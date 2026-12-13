"""
Strategy-agnostic, high-speed pending-order (STOP) and market-order (MARKET)
backtest engine. Computes exact Max R:R (MFE) strictly prior to Stop-Loss
and evaluates fixed-R:R outcomes with trading fees.
Parallelizes across all (strategy, symbol, timeframe) combinations via
ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import os
from typing import Any

import numpy as np
import pandas as pd

from src.indicators import tv_adx, tv_atr, tv_ema, tv_rsi, tv_sma
from strategies.base_strategy import BaseStrategy


STANDARD_MARKET_FEATURES = [
    "mkt_rsi",
    "mkt_adx",
    "mkt_dist_ema50_atr",
    "mkt_dist_ema200_atr",
    "mkt_vol_ma_ratio",
    "mkt_body_atr_ratio",
    "mkt_hour_of_day",
]


@dataclass
class BacktestConfig:
    """Configuration for order execution, fees, and portfolio sizing."""

    fee_rate: float = 0.0003  # 0.03% per side
    risk_per_trade: float = 0.01  # 1% equity risk per trade
    initial_capital: float = 10_000.0
    allow_overlapping: bool = False


def attach_standard_market_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute standard zero-lookahead market context features on `df`
    (reusing already-computed indicator columns when present).
    """
    out = df.copy()
    open_ = out["open"].astype(np.float64)
    high = out["high"].astype(np.float64)
    low = out["low"].astype(np.float64)
    close = out["close"].astype(np.float64)
    volume = out["volume"].astype(np.float64)

    rsi = out["rsi"] if "rsi" in out.columns else tv_rsi(close, 14)
    atr = out["atr"] if "atr" in out.columns else tv_atr(high, low, close, 14)
    adx = out["adx"] if "adx" in out.columns else tv_adx(high, low, close, 14)
    ema50 = out["ema50"] if "ema50" in out.columns else tv_ema(close, 50)
    ema200 = out["ema200"] if "ema200" in out.columns else tv_ema(close, 200)
    vol_ma = out["vol_ma"] if "vol_ma" in out.columns else tv_sma(volume, 20)

    safe_atr = atr.replace(0.0, np.nan)
    safe_vol_ma = vol_ma.replace(0.0, np.nan)

    out["mkt_rsi"] = rsi.fillna(50.0)
    out["mkt_adx"] = adx.fillna(20.0)
    out["mkt_dist_ema50_atr"] = ((close - ema50) / safe_atr).fillna(0.0)
    out["mkt_dist_ema200_atr"] = ((close - ema200) / safe_atr).fillna(0.0)
    out["mkt_vol_ma_ratio"] = (volume / safe_vol_ma).fillna(0.0)
    out["mkt_body_atr_ratio"] = ((close - open_).abs() / safe_atr).fillna(0.0)

    if "timestamp" in out.columns:
        out["mkt_hour_of_day"] = pd.to_datetime(out["timestamp"], utc=True).dt.hour
    elif isinstance(out.index, pd.DatetimeIndex):
        out["mkt_hour_of_day"] = out.index.hour
    else:
        out["mkt_hour_of_day"] = 0

    return out


def evaluate_fixed_rr_on_trades(
    active_trades: pd.DataFrame,
    target_rr: float | dict[str, float],
    fee_rate: float = 0.0003,
) -> pd.DataFrame:
    """
    Given active trades with computed `max_rr`, evaluate fixed Take-Profit
    target(s) `target_rr` including trading fees on both sides.
    """
    if active_trades.empty:
        return active_trades.copy()

    df = active_trades.copy()
    if isinstance(target_rr, dict):
        rr_arr = df["strategy_id"].map(lambda s: float(target_rr.get(s, 2.0))).to_numpy(
            dtype=np.float64
        )
    else:
        rr_arr = np.full(len(df), float(target_rr), dtype=np.float64)

    max_rr = df["max_rr"].to_numpy(dtype=np.float64)
    entry_p = df["entry_price"].to_numpy(dtype=np.float64)
    sl_p = df["sl_price"].to_numpy(dtype=np.float64)
    one_r = df["one_r"].to_numpy(dtype=np.float64)
    direction = df["direction"].to_numpy(dtype=np.int64)

    is_win = max_rr >= rr_arr
    tp_p = np.where(direction == 1, entry_p + rr_arr * one_r, entry_p - rr_arr * one_r)
    exit_p = np.where(is_win, tp_p, sl_p)
    fee_r = ((entry_p + np.maximum(exit_p, 0.0)) * fee_rate) / one_r
    net_r = np.where(is_win, rr_arr - fee_r, -1.0 - fee_r)

    df["rr_target"] = rr_arr
    df["tp_price"] = tp_p
    df["exit_price"] = exit_p
    df["outcome"] = np.where(is_win, "win", "loss")
    df["target"] = is_win.astype(np.int64)
    df["net_r"] = net_r
    return df


def _resolve_exit_param(val: float | dict[str, float], sid: str, default: float) -> float:
    if isinstance(val, dict):
        return float(val.get(sid, default))
    return float(val)


def simulate_single_trade_multistage(
    *,
    entry_price: float,
    sl_price: float,
    one_r: float,
    direction: int,
    stopped_on_trigger_bar: bool,
    path_fav_r: tuple[float, ...] | list[float],
    path_adv_r: tuple[float, ...] | list[float],
    be_trigger_rr: float = 2.0,
    tp1_rr: float = 5.0,
    tp1_close_pct: float = 0.40,
    tp2_rr: float = 10.0,
    fee_rate: float = 0.0003,
) -> tuple[float, str, float]:
    """
    Simulate candle-by-candle multi-stage exit management with exact leg fees:
      1. Move SL to Break-Even (fee-adjusted so remaining leg nets 0.0R) at `be_trigger_rr`.
      2. Close `tp1_close_pct` at `tp1_rr`.
      3. Close remaining position at `tp2_rr`.
    Returns (net_r, exit_stage, final_exit_price).
    """
    if stopped_on_trigger_bar or not path_fav_r:
        fee_r = ((entry_price + max(sl_price, 0.0)) * fee_rate) / one_r
        return -1.0 - fee_r, "SL", sl_price

    remaining = 1.0
    realized_gross_r = 0.0
    fee_r_total = (entry_price * fee_rate) / one_r  # entry leg fee

    # Fee-adjusted Break-Even R so remaining leg nets 0.0R if stopped at BE
    be_sl_r = (2.0 * entry_price * fee_rate) / one_r if entry_price > 0 else 0.0
    be_active = False
    tp1_hit = False
    current_sl_r = -1.0
    exit_stage = "SL"
    last_exit_price = sl_price

    def _r_to_price(r_mult: float) -> float:
        return entry_price + r_mult * one_r if direction == 1 else entry_price - r_mult * one_r

    for idx_bar, (fav_r, adv_r) in enumerate(zip(path_fav_r, path_adv_r)):
        # On bars after entry trigger, check SL/BE first (conservative intrabar rule)
        if idx_bar > 0 and adv_r <= current_sl_r:
            exit_px = max(_r_to_price(current_sl_r), 0.0)
            realized_gross_r += remaining * current_sl_r
            fee_r_total += remaining * (exit_px * fee_rate) / one_r
            remaining = 0.0
            exit_stage = ("TP1+BE" if tp1_hit else "BE") if be_active else ("TP1+SL" if tp1_hit else "SL")
            last_exit_price = exit_px
            break

        # Upside stage checks in order: BE trigger -> TP1 -> TP2
        if be_trigger_rr > 0.0 and not be_active and fav_r >= be_trigger_rr:
            be_active = True
            current_sl_r = be_sl_r

        if tp1_close_pct > 0.0 and not tp1_hit and fav_r >= tp1_rr and remaining > 1e-9:
            close_frac = min(remaining, max(0.0, min(1.0, tp1_close_pct)))
            tp1_px = max(_r_to_price(tp1_rr), 0.0)
            realized_gross_r += close_frac * tp1_rr
            fee_r_total += close_frac * (tp1_px * fee_rate) / one_r
            remaining -= close_frac
            tp1_hit = True
            last_exit_price = tp1_px
            if remaining <= 1e-9:
                exit_stage = "TP1"
                break

        if remaining > 1e-9 and fav_r >= tp2_rr:
            tp2_px = max(_r_to_price(tp2_rr), 0.0)
            realized_gross_r += remaining * tp2_rr
            fee_r_total += remaining * (tp2_px * fee_rate) / one_r
            remaining = 0.0
            exit_stage = "TP2"
            last_exit_price = tp2_px
            break

    if remaining > 1e-9:
        exit_px = max(_r_to_price(current_sl_r), 0.0)
        realized_gross_r += remaining * current_sl_r
        fee_r_total += remaining * (exit_px * fee_rate) / one_r
        exit_stage = ("TP1+BE" if tp1_hit else "BE") if be_active else ("TP1+SL" if tp1_hit else "SL")
        last_exit_price = exit_px

    net_r = realized_gross_r - fee_r_total
    return net_r, exit_stage, last_exit_price


def evaluate_multistage_exit_on_trades(
    active_trades: pd.DataFrame,
    be_trigger_rr: float | dict[str, float] = 2.0,
    tp1_rr: float | dict[str, float] = 5.0,
    tp1_close_pct: float | dict[str, float] = 0.40,
    tp2_rr: float | dict[str, float] = 10.0,
    fee_rate: float = 0.0003,
) -> pd.DataFrame:
    """Evaluate multi-stage BE + TP1 + TP2 exit plan on all active trades."""
    if active_trades.empty:
        return active_trades.copy()

    df = active_trades.copy()
    has_paths = "path_fav_r" in df.columns and "path_adv_r" in df.columns

    net_rs = []
    stages = []
    exit_prices = []
    be_prices = []
    tp1_prices = []
    tp2_prices = []
    rr_targets = []
    is_wins = []

    for _, r in df.iterrows():
        sid = str(r["strategy_id"])
        be_r = _resolve_exit_param(be_trigger_rr, sid, 2.0)
        t1_r = _resolve_exit_param(tp1_rr, sid, 5.0)
        t1_pct = _resolve_exit_param(tp1_close_pct, sid, 0.40)
        t2_r = _resolve_exit_param(tp2_rr, sid, 10.0)

        ep = float(r["entry_price"])
        slp = float(r["sl_price"])
        one_r = float(r["one_r"])
        sig = int(r["direction"])

        if has_paths:
            net_r, stage, ex_px = simulate_single_trade_multistage(
                entry_price=ep,
                sl_price=slp,
                one_r=one_r,
                direction=sig,
                stopped_on_trigger_bar=bool(r.get("stopped_on_trigger_bar", False)),
                path_fav_r=r["path_fav_r"],
                path_adv_r=r["path_adv_r"],
                be_trigger_rr=be_r,
                tp1_rr=t1_r,
                tp1_close_pct=t1_pct,
                tp2_rr=t2_r,
                fee_rate=fee_rate,
            )
        else:
            max_rr = float(r["max_rr"])
            win = max_rr >= t2_r
            ex_px = (ep + t2_r * one_r if sig == 1 else ep - t2_r * one_r) if win else slp
            fee_r = ((ep + max(ex_px, 0.0)) * fee_rate) / one_r
            net_r = (t2_r - fee_r) if win else (-1.0 - fee_r)
            stage = "TP2" if win else "SL"

        be_px = (ep + be_r * one_r if sig == 1 else ep - be_r * one_r) if be_r > 0 else np.nan
        tp1_px = (ep + t1_r * one_r if sig == 1 else ep - t1_r * one_r) if t1_pct > 0 else np.nan
        tp2_px = ep + t2_r * one_r if sig == 1 else ep - t2_r * one_r

        net_rs.append(net_r)
        stages.append(stage)
        exit_prices.append(ex_px)
        be_prices.append(be_px)
        tp1_prices.append(tp1_px)
        tp2_prices.append(tp2_px)
        rr_targets.append(t2_r)
        is_wins.append(1 if net_r > 0.0 else 0)

    df["rr_target"] = rr_targets
    df["be_trigger_price"] = be_prices
    df["tp1_price"] = tp1_prices
    df["tp2_price"] = tp2_prices
    df["tp_price"] = tp2_prices
    df["exit_price"] = exit_prices
    df["exit_stage"] = stages
    df["outcome"] = ["win" if w == 1 else "loss" for w in is_wins]
    df["target"] = is_wins
    df["net_r"] = net_rs
    return df


def backtest_strategy_chart(
    enriched_df: pd.DataFrame,
    strategy_id: str,
    symbol: str,
    timeframe: str,
    config: BacktestConfig,
    custom_feature_cols: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Simulate STOP and MARKET signals produced by any `BaseStrategy` on a
    single (symbol, timeframe) DataFrame, computing exact `max_rr` (MFE).
    """
    n = len(enriched_df)
    if n < 3:
        return pd.DataFrame(), pd.DataFrame()

    df = attach_standard_market_features(enriched_df)
    opens = df["open"].to_numpy(dtype=np.float64)
    highs = df["high"].to_numpy(dtype=np.float64)
    lows = df["low"].to_numpy(dtype=np.float64)
    signals = df["signal"].to_numpy(dtype=np.int64)
    order_types = df["order_type"].astype(str).to_numpy()
    entry_prices = df["entry_price"].to_numpy(dtype=np.float64)
    sl_prices = df["sl_price"].to_numpy(dtype=np.float64)
    max_waits = df["max_wait_bars"].to_numpy(dtype=np.int64)
    timestamps_dt = pd.to_datetime(df["timestamp"], utc=True)
    timestamps = timestamps_dt.to_numpy()
    ts_sec_arr = (
        timestamps_dt - pd.Timestamp("1970-01-01", tz="UTC")
    ).dt.total_seconds().astype("int64").to_numpy()

    # Collect standard + strategy custom ML feature columns
    auto_feat_cols = [c for c in df.columns if c.startswith("feat_")]
    extra_cols = list(dict.fromkeys([*(custom_feature_cols or []), *auto_feat_cols]))
    all_feat_cols = [*STANDARD_MARKET_FEATURES, *extra_cols]
    feat_arrays = {col: df[col].to_numpy(dtype=np.float64) for col in all_feat_cols if col in df.columns}

    active_trades: list[dict] = []
    setup_records: list[dict] = []
    next_allowed_idx = 0

    filt_adx_arr = (
        enriched_df["filtered_by_adx"].to_numpy(dtype=np.int64)
        if "filtered_by_adx" in enriched_df.columns
        else None
    )
    filt_sess_arr = (
        enriched_df["filtered_by_session"].to_numpy(dtype=np.int64)
        if "filtered_by_session" in enriched_df.columns
        else None
    )

    for i in range(n - 1):
        if filt_adx_arr is not None and filt_adx_arr[i] == 1:
            setup_records.append(
                {
                    "strategy_id": strategy_id,
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "signal_time": timestamps[i],
                    "status": "FILTERED_ADX",
                }
            )
            continue
        if filt_sess_arr is not None and filt_sess_arr[i] == 1:
            setup_records.append(
                {
                    "strategy_id": strategy_id,
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "signal_time": timestamps[i],
                    "status": "FILTERED_SESSION",
                }
            )
            continue

        if not config.allow_overlapping and i < next_allowed_idx:
            continue

        sig = int(signals[i])
        if sig not in (1, -1):
            continue

        sl_price = sl_prices[i]
        if np.isnan(sl_price):
            continue

        o_type = order_types[i].upper()
        if o_type == "MARKET":
            entry_price = opens[i + 1]
            status = "active"
            trigger_idx = i + 1
            if sig == 1:
                stopped_on_trigger_bar = lows[trigger_idx] <= sl_price
            else:
                stopped_on_trigger_bar = highs[trigger_idx] >= sl_price
        else:
            # Pending STOP order
            entry_price = entry_prices[i]
            if np.isnan(entry_price):
                continue
            wait_bars = max(1, int(max_waits[i]))
            max_wait_idx = min(n - 1, i + wait_bars)
            status = "expired"
            trigger_idx = -1
            stopped_on_trigger_bar = False

            for j in range(i + 1, max_wait_idx + 1):
                if sig == 1:
                    hit_trig = highs[j] >= entry_price
                    hit_sl = lows[j] <= sl_price
                else:
                    hit_trig = lows[j] <= entry_price
                    hit_sl = highs[j] >= sl_price

                if hit_sl and not hit_trig:
                    status = "CANCELED_SL_BREACHED"
                    break
                if hit_trig and hit_sl:
                    # Conservative same-candle conflict: treat as triggered & immediately stopped out (1R loss)
                    status = "active"
                    trigger_idx = j
                    stopped_on_trigger_bar = True
                    break
                if hit_trig:
                    status = "active"
                    trigger_idx = j
                    break

        one_r = abs(entry_price - sl_price)
        if one_r <= 0.0:
            continue

        setup_records.append(
            {
                "strategy_id": strategy_id,
                "symbol": symbol,
                "timeframe": timeframe,
                "signal_time": timestamps[i],
                "status": status,
            }
        )

        if status != "active":
            continue

        # Track Max R:R (MFE) & candle-by-candle path strictly before SL is touched
        path_fav_r: list[float] = []
        path_adv_r: list[float] = []
        if stopped_on_trigger_bar:
            max_rr = 0.0
            exit_idx = trigger_idx
            resolved = True
            path_fav_r.append(0.0)
            path_adv_r.append(-1.0)
        else:
            if sig == 1:
                fav0 = max(0.0, (highs[trigger_idx] - entry_price) / one_r)
                adv0 = min(0.0, (lows[trigger_idx] - entry_price) / one_r)
            else:
                fav0 = max(0.0, (entry_price - lows[trigger_idx]) / one_r)
                adv0 = min(0.0, (entry_price - highs[trigger_idx]) / one_r)
            max_rr = fav0
            path_fav_r.append(fav0)
            path_adv_r.append(adv0)

            exit_idx = n - 1
            resolved = False
            for k in range(trigger_idx + 1, n):
                if sig == 1:
                    fav_k = (highs[k] - entry_price) / one_r
                    adv_k = (lows[k] - entry_price) / one_r
                    path_fav_r.append(fav_k)
                    path_adv_r.append(adv_k)
                    if lows[k] <= sl_price:
                        exit_idx = k
                        resolved = True
                        break
                    max_rr = max(max_rr, fav_k)
                else:
                    fav_k = (entry_price - lows[k]) / one_r
                    adv_k = (entry_price - highs[k]) / one_r
                    path_fav_r.append(fav_k)
                    path_adv_r.append(adv_k)
                    if highs[k] >= sl_price:
                        exit_idx = k
                        resolved = True
                        break
                    max_rr = max(max_rr, fav_k)

        if not resolved or trigger_idx <= i or exit_idx < trigger_idx:
            continue

        if not config.allow_overlapping:
            next_allowed_idx = exit_idx + 1

        max_rr_price = (
            entry_price + max_rr * one_r
            if sig == 1
            else entry_price - max_rr * one_r
        )
        record = {
            "strategy_id": strategy_id,
            "symbol": symbol,
            "timeframe": timeframe,
            "direction": sig,
            "side": "LONG" if sig == 1 else "SHORT",
            "order_type": o_type,
            "setup_time": timestamps[i],
            "signal_time": timestamps[i],
            "entry_time": timestamps[trigger_idx],
            "exit_time": timestamps[exit_idx],
            "setup_ts": int(ts_sec_arr[i]),
            "entry_ts": int(ts_sec_arr[trigger_idx]),
            "exit_ts": int(ts_sec_arr[exit_idx]),
            "bars_to_fill": trigger_idx - i,
            "bars_to_sl": exit_idx - trigger_idx + 1,
            "entry_price": entry_price,
            "sl_price": sl_price,
            "one_r": one_r,
            "max_rr": max_rr,
            "max_rr_price": max_rr_price,
            "stopped_on_trigger_bar": stopped_on_trigger_bar,
            "path_fav_r": tuple(path_fav_r),
            "path_adv_r": tuple(path_adv_r),
        }
        for col, arr in feat_arrays.items():
            val = arr[i]
            record[col] = 0.0 if np.isnan(val) else float(val)

        active_trades.append(record)

    trades_df = pd.DataFrame(active_trades) if active_trades else pd.DataFrame()
    setups_df = pd.DataFrame(setup_records) if setup_records else pd.DataFrame()
    return trades_df, setups_df


def _process_strategy_chart_worker(
    task: tuple[type[BaseStrategy], dict[str, Any] | None, str, str, pd.DataFrame, BacktestConfig],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Top-level picklable worker for (strategy, symbol, timeframe) execution."""
    strategy_cls, params, symbol, timeframe, raw_df, bt_cfg = task
    strategy = strategy_cls()
    enriched = strategy.generate_signals(raw_df, params=params)
    return backtest_strategy_chart(
        enriched_df=enriched,
        strategy_id=strategy.strategy_id,
        symbol=symbol,
        timeframe=timeframe,
        config=bt_cfg,
        custom_feature_cols=strategy.get_custom_feature_names(),
    )


def run_parallel_backtest(
    raw_charts: dict[tuple[str, str], pd.DataFrame],
    strategies: dict[str, BaseStrategy],
    params_by_strategy: dict[str, dict[str, Any]] | None = None,
    bt_cfg: BacktestConfig | None = None,
    max_workers: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run signal generation and pending/market MFE backtesting across all
    (strategy, symbol, timeframe) combinations in parallel via ProcessPoolExecutor.
    """
    cfg = bt_cfg or BacktestConfig()
    params_map = params_by_strategy or {}

    tasks = [
        (
            type(strat),
            params_map.get(strat_id),
            sym,
            tf,
            df,
            cfg,
        )
        for strat_id, strat in strategies.items()
        for (sym, tf), df in raw_charts.items()
    ]
    if not tasks:
        return pd.DataFrame(), pd.DataFrame()

    if len(tasks) == 1:
        results = [_process_strategy_chart_worker(tasks[0])]
    else:
        cpu_n = os.cpu_count() or 1
        workers = min(max_workers or cpu_n, len(tasks))
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_process_strategy_chart_worker, tasks))

    trade_frames = [t for t, _ in results if not t.empty]
    setup_frames = [s for _, s in results if not s.empty]

    all_trades = (
        pd.concat(trade_frames, ignore_index=True)
        .sort_values("entry_time")
        .reset_index(drop=True)
        if trade_frames
        else pd.DataFrame()
    )
    all_setups = (
        pd.concat(setup_frames, ignore_index=True)
        .sort_values("signal_time")
        .reset_index(drop=True)
        if setup_frames
        else pd.DataFrame()
    )
    return all_trades, all_setups


def simulate_equity_curve(
    evaluated_trades: pd.DataFrame,
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> pd.DataFrame:
    """Compute cumulative R and compounded dollar equity curve."""
    if evaluated_trades.empty:
        return evaluated_trades.copy()

    df = evaluated_trades.sort_values("entry_time").reset_index(drop=True).copy()
    equity = initial_capital
    equities = []
    pnls = []

    net_r_arr = df["net_r"].to_numpy(dtype=np.float64)
    df["cum_r"] = np.cumsum(net_r_arr)

    for net_r in net_r_arr:
        risk_amt = equity * risk_per_trade
        pnl = risk_amt * net_r
        equity = max(0.0, equity + pnl)
        pnls.append(pnl)
        equities.append(equity)

    df["pnl_dollar"] = pnls
    df["equity"] = equities
    return df


def compute_metrics(
    evaluated_trades: pd.DataFrame,
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> dict[str, float | int]:
    """Compute comprehensive performance metrics for evaluated fixed-R:R trades."""
    if evaluated_trades.empty:
        return {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate_pct": 0.0,
            "avg_max_rr": 0.0,
            "median_max_rr": 0.0,
            "p75_max_rr": 0.0,
            "expectancy_r": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "max_drawdown_r": 0.0,
            "net_r_total": 0.0,
            "net_profit": 0.0,
            "net_return_pct": 0.0,
        }

    sim = simulate_equity_curve(evaluated_trades, initial_capital, risk_per_trade)
    total_trades = len(sim)
    wins = int((sim["target"] == 1).sum())
    losses = total_trades - wins
    win_rate = wins / total_trades

    max_rr_vals = sim["max_rr"].to_numpy(dtype=np.float64)
    expectancy_r = float(sim["net_r"].mean())
    net_r_total = float(sim["net_r"].sum())

    gross_profit_usd = float(sim.loc[sim["pnl_dollar"] > 0, "pnl_dollar"].sum())
    gross_loss_usd = float(sim.loc[sim["pnl_dollar"] < 0, "pnl_dollar"].abs().sum())
    if gross_loss_usd > 0.0:
        profit_factor = gross_profit_usd / gross_loss_usd
    elif gross_profit_usd > 0.0:
        profit_factor = 999.0
    else:
        profit_factor = 0.0

    equity_curve = np.concatenate(([initial_capital], sim["equity"].to_numpy()))
    running_max = np.maximum.accumulate(equity_curve)
    drawdowns = (running_max - equity_curve) / np.where(running_max > 0, running_max, 1.0)
    max_drawdown_pct = float(np.max(drawdowns) * 100.0)

    cum_r_curve = np.concatenate(([0.0], sim["cum_r"].to_numpy()))
    cum_r_peak = np.maximum.accumulate(cum_r_curve)
    max_drawdown_r = float(np.max(cum_r_peak - cum_r_curve))

    final_equity = float(sim["equity"].iloc[-1])
    net_profit = final_equity - initial_capital
    net_return_pct = (net_profit / initial_capital) * 100.0

    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": round(win_rate * 100.0, 2),
        "avg_max_rr": round(float(np.mean(max_rr_vals)), 3),
        "median_max_rr": round(float(np.median(max_rr_vals)), 3),
        "p75_max_rr": round(float(np.percentile(max_rr_vals, 75)), 3),
        "expectancy_r": round(expectancy_r, 4),
        "profit_factor": round(profit_factor, 3),
        "max_drawdown_pct": round(max_drawdown_pct, 2),
        "max_drawdown_r": round(max_drawdown_r, 2),
        "net_r_total": round(net_r_total, 2),
        "net_profit": round(net_profit, 2),
        "net_return_pct": round(net_return_pct, 2),
    }

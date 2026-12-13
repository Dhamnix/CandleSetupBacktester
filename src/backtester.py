"""
Realistic pending-order (trigger) backtest engine that computes exact
Max R:R (Maximum Favorable Excursion) and fixed-R:R outcomes with fees.
Each of the 4 setup categories is tracked independently, and chart
processing scales across CPU cores via ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
import os

import numpy as np
import pandas as pd

from src.strategy import SETUP_CATEGORIES, DhamnixSetupStrategy, StrategyConfig


ML_FEATURE_COLUMNS = [
    # Setup category one-hot
    "cat_long_green",
    "cat_long_yellow",
    "cat_short_red",
    "cat_short_yellow",
    # Confirmation flags
    "rsi_flag",
    "vol_up",
    "ma_vol_up",
    # Candle geometry & setup risk
    "lower_wick_body_ratio",
    "upper_wick_body_ratio",
    "body_atr_ratio",
    "setup_risk_atr",
    "vol_ma_ratio",
    # SMA7 slope & wick position
    "sma7_slope_norm",
    "sma7_wick_pos",
    # Market regime
    "rsi",
    "adx",
    "dist_ema50_atr",
    "dist_ema200_atr",
    "hour_of_day",
]


@dataclass
class BacktestConfig:
    """Configuration for pending-order execution, fees, and portfolio sizing."""

    max_trigger_wait_bars: int = 3
    fee_rate: float = 0.0005  # 0.05% per side
    risk_per_trade: float = 0.01  # 1% equity risk per trade
    initial_capital: float = 10_000.0
    allow_overlapping: bool = False
    setup_filter: set[str] | None = field(default=None)


def evaluate_fixed_rr_on_trades(
    active_trades: pd.DataFrame,
    target_rr: float | dict[str, float],
    fee_rate: float = 0.0005,
) -> pd.DataFrame:
    """
    Given active trades with computed `max_rr`, evaluate fixed Take-Profit
    target(s) `target_rr` including trading fees on both sides.
    """
    if active_trades.empty:
        return active_trades.copy()

    df = active_trades.copy()
    if isinstance(target_rr, dict):
        rr_arr = df["setup_type"].map(lambda s: float(target_rr.get(s, 2.0))).to_numpy(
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


def backtest_chart(
    df: pd.DataFrame,
    symbol: str,
    timeframe: str,
    config: BacktestConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run pending-order backtest on a single enriched (symbol, timeframe) DataFrame.
    Each of the 4 setup categories maintains independent non-overlapping state.
    """
    n = len(df)
    if n < 3:
        return pd.DataFrame(), pd.DataFrame()

    highs = df["high"].to_numpy(dtype=np.float64)
    lows = df["low"].to_numpy(dtype=np.float64)
    atrs = df["atr"].to_numpy(dtype=np.float64)
    setup_types = df["setup_type"].to_numpy()
    directions = df["direction"].to_numpy(dtype=np.int64)
    trigger_prices = df["trigger_price"].to_numpy(dtype=np.float64)
    sl_prices = df["sl_price"].to_numpy(dtype=np.float64)
    timestamps = pd.to_datetime(df["timestamp"], utc=True).to_numpy()

    rsi_arr = df["rsi"].to_numpy(dtype=np.float64)
    adx_arr = df["adx"].to_numpy(dtype=np.float64)
    rsi_flag_arr = df["rsi_flag"].to_numpy(dtype=np.int64)
    vol_up_arr = df["vol_up"].to_numpy(dtype=np.int64)
    ma_vol_up_arr = df["ma_vol_up"].to_numpy(dtype=np.int64)
    lw_body_arr = df["lower_wick_body_ratio"].to_numpy(dtype=np.float64)
    uw_body_arr = df["upper_wick_body_ratio"].to_numpy(dtype=np.float64)
    body_atr_arr = df["body_atr_ratio"].to_numpy(dtype=np.float64)
    setup_risk_atr_arr = df["setup_risk_atr"].to_numpy(dtype=np.float64)
    vol_ma_ratio_arr = df["vol_ma_ratio"].to_numpy(dtype=np.float64)
    sma_slope_arr = df["sma7_slope_norm"].to_numpy(dtype=np.float64)
    sma_wick_pos_arr = df["sma7_wick_pos"].to_numpy(dtype=np.float64)
    dist_ema50_arr = df["dist_ema50_atr"].to_numpy(dtype=np.float64)
    dist_ema200_arr = df["dist_ema200_atr"].to_numpy(dtype=np.float64)
    hour_arr = df["hour_of_day"].to_numpy(dtype=np.int64)

    active_trades: list[dict] = []
    setup_records: list[dict] = []
    next_allowed_by_setup: dict[str, int] = {cat: 0 for cat in SETUP_CATEGORIES}

    for i in range(n - 1):
        setup_type = str(setup_types[i])
        if not setup_type:
            continue
        if config.setup_filter is not None and setup_type not in config.setup_filter:
            continue
        if not config.allow_overlapping and i < next_allowed_by_setup.get(setup_type, 0):
            continue

        atr_val = atrs[i]
        entry_price = trigger_prices[i]
        sl_price = sl_prices[i]
        if (
            np.isnan(atr_val)
            or atr_val <= 0.0
            or np.isnan(entry_price)
            or np.isnan(sl_price)
        ):
            continue

        direction = int(directions[i])
        one_r = abs(entry_price - sl_price)
        if one_r <= 0.0:
            continue

        # --- Phase 1: Pending Order Activation / Invalidation / Expiry ---
        max_wait = min(n - 1, i + config.max_trigger_wait_bars)
        status = "expired"
        trigger_idx = -1
        stopped_on_trigger_bar = False

        for j in range(i + 1, max_wait + 1):
            if direction == 1:
                hit_trig = highs[j] >= entry_price
                hit_sl = lows[j] <= sl_price
            else:
                hit_trig = lows[j] <= entry_price
                hit_sl = highs[j] >= sl_price

            if hit_sl and not hit_trig:
                status = "invalidated"
                break
            if hit_trig and hit_sl:
                status = "active"
                trigger_idx = j
                stopped_on_trigger_bar = True
                break
            if hit_trig:
                status = "active"
                trigger_idx = j
                break

        setup_records.append(
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "setup_type": setup_type,
                "signal_time": timestamps[i],
                "status": status,
            }
        )

        if status != "active":
            continue

        # --- Phase 2: Track Max R:R (MFE) strictly before SL is touched ---
        if stopped_on_trigger_bar:
            max_rr = 0.0
            exit_idx = trigger_idx
            resolved = True
        else:
            if direction == 1:
                max_rr = max(0.0, (highs[trigger_idx] - entry_price) / one_r)
            else:
                max_rr = max(0.0, (entry_price - lows[trigger_idx]) / one_r)

            exit_idx = n - 1
            resolved = False
            for k in range(trigger_idx + 1, n):
                if direction == 1:
                    if lows[k] <= sl_price:
                        exit_idx = k
                        resolved = True
                        break
                    max_rr = max(max_rr, (highs[k] - entry_price) / one_r)
                else:
                    if highs[k] >= sl_price:
                        exit_idx = k
                        resolved = True
                        break
                    max_rr = max(max_rr, (entry_price - lows[k]) / one_r)

        if not resolved:
            continue

        if not config.allow_overlapping:
            next_allowed_by_setup[setup_type] = exit_idx + 1

        active_trades.append(
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "setup_type": setup_type,
                "direction": direction,
                "signal_time": timestamps[i],
                "entry_time": timestamps[trigger_idx],
                "exit_time": timestamps[exit_idx],
                "bars_to_fill": trigger_idx - i,
                "bars_to_sl": exit_idx - trigger_idx + 1,
                "entry_price": entry_price,
                "sl_price": sl_price,
                "one_r": one_r,
                "max_rr": max_rr,
                "cat_long_green": int(setup_type == "long_green"),
                "cat_long_yellow": int(setup_type == "long_yellow"),
                "cat_short_red": int(setup_type == "short_red"),
                "cat_short_yellow": int(setup_type == "short_yellow"),
                "rsi_flag": int(rsi_flag_arr[i]),
                "vol_up": int(vol_up_arr[i]),
                "ma_vol_up": int(ma_vol_up_arr[i]),
                "lower_wick_body_ratio": float(lw_body_arr[i]),
                "upper_wick_body_ratio": float(uw_body_arr[i]),
                "body_atr_ratio": float(body_atr_arr[i]),
                "setup_risk_atr": float(setup_risk_atr_arr[i]),
                "vol_ma_ratio": float(vol_ma_ratio_arr[i]),
                "sma7_slope_norm": float(sma_slope_arr[i]),
                "sma7_wick_pos": float(sma_wick_pos_arr[i]),
                "rsi": float(rsi_arr[i]) if not np.isnan(rsi_arr[i]) else 50.0,
                "adx": float(adx_arr[i]) if not np.isnan(adx_arr[i]) else 20.0,
                "dist_ema50_atr": float(dist_ema50_arr[i]),
                "dist_ema200_atr": float(dist_ema200_arr[i]),
                "hour_of_day": int(hour_arr[i]),
            }
        )

    trades_df = pd.DataFrame(active_trades) if active_trades else pd.DataFrame()
    setups_df = pd.DataFrame(setup_records) if setup_records else pd.DataFrame()
    return trades_df, setups_df


def _process_raw_chart_worker(
    task: tuple[str, str, pd.DataFrame, StrategyConfig, BacktestConfig],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Top-level picklable worker for parallel signal generation + chart backtest."""
    symbol, timeframe, raw_df, strat_cfg, bt_cfg = task
    enriched = DhamnixSetupStrategy(config=strat_cfg).generate_signals(raw_df)
    return backtest_chart(enriched, symbol, timeframe, bt_cfg)


def run_parallel_backtest(
    raw_charts: dict[tuple[str, str], pd.DataFrame],
    strat_cfg: StrategyConfig,
    bt_cfg: BacktestConfig,
    max_workers: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate signals and run pending-order MFE backtests across all raw charts
    in parallel using ProcessPoolExecutor (with safe fallback for single-chart runs).
    """
    tasks = [
        (sym, tf, df, strat_cfg, bt_cfg)
        for (sym, tf), df in raw_charts.items()
    ]
    if not tasks:
        return pd.DataFrame(), pd.DataFrame()

    trade_frames: list[pd.DataFrame] = []
    setup_frames: list[pd.DataFrame] = []

    if len(tasks) == 1:
        results = [_process_raw_chart_worker(tasks[0])]
    else:
        cpu_n = os.cpu_count() or 1
        workers = min(max_workers or cpu_n, len(tasks))
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_process_raw_chart_worker, tasks))

    for t_df, s_df in results:
        if not t_df.empty:
            trade_frames.append(t_df)
        if not s_df.empty:
            setup_frames.append(s_df)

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


def backtest_portfolio(
    charts: dict[tuple[str, str], pd.DataFrame],
    config: BacktestConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run pending-order backtest across already-enriched charts."""
    trade_frames: list[pd.DataFrame] = []
    setup_frames: list[pd.DataFrame] = []

    for (symbol, timeframe), df in charts.items():
        t_df, s_df = backtest_chart(df, symbol, timeframe, config)
        if not t_df.empty:
            trade_frames.append(t_df)
        if not s_df.empty:
            setup_frames.append(s_df)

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

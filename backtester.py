"""
Realistic, zero-lookahead backtest engine for the Setup + Momentum Filter strategy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

from indicators import SETUP_CATEGORIES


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
    # Candle & volume ratios
    "lower_wick_body_ratio",
    "upper_wick_body_ratio",
    "body_atr_ratio",
    "vol_ma_ratio",
    # SMA7 slope & wick position
    "sma7_slope_norm",
    "sma7_wick_pos",
    # Market context
    "rsi",
    "adx",
    "dist_ema50_atr",
    "dist_ema200_atr",
    "hour_of_day",
]


@dataclass
class BacktestConfig:
    """Configuration for trade execution, risk, and costs."""

    sl_mode: Literal["candle_wick", "atr"] = "candle_wick"
    sl_atr_buffer: float = 0.25
    sl_atr_mult: float = 1.5
    rr_ratio: float | dict[str, float] = 2.0
    sl_buffer_by_setup: dict[str, float] | None = None
    fee_rate: float = 0.0005  # 0.05% taker fee per side
    slippage_rate: float = 0.0002  # 0.02% slippage per side
    risk_per_trade: float = 0.01  # 1% of equity risked per trade
    initial_capital: float = 10_000.0
    allow_overlapping: bool = False
    setup_filter: set[str] | None = field(default=None)


def _get_rr_for_setup(config: BacktestConfig, setup_type: str) -> float:
    if isinstance(config.rr_ratio, dict):
        return float(config.rr_ratio.get(setup_type, 2.0))
    return float(config.rr_ratio)


def _get_sl_param_for_setup(config: BacktestConfig, setup_type: str) -> float:
    if config.sl_buffer_by_setup is not None and setup_type in config.sl_buffer_by_setup:
        return float(config.sl_buffer_by_setup[setup_type])
    if config.sl_mode == "candle_wick":
        return float(config.sl_atr_buffer)
    return float(config.sl_atr_mult)


def backtest_chart(
    df: pd.DataFrame,
    symbol: str,
    timeframe: str,
    config: BacktestConfig,
) -> pd.DataFrame:
    """
    Run backtest on a single (symbol, timeframe) DataFrame that already has
    indicators, setup signals, and ML features computed.
    """
    n = len(df)
    if n < 3:
        return pd.DataFrame()

    opens = df["open"].to_numpy(dtype=np.float64)
    highs = df["high"].to_numpy(dtype=np.float64)
    lows = df["low"].to_numpy(dtype=np.float64)
    atrs = df["atr"].to_numpy(dtype=np.float64)
    setup_types = df["setup_type"].to_numpy()
    directions = df["direction"].to_numpy(dtype=np.int64)
    timestamps = pd.to_datetime(df["timestamp"], utc=True).to_numpy()

    # Pre-extract ML feature arrays
    rsi_arr = df["rsi"].to_numpy(dtype=np.float64)
    adx_arr = df["adx"].to_numpy(dtype=np.float64)
    rsi_flag_arr = df["rsi_flag"].to_numpy(dtype=np.int64)
    vol_up_arr = df["vol_up"].to_numpy(dtype=np.int64)
    ma_vol_up_arr = df["ma_vol_up"].to_numpy(dtype=np.int64)
    lw_body_arr = df["lower_wick_body_ratio"].to_numpy(dtype=np.float64)
    uw_body_arr = df["upper_wick_body_ratio"].to_numpy(dtype=np.float64)
    body_atr_arr = df["body_atr_ratio"].to_numpy(dtype=np.float64)
    vol_ma_ratio_arr = df["vol_ma_ratio"].to_numpy(dtype=np.float64)
    sma_slope_arr = df["sma7_slope_norm"].to_numpy(dtype=np.float64)
    sma_wick_pos_arr = df["sma7_wick_pos"].to_numpy(dtype=np.float64)
    dist_ema50_arr = df["dist_ema50_atr"].to_numpy(dtype=np.float64)
    dist_ema200_arr = df["dist_ema200_atr"].to_numpy(dtype=np.float64)
    hour_arr = df["hour_of_day"].to_numpy(dtype=np.int64)

    trades: list[dict] = []
    next_allowed_idx = 0

    for i in range(n - 1):
        if not config.allow_overlapping and i < next_allowed_idx:
            continue

        setup_type = str(setup_types[i])
        if not setup_type:
            continue
        if config.setup_filter is not None and setup_type not in config.setup_filter:
            continue

        atr_val = atrs[i]
        if np.isnan(atr_val) or atr_val <= 0.0:
            continue

        direction = int(directions[i])
        rr = _get_rr_for_setup(config, setup_type)
        sl_param = _get_sl_param_for_setup(config, setup_type)

        raw_entry = opens[i + 1]
        if direction == 1:
            entry_price = raw_entry * (1.0 + config.slippage_rate)
            if config.sl_mode == "candle_wick":
                sl_price = lows[i] - sl_param * atr_val
            else:
                sl_price = entry_price - sl_param * atr_val
            risk_distance = entry_price - sl_price
            if risk_distance <= 0.0:
                continue
            tp_price = entry_price + rr * risk_distance
        else:
            entry_price = raw_entry * (1.0 - config.slippage_rate)
            if config.sl_mode == "candle_wick":
                sl_price = highs[i] + sl_param * atr_val
            else:
                sl_price = entry_price + sl_param * atr_val
            risk_distance = sl_price - entry_price
            if risk_distance <= 0.0:
                continue
            tp_price = entry_price - rr * risk_distance

        # Scan future candles conservatively: if both SL and TP breached on same bar, SL wins
        outcome = None
        exit_price = np.nan
        exit_idx = -1

        for j in range(i + 1, n):
            if direction == 1:
                hit_sl = lows[j] <= sl_price
                hit_tp = highs[j] >= tp_price
                if hit_sl:
                    outcome = "loss"
                    exit_price = sl_price * (1.0 - config.slippage_rate)
                    exit_idx = j
                    break
                if hit_tp:
                    outcome = "win"
                    exit_price = tp_price * (1.0 - config.slippage_rate)
                    exit_idx = j
                    break
            else:
                hit_sl = highs[j] >= sl_price
                hit_tp = lows[j] <= tp_price
                if hit_sl:
                    outcome = "loss"
                    exit_price = sl_price * (1.0 + config.slippage_rate)
                    exit_idx = j
                    break
                if hit_tp:
                    outcome = "win"
                    exit_price = tp_price * (1.0 + config.slippage_rate)
                    exit_idx = j
                    break

        if outcome is None:
            continue

        if not config.allow_overlapping:
            next_allowed_idx = exit_idx + 1

        # Unit-risk R calculation (independent of account equity compounding)
        # qty per $1 risk = 1.0 / risk_distance
        if direction == 1:
            gross_r = (exit_price - entry_price) / risk_distance
        else:
            gross_r = (entry_price - exit_price) / risk_distance

        fee_r = ((entry_price + exit_price) * config.fee_rate) / risk_distance
        net_r = gross_r - fee_r

        trades.append(
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "setup_type": setup_type,
                "direction": direction,
                "signal_time": timestamps[i],
                "entry_time": timestamps[i + 1],
                "exit_time": timestamps[exit_idx],
                "bars_held": exit_idx - (i + 1) + 1,
                "entry_price": entry_price,
                "sl_price": sl_price,
                "tp_price": tp_price,
                "exit_price": exit_price,
                "rr_target": rr,
                "sl_param": sl_param,
                "outcome": outcome,
                "target": 1 if outcome == "win" else 0,
                "gross_r": gross_r,
                "net_r": net_r,
                # ML features (all from candle i)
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

    if not trades:
        return pd.DataFrame()

    return pd.DataFrame(trades)


def backtest_portfolio(
    charts: dict[tuple[str, str], pd.DataFrame],
    config: BacktestConfig,
) -> pd.DataFrame:
    """Run backtest across all (symbol, timeframe) charts and sort chronologically."""
    frames: list[pd.DataFrame] = []
    for (symbol, timeframe), df in charts.items():
        t_df = backtest_chart(df, symbol, timeframe, config)
        if not t_df.empty:
            frames.append(t_df)

    if not frames:
        return pd.DataFrame()

    all_trades = (
        pd.concat(frames, ignore_index=True)
        .sort_values("entry_time")
        .reset_index(drop=True)
    )
    return all_trades


def simulate_equity_curve(
    trades_df: pd.DataFrame,
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> pd.DataFrame:
    """
    Simulate chronological compounded equity curve from a trades DataFrame.
    Adds 'pnl_dollar' and 'equity' columns.
    """
    if trades_df.empty:
        return trades_df.copy()

    df = trades_df.sort_values("entry_time").reset_index(drop=True).copy()
    equity = initial_capital
    equities = []
    pnls = []

    for net_r in df["net_r"].to_numpy(dtype=np.float64):
        risk_amt = equity * risk_per_trade
        pnl = risk_amt * net_r
        equity = max(0.0, equity + pnl)
        pnls.append(pnl)
        equities.append(equity)

    df["pnl_dollar"] = pnls
    df["equity"] = equities
    return df


def compute_metrics(
    trades_df: pd.DataFrame,
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> dict[str, float | int]:
    """Compute comprehensive performance metrics for a set of trades."""
    if trades_df.empty:
        return {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate_pct": 0.0,
            "avg_win_r": 0.0,
            "avg_loss_r": 0.0,
            "avg_rr_realized": 0.0,
            "expectancy_r": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "net_profit": 0.0,
            "net_return_pct": 0.0,
        }

    sim = simulate_equity_curve(trades_df, initial_capital, risk_per_trade)
    total_trades = len(sim)
    wins_mask = sim["target"] == 1
    losses_mask = sim["target"] == 0
    wins = int(wins_mask.sum())
    losses = int(losses_mask.sum())

    win_rate = wins / total_trades
    loss_rate = losses / total_trades

    avg_win_r = float(sim.loc[wins_mask, "net_r"].mean()) if wins > 0 else 0.0
    avg_loss_r = float(sim.loc[losses_mask, "net_r"].mean()) if losses > 0 else 0.0
    avg_rr_realized = float(sim["net_r"].mean())

    # Mathematical Expectancy: (Win Rate * Avg Win R) - (Loss Rate * 1)
    # Using exact realized loss magnitude when fees/slippage apply:
    expectancy_r = (win_rate * avg_win_r) - (loss_rate * 1.0)
    expectancy_net_r = float(sim["net_r"].mean())

    gross_profit_usd = float(sim.loc[sim["pnl_dollar"] > 0, "pnl_dollar"].sum())
    gross_loss_usd = float(sim.loc[sim["pnl_dollar"] < 0, "pnl_dollar"].abs().sum())
    if gross_loss_usd > 0.0:
        profit_factor = gross_profit_usd / gross_loss_usd
    elif gross_profit_usd > 0.0:
        profit_factor = float("inf")
    else:
        profit_factor = 0.0

    equity_curve = np.concatenate(([initial_capital], sim["equity"].to_numpy()))
    running_max = np.maximum.accumulate(equity_curve)
    drawdowns = (running_max - equity_curve) / np.where(running_max > 0, running_max, 1.0)
    max_drawdown_pct = float(np.max(drawdowns) * 100.0)

    final_equity = float(sim["equity"].iloc[-1])
    net_profit = final_equity - initial_capital
    net_return_pct = (net_profit / initial_capital) * 100.0

    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": round(win_rate * 100.0, 2),
        "avg_win_r": round(avg_win_r, 3),
        "avg_loss_r": round(avg_loss_r, 3),
        "avg_rr_realized": round(avg_rr_realized, 3),
        "expectancy_r": round(expectancy_net_r, 4),
        "expectancy_std_r": round(expectancy_r, 4),
        "profit_factor": round(profit_factor, 3) if np.isfinite(profit_factor) else 999.0,
        "max_drawdown_pct": round(max_drawdown_pct, 2),
        "net_profit": round(net_profit, 2),
        "net_return_pct": round(net_return_pct, 2),
    }

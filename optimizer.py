"""
Risk-to-Reward (R:R) & SL Buffer Optimizer for each of the 4 setup categories.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable

import numpy as np
import pandas as pd

from backtester import BacktestConfig, backtest_portfolio, compute_metrics
from indicators import SETUP_CATEGORIES, SETUP_LABELS


DEFAULT_RR_GRID = [round(x, 2) for x in np.arange(1.0, 5.01, 0.25)]
DEFAULT_WICK_SL_BUFFERS = [0.0, 0.25, 0.5, 0.75, 1.0]
DEFAULT_ATR_SL_MULTS = [1.0, 1.5, 2.0]


def optimize_rr_and_sl(
    charts: dict[tuple[str, str], pd.DataFrame],
    base_config: BacktestConfig,
    rr_grid: Iterable[float] = DEFAULT_RR_GRID,
    sl_grid: Iterable[float] | None = None,
    min_trades: int = 20,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    """
    Sweep over R:R targets and SL buffers for each of the 4 setup categories
    across all charts, returning:
      1. Full optimization results DataFrame (for rr_optimization.csv)
      2. Optimal configuration dict keyed by setup_type
    """
    rr_list = list(rr_grid)
    if sl_grid is None:
        sl_list = (
            DEFAULT_WICK_SL_BUFFERS
            if base_config.sl_mode == "candle_wick"
            else DEFAULT_ATR_SL_MULTS
        )
    else:
        sl_list = list(sl_grid)

    rows: list[dict] = []
    optimal_by_setup: dict[str, dict] = {}

    for setup_type in SETUP_CATEGORIES:
        setup_rows: list[dict] = []
        for sl_val in sl_list:
            for rr in rr_list:
                cfg = replace(
                    base_config,
                    rr_ratio=float(rr),
                    sl_atr_buffer=(
                        float(sl_val)
                        if base_config.sl_mode == "candle_wick"
                        else base_config.sl_atr_buffer
                    ),
                    sl_atr_mult=(
                        float(sl_val)
                        if base_config.sl_mode == "atr"
                        else base_config.sl_atr_mult
                    ),
                    setup_filter={setup_type},
                )
                trades_df = backtest_portfolio(charts, cfg)
                metrics = compute_metrics(
                    trades_df,
                    initial_capital=base_config.initial_capital,
                    risk_per_trade=base_config.risk_per_trade,
                )
                row = {
                    "setup_type": setup_type,
                    "setup_label": SETUP_LABELS[setup_type],
                    "sl_mode": base_config.sl_mode,
                    "sl_param": float(sl_val),
                    "rr_target": float(rr),
                    **metrics,
                }
                rows.append(row)
                setup_rows.append(row)

        setup_df = pd.DataFrame(setup_rows)
        eligible = setup_df[setup_df["total_trades"] >= min_trades]
        if eligible.empty:
            eligible = setup_df[setup_df["total_trades"] > 0]

        if eligible.empty:
            optimal_by_setup[setup_type] = {
                "rr_ratio": 2.0,
                "sl_param": sl_list[0],
                "expectancy_r": 0.0,
                "net_profit": 0.0,
                "win_rate_pct": 0.0,
                "total_trades": 0,
                "profit_factor": 0.0,
                "max_drawdown_pct": 0.0,
            }
        else:
            # Maximize Expectancy per trade, breaking ties by Net Profit and Win Rate
            best_row = eligible.sort_values(
                by=["expectancy_r", "net_profit", "win_rate_pct"],
                ascending=[False, False, False],
            ).iloc[0]
            optimal_by_setup[setup_type] = {
                "rr_ratio": float(best_row["rr_target"]),
                "sl_param": float(best_row["sl_param"]),
                "expectancy_r": float(best_row["expectancy_r"]),
                "net_profit": float(best_row["net_profit"]),
                "win_rate_pct": float(best_row["win_rate_pct"]),
                "total_trades": int(best_row["total_trades"]),
                "profit_factor": float(best_row["profit_factor"]),
                "max_drawdown_pct": float(best_row["max_drawdown_pct"]),
            }

    opt_df = pd.DataFrame(rows)
    return opt_df, optimal_by_setup

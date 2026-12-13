"""
R:R & Expectancy Sweep Analyzer across all 4 setup types (R:R 1.0 to 10.0, step 0.25).
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from src.backtester import BacktestConfig, compute_metrics, evaluate_fixed_rr_on_trades
from src.strategy import SETUP_CATEGORIES, SETUP_LABELS


DEFAULT_RR_GRID = [round(float(x), 2) for x in np.arange(1.0, 10.01, 0.25)]


def compute_fill_rates(setups_df: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    """Compute total setups, active fills, invalidated, expired, and fill rate % per category."""
    stats: dict[str, dict[str, float | int]] = {}
    for cat in SETUP_CATEGORIES:
        sub = (
            setups_df[setups_df["setup_type"] == cat]
            if not setups_df.empty
            else pd.DataFrame()
        )
        total = len(sub)
        active = int((sub["status"] == "active").sum()) if total > 0 else 0
        invalidated = int((sub["status"] == "invalidated").sum()) if total > 0 else 0
        expired = int((sub["status"] == "expired").sum()) if total > 0 else 0
        fill_rate = round((active / total) * 100.0, 2) if total > 0 else 0.0
        stats[cat] = {
            "total_setups": total,
            "active_fills": active,
            "invalidated": invalidated,
            "expired": expired,
            "trigger_fill_rate_pct": fill_rate,
        }
    return stats


def optimize_rr(
    active_trades: pd.DataFrame,
    setups_df: pd.DataFrame,
    config: BacktestConfig,
    rr_grid: Iterable[float] = DEFAULT_RR_GRID,
    min_trades: int = 20,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    """
    Sweep Target R:R from 1.0 to 10.0 (step 0.25) for each of the 4 setup types.
    Returns:
      1. Full sweep DataFrame across all (setup_type, rr_target)
      2. Optimal R:R and summary metrics keyed by setup_type
    """
    rr_list = list(rr_grid)
    fill_stats = compute_fill_rates(setups_df)
    rows: list[dict] = []
    optimal_by_setup: dict[str, dict] = {}

    for cat in SETUP_CATEGORIES:
        cat_trades = (
            active_trades[active_trades["setup_type"] == cat].copy()
            if not active_trades.empty
            else pd.DataFrame()
        )
        cat_rows: list[dict] = []
        f_stat = fill_stats[cat]

        for rr in rr_list:
            evaluated = evaluate_fixed_rr_on_trades(
                cat_trades, target_rr=rr, fee_rate=config.fee_rate
            )
            m = compute_metrics(
                evaluated,
                initial_capital=config.initial_capital,
                risk_per_trade=config.risk_per_trade,
            )
            row = {
                "setup_type": cat,
                "setup_label": SETUP_LABELS[cat],
                "rr_target": float(rr),
                "total_setups": f_stat["total_setups"],
                "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
                **m,
            }
            rows.append(row)
            cat_rows.append(row)

        cat_df = pd.DataFrame(cat_rows)
        eligible = cat_df[cat_df["total_trades"] >= min_trades]
        if eligible.empty:
            eligible = cat_df[cat_df["total_trades"] > 0]

        if eligible.empty:
            optimal_by_setup[cat] = {
                "rr_target": 2.0,
                "total_setups": f_stat["total_setups"],
                "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
                "total_trades": 0,
                "win_rate_pct": 0.0,
                "avg_max_rr": 0.0,
                "median_max_rr": 0.0,
                "p75_max_rr": 0.0,
                "expectancy_r": 0.0,
                "profit_factor": 0.0,
                "max_drawdown_pct": 0.0,
                "net_r_total": 0.0,
                "net_profit": 0.0,
            }
        else:
            best = eligible.sort_values(
                by=["expectancy_r", "net_r_total", "win_rate_pct"],
                ascending=[False, False, False],
            ).iloc[0]
            optimal_by_setup[cat] = {
                "rr_target": float(best["rr_target"]),
                "total_setups": int(best["total_setups"]),
                "trigger_fill_rate_pct": float(best["trigger_fill_rate_pct"]),
                "total_trades": int(best["total_trades"]),
                "win_rate_pct": float(best["win_rate_pct"]),
                "avg_max_rr": float(best["avg_max_rr"]),
                "median_max_rr": float(best["median_max_rr"]),
                "p75_max_rr": float(best["p75_max_rr"]),
                "expectancy_r": float(best["expectancy_r"]),
                "profit_factor": float(best["profit_factor"]),
                "max_drawdown_pct": float(best["max_drawdown_pct"]),
                "net_r_total": float(best["net_r_total"]),
                "net_profit": float(best["net_profit"]),
            }

    return pd.DataFrame(rows), optimal_by_setup

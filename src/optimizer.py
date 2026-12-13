"""
R:R & Expectancy Sweep Analyzer across all 4 independent strategies
(R:R 1.0 to 10.0, step 0.25), parallelized via ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import os
from typing import Iterable

import numpy as np
import pandas as pd

from src.backtester import BacktestConfig, compute_metrics, evaluate_fixed_rr_on_trades
from src.strategy import SETUP_CATEGORIES, SETUP_LABELS


DEFAULT_RR_GRID = [round(float(x), 2) for x in np.arange(1.0, 10.01, 0.25)]


def compute_fill_rates(setups_df: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    """Compute total setups, active fills, invalidated, expired, and fill rate % per strategy."""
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


def _optimize_single_strategy_worker(
    task: tuple[str, pd.DataFrame, dict, list[float], BacktestConfig, int],
) -> tuple[str, list[dict], dict]:
    """Top-level picklable worker optimizing R:R for one independent strategy."""
    cat, cat_trades, f_stat, rr_list, config, min_trades = task
    cat_rows: list[dict] = []

    for rr in rr_list:
        evaluated = evaluate_fixed_rr_on_trades(
            cat_trades, target_rr=rr, fee_rate=config.fee_rate
        )
        m = compute_metrics(
            evaluated,
            initial_capital=config.initial_capital,
            risk_per_trade=config.risk_per_trade,
        )
        cat_rows.append(
            {
                "setup_type": cat,
                "setup_label": SETUP_LABELS[cat],
                "rr_target": float(rr),
                "total_setups": f_stat["total_setups"],
                "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
                **m,
            }
        )

    cat_df = pd.DataFrame(cat_rows)
    eligible = cat_df[cat_df["total_trades"] >= min_trades]
    if eligible.empty:
        eligible = cat_df[cat_df["total_trades"] > 0]

    if eligible.empty:
        opt_dict = {
            "rr_target": 2.0,
            "total_setups": f_stat["total_setups"],
            "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
            "total_trades": 0,
            "wins": 0,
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
    else:
        best = eligible.sort_values(
            by=["net_r_total", "expectancy_r", "win_rate_pct"],
            ascending=[False, False, False],
        ).iloc[0]
        opt_dict = {
            "rr_target": float(best["rr_target"]),
            "total_setups": int(best["total_setups"]),
            "trigger_fill_rate_pct": float(best["trigger_fill_rate_pct"]),
            "total_trades": int(best["total_trades"]),
            "wins": int(best["wins"]),
            "win_rate_pct": float(best["win_rate_pct"]),
            "avg_max_rr": float(best["avg_max_rr"]),
            "median_max_rr": float(best["median_max_rr"]),
            "p75_max_rr": float(best["p75_max_rr"]),
            "expectancy_r": float(best["expectancy_r"]),
            "profit_factor": float(best["profit_factor"]),
            "max_drawdown_pct": float(best["max_drawdown_pct"]),
            "max_drawdown_r": float(best["max_drawdown_r"]),
            "net_r_total": float(best["net_r_total"]),
            "net_profit": float(best["net_profit"]),
            "net_return_pct": float(best["net_return_pct"]),
        }

    return cat, cat_rows, opt_dict


def compute_final_optimization_summary(
    optimal_by_setup: dict[str, dict],
) -> dict:
    """
    Compute the post-backtest Average Optimal R:R for Maximum Profit
    (both Trade-Weighted and Simple Mean across profitable strategies,
    falling back to all active strategies if none are net-profitable),
    plus Combined Max Net Profit (R) and Combined Win Rate (%).
    """
    active_cats = [
        c for c in SETUP_CATEGORIES if optimal_by_setup.get(c, {}).get("total_trades", 0) > 0
    ]
    profitable_cats = [
        c
        for c in active_cats
        if optimal_by_setup[c].get("net_r_total", 0.0) > 0.0
        and optimal_by_setup[c].get("expectancy_r", 0.0) > 0.0
    ]
    rr_source_cats = profitable_cats if profitable_cats else active_cats

    if rr_source_cats:
        total_w = sum(optimal_by_setup[c]["total_trades"] for c in rr_source_cats)
        weighted_avg_rr = round(
            sum(
                optimal_by_setup[c]["rr_target"] * optimal_by_setup[c]["total_trades"]
                for c in rr_source_cats
            )
            / total_w,
            2,
        )
        simple_mean_rr = round(
            sum(optimal_by_setup[c]["rr_target"] for c in rr_source_cats)
            / len(rr_source_cats),
            2,
        )
    else:
        weighted_avg_rr = 0.0
        simple_mean_rr = 0.0

    total_trades_all = sum(
        optimal_by_setup.get(c, {}).get("total_trades", 0) for c in SETUP_CATEGORIES
    )
    total_wins_all = sum(
        optimal_by_setup.get(c, {}).get("wins", 0) for c in SETUP_CATEGORIES
    )
    combined_net_r = round(
        sum(optimal_by_setup.get(c, {}).get("net_r_total", 0.0) for c in SETUP_CATEGORIES),
        2,
    )
    combined_win_rate_pct = (
        round((total_wins_all / total_trades_all) * 100.0, 2)
        if total_trades_all > 0
        else 0.0
    )

    per_strategy = {
        c: {
            "label": SETUP_LABELS[c],
            "best_rr": optimal_by_setup.get(c, {}).get("rr_target", 0.0),
            "net_r": optimal_by_setup.get(c, {}).get("net_r_total", 0.0),
            "expectancy_r": optimal_by_setup.get(c, {}).get("expectancy_r", 0.0),
            "trades": optimal_by_setup.get(c, {}).get("total_trades", 0),
            "profitable": c in profitable_cats,
        }
        for c in SETUP_CATEGORIES
    }

    return {
        "weighted_avg_rr": weighted_avg_rr,
        "simple_mean_rr": simple_mean_rr,
        "profitable_strategies_count": len(profitable_cats),
        "combined_net_r": combined_net_r,
        "combined_win_rate_pct": combined_win_rate_pct,
        "total_active_trades": total_trades_all,
        "per_strategy_best_rr": per_strategy,
    }


def optimize_rr(
    active_trades: pd.DataFrame,
    setups_df: pd.DataFrame,
    config: BacktestConfig,
    rr_grid: Iterable[float] = DEFAULT_RR_GRID,
    min_trades: int = 20,
    parallel: bool = True,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    """
    Sweep Target R:R from 1.0 to 10.0 (step 0.25) independently for each of
    the 4 strategies across CPU cores.
    """
    rr_list = list(rr_grid)
    fill_stats = compute_fill_rates(setups_df)

    tasks = []
    for cat in SETUP_CATEGORIES:
        cat_trades = (
            active_trades[active_trades["setup_type"] == cat].copy()
            if not active_trades.empty
            else pd.DataFrame()
        )
        tasks.append((cat, cat_trades, fill_stats[cat], rr_list, config, min_trades))

    if parallel and len(active_trades) >= 100:
        workers = min(len(tasks), os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_optimize_single_strategy_worker, tasks))
    else:
        results = [_optimize_single_strategy_worker(t) for t in tasks]

    rows: list[dict] = []
    optimal_by_setup: dict[str, dict] = {}
    for cat, cat_rows, opt_dict in results:
        rows.extend(cat_rows)
        optimal_by_setup[cat] = opt_dict

    return pd.DataFrame(rows), optimal_by_setup

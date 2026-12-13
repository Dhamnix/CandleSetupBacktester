"""
Strategy-agnostic R:R & Expectancy Sweep + Strategy Leaderboard Ranking Engine
(R:R 1.0 to 10.0, step 0.25), parallelized via ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import os
from typing import Any, Iterable

import numpy as np
import pandas as pd

from src.backtester import BacktestConfig, compute_metrics, evaluate_fixed_rr_on_trades


DEFAULT_RR_GRID = [round(float(x), 2) for x in np.arange(1.0, 10.01, 0.25)]


def compute_fill_rates(
    setups_df: pd.DataFrame,
    strategy_ids: list[str],
) -> dict[str, dict[str, float | int]]:
    """Compute total setups, active fills, invalidated, expired, and fill rate % per strategy."""
    stats: dict[str, dict[str, float | int]] = {}
    for sid in strategy_ids:
        sub = (
            setups_df[setups_df["strategy_id"] == sid]
            if not setups_df.empty
            else pd.DataFrame()
        )
        total = len(sub)
        active = int((sub["status"] == "active").sum()) if total > 0 else 0
        invalidated = int((sub["status"] == "invalidated").sum()) if total > 0 else 0
        expired = int((sub["status"] == "expired").sum()) if total > 0 else 0
        fill_rate = round((active / total) * 100.0, 2) if total > 0 else 0.0
        stats[sid] = {
            "total_setups": total,
            "active_fills": active,
            "invalidated": invalidated,
            "expired": expired,
            "trigger_fill_rate_pct": fill_rate,
        }
    return stats


def _optimize_single_strategy_worker(
    task: tuple[str, str, pd.DataFrame, dict, list[float], BacktestConfig, int],
) -> tuple[str, list[dict], dict]:
    """Top-level picklable worker optimizing R:R for one independent strategy."""
    sid, label, strat_trades, f_stat, rr_list, config, min_trades = task
    strat_rows: list[dict] = []

    for rr in rr_list:
        evaluated = evaluate_fixed_rr_on_trades(
            strat_trades, target_rr=rr, fee_rate=config.fee_rate
        )
        m = compute_metrics(
            evaluated,
            initial_capital=config.initial_capital,
            risk_per_trade=config.risk_per_trade,
        )
        strat_rows.append(
            {
                "strategy_id": sid,
                "strategy_name": label,
                "rr_target": float(rr),
                "total_setups": f_stat["total_setups"],
                "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
                **m,
            }
        )

    strat_df = pd.DataFrame(strat_rows)
    eligible = strat_df[strat_df["total_trades"] >= min_trades]
    if eligible.empty:
        eligible = strat_df[strat_df["total_trades"] > 0]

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

    return sid, strat_rows, opt_dict


def optimize_strategies(
    active_trades: pd.DataFrame,
    setups_df: pd.DataFrame,
    strategies_meta: dict[str, dict[str, Any]],
    config: BacktestConfig,
    rr_grid: Iterable[float] = DEFAULT_RR_GRID,
    min_trades: int = 15,
    parallel: bool = True,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    """
    Sweep Target R:R from 1.0 to 10.0 (step 0.25) independently for every
    discovered strategy in parallel across CPU cores.
    """
    rr_list = list(rr_grid)
    strategy_ids = list(strategies_meta.keys())
    fill_stats = compute_fill_rates(setups_df, strategy_ids)

    tasks = []
    for sid in strategy_ids:
        strat_trades = (
            active_trades[active_trades["strategy_id"] == sid].copy()
            if not active_trades.empty
            else pd.DataFrame()
        )
        label = strategies_meta[sid].get("name", sid)
        tasks.append((sid, label, strat_trades, fill_stats[sid], rr_list, config, min_trades))

    if parallel and len(active_trades) >= 100 and len(tasks) > 1:
        workers = min(len(tasks), os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_optimize_single_strategy_worker, tasks))
    else:
        results = [_optimize_single_strategy_worker(t) for t in tasks]

    rows: list[dict] = []
    optimal_by_strategy: dict[str, dict] = {}
    for sid, strat_rows, opt_dict in results:
        rows.extend(strat_rows)
        optimal_by_strategy[sid] = opt_dict

    return pd.DataFrame(rows), optimal_by_strategy


def build_strategy_leaderboard(
    optimal_by_strategy: dict[str, dict],
    strategies_meta: dict[str, dict[str, Any]],
) -> list[dict]:
    """Rank all tested strategies head-to-head by Net Profit (R) and Expectancy."""
    entries = []
    for sid, metrics in optimal_by_strategy.items():
        meta = strategies_meta.get(sid, {})
        entries.append(
            {
                "strategy_id": sid,
                "name": meta.get("name", sid),
                "group": meta.get("group", "general"),
                "color": meta.get("color", "#3b82f6"),
                **metrics,
            }
        )
    entries.sort(
        key=lambda r: (r["net_r_total"], r["expectancy_r"], r["win_rate_pct"]),
        reverse=True,
    )
    for idx, entry in enumerate(entries, start=1):
        entry["rank"] = idx
    return entries


def compute_final_optimization_summary(
    optimal_by_strategy: dict[str, dict],
    strategies_meta: dict[str, dict[str, Any]],
) -> dict:
    """
    Compute the post-backtest Average Optimal R:R for Maximum Profit,
    #1 Winning Strategy, Combined Max Net Profit (R), and Combined Win Rate (%).
    """
    strategy_ids = list(optimal_by_strategy.keys())
    leaderboard = build_strategy_leaderboard(optimal_by_strategy, strategies_meta)
    winner = leaderboard[0] if leaderboard else None

    active_ids = [
        sid for sid in strategy_ids if optimal_by_strategy[sid].get("total_trades", 0) > 0
    ]
    profitable_ids = [
        sid
        for sid in active_ids
        if optimal_by_strategy[sid].get("net_r_total", 0.0) > 0.0
        and optimal_by_strategy[sid].get("expectancy_r", 0.0) > 0.0
    ]
    rr_source_ids = profitable_ids if profitable_ids else active_ids

    if rr_source_ids:
        total_w = sum(optimal_by_strategy[sid]["total_trades"] for sid in rr_source_ids)
        weighted_avg_rr = round(
            sum(
                optimal_by_strategy[sid]["rr_target"]
                * optimal_by_strategy[sid]["total_trades"]
                for sid in rr_source_ids
            )
            / total_w,
            2,
        )
        simple_mean_rr = round(
            sum(optimal_by_strategy[sid]["rr_target"] for sid in rr_source_ids)
            / len(rr_source_ids),
            2,
        )
    else:
        weighted_avg_rr = 0.0
        simple_mean_rr = 0.0

    total_trades_all = sum(
        optimal_by_strategy[sid].get("total_trades", 0) for sid in strategy_ids
    )
    total_wins_all = sum(
        optimal_by_strategy[sid].get("wins", 0) for sid in strategy_ids
    )
    combined_net_r = round(
        sum(optimal_by_strategy[sid].get("net_r_total", 0.0) for sid in strategy_ids),
        2,
    )
    combined_win_rate_pct = (
        round((total_wins_all / total_trades_all) * 100.0, 2)
        if total_trades_all > 0
        else 0.0
    )

    per_strategy = {
        sid: {
            "label": strategies_meta.get(sid, {}).get("name", sid),
            "color": strategies_meta.get(sid, {}).get("color", "#3b82f6"),
            "best_rr": optimal_by_strategy[sid].get("rr_target", 0.0),
            "net_r": optimal_by_strategy[sid].get("net_r_total", 0.0),
            "expectancy_r": optimal_by_strategy[sid].get("expectancy_r", 0.0),
            "trades": optimal_by_strategy[sid].get("total_trades", 0),
            "profitable": sid in profitable_ids,
        }
        for sid in strategy_ids
    }

    return {
        "weighted_avg_rr": weighted_avg_rr,
        "simple_mean_rr": simple_mean_rr,
        "profitable_strategies_count": len(profitable_ids),
        "total_strategies_count": len(strategy_ids),
        "combined_net_r": combined_net_r,
        "combined_win_rate_pct": combined_win_rate_pct,
        "total_active_trades": total_trades_all,
        "winner": winner,
        "leaderboard": leaderboard,
        "per_strategy_best_rr": per_strategy,
    }

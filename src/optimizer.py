"""
Strategy-agnostic R:R & Expectancy Sweep + Advanced Parameter Auto-Tune +
Strategy Leaderboard Ranking Engine, parallelized via ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import itertools
import os
import random
from typing import Any, Callable, Iterable

import numpy as np
import pandas as pd

from src.backtester import (
    BacktestConfig,
    backtest_strategy_chart,
    compute_metrics,
    evaluate_fixed_rr_on_trades,
    evaluate_multistage_exit_on_trades,
    simulate_single_trade_multistage,
)
from strategies.base_strategy import BaseStrategy


DEFAULT_RR_GRID = [round(float(x), 2) for x in np.arange(1.0, 10.01, 0.25)]
FINE_RR_GRID = [round(float(x), 1) for x in np.arange(1.0, 10.05, 0.1)]

AUTO_TUNE_SPACE = {
    "main_wick_mult": [1.5, 2.0, 2.5, 3.0, 3.5, 4.0],
    "opp_wick_max": [0.5, 1.0, 1.5, 2.0],
    "slope_bars": [1, 2, 3],
    "min_slope_atr": [0.0, 0.03, 0.05, 0.10, 0.15, 0.25],
    "max_trigger_wait_bars": [5, 10, 20, 35, 50],
}

EXIT_TUNE_SPACE = {
    "be_trigger_rr": [0.0, 1.5, 2.0, 2.5, 3.0],
    "tp1_rr": [2.5, 3.5, 5.0, 6.5],
    "tp1_close_pct": [0.0, 0.30, 0.40, 0.50, 0.60],
    "tp2_rr": [6.0, 8.0, 10.0, 12.0],
}


def compute_strategy_score(
    net_profit_r: float,
    max_dd_r: float,
    expectancy_r: float,
    profit_factor: float,
    trades_count: int,
) -> dict[str, Any]:
    """
    Drawdown-penalized risk-adjusted Strategy Score (0-100).
    Rewards Net Profit/Recovery Factor, Expectancy & Profit Factor while
    steeply penalizing Max Drawdown > 10R and low sample sizes (< 40 trades).
    """
    dd_abs = max(1.0, abs(float(max_dd_r)))
    recovery_factor = round(float(net_profit_r) / dd_abs, 2)

    if dd_abs <= 10.0:
        dd_penalty = 1.0
    elif dd_abs <= 20.0:
        dd_penalty = 1.0 - 0.025 * (dd_abs - 10.0)
    else:
        dd_penalty = 0.75 * ((20.0 / dd_abs) ** 1.5)
    dd_penalty = round(max(0.0, dd_penalty), 4)

    if net_profit_r <= 0.0 or trades_count <= 0:
        return {
            "score": 0.0,
            "grade": "F",
            "recovery_factor": recovery_factor,
            "dd_penalty": dd_penalty,
        }

    sample_weight = min(1.0, float(trades_count) / 40.0)
    raw = (
        recovery_factor * 18.0
        + max(0.0, float(expectancy_r)) * 20.0
        + max(0.0, float(profit_factor) - 1.0) * 15.0
    ) * dd_penalty * sample_weight
    score = round(max(0.0, min(100.0, raw)), 1)

    if score >= 75.0:
        grade = "A+"
    elif score >= 55.0:
        grade = "A"
    elif score >= 35.0:
        grade = "B"
    elif score >= 15.0:
        grade = "C"
    else:
        grade = "D"

    return {
        "score": score,
        "grade": grade,
        "recovery_factor": recovery_factor,
        "dd_penalty": dd_penalty,
    }


def format_exit_plan_label(
    be_trigger_rr: float,
    tp1_rr: float,
    tp1_close_pct: float,
    tp2_rr: float,
) -> str:
    """Format human-readable multi-stage exit summary."""
    be_part = f"BE @ {be_trigger_rr:.1f}R" if be_trigger_rr > 0.0 else "No BE"
    if tp1_close_pct > 0.0:
        p1 = int(round(tp1_close_pct * 100))
        p2 = max(0, 100 - p1)
        return f"{be_part} • Close {p1}% @ {tp1_rr:.1f}R • Close {p2}% @ {tp2_rr:.1f}R"
    return f"{be_part} • Close 100% @ {tp2_rr:.1f}R"


def compute_fill_rates(
    setups_df: pd.DataFrame,
    strategy_ids: list[str],
) -> dict[str, dict[str, float | int]]:
    """Compute setup funnel counts (ADX/Session filtered, SL breached, expired, active) & fill rate %."""
    stats: dict[str, dict[str, float | int]] = {}
    for sid in strategy_ids:
        sub = (
            setups_df[setups_df["strategy_id"] == sid]
            if not setups_df.empty
            else pd.DataFrame()
        )
        raw_total = len(sub)
        filtered_adx = int((sub["status"] == "FILTERED_ADX").sum()) if raw_total > 0 else 0
        filtered_session = int((sub["status"] == "FILTERED_SESSION").sum()) if raw_total > 0 else 0
        passed_total = max(0, raw_total - filtered_adx - filtered_session)
        active = int((sub["status"] == "active").sum()) if raw_total > 0 else 0
        canceled = (
            int((sub["status"] == "CANCELED_SL_BREACHED").sum()) if raw_total > 0 else 0
        )
        expired = int((sub["status"] == "expired").sum()) if raw_total > 0 else 0
        fill_rate = round((active / passed_total) * 100.0, 2) if passed_total > 0 else 0.0
        stats[sid] = {
            "total_setups": passed_total,
            "raw_setups_pre_filter": raw_total,
            "filtered_adx": filtered_adx,
            "filtered_session": filtered_session,
            "active_fills": active,
            "canceled_sl_breached": canceled,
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
        n_tr = m["total_trades"]
        if n_tr >= 2 and not evaluated.empty:
            r_std = float(evaluated["net_r"].std(ddof=1))
            sqn = round(float(np.sqrt(n_tr) * (m["expectancy_r"] / r_std)), 2) if r_std > 1e-9 else 0.0
        else:
            sqn = 0.0
        sc_info = compute_strategy_score(
            m["net_r_total"],
            m["max_drawdown_r"],
            m["expectancy_r"],
            m["profit_factor"],
            n_tr,
        )
        strat_rows.append(
            {
                "strategy_id": sid,
                "strategy_name": label,
                "rr_target": float(rr),
                "strategy_score": sc_info["score"],
                "strategy_grade": sc_info["grade"],
                "recovery_factor": sc_info["recovery_factor"],
                "dd_penalty": sc_info["dd_penalty"],
                "total_setups": f_stat["total_setups"],
                "canceled_sl_breached": f_stat["canceled_sl_breached"],
                "expired": f_stat["expired"],
                "trigger_fill_rate_pct": f_stat["trigger_fill_rate_pct"],
                "sqn": sqn,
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
            "robust_rr": 2.0,
            "sqn": 0.0,
            "strategy_score": 0.0,
            "strategy_grade": "F",
            "recovery_factor": 0.0,
            "dd_penalty": 1.0,
            "total_setups": f_stat["total_setups"],
            "canceled_sl_breached": f_stat["canceled_sl_breached"],
            "expired": f_stat["expired"],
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
            by=["strategy_score", "net_r_total", "expectancy_r", "win_rate_pct"],
            ascending=[False, False, False, False],
        ).iloc[0]
        robust_best = eligible.sort_values(
            by=["sqn", "net_r_total"],
            ascending=[False, False],
        ).iloc[0]
        opt_dict = {
            "rr_target": float(best["rr_target"]),
            "robust_rr": float(robust_best["rr_target"]),
            "sqn": float(best["sqn"]),
            "strategy_score": float(best["strategy_score"]),
            "strategy_grade": str(best["strategy_grade"]),
            "recovery_factor": float(best["recovery_factor"]),
            "dd_penalty": float(best["dd_penalty"]),
            "total_setups": int(best["total_setups"]),
            "canceled_sl_breached": int(best["canceled_sl_breached"]),
            "expired": int(best["expired"]),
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


def _optimize_granular_slice_worker(
    task: tuple[
        str,
        str,
        str,
        str,
        str,
        pd.DataFrame,
        pd.DataFrame,
        list[float],
        BacktestConfig,
        int,
        dict[str, Any] | None,
    ],
) -> dict[str, Any]:
    """
    Top-level picklable worker: runs independent R:R sweep (1.0–10.0) for a
    single (strategy_id, symbol, timeframe) slice.
    """
    (
        sid,
        s_name,
        s_color,
        symbol,
        timeframe,
        slice_trades,
        slice_setups,
        rr_list,
        config,
        min_trades,
        best_params,
    ) = task

    total_setups = len(slice_setups)
    active_cnt = int((slice_setups["status"] == "active").sum()) if total_setups > 0 else 0
    canceled_cnt = (
        int((slice_setups["status"] == "CANCELED_SL_BREACHED").sum())
        if total_setups > 0
        else 0
    )
    fill_rate = round((active_cnt / total_setups) * 100.0, 2) if total_setups > 0 else 0.0

    if slice_trades.empty:
        return {
            "strategy_id": sid,
            "strategy_name": s_name,
            "strategy_color": s_color,
            "symbol": symbol,
            "timeframe": timeframe,
            "total_setups": total_setups,
            "canceled_sl_breached": canceled_cnt,
            "triggered_trades": 0,
            "fill_rate_pct": fill_rate,
            "optimal_rr": 2.0,
            "win_rate_pct": 0.0,
            "avg_max_rr": 0.0,
            "net_profit_r": 0.0,
            "expectancy_r": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_r": 0.0,
            "best_params": best_params,
        }

    sweep_rows: list[dict] = []
    for rr in rr_list:
        evaluated = evaluate_fixed_rr_on_trades(
            slice_trades, target_rr=rr, fee_rate=config.fee_rate
        )
        m = compute_metrics(
            evaluated,
            initial_capital=config.initial_capital,
            risk_per_trade=config.risk_per_trade,
        )
        sweep_rows.append({"rr_target": float(rr), **m})

    sweep_df = pd.DataFrame(sweep_rows)
    eligible = sweep_df[sweep_df["total_trades"] >= min_trades]
    if eligible.empty:
        eligible = sweep_df[sweep_df["total_trades"] > 0]

    best = eligible.sort_values(
        by=["net_r_total", "expectancy_r", "win_rate_pct"],
        ascending=[False, False, False],
    ).iloc[0]
    sc_chart = compute_strategy_score(
        float(best["net_r_total"]),
        float(best["max_drawdown_r"]),
        float(best["expectancy_r"]),
        float(best["profit_factor"]),
        int(best["total_trades"]),
    )

    return {
        "strategy_id": sid,
        "strategy_name": s_name,
        "strategy_color": s_color,
        "symbol": symbol,
        "timeframe": timeframe,
        "strategy_score": sc_chart["score"],
        "strategy_grade": sc_chart["grade"],
        "recovery_factor": sc_chart["recovery_factor"],
        "dd_penalty": sc_chart["dd_penalty"],
        "total_setups": total_setups,
        "canceled_sl_breached": canceled_cnt,
        "triggered_trades": int(best["total_trades"]),
        "fill_rate_pct": fill_rate,
        "optimal_rr": float(best["rr_target"]),
        "win_rate_pct": float(best["win_rate_pct"]),
        "avg_max_rr": float(best["avg_max_rr"]),
        "net_profit_r": float(best["net_r_total"]),
        "expectancy_r": float(best["expectancy_r"]),
        "profit_factor": float(best["profit_factor"]),
        "max_drawdown_r": float(best["max_drawdown_r"]),
        "best_params": best_params,
    }


def optimize_granular_matrix(
    active_trades: pd.DataFrame,
    setups_df: pd.DataFrame,
    strategies_meta: dict[str, dict[str, Any]],
    chart_keys: list[tuple[str, str]],
    config: BacktestConfig,
    rr_grid: Iterable[float] = DEFAULT_RR_GRID,
    min_trades: int = 1,
    parallel: bool = True,
    best_params_by_strategy: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Compute independent R:R optimization for every (strategy_id, symbol, timeframe)
    combination (S × N × M) in parallel via ProcessPoolExecutor.
    """
    rr_list = list(rr_grid)
    tasks = []
    for sid, meta in strategies_meta.items():
        s_name = meta.get("name", sid)
        s_color = meta.get("color", "#3b82f6")
        bp = (best_params_by_strategy or {}).get(sid)
        for sym, tf in chart_keys:
            if not active_trades.empty:
                t_slice = active_trades[
                    (active_trades["strategy_id"] == sid)
                    & (active_trades["symbol"] == sym)
                    & (active_trades["timeframe"] == tf)
                ].copy()
            else:
                t_slice = pd.DataFrame()

            if not setups_df.empty:
                s_slice = setups_df[
                    (setups_df["strategy_id"] == sid)
                    & (setups_df["symbol"] == sym)
                    & (setups_df["timeframe"] == tf)
                ].copy()
            else:
                s_slice = pd.DataFrame()

            tasks.append(
                (
                    sid,
                    s_name,
                    s_color,
                    sym,
                    tf,
                    t_slice,
                    s_slice,
                    rr_list,
                    config,
                    min_trades,
                    bp,
                )
            )

    if not tasks:
        return []

    if parallel and len(tasks) >= 4 and len(active_trades) >= 40:
        workers = min(len(tasks), os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            records = list(executor.map(_optimize_granular_slice_worker, tasks))
    else:
        records = [_optimize_granular_slice_worker(t) for t in tasks]

    records.sort(
        key=lambda r: (r["net_profit_r"], r["expectancy_r"], r["win_rate_pct"]),
        reverse=True,
    )
    return records


def _sample_auto_tune_combos(
    baseline_params: dict[str, Any],
    max_combos: int = 60,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Generate a deterministic sample of parameter combinations including baseline."""
    keys = list(AUTO_TUNE_SPACE.keys())
    all_tuples = list(itertools.product(*(AUTO_TUNE_SPACE[k] for k in keys)))
    rng = random.Random(seed)
    if len(all_tuples) > max_combos:
        sampled = rng.sample(all_tuples, max_combos - 1)
    else:
        sampled = all_tuples

    combos = [dict(zip(keys, tup)) for tup in sampled]
    base_combo = {k: baseline_params.get(k, AUTO_TUNE_SPACE[k][0]) for k in keys}
    if base_combo not in combos:
        combos.insert(0, base_combo)
    return combos


def _auto_tune_combo_worker(
    task: tuple[
        dict[str, Any],
        dict[tuple[str, str], pd.DataFrame],
        list[tuple[str, type[BaseStrategy], dict[str, Any]]],
        BacktestConfig,
        list[float],
        int,
    ],
) -> tuple[dict[str, Any], dict[str, dict], dict[str, list[dict[str, Any]]]]:
    """
    Top-level picklable worker: evaluates one parameter combo across all charts
    and all strategies, returning per-strategy optimal R:R, metrics, and compact trades.
    """
    combo, raw_charts, strat_specs, bt_cfg, rr_list, min_trades = task
    out_by_sid: dict[str, dict] = {}
    trades_by_sid: dict[str, list[dict[str, Any]]] = {}

    for sid, strat_cls, base_params in strat_specs:
        strat = strat_cls()
        merged_params = {**base_params}
        for k, v in combo.items():
            if k in merged_params:
                merged_params[k] = v

        t_frames = []
        s_frames = []
        custom_cols = strat.get_custom_feature_names()
        for (sym, tf), raw_df in raw_charts.items():
            enriched = strat.generate_signals(raw_df, params=merged_params)
            t_df, s_df = backtest_strategy_chart(
                enriched_df=enriched,
                strategy_id=sid,
                symbol=sym,
                timeframe=tf,
                config=bt_cfg,
                custom_feature_cols=custom_cols,
            )
            if not t_df.empty:
                t_frames.append(t_df)
            if not s_df.empty:
                s_frames.append(s_df)

        strat_trades = (
            pd.concat(t_frames, ignore_index=True) if t_frames else pd.DataFrame()
        )
        strat_setups = (
            pd.concat(s_frames, ignore_index=True) if s_frames else pd.DataFrame()
        )
        f_stat = compute_fill_rates(strat_setups, [sid])[sid]
        _, _, opt_dict = _optimize_single_strategy_worker(
            (sid, strat.name, strat_trades, f_stat, rr_list, bt_cfg, min_trades)
        )
        out_by_sid[sid] = opt_dict

        if not strat_trades.empty:
            eval_df = evaluate_fixed_rr_on_trades(
                strat_trades, target_rr=opt_dict["rr_target"], fee_rate=bt_cfg.fee_rate
            ).sort_values("entry_time", ascending=False)
            compact: list[dict[str, Any]] = []
            for _, r in eval_df.head(250).iterrows():
                ep = float(r["entry_price"])
                one_r = float(r["one_r"])
                compact.append(
                    {
                        "strategy_id": sid,
                        "strategy_name": strat.name,
                        "color": strat.color,
                        "symbol": str(r["symbol"]),
                        "timeframe": str(r["timeframe"]),
                        "side": str(r["side"]),
                        "setup_time": str(r["setup_time"])[:16],
                        "entry_time": str(r["entry_time"])[:16],
                        "exit_time": str(r["exit_time"])[:16],
                        "setup_ts": int(r["setup_ts"]) if "setup_ts" in r and pd.notna(r["setup_ts"]) else int(pd.Timestamp(r["setup_time"]).timestamp()),
                        "entry_ts": int(r["entry_ts"]) if "entry_ts" in r and pd.notna(r["entry_ts"]) else int(pd.Timestamp(r["entry_time"]).timestamp()),
                        "exit_ts": int(r["exit_ts"]) if "exit_ts" in r and pd.notna(r["exit_ts"]) else int(pd.Timestamp(r["exit_time"]).timestamp()),
                        "outcome": str(r["outcome"]).upper(),
                        "rr_target": round(float(r["rr_target"]), 2),
                        "max_rr": round(float(r["max_rr"]), 2),
                        "net_r": round(float(r["net_r"]), 2),
                        "entry_price": round(ep, 6),
                        "sl_price": round(float(r["sl_price"]), 6),
                        "tp_price": round(float(r["tp_price"]), 6),
                        "max_rr_price": round(float(r["max_rr_price"]), 6),
                        "risk_pct": round((one_r / ep) * 100.0, 2) if ep > 0 else 0.0,
                        "ml_prob": None,
                        "ml_pred_max_rr": None,
                    }
                )
            trades_by_sid[sid] = compact
        else:
            trades_by_sid[sid] = []

    return combo, out_by_sid, trades_by_sid


def _optimize_multistage_exit_worker(
    task: tuple[str, pd.DataFrame, float],
) -> tuple[str, dict[str, Any]]:
    """Top-level picklable worker optimizing (be_trigger_rr, tp1_rr, tp1_close_pct, tp2_rr) for one strategy."""
    sid, sub_df, fee_rate = task
    default_exit = {
        "be_trigger_rr": 2.0,
        "tp1_rr": 5.0,
        "tp1_close_pct": 0.40,
        "tp2_rr": 10.0,
        "exit_plan_label": format_exit_plan_label(2.0, 5.0, 0.40, 10.0),
        "net_r_total": 0.0,
        "max_drawdown_r": 0.0,
        "win_rate_pct": 0.0,
        "expectancy_r": 0.0,
    }
    if sub_df.empty:
        return sid, default_exit

    # Pre-extract arrays/tuples for fast inner loop
    sub_sorted = sub_df.sort_values("entry_time").reset_index(drop=True)
    rows_data = [
        (
            float(r["entry_price"]),
            float(r["sl_price"]),
            float(r["one_r"]),
            int(r["direction"]),
            bool(r.get("stopped_on_trigger_bar", False)),
            r.get("path_fav_r", ()),
            r.get("path_adv_r", ()),
        )
        for _, r in sub_sorted.iterrows()
    ]

    best_score = (-1e9, -1e9, -1e9)
    best_cfg = default_exit

    for be_r in EXIT_TUNE_SPACE["be_trigger_rr"]:
        for pct1 in EXIT_TUNE_SPACE["tp1_close_pct"]:
            tp1_choices = [EXIT_TUNE_SPACE["tp1_rr"][0]] if pct1 == 0.0 else EXIT_TUNE_SPACE["tp1_rr"]
            for t1_r in tp1_choices:
                for t2_r in EXIT_TUNE_SPACE["tp2_rr"]:
                    if pct1 > 0.0 and t2_r <= t1_r:
                        continue
                    net_rs = []
                    wins = 0
                    for ep, slp, one_r, sig, stopped, favs, advs in rows_data:
                        nr, _, _ = simulate_single_trade_multistage(
                            entry_price=ep,
                            sl_price=slp,
                            one_r=one_r,
                            direction=sig,
                            stopped_on_trigger_bar=stopped,
                            path_fav_r=favs,
                            path_adv_r=advs,
                            be_trigger_rr=be_r,
                            tp1_rr=t1_r,
                            tp1_close_pct=pct1,
                            tp2_rr=t2_r,
                            fee_rate=fee_rate,
                        )
                        net_rs.append(nr)
                        if nr > 0.0:
                            wins += 1

                    arr = np.asarray(net_rs, dtype=np.float64)
                    net_total = float(arr.sum())
                    cum = np.concatenate(([0.0], np.cumsum(arr)))
                    peak = np.maximum.accumulate(cum)
                    max_dd = float(np.max(peak - cum))
                    exp_r = float(arr.mean())
                    wr_pct = round((wins / len(arr)) * 100.0, 2)
                    pos_r = float(arr[arr > 0.0].sum())
                    neg_r = float(np.abs(arr[arr < 0.0]).sum())
                    pf_ex = (pos_r / neg_r) if neg_r > 0.0 else (999.0 if pos_r > 0.0 else 0.0)
                    ex_sc = compute_strategy_score(net_total, max_dd, exp_r, pf_ex, len(arr))
                    score = (ex_sc["score"], net_total, -max_dd, exp_r)
                    if score > best_score:
                        best_score = score
                        best_cfg = {
                            "be_trigger_rr": be_r,
                            "tp1_rr": t1_r if pct1 > 0.0 else 0.0,
                            "tp1_close_pct": pct1,
                            "tp2_rr": t2_r,
                            "exit_plan_label": format_exit_plan_label(be_r, t1_r, pct1, t2_r),
                            "net_r_total": round(net_total, 2),
                            "max_drawdown_r": round(max_dd, 2),
                            "win_rate_pct": wr_pct,
                            "expectancy_r": round(exp_r, 4),
                        }
    return sid, best_cfg


def optimize_multistage_exits(
    raw_trades: pd.DataFrame,
    strategy_ids: list[str],
    bt_cfg: BacktestConfig,
    parallel: bool = True,
) -> dict[str, dict[str, Any]]:
    """Parallel optimization of multi-stage BE + TP1 + TP2 exit plans per strategy."""
    tasks = [
        (
            sid,
            raw_trades[raw_trades["strategy_id"] == sid].copy() if not raw_trades.empty else pd.DataFrame(),
            bt_cfg.fee_rate,
        )
        for sid in strategy_ids
    ]
    if parallel and len(tasks) > 1 and (len(raw_trades) >= 40):
        workers = min(len(tasks), os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_optimize_multistage_exit_worker, tasks))
    else:
        results = [_optimize_multistage_exit_worker(t) for t in tasks]
    return dict(results)


def auto_tune_strategies(
    raw_charts: dict[tuple[str, str], pd.DataFrame],
    strategies: dict[str, BaseStrategy],
    base_params_by_strategy: dict[str, dict[str, Any]],
    bt_cfg: BacktestConfig,
    max_combos: int = 60,
    min_trades: int = 15,
    progress_cb: Callable[[int, int], None] | None = None,
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict],
    list[dict[str, Any]],
    dict[str, list[dict[str, Any]]],
]:
    """
    Parallel randomized grid search across parameter ranges for each strategy
    independently. Returns:
      (best_params_by_strategy, best_opt_metrics_by_strategy, tune_history, combo_trades_map)
    """
    first_sid = next(iter(strategies.keys()))
    combos = _sample_auto_tune_combos(
        base_params_by_strategy.get(first_sid, {}), max_combos=max_combos
    )
    strat_specs = [
        (sid, type(strat), base_params_by_strategy.get(sid, strat.get_default_params()))
        for sid, strat in strategies.items()
    ]
    strat_meta = {sid: strat.to_metadata() for sid, strat in strategies.items()}

    tasks = [
        (combo, raw_charts, strat_specs, bt_cfg, DEFAULT_RR_GRID, min_trades)
        for combo in combos
    ]

    best_score: dict[str, tuple[float, float, float]] = {
        sid: (-1e9, -1e9, -1e9) for sid in strategies
    }
    best_params: dict[str, dict[str, Any]] = {
        sid: dict(combos[0]) for sid in strategies
    }
    best_metrics: dict[str, dict] = {}
    tune_history: list[dict[str, Any]] = []
    combo_trades_map: dict[str, list[dict[str, Any]]] = {}

    def _record_result(
        combo_idx: int,
        combo: dict[str, Any],
        res_by_sid: dict[str, dict],
        trades_by_sid: dict[str, list[dict[str, Any]]],
    ) -> None:
        for sid, m in res_by_sid.items():
            sc = (m.get("strategy_score", 0.0), m["net_r_total"], m["expectancy_r"])
            if sid not in best_metrics or sc > best_score[sid]:
                best_score[sid] = sc
                best_params[sid] = dict(combo)
                best_metrics[sid] = m
            meta = strat_meta[sid]
            combo_trades_map[f"{combo_idx}:{sid}"] = trades_by_sid.get(sid, [])
            tune_history.append(
                {
                    "combination_id": combo_idx,
                    "strategy_id": sid,
                    "strategy_name": meta["name"],
                    "strategy_color": meta["color"],
                    "strategy_score": m.get("strategy_score", 0.0),
                    "strategy_grade": m.get("strategy_grade", "F"),
                    "recovery_factor": m.get("recovery_factor", 0.0),
                    "dd_penalty": m.get("dd_penalty", 1.0),
                    "max_drawdown_r": m.get("max_drawdown_r", 0.0),
                    "main_wick_mult": combo["main_wick_mult"],
                    "opp_wick_max": combo["opp_wick_max"],
                    "slope_bars": combo["slope_bars"],
                    "min_slope_atr": combo["min_slope_atr"],
                    "max_trigger_wait_bars": combo["max_trigger_wait_bars"],
                    "optimal_rr": m["rr_target"],
                    "trades_count": m["total_trades"],
                    "win_rate_pct": m["win_rate_pct"],
                    "avg_max_rr": m["avg_max_rr"],
                    "net_profit_r": m["net_r_total"],
                    "expectancy_r": m["expectancy_r"],
                    "be_trigger_rr": 2.0,
                    "tp1_rr": 5.0,
                    "tp1_close_pct": 0.40,
                    "tp2_rr": 10.0,
                    "exit_plan_label": format_exit_plan_label(2.0, 5.0, 0.40, 10.0),
                }
            )

    cpu_n = os.cpu_count() or 1
    workers = min(cpu_n, len(tasks))

    if len(tasks) == 1:
        combo, res_by_sid, trades_by_sid = _auto_tune_combo_worker(tasks[0])
        _record_result(1, combo, res_by_sid, trades_by_sid)
        if progress_cb:
            progress_cb(1, 1)
    else:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            for idx, (combo, res_by_sid, trades_by_sid) in enumerate(
                executor.map(_auto_tune_combo_worker, tasks), start=1
            ):
                _record_result(idx, combo, res_by_sid, trades_by_sid)
                if progress_cb:
                    progress_cb(idx, len(tasks))

    tune_history.sort(
        key=lambda r: (r.get("strategy_score", 0.0), r["net_profit_r"], r["expectancy_r"]),
        reverse=True,
    )

    full_best_params: dict[str, dict[str, Any]] = {}
    for sid, strat in strategies.items():
        base = dict(base_params_by_strategy.get(sid, strat.get_default_params()))
        for k, v in best_params[sid].items():
            if k in base:
                base[k] = v
        full_best_params[sid] = base

    # Run exhaustive parallel multi-stage exit optimization on each strategy's winning entry params
    best_entry_trades_frames = []
    for sid, strat in strategies.items():
        s_inst = strat
        p = full_best_params[sid]
        c_cols = s_inst.get_custom_feature_names()
        for (sym, tf), raw_df in raw_charts.items():
            enr = s_inst.generate_signals(raw_df, params=p)
            t_df, _ = backtest_strategy_chart(
                enriched_df=enr,
                strategy_id=sid,
                symbol=sym,
                timeframe=tf,
                config=bt_cfg,
                custom_feature_cols=c_cols,
            )
            if not t_df.empty:
                best_entry_trades_frames.append(t_df)

    best_entry_trades = (
        pd.concat(best_entry_trades_frames, ignore_index=True)
        if best_entry_trades_frames
        else pd.DataFrame()
    )
    best_exits = optimize_multistage_exits(
        best_entry_trades, list(strategies.keys()), bt_cfg, parallel=True
    )
    for sid, ex_cfg in best_exits.items():
        full_best_params[sid].update(
            {
                "be_trigger_rr": ex_cfg["be_trigger_rr"],
                "tp1_rr": ex_cfg["tp1_rr"],
                "tp1_close_pct": ex_cfg["tp1_close_pct"],
                "tp2_rr": ex_cfg["tp2_rr"],
                "exit_plan_label": ex_cfg["exit_plan_label"],
                "exit_net_r": ex_cfg["net_r_total"],
                "exit_max_dd_r": ex_cfg["max_drawdown_r"],
            }
        )
        # Update matching top tune_history rows for this strategy with discovered exit plan
        for row in tune_history:
            if row["strategy_id"] == sid and (
                row["main_wick_mult"] == best_params[sid]["main_wick_mult"]
                and row["opp_wick_max"] == best_params[sid]["opp_wick_max"]
                and row["slope_bars"] == best_params[sid]["slope_bars"]
                and row["min_slope_atr"] == best_params[sid]["min_slope_atr"]
                and row["max_trigger_wait_bars"] == best_params[sid]["max_trigger_wait_bars"]
            ):
                row["be_trigger_rr"] = ex_cfg["be_trigger_rr"]
                row["tp1_rr"] = ex_cfg["tp1_rr"]
                row["tp1_close_pct"] = ex_cfg["tp1_close_pct"]
                row["tp2_rr"] = ex_cfg["tp2_rr"]
                row["exit_plan_label"] = ex_cfg["exit_plan_label"]

    return full_best_params, best_metrics, tune_history, combo_trades_map


def build_strategy_leaderboard(
    optimal_by_strategy: dict[str, dict],
    strategies_meta: dict[str, dict[str, Any]],
    best_params_by_strategy: dict[str, dict[str, Any]] | None = None,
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
                "best_params": (best_params_by_strategy or {}).get(sid),
                **metrics,
            }
        )
    entries.sort(
        key=lambda r: (r.get("strategy_score", 0.0), r["net_r_total"], r["expectancy_r"]),
        reverse=True,
    )
    for idx, entry in enumerate(entries, start=1):
        entry["rank"] = idx
    return entries


def compute_final_optimization_summary(
    optimal_by_strategy: dict[str, dict],
    strategies_meta: dict[str, dict[str, Any]],
    best_params_by_strategy: dict[str, dict[str, Any]] | None = None,
) -> dict:
    """
    Compute the post-backtest Average Optimal R:R for Maximum Profit,
    #1 Winning Strategy, Combined Max Net Profit (R), and Combined Win Rate (%).
    """
    strategy_ids = list(optimal_by_strategy.keys())
    leaderboard = build_strategy_leaderboard(
        optimal_by_strategy, strategies_meta, best_params_by_strategy
    )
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
    total_canceled_all = sum(
        optimal_by_strategy[sid].get("canceled_sl_breached", 0) for sid in strategy_ids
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
            "strategy_score": optimal_by_strategy[sid].get("strategy_score", 0.0),
            "strategy_grade": optimal_by_strategy[sid].get("strategy_grade", "F"),
            "recovery_factor": optimal_by_strategy[sid].get("recovery_factor", 0.0),
            "dd_penalty": optimal_by_strategy[sid].get("dd_penalty", 1.0),
            "net_r": optimal_by_strategy[sid].get("net_r_total", 0.0),
            "expectancy_r": optimal_by_strategy[sid].get("expectancy_r", 0.0),
            "trades": optimal_by_strategy[sid].get("total_trades", 0),
            "canceled_sl_breached": optimal_by_strategy[sid].get("canceled_sl_breached", 0),
            "profitable": sid in profitable_ids,
            "best_params": (best_params_by_strategy or {}).get(sid),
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
        "total_canceled_sl_breached": total_canceled_all,
        "winner": winner,
        "leaderboard": leaderboard,
        "per_strategy_best_rr": per_strategy,
    }


def _sweep_fine_rr_curve(
    trades_df: pd.DataFrame,
    config: BacktestConfig,
    rr_grid: list[float],
) -> tuple[dict[str, list[float]], dict[str, float]]:
    """Sweep a 0.1-step fixed R:R curve over `trades_df` and return (curve, peak_stats)."""
    rr_vals: list[float] = []
    net_r_vals: list[float] = []
    wr_vals: list[float] = []
    exp_vals: list[float] = []
    dd_vals: list[float] = []

    if trades_df.empty:
        return (
            {
                "rr": rr_grid,
                "net_profit_r": [0.0] * len(rr_grid),
                "win_rate_pct": [0.0] * len(rr_grid),
                "expectancy_r": [0.0] * len(rr_grid),
                "max_drawdown_r": [0.0] * len(rr_grid),
            },
            {
                "peak_rr": 2.0,
                "peak_net_r": 0.0,
                "peak_win_rate_pct": 0.0,
                "peak_expectancy_r": 0.0,
                "peak_max_drawdown_r": 0.0,
            },
        )

    best_idx = 0
    best_score = (-1e12, -1e12, -1e12)

    for idx, rr in enumerate(rr_grid):
        evaluated = evaluate_fixed_rr_on_trades(
            trades_df, target_rr=rr, fee_rate=config.fee_rate
        )
        m = compute_metrics(
            evaluated,
            initial_capital=config.initial_capital,
            risk_per_trade=config.risk_per_trade,
        )
        rr_vals.append(float(rr))
        net_r_vals.append(float(m["net_r_total"]))
        wr_vals.append(float(m["win_rate_pct"]))
        exp_vals.append(float(m["expectancy_r"]))
        dd_vals.append(float(m["max_drawdown_r"]))

        score = (float(m["net_r_total"]), float(m["expectancy_r"]), float(m["win_rate_pct"]))
        if score > best_score:
            best_score = score
            best_idx = idx

    curve = {
        "rr": rr_vals,
        "net_profit_r": net_r_vals,
        "win_rate_pct": wr_vals,
        "expectancy_r": exp_vals,
        "max_drawdown_r": dd_vals,
    }
    peak_stats = {
        "peak_rr": rr_vals[best_idx],
        "peak_net_r": net_r_vals[best_idx],
        "peak_win_rate_pct": wr_vals[best_idx],
        "peak_expectancy_r": exp_vals[best_idx],
        "peak_max_drawdown_r": dd_vals[best_idx],
    }
    return curve, peak_stats


def compute_universal_rr_peak(
    active_trades: pd.DataFrame,
    strategy_ids: list[str],
    strategies_meta: dict[str, dict[str, Any]],
    config: BacktestConfig,
    rr_grid: Iterable[float] = FINE_RR_GRID,
) -> dict[str, Any]:
    """
    Find the single universal fixed Take-Profit R:R (R*) across all active
    trades where portfolio Net Profit (R) reaches its mathematical peak,
    plus the exact 0.1-step peak independently for each strategy.
    """
    grid = list(rr_grid)
    curve, peak = _sweep_fine_rr_curve(active_trades, config, grid)

    peak_rr = peak["peak_rr"]
    early_rr = 1.5 if peak_rr >= 2.0 else 1.0
    late_rr = 5.0 if peak_rr <= 4.0 else 8.0

    def _lookup_net_r(target_r: float) -> float:
        if target_r in curve["rr"]:
            return curve["net_profit_r"][curve["rr"].index(target_r)]
        # Nearest point in grid
        nearest_i = min(range(len(curve["rr"])), key=lambda i: abs(curve["rr"][i] - target_r))
        return curve["net_profit_r"][nearest_i]

    per_strategy_peaks: dict[str, dict[str, Any]] = {}
    for sid in strategy_ids:
        sub = (
            active_trades[active_trades["strategy_id"] == sid]
            if not active_trades.empty
            else pd.DataFrame()
        )
        s_curve, s_peak = _sweep_fine_rr_curve(sub, config, grid)
        meta = strategies_meta.get(sid, {})
        per_strategy_peaks[sid] = {
            "strategy_id": sid,
            "name": meta.get("name", sid),
            "color": meta.get("color", "#4f7df3"),
            **s_peak,
            "curve": {
                "rr": s_curve["rr"],
                "net_profit_r": s_curve["net_profit_r"],
            },
        }

    return {
        "universal_peak_rr": peak["peak_rr"],
        "peak_net_profit_r": peak["peak_net_r"],
        "peak_win_rate_pct": peak["peak_win_rate_pct"],
        "peak_expectancy_r": peak["peak_expectancy_r"],
        "peak_max_drawdown_r": peak["peak_max_drawdown_r"],
        "total_trades": len(active_trades),
        "dropoff": {
            "early_rr": early_rr,
            "early_net_r": _lookup_net_r(early_rr),
            "late_rr": late_rr,
            "late_net_r": _lookup_net_r(late_rr),
        },
        "universal_rr_curve": curve,
        "per_strategy_peaks": per_strategy_peaks,
    }

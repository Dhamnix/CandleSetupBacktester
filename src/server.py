"""
Lightweight FastAPI web server for CandleSetupBacktester.
Exposes:
  - GET  /
  - GET  /api/strategies
  - GET  /api/config
  - POST /api/run-backtest        (synchronous execution)
  - POST /api/start-backtest      (async background job returning job_id)
  - GET  /api/progress/{job_id}   (live percentage progress & final result)
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import threading
import time
from typing import Annotated, Any, Callable
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import numpy as np
import pandas as pd

from src.audit_logger import (
    build_diagnostic_audit_log,
    compute_run_hash,
    compute_strategy_code_hashes,
    load_cached_result,
    read_cached_log,
    save_cached_result,
    write_run_audit_log,
)
from src.backtester import (
    BacktestConfig,
    compute_metrics,
    evaluate_fixed_rr_on_trades,
    evaluate_multistage_exit_on_trades,
    run_parallel_backtest,
    simulate_equity_curve,
)
from src.data_fetcher import (
    SUPPORTED_TIMEFRAMES,
    TOP_10_COINS,
    DataFetcher,
    parse_ohlcv_csv,
)
from src.indicators import tv_sma
from src.ml_pipeline import (
    MLPipelineResult,
    run_ai_diagnostics,
    run_per_strategy_walk_forward_ml,
)
from src.optimizer import (
    auto_tune_strategies,
    compute_final_optimization_summary,
    compute_universal_rr_peak,
    format_exit_plan_label,
    optimize_granular_matrix,
    optimize_strategies,
)
from src.strategy_registry import discover_strategies, list_strategies_metadata


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

MFE_BIN_EDGES = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, float("inf")]
MFE_BIN_LABELS = [
    "0–1R", "1–2R", "2–3R", "3–4R", "4–5R",
    "5–6R", "6–7R", "7–8R", "8–9R", "9–10R", "10R+",
]

app = FastAPI(title="CandleSetupBacktester API", version="3.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()
CUSTOM_CHARTS_CACHE: dict[tuple[str, str], pd.DataFrame] = {}


def _set_job_progress(
    job_id: str | None,
    percent: int,
    stage: str,
    message_en: str,
    message_fa: str,
) -> None:
    if not job_id:
        return
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(
                {
                    "percent": int(max(0, min(100, percent))),
                    "stage": stage,
                    "message_en": message_en,
                    "message_fa": message_fa,
                }
            )


def _compute_mfe_bins(max_rr_values: np.ndarray) -> dict[str, list]:
    if len(max_rr_values) == 0:
        return {"labels": MFE_BIN_LABELS, "counts": [0] * len(MFE_BIN_LABELS)}
    counts, _ = np.histogram(np.clip(max_rr_values, 0.0, 1e6), bins=MFE_BIN_EDGES)
    return {"labels": MFE_BIN_LABELS, "counts": [int(c) for c in counts]}


def _execute_pipeline_core(
    *,
    symbols: str,
    timeframes: str,
    strategy_ids: str,
    days: int,
    main_wick_mult: float,
    opp_wick_max: float,
    slope_bars: int,
    min_slope_atr: float,
    entry_buffer_atr: float,
    min_adx: float,
    block_dead_session: bool,
    be_trigger_rr: float,
    tp1_rr: float,
    tp1_close_pct: float,
    tp2_rr: float,
    max_trigger_wait_bars: int,
    fee_pct: float,
    ml_threshold: float,
    ml_model_type: str,
    force_refresh: bool,
    auto_tune: bool,
    uploaded_csv_blobs: list[tuple[str, bytes]],
    job_id: str | None = None,
) -> dict[str, Any]:
    t_start = time.perf_counter()

    _set_job_progress(
        job_id, 5, "parse", "Validating configuration & strategies...", "در حال بررسی تنظیمات و استراتژی‌ها..."
    )
    try:
        symbol_list: list[str] = json.loads(symbols)
        tf_list: list[str] = json.loads(timeframes)
        requested_sids: list[str] = json.loads(strategy_ids) if strategy_ids.strip() else []
    except Exception as exc:
        raise ValueError(f"Invalid JSON input: {exc}")

    registry = discover_strategies()
    if not registry:
        raise RuntimeError("No strategies discovered in strategies/.")

    if requested_sids:
        selected_strategies = {sid: registry[sid] for sid in requested_sids if sid in registry}
    else:
        selected_strategies = dict(registry)

    if not selected_strategies:
        raise ValueError("Select at least one valid strategy.")

    days = max(7, min(365, int(days)))
    ml_threshold = round(max(0.50, min(0.80, float(ml_threshold))), 2)
    fee_rate = max(0.0, float(fee_pct)) / 100.0
    norm_tp1_pct = float(tp1_close_pct) / 100.0 if float(tp1_close_pct) > 1.0 else float(tp1_close_pct)
    norm_tp1_pct = max(0.0, min(1.0, norm_tp1_pct))

    # Deterministic SHA-256 Run Hash & Cache Check
    strategy_code_hashes = compute_strategy_code_hashes(BASE_DIR / "strategies")
    hash_payload = {
        "strategy_ids": list(selected_strategies.keys()),
        "symbols": symbol_list,
        "timeframes": tf_list,
        "days": days,
        "main_wick_mult": float(main_wick_mult),
        "opp_wick_max": float(opp_wick_max),
        "slope_bars": int(slope_bars),
        "min_slope_atr": max(0.0, float(min_slope_atr)),
        "entry_buffer_atr": max(0.0, float(entry_buffer_atr)),
        "min_adx": max(0.0, float(min_adx)),
        "block_dead_session": bool(block_dead_session),
        "be_trigger_rr": max(0.0, float(be_trigger_rr)),
        "tp1_rr": max(1.0, float(tp1_rr)),
        "tp1_close_pct": norm_tp1_pct,
        "tp2_rr": max(1.0, float(tp2_rr)),
        "max_trigger_wait_bars": int(max_trigger_wait_bars),
        "fee_pct": float(fee_pct),
        "ml_threshold": ml_threshold,
        "ml_model_type": ml_model_type,
        "auto_tune": bool(auto_tune),
    }
    run_hash = compute_run_hash(hash_payload, strategy_code_hashes, uploaded_csv_blobs)

    if not force_refresh:
        cached_res, cached_log, cached_combos = load_cached_result(LOGS_DIR, run_hash)
        if cached_res is not None:
            for filename, blob in uploaded_csv_blobs:
                try:
                    key, df = parse_ohlcv_csv(io.BytesIO(blob), filename)
                    with JOBS_LOCK:
                        CUSTOM_CHARTS_CACHE[key] = df
                except Exception:
                    pass
            elapsed_cache = round(time.perf_counter() - t_start, 3)
            if job_id:
                with JOBS_LOCK:
                    if job_id in JOBS:
                        JOBS[job_id]["combo_trades"] = cached_combos
            out = dict(cached_res)
            out["job_id"] = job_id
            out["from_cache"] = True
            out["run_hash"] = run_hash
            out["diagnostic_log"] = cached_log or out.get("diagnostic_log", "")
            exec_stats = dict(out.get("execution_stats", {}))
            exec_stats["elapsed_seconds"] = elapsed_cache
            out["execution_stats"] = exec_stats
            write_run_audit_log(
                LOGS_DIR,
                run_hash,
                f"[CACHE HIT in {elapsed_cache:.3f}s]\n{out['diagnostic_log']}",
            )
            _set_job_progress(
                job_id,
                100,
                "done",
                f"Loaded from cache ({elapsed_cache:.2f}s)!",
                f"از کش بازیابی شد ({elapsed_cache:.2f} ثانیه)!",
            )
            return out

    # 1. Multithreaded Data Fetching
    _set_job_progress(
        job_id,
        15,
        "fetch",
        f"Fetching OHLCV candles for {len(symbol_list)}×{len(tf_list)} charts...",
        f"در حال دریافت کندل‌ها برای {len(symbol_list)}×{len(tf_list)} چارت...",
    )
    fetcher = DataFetcher(data_dir=BASE_DIR / "data")
    pairs = [(sym, tf) for sym in symbol_list for tf in tf_list]
    raw_charts, warnings = fetcher.fetch_pairs_parallel(
        pairs=pairs,
        days=days,
        force_refresh=force_refresh,
        max_workers=8,
    )

    for filename, blob in uploaded_csv_blobs:
        try:
            key, df = parse_ohlcv_csv(io.BytesIO(blob), filename)
            raw_charts[key] = df
            with JOBS_LOCK:
                CUSTOM_CHARTS_CACHE[key] = df
        except Exception as exc:
            warnings.append(f"Skipped CSV {filename}: {exc}")

    if not raw_charts:
        raise ValueError(
            "No OHLCV data could be loaded. Select at least one symbol & timeframe or upload a valid CSV."
        )

    global_overrides: dict[str, Any] = {
        "main_wick_mult": float(main_wick_mult),
        "opp_wick_max": float(opp_wick_max),
        "slope_bars": int(slope_bars),
        "min_slope_atr": max(0.0, float(min_slope_atr)),
        "entry_buffer_atr": max(0.0, float(entry_buffer_atr)),
        "min_adx": max(0.0, float(min_adx)),
        "block_dead_session": bool(block_dead_session),
        "max_trigger_wait_bars": int(max_trigger_wait_bars),
    }
    params_by_strategy: dict[str, dict[str, Any]] = {}
    for sid, strat in selected_strategies.items():
        defaults = strat.get_default_params()
        merged = {**defaults}
        for k, v in global_overrides.items():
            if k in defaults:
                merged[k] = v
        params_by_strategy[sid] = merged

    bt_cfg = BacktestConfig(fee_rate=fee_rate)
    best_params_by_strategy: dict[str, dict[str, Any]] | None = None
    tune_history: list[dict[str, Any]] = []
    combo_trades_map: dict[str, list[dict[str, Any]]] = {}

    # 2. Optional Advanced Auto-Tune Parameter Search
    if auto_tune:
        _set_job_progress(
            job_id,
            35,
            "autotune",
            "Running Advanced Parameter Auto-Tune (ProcessPoolExecutor)...",
            "در حال اجرای بهینه‌سازی خودکار پارامترها روی هسته‌های CPU...",
        )

        def _tune_progress(done: int, total: int) -> None:
            pct = 35 + int(35 * (done / max(1, total)))
            _set_job_progress(
                job_id,
                pct,
                "autotune",
                f"Auto-Tuning parameters ({done}/{total} combinations)...",
                f"بهینه‌سازی خودکار پارامترها ({done} از {total} ترکیب)...",
            )

        best_params_by_strategy, _, tune_history, combo_trades_map = auto_tune_strategies(
            raw_charts=raw_charts,
            strategies=selected_strategies,
            base_params_by_strategy=params_by_strategy,
            bt_cfg=bt_cfg,
            max_combos=60,
            min_trades=15,
            progress_cb=_tune_progress,
        )
        run_params = best_params_by_strategy
    else:
        run_params = params_by_strategy

    # 3. Multiprocessing (Strategy × Symbol × Timeframe) Backtesting
    _set_job_progress(
        job_id,
        72,
        "backtest",
        "Running multiprocessing pending-trigger & MFE backtests...",
        "در حال اجرای بکتست موازی سفارش‌های شرطی و MFE...",
    )
    active_trades, setups_df = run_parallel_backtest(
        raw_charts=raw_charts,
        strategies=selected_strategies,
        params_by_strategy=run_params,
        bt_cfg=bt_cfg,
    )
    if active_trades.empty:
        raise ValueError(
            "No active triggered trades were generated for the selected range/parameters."
        )

    strategies_meta = {sid: strat.to_metadata() for sid, strat in selected_strategies.items()}
    selected_sids = list(selected_strategies.keys())

    # 4. Multiprocessing R:R Optimization & Leaderboard
    _set_job_progress(
        job_id,
        82,
        "optimize",
        "Optimizing R:R (1.0–10.0) & ranking Strategy Leaderboard...",
        "در حال بهینه‌سازی R:R (۱ تا ۱۰) و رتبه‌بندی استراتژی‌ها...",
    )
    opt_df, optimal_by_strategy = optimize_strategies(
        active_trades=active_trades,
        setups_df=setups_df,
        strategies_meta=strategies_meta,
        config=bt_cfg,
        min_trades=15,
        parallel=True,
    )
    optimization_summary = compute_final_optimization_summary(
        optimal_by_strategy=optimal_by_strategy,
        strategies_meta=strategies_meta,
        best_params_by_strategy=best_params_by_strategy,
    )
    universal_peak = compute_universal_rr_peak(
        active_trades=active_trades,
        strategy_ids=selected_sids,
        strategies_meta=strategies_meta,
        config=bt_cfg,
    )
    granular_matrix = optimize_granular_matrix(
        active_trades=active_trades,
        setups_df=setups_df,
        strategies_meta=strategies_meta,
        chart_keys=sorted(raw_charts.keys()),
        config=bt_cfg,
        min_trades=1,
        parallel=True,
        best_params_by_strategy=best_params_by_strategy,
    )

    opt_rr_map = {sid: optimal_by_strategy[sid]["rr_target"] for sid in selected_sids}
    evaluated = evaluate_fixed_rr_on_trades(
        active_trades, target_rr=opt_rr_map, fee_rate=bt_cfg.fee_rate
    )

    # Multi-stage exit evaluation (BE + TP1 + TP2) per strategy
    be_map: dict[str, float] = {}
    tp1_map: dict[str, float] = {}
    pct1_map: dict[str, float] = {}
    tp2_map: dict[str, float] = {}
    for sid in selected_sids:
        bp = (best_params_by_strategy or {}).get(sid, {})
        be_map[sid] = float(bp.get("be_trigger_rr", max(0.0, float(be_trigger_rr))))
        tp1_map[sid] = float(bp.get("tp1_rr", max(1.0, float(tp1_rr))))
        pct1_map[sid] = float(bp.get("tp1_close_pct", norm_tp1_pct))
        tp2_map[sid] = float(bp.get("tp2_rr", max(1.0, float(tp2_rr))))

    evaluated_ms = evaluate_multistage_exit_on_trades(
        active_trades,
        be_trigger_rr=be_map,
        tp1_rr=tp1_map,
        tp1_close_pct=pct1_map,
        tp2_rr=tp2_map,
        fee_rate=bt_cfg.fee_rate,
    )
    if not evaluated_ms.empty:
        for col in ("be_trigger_price", "tp1_price", "tp2_price", "exit_stage"):
            if col in evaluated_ms.columns:
                evaluated[col] = evaluated_ms[col].values

    # 5. Multiprocessing Independent ML Pipelines
    _set_job_progress(
        job_id,
        90,
        "ml",
        f"Training independent Walk-Forward ML models ({ml_model_type})...",
        f"در حال آموزش مدل‌های مستقل هوش مصنوعی ({ml_model_type})...",
    )
    thresholds = tuple(sorted({0.50, 0.55, 0.60, ml_threshold}))
    ml_by_strategy, ml_warnings = run_per_strategy_walk_forward_ml(
        evaluated_trades=evaluated,
        strategy_ids=selected_sids,
        model_type=ml_model_type,  # type: ignore[arg-type]
        thresholds=thresholds,
        initial_capital=bt_cfg.initial_capital,
        risk_per_trade=bt_cfg.risk_per_trade,
        min_trades=25,
        parallel=True,
    )
    warnings.extend(ml_warnings)

    _set_job_progress(
        job_id,
        96,
        "diagnostics",
        "Running AI Strategy Diagnostic & Counterfactual Advisor...",
        "در حال اجرای تحلیل هوشمند و پیشنهادهای بهینه‌سازی...",
    )
    ai_recommendations = run_ai_diagnostics(
        evaluated_trades=evaluated,
        optimal_by_strategy=optimal_by_strategy,
        strategies_meta=strategies_meta,
        raw_charts=raw_charts,
        fee_rate=bt_cfg.fee_rate,
    )

    strategies_payload: dict[str, dict] = {}
    oos_frames_for_log: list[pd.DataFrame] = []

    for sid in selected_sids:
        meta = strategies_meta[sid]
        strat_eval = evaluated[evaluated["strategy_id"] == sid].copy()
        strat_opt = optimal_by_strategy[sid]
        strat_ml: MLPipelineResult | None = ml_by_strategy.get(sid)

        sub_opt = opt_df[opt_df["strategy_id"] == sid].sort_values("rr_target")
        rr_curve = {
            "label": meta["name"],
            "rr": sub_opt["rr_target"].tolist(),
            "win_rate": sub_opt["win_rate_pct"].tolist(),
            "expectancy": sub_opt["expectancy_r"].tolist(),
        }
        mfe_bins = _compute_mfe_bins(
            strat_eval["max_rr"].to_numpy(dtype=np.float64) if not strat_eval.empty else np.array([])
        )

        strat_chart_matrix = []
        if not strat_eval.empty:
            for (sym, tf), sub_c in strat_eval.groupby(["symbol", "timeframe"], sort=True):
                m_c = compute_metrics(sub_c, bt_cfg.initial_capital, bt_cfg.risk_per_trade)
                strat_chart_matrix.append({"symbol": sym, "timeframe": tf, **m_c})

        strat_eq_traces = []
        if strat_ml is not None and not strat_ml.oos_trades.empty:
            base_sim = simulate_equity_curve(
                strat_ml.oos_trades, bt_cfg.initial_capital, bt_cfg.risk_per_trade
            )
            strat_eq_traces.append(
                {
                    "name": f"{meta['name']} Raw OOS (n={len(base_sim)})",
                    "x": pd.to_datetime(base_sim["exit_time"])
                    .dt.strftime("%Y-%m-%d %H:%M")
                    .tolist(),
                    "y": np.round(base_sim["cum_r"], 2).tolist(),
                }
            )
            filt_df = strat_ml.filtered_trades.get(ml_threshold, pd.DataFrame())
            if not filt_df.empty:
                f_sim = simulate_equity_curve(
                    filt_df, bt_cfg.initial_capital, bt_cfg.risk_per_trade
                )
                strat_eq_traces.append(
                    {
                        "name": f"{meta['name']} ML p≥{ml_threshold:.2f} (n={len(f_sim)})",
                        "x": pd.to_datetime(f_sim["exit_time"])
                        .dt.strftime("%Y-%m-%d %H:%M")
                        .tolist(),
                        "y": np.round(f_sim["cum_r"], 2).tolist(),
                    }
                )
            oos_frames_for_log.append(
                strat_ml.oos_trades[
                    ["symbol", "timeframe", "strategy_id", "entry_time", "ml_prob", "ml_pred_max_rr"]
                ]
            )
        elif not strat_eval.empty:
            sim = simulate_equity_curve(
                strat_eval, bt_cfg.initial_capital, bt_cfg.risk_per_trade
            )
            strat_eq_traces.append(
                {
                    "name": f"{meta['name']} (n={len(sim)})",
                    "x": pd.to_datetime(sim["exit_time"])
                    .dt.strftime("%Y-%m-%d %H:%M")
                    .tolist(),
                    "y": np.round(sim["cum_r"], 2).tolist(),
                }
            )

        ml_payload = None
        ml_boost_pct = None
        if strat_ml is not None:
            if ml_threshold in strat_ml.filtered_metrics:
                ml_boost_pct = round(
                    float(strat_ml.filtered_metrics[ml_threshold]["win_rate_pct"])
                    - float(strat_ml.baseline_metrics["win_rate_pct"]),
                    2,
                )
            ml_comp = [{"strategy": f"{meta['name']} Raw (OOS)", **strat_ml.baseline_metrics}]
            for t, m in sorted(strat_ml.filtered_metrics.items()):
                ml_comp.append({"strategy": f"ML Filtered (p >= {t:.2f})", **m})
            top_f = strat_ml.feature_importances.head(12).iloc[::-1]
            ml_payload = {
                "auc": strat_ml.classifier_auc,
                "reg_mae": strat_ml.regressor_mae,
                "ml_boost_pct": ml_boost_pct,
                "ml_threshold": ml_threshold,
                "comparison": ml_comp,
                "feature_importances": {
                    "features": top_f["feature"].tolist(),
                    "scores": [float(v) for v in top_f["importance"].tolist()],
                },
            }

        ms_sub = (
            evaluated_ms[evaluated_ms["strategy_id"] == sid]
            if not evaluated_ms.empty
            else pd.DataFrame()
        )
        ms_metrics = compute_metrics(ms_sub, bt_cfg.initial_capital, bt_cfg.risk_per_trade)
        exit_plan_payload = {
            "be_trigger_rr": be_map[sid],
            "tp1_rr": tp1_map[sid],
            "tp1_close_pct": pct1_map[sid],
            "tp2_rr": tp2_map[sid],
            "exit_plan_label": format_exit_plan_label(
                be_map[sid], tp1_map[sid], pct1_map[sid], tp2_map[sid]
            ),
            "net_r_total": ms_metrics["net_r_total"],
            "max_drawdown_r": ms_metrics["max_drawdown_r"],
            "win_rate_pct": ms_metrics["win_rate_pct"],
            "expectancy_r": ms_metrics["expectancy_r"],
        }

        strategies_payload[sid] = {
            **meta,
            "best_params": (best_params_by_strategy or {}).get(sid),
            "exit_plan": exit_plan_payload,
            "metrics": {
                **strat_opt,
                "ml_boost_pct": ml_boost_pct,
                "ml_threshold": ml_threshold,
            },
            "rr_curve": rr_curve,
            "mfe_bins": mfe_bins,
            "chart_matrix": strat_chart_matrix,
            "equity_traces": strat_eq_traces,
            "ml": ml_payload,
        }

    if oos_frames_for_log:
        all_oos = pd.concat(oos_frames_for_log, ignore_index=True)
        trade_df_export = evaluated.merge(
            all_oos,
            on=["symbol", "timeframe", "strategy_id", "entry_time"],
            how="left",
        )
    else:
        trade_df_export = evaluated.copy()

    trade_log = []
    for _, r in trade_df_export.sort_values("entry_time", ascending=False).head(1500).iterrows():
        sid = str(r["strategy_id"])
        meta = strategies_meta.get(sid, {})
        ep = float(r["entry_price"])
        one_r = float(r["one_r"])
        trade_log.append(
            {
                "setup_time": str(r["setup_time"])[:16],
                "entry_time": str(r["entry_time"])[:16],
                "exit_time": str(r["exit_time"])[:16],
                "setup_ts": int(r["setup_ts"]) if "setup_ts" in r and pd.notna(r["setup_ts"]) else int(pd.Timestamp(r["setup_time"]).timestamp()),
                "entry_ts": int(r["entry_ts"]) if "entry_ts" in r and pd.notna(r["entry_ts"]) else int(pd.Timestamp(r["entry_time"]).timestamp()),
                "exit_ts": int(r["exit_ts"]) if "exit_ts" in r and pd.notna(r["exit_ts"]) else int(pd.Timestamp(r["exit_time"]).timestamp()),
                "symbol": str(r["symbol"]),
                "timeframe": str(r["timeframe"]),
                "strategy_id": sid,
                "strategy_name": meta.get("name", sid),
                "color": meta.get("color", "#3b82f6"),
                "side": str(r["side"]),
                "outcome": str(r["outcome"]).upper(),
                "rr_target": round(float(r["rr_target"]), 2),
                "max_rr": round(float(r["max_rr"]), 2),
                "net_r": round(float(r["net_r"]), 2),
                "entry_price": round(ep, 6),
                "sl_price": round(float(r["sl_price"]), 6),
                "tp_price": round(float(r["tp_price"]), 6),
                "be_trigger_price": round(float(r["be_trigger_price"]), 6)
                if "be_trigger_price" in r and pd.notna(r["be_trigger_price"])
                else None,
                "tp1_price": round(float(r["tp1_price"]), 6)
                if "tp1_price" in r and pd.notna(r["tp1_price"])
                else None,
                "tp2_price": round(float(r["tp2_price"]), 6)
                if "tp2_price" in r and pd.notna(r["tp2_price"])
                else None,
                "exit_stage": str(r["exit_stage"]) if "exit_stage" in r else None,
                "max_rr_price": round(float(r["max_rr_price"]), 6),
                "risk_pct": round((one_r / ep) * 100.0, 2) if ep > 0 else 0.0,
                "ml_prob": round(float(r["ml_prob"]), 3)
                if "ml_prob" in r and pd.notna(r["ml_prob"])
                else None,
                "ml_pred_max_rr": round(float(r["ml_pred_max_rr"]), 2)
                if "ml_pred_max_rr" in r and pd.notna(r["ml_pred_max_rr"])
                else None,
            }
        )

    if job_id:
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id]["combo_trades"] = combo_trades_map

    elapsed = round(time.perf_counter() - t_start, 2)
    cpu_cores = os.cpu_count() or 1
    summary_log = (
        f"Completed {len(raw_charts)} charts & {len(selected_sids)} strategy pipelines in "
        f"{elapsed:.2f}s using {cpu_cores} CPU cores"
    )
    print(f"[Pipeline] {summary_log}")
    total_candles_scanned = sum(int(len(df)) for df in raw_charts.values())
    diagnostic_log = build_diagnostic_audit_log(
        run_hash=run_hash,
        cache_status="FRESH RUN" + (" (force_refresh)" if force_refresh else ""),
        elapsed_seconds=elapsed,
        cpu_cores=cpu_cores,
        config_payload=hash_payload,
        total_candles_scanned=total_candles_scanned,
        setups_df=setups_df,
        evaluated_df=evaluated,
        strategies_payload=strategies_payload,
        granular_matrix=granular_matrix,
        warnings=warnings,
    )

    result_payload = {
        "job_id": job_id,
        "run_hash": run_hash,
        "from_cache": False,
        "diagnostic_log": diagnostic_log,
        "strategies": strategies_payload,
        "optimization_summary": optimization_summary,
        "universal_peak": universal_peak,
        "granular_matrix": granular_matrix,
        "ai_recommendations": ai_recommendations,
        "tune_history": tune_history,
        "auto_tuned": auto_tune,
        "mfe_bin_labels": MFE_BIN_LABELS,
        "trade_log": trade_log,
        "warnings": warnings,
        "execution_stats": {
            "elapsed_seconds": elapsed,
            "charts_count": len(raw_charts),
            "strategies_count": len(selected_sids),
            "cpu_cores": cpu_cores,
            "summary_log": summary_log,
        },
    }
    save_cached_result(LOGS_DIR, run_hash, result_payload, diagnostic_log, combo_trades_map)
    write_run_audit_log(LOGS_DIR, run_hash, diagnostic_log)
    _set_job_progress(job_id, 100, "done", "Complete!", "تکمیل شد!")
    return result_payload


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/strategies")
async def get_strategies() -> JSONResponse:
    return JSONResponse({"strategies": list_strategies_metadata()})


@app.get("/api/logs/{run_hash}")
async def get_run_log(run_hash: str) -> JSONResponse:
    log_text = read_cached_log(LOGS_DIR, run_hash)
    if log_text is None:
        raise HTTPException(status_code=404, detail=f"Diagnostic log not found for hash {run_hash}.")
    return JSONResponse({"run_hash": run_hash, "log": log_text})


@app.get("/api/config")
async def get_config() -> JSONResponse:
    return JSONResponse(
        {
            "top_10_coins": TOP_10_COINS,
            "supported_timeframes": SUPPORTED_TIMEFRAMES,
            "strategies": list_strategies_metadata(),
            "defaults": {
                "symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT"],
                "timeframes": ["1h", "4h"],
                "days": 90,
                "main_wick_mult": 2.0,
                "opp_wick_max": 2.0,
                "slope_bars": 1,
                "min_slope_atr": 0.05,
                "entry_buffer_atr": 0.05,
                "min_adx": 18.0,
                "block_dead_session": True,
                "be_trigger_rr": 2.0,
                "tp1_rr": 5.0,
                "tp1_close_pct": 0.40,
                "tp2_rr": 10.0,
                "max_trigger_wait_bars": 3,
                "fee_pct": 0.03,
                "ml_threshold": 0.55,
                "ml_model_type": "lightgbm",
                "auto_tune": False,
            },
        }
    )


@app.post("/api/run-backtest")
async def run_backtest_endpoint(
    symbols: Annotated[str, Form()] = '["BTC/USDT","ETH/USDT","SOL/USDT"]',
    timeframes: Annotated[str, Form()] = '["1h","4h"]',
    strategy_ids: Annotated[str, Form()] = "",
    days: Annotated[int, Form()] = 90,
    main_wick_mult: Annotated[float, Form()] = 2.0,
    opp_wick_max: Annotated[float, Form()] = 2.0,
    slope_bars: Annotated[int, Form()] = 1,
    min_slope_atr: Annotated[float, Form()] = 0.05,
    entry_buffer_atr: Annotated[float, Form()] = 0.05,
    min_adx: Annotated[float, Form()] = 18.0,
    block_dead_session: Annotated[bool, Form()] = True,
    be_trigger_rr: Annotated[float, Form()] = 2.0,
    tp1_rr: Annotated[float, Form()] = 5.0,
    tp1_close_pct: Annotated[float, Form()] = 0.40,
    tp2_rr: Annotated[float, Form()] = 10.0,
    max_trigger_wait_bars: Annotated[int, Form()] = 3,
    fee_pct: Annotated[float, Form()] = 0.03,
    ml_threshold: Annotated[float, Form()] = 0.55,
    ml_model_type: Annotated[str, Form()] = "lightgbm",
    force_refresh: Annotated[bool, Form()] = False,
    auto_tune: Annotated[bool, Form()] = False,
    custom_files: list[UploadFile] = File(default=[]),
) -> JSONResponse:
    blobs = [(up.filename, await up.read()) for up in custom_files if up.filename]
    try:
        result = _execute_pipeline_core(
            symbols=symbols,
            timeframes=timeframes,
            strategy_ids=strategy_ids,
            days=days,
            main_wick_mult=main_wick_mult,
            opp_wick_max=opp_wick_max,
            slope_bars=slope_bars,
            min_slope_atr=min_slope_atr,
            entry_buffer_atr=entry_buffer_atr,
            min_adx=min_adx,
            block_dead_session=block_dead_session,
            be_trigger_rr=be_trigger_rr,
            tp1_rr=tp1_rr,
            tp1_close_pct=tp1_close_pct,
            tp2_rr=tp2_rr,
            max_trigger_wait_bars=max_trigger_wait_bars,
            fee_pct=fee_pct,
            ml_threshold=ml_threshold,
            ml_model_type=ml_model_type,
            force_refresh=force_refresh,
            auto_tune=auto_tune,
            uploaded_csv_blobs=blobs,
        )
        return JSONResponse(result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/start-backtest")
async def start_backtest_endpoint(
    symbols: Annotated[str, Form()] = '["BTC/USDT","ETH/USDT","SOL/USDT"]',
    timeframes: Annotated[str, Form()] = '["1h","4h"]',
    strategy_ids: Annotated[str, Form()] = "",
    days: Annotated[int, Form()] = 90,
    main_wick_mult: Annotated[float, Form()] = 2.0,
    opp_wick_max: Annotated[float, Form()] = 2.0,
    slope_bars: Annotated[int, Form()] = 1,
    min_slope_atr: Annotated[float, Form()] = 0.05,
    entry_buffer_atr: Annotated[float, Form()] = 0.05,
    min_adx: Annotated[float, Form()] = 18.0,
    block_dead_session: Annotated[bool, Form()] = True,
    be_trigger_rr: Annotated[float, Form()] = 2.0,
    tp1_rr: Annotated[float, Form()] = 5.0,
    tp1_close_pct: Annotated[float, Form()] = 0.40,
    tp2_rr: Annotated[float, Form()] = 10.0,
    max_trigger_wait_bars: Annotated[int, Form()] = 3,
    fee_pct: Annotated[float, Form()] = 0.03,
    ml_threshold: Annotated[float, Form()] = 0.55,
    ml_model_type: Annotated[str, Form()] = "lightgbm",
    force_refresh: Annotated[bool, Form()] = False,
    auto_tune: Annotated[bool, Form()] = False,
    custom_files: list[UploadFile] = File(default=[]),
) -> JSONResponse:
    blobs = [(up.filename, await up.read()) for up in custom_files if up.filename]
    job_id = uuid.uuid4().hex[:12]
    with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "running",
            "percent": 0,
            "stage": "init",
            "message_en": "Starting pipeline...",
            "message_fa": "در حال شروع پایپ‌لاین...",
            "result": None,
            "error": None,
        }

    def _worker() -> None:
        try:
            res = _execute_pipeline_core(
                symbols=symbols,
                timeframes=timeframes,
                strategy_ids=strategy_ids,
                days=days,
                main_wick_mult=main_wick_mult,
                opp_wick_max=opp_wick_max,
                slope_bars=slope_bars,
                min_slope_atr=min_slope_atr,
                entry_buffer_atr=entry_buffer_atr,
                min_adx=min_adx,
                block_dead_session=block_dead_session,
                be_trigger_rr=be_trigger_rr,
                tp1_rr=tp1_rr,
                tp1_close_pct=tp1_close_pct,
                tp2_rr=tp2_rr,
                max_trigger_wait_bars=max_trigger_wait_bars,
                fee_pct=fee_pct,
                ml_threshold=ml_threshold,
                ml_model_type=ml_model_type,
                force_refresh=force_refresh,
                auto_tune=auto_tune,
                uploaded_csv_blobs=blobs,
                job_id=job_id,
            )
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "done"
                JOBS[job_id]["percent"] = 100
                JOBS[job_id]["result"] = res
        except Exception as exc:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "error"
                JOBS[job_id]["error"] = str(exc)

    threading.Thread(target=_worker, daemon=True).start()
    return JSONResponse({"job_id": job_id})


@app.get("/api/progress/{job_id}")
async def get_progress_endpoint(job_id: str) -> JSONResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Unknown job_id")
        return JSONResponse(
            {
                "job_id": job_id,
                "status": job["status"],
                "percent": job["percent"],
                "stage": job["stage"],
                "message_en": job["message_en"],
                "message_fa": job["message_fa"],
                "result": job["result"] if job["status"] == "done" else None,
                "error": job["error"],
            }
        )


def _parse_ts_seconds(val: str) -> int:
    try:
        num = int(float(val))
        return num // 1000 if num > 10**11 else num
    except ValueError:
        return int(pd.Timestamp(val, tz="UTC").timestamp())


@app.get("/api/trade-chart")
async def get_trade_chart(
    symbol: str,
    timeframe: str,
    setup_ts: int | None = None,
    exit_ts: int | None = None,
    entry_ts: int | None = None,
    setup_time: str | None = None,
    exit_time: str | None = None,
    entry_time: str | None = None,
    entry_price: float | None = None,
    bars_before: int = 50,
    bars_after: int = 40,
) -> JSONResponse:
    fetcher = DataFetcher(data_dir=BASE_DIR / "data")
    df: pd.DataFrame | None = None

    with JOBS_LOCK:
        if (symbol, timeframe) in CUSTOM_CHARTS_CACHE:
            df = CUSTOM_CHARTS_CACHE[(symbol, timeframe)].copy()

    if df is None:
        cache_path = fetcher._cache_path(symbol, timeframe)
        if cache_path.exists():
            df = pd.read_csv(cache_path)
        else:
            custom_map = fetcher.load_custom_csvs()
            if (symbol, timeframe) in custom_map:
                df = custom_map[(symbol, timeframe)].copy()

    if df is None or df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"Cached OHLCV data not found for {symbol} ({timeframe}).",
        )

    df = df.copy()
    if pd.api.types.is_numeric_dtype(df["timestamp"]):
        raw_num = df["timestamp"].astype("int64")
        df["ts_sec"] = (raw_num // 1000).astype("int64") if int(raw_num.max()) > 10**11 else raw_num
    else:
        ts_utc = pd.to_datetime(df["timestamp"], utc=True)
        df["ts_sec"] = (
            ts_utc - pd.Timestamp("1970-01-01", tz="UTC")
        ).dt.total_seconds().astype("int64")

    df = (
        df.drop_duplicates(subset=["ts_sec"])
        .sort_values("ts_sec")
        .reset_index(drop=True)
    )
    ts_sec = df["ts_sec"].to_numpy(dtype=np.int64)

    sma7 = tv_sma(df["close"].astype(np.float64), 7)
    sma7_up = sma7 > sma7.shift(1)

    if setup_ts is not None:
        setup_sec = int(setup_ts) // 1000 if int(setup_ts) > 10**11 else int(setup_ts)
    elif setup_time is not None:
        setup_sec = _parse_ts_seconds(setup_time)
    else:
        raise HTTPException(status_code=400, detail="setup_ts or setup_time is required.")

    if exit_ts is not None:
        exit_sec = int(exit_ts) // 1000 if int(exit_ts) > 10**11 else int(exit_ts)
    elif exit_time is not None:
        exit_sec = _parse_ts_seconds(exit_time)
    else:
        exit_sec = setup_sec

    if entry_ts is not None:
        entry_sec = int(entry_ts) // 1000 if int(entry_ts) > 10**11 else int(entry_ts)
    elif entry_time is not None:
        entry_sec = _parse_ts_seconds(entry_time)
    else:
        entry_sec = None

    bar_sec = int(np.median(np.diff(ts_sec))) if len(ts_sec) > 1 else 3600
    setup_idx = int(np.abs(ts_sec - setup_sec).argmin())
    if abs(int(ts_sec[setup_idx]) - setup_sec) > max(60, bar_sec):
        raise HTTPException(
            status_code=404,
            detail=f"setup_ts {setup_sec} is outside cached range for {symbol} ({timeframe}).",
        )

    exit_idx = int(np.abs(ts_sec - exit_sec).argmin())
    if len(df) > setup_idx + 1:
        exit_idx = max(setup_idx + 1, min(len(df) - 1, exit_idx))

    if entry_sec is not None:
        entry_idx = int(np.abs(ts_sec - entry_sec).argmin())
        if len(df) > setup_idx + 1:
            entry_idx = max(setup_idx + 1, min(len(df) - 1, entry_idx))
        snapped_entry_ts = int(ts_sec[entry_idx])
    else:
        snapped_entry_ts = None

    start_idx = max(0, setup_idx - max(0, bars_before))
    end_idx = min(len(df), exit_idx + max(0, bars_after))

    sliced = df.iloc[start_idx:end_idx]
    if entry_price is not None and not sliced.empty:
        win_low = float(sliced["low"].min())
        win_high = float(sliced["high"].max())
        if entry_price < win_low * 0.98 or entry_price > win_high * 1.02:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Sliced window [{win_low:.4f}, {win_high:.4f}] does not contain "
                    f"entry_price {entry_price:.4f} for {symbol} ({timeframe})."
                ),
            )
    candles = []
    sma7_points = []
    for idx, r in sliced.iterrows():
        t_val = int(r["ts_sec"])
        candles.append(
            {
                "time": t_val,
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
            }
        )
        s_val = sma7.iloc[idx]
        if pd.notna(s_val):
            is_up = bool(sma7_up.iloc[idx]) if pd.notna(sma7_up.iloc[idx]) else True
            sma7_points.append(
                {
                    "time": t_val,
                    "value": round(float(s_val), 6),
                    "color": "#34d399" if is_up else "#f87171",
                }
            )

    return JSONResponse(
        {
            "candles": candles,
            "sma7": sma7_points,
            "setup_ts": int(ts_sec[setup_idx]),
            "entry_ts": snapped_entry_ts,
            "exit_ts": int(ts_sec[exit_idx]),
        }
    )


@app.get("/api/combination-trades/{job_id}/{combination_id}")
async def get_combination_trades(
    job_id: str,
    combination_id: int,
    strategy_id: str | None = None,
) -> JSONResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Unknown job_id")
        combo_map: dict[str, list[dict[str, Any]]] = job.get("combo_trades") or {}

    if strategy_id:
        trades = combo_map.get(f"{combination_id}:{strategy_id}", [])
    else:
        trades = []
        prefix = f"{combination_id}:"
        for k, v in combo_map.items():
            if k.startswith(prefix):
                trades.extend(v)
        trades.sort(key=lambda t: t["entry_ts"], reverse=True)

    return JSONResponse({"combination_id": combination_id, "trades": trades})

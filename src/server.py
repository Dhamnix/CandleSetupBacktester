"""
Lightweight FastAPI web server for CandleSetupBacktester.
Serves static/index.html and exposes /api/config and /api/run-backtest.
Uses multithreaded data fetching + multiprocessing backtest/optimization/ML
with 4 completely independent setup strategies.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import numpy as np
import pandas as pd

from src.backtester import (
    BacktestConfig,
    compute_metrics,
    evaluate_fixed_rr_on_trades,
    run_parallel_backtest,
    simulate_equity_curve,
)
from src.data_fetcher import (
    SUPPORTED_TIMEFRAMES,
    TOP_10_COINS,
    DataFetcher,
    parse_ohlcv_csv,
)
from src.ml_pipeline import MLPipelineResult, run_per_strategy_walk_forward_ml
from src.optimizer import compute_final_optimization_summary, optimize_rr
from src.strategy import (
    SETUP_CATEGORIES,
    SETUP_LABELS,
    StrategyConfig,
)


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

MFE_BIN_EDGES = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, float("inf")]
MFE_BIN_LABELS = [
    "0–1R", "1–2R", "2–3R", "3–4R", "4–5R",
    "5–6R", "6–7R", "7–8R", "8–9R", "9–10R", "10R+",
]

app = FastAPI(title="CandleSetupBacktester API", version="2.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _compute_mfe_bins(max_rr_values: np.ndarray) -> dict[str, list]:
    if len(max_rr_values) == 0:
        return {"labels": MFE_BIN_LABELS, "counts": [0] * len(MFE_BIN_LABELS)}
    counts, _ = np.histogram(np.clip(max_rr_values, 0.0, 1e6), bins=MFE_BIN_EDGES)
    return {"labels": MFE_BIN_LABELS, "counts": [int(c) for c in counts]}


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/config")
async def get_config() -> JSONResponse:
    defaults = StrategyConfig()
    return JSONResponse(
        {
            "top_10_coins": TOP_10_COINS,
            "supported_timeframes": SUPPORTED_TIMEFRAMES,
            "defaults": {
                "symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT"],
                "timeframes": ["1h", "4h"],
                "days": 90,
                "main_wick_mult": defaults.main_wick_mult,
                "opp_wick_max": defaults.opp_wick_max,
                "slope_bars": defaults.slope_bars,
                "max_trigger_wait_bars": defaults.max_trigger_wait_bars,
                "fee_pct": 0.05,
                "ml_threshold": 0.55,
                "ml_model_type": "lightgbm",
            },
        }
    )


@app.post("/api/run-backtest")
async def run_backtest_endpoint(
    symbols: Annotated[str, Form()] = '["BTC/USDT","ETH/USDT","SOL/USDT"]',
    timeframes: Annotated[str, Form()] = '["1h","4h"]',
    days: Annotated[int, Form()] = 90,
    main_wick_mult: Annotated[float, Form()] = 2.0,
    opp_wick_max: Annotated[float, Form()] = 2.0,
    slope_bars: Annotated[int, Form()] = 1,
    max_trigger_wait_bars: Annotated[int, Form()] = 3,
    fee_pct: Annotated[float, Form()] = 0.05,
    ml_threshold: Annotated[float, Form()] = 0.55,
    ml_model_type: Annotated[str, Form()] = "lightgbm",
    force_refresh: Annotated[bool, Form()] = False,
    custom_files: list[UploadFile] = File(default=[]),
) -> JSONResponse:
    t_start = time.perf_counter()

    try:
        symbol_list: list[str] = json.loads(symbols)
        tf_list: list[str] = json.loads(timeframes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid symbols/timeframes JSON: {exc}")

    days = max(7, min(365, int(days)))
    ml_threshold = round(max(0.50, min(0.80, float(ml_threshold))), 2)
    fee_rate = max(0.0, float(fee_pct)) / 100.0

    # 1. Multithreaded Data Fetching
    fetcher = DataFetcher(data_dir=BASE_DIR / "data")
    pairs = [(sym, tf) for sym in symbol_list for tf in tf_list]
    raw_charts, warnings = fetcher.fetch_pairs_parallel(
        pairs=pairs,
        days=days,
        force_refresh=force_refresh,
        max_workers=8,
    )

    for up in custom_files:
        if not up.filename:
            continue
        try:
            key, df = parse_ohlcv_csv(up.file, up.filename)
            raw_charts[key] = df
        except Exception as exc:
            warnings.append(f"Skipped CSV {up.filename}: {exc}")

    if not raw_charts:
        raise HTTPException(
            status_code=400,
            detail="No OHLCV data could be loaded. Select at least one symbol & timeframe or upload a valid CSV.",
        )

    # 2. Multiprocessing Signal Generation + Pending-Trigger MFE Backtest
    strat_cfg = StrategyConfig(
        main_wick_mult=float(main_wick_mult),
        opp_wick_max=float(opp_wick_max),
        slope_bars=int(slope_bars),
        max_trigger_wait_bars=int(max_trigger_wait_bars),
    )
    bt_cfg = BacktestConfig(
        max_trigger_wait_bars=int(max_trigger_wait_bars),
        fee_rate=fee_rate,
    )
    active_trades, setups_df = run_parallel_backtest(raw_charts, strat_cfg, bt_cfg)
    if active_trades.empty:
        raise HTTPException(
            status_code=400,
            detail="No active triggered trades were generated for the selected range/parameters.",
        )

    # 3. Multiprocessing R:R Optimization (4 Independent Strategies)
    opt_df, optimal_by_setup = optimize_rr(
        active_trades=active_trades,
        setups_df=setups_df,
        config=bt_cfg,
        min_trades=15,
        parallel=True,
    )
    optimization_summary = compute_final_optimization_summary(optimal_by_setup)
    opt_rr_map = {cat: optimal_by_setup[cat]["rr_target"] for cat in SETUP_CATEGORIES}
    evaluated = evaluate_fixed_rr_on_trades(
        active_trades, target_rr=opt_rr_map, fee_rate=bt_cfg.fee_rate
    )

    # 4. Multiprocessing Independent ML Pipelines (4 Separate Models)
    thresholds = tuple(sorted({0.50, 0.55, 0.60, ml_threshold}))
    ml_by_strategy, ml_warnings = run_per_strategy_walk_forward_ml(
        evaluated_trades=evaluated,
        model_type=ml_model_type,  # type: ignore[arg-type]
        thresholds=thresholds,
        initial_capital=bt_cfg.initial_capital,
        risk_per_trade=bt_cfg.risk_per_trade,
        min_trades=25,
        parallel=True,
    )
    warnings.extend(ml_warnings)

    # Build per-strategy isolated payloads
    strategies_payload: dict[str, dict] = {}
    oos_frames_for_log: list[pd.DataFrame] = []

    for cat in SETUP_CATEGORIES:
        cat_eval = evaluated[evaluated["setup_type"] == cat].copy()
        cat_opt = optimal_by_setup[cat]
        cat_ml: MLPipelineResult | None = ml_by_strategy.get(cat)

        sub_opt = opt_df[opt_df["setup_type"] == cat].sort_values("rr_target")
        rr_curve = {
            "label": SETUP_LABELS[cat],
            "rr": sub_opt["rr_target"].tolist(),
            "win_rate": sub_opt["win_rate_pct"].tolist(),
            "expectancy": sub_opt["expectancy_r"].tolist(),
        }
        mfe_bins = _compute_mfe_bins(
            cat_eval["max_rr"].to_numpy(dtype=np.float64) if not cat_eval.empty else np.array([])
        )

        cat_chart_matrix = []
        if not cat_eval.empty:
            for (sym, tf), sub_c in cat_eval.groupby(["symbol", "timeframe"], sort=True):
                m_c = compute_metrics(sub_c, bt_cfg.initial_capital, bt_cfg.risk_per_trade)
                cat_chart_matrix.append({"symbol": sym, "timeframe": tf, **m_c})

        # Independent Equity Curves for this strategy
        cat_eq_traces = []
        if cat_ml is not None and not cat_ml.oos_trades.empty:
            base_sim = simulate_equity_curve(
                cat_ml.oos_trades, bt_cfg.initial_capital, bt_cfg.risk_per_trade
            )
            cat_eq_traces.append(
                {
                    "name": f"{SETUP_LABELS[cat]} Raw OOS (n={len(base_sim)})",
                    "x": pd.to_datetime(base_sim["exit_time"])
                    .dt.strftime("%Y-%m-%d %H:%M")
                    .tolist(),
                    "y": np.round(base_sim["cum_r"], 2).tolist(),
                }
            )
            filt_df = cat_ml.filtered_trades.get(ml_threshold, pd.DataFrame())
            if not filt_df.empty:
                f_sim = simulate_equity_curve(
                    filt_df, bt_cfg.initial_capital, bt_cfg.risk_per_trade
                )
                cat_eq_traces.append(
                    {
                        "name": f"{SETUP_LABELS[cat]} ML p≥{ml_threshold:.2f} (n={len(f_sim)})",
                        "x": pd.to_datetime(f_sim["exit_time"])
                        .dt.strftime("%Y-%m-%d %H:%M")
                        .tolist(),
                        "y": np.round(f_sim["cum_r"], 2).tolist(),
                    }
                )
            oos_frames_for_log.append(
                cat_ml.oos_trades[
                    ["symbol", "timeframe", "setup_type", "entry_time", "ml_prob", "ml_pred_max_rr"]
                ]
            )
        elif not cat_eval.empty:
            sim = simulate_equity_curve(
                cat_eval, bt_cfg.initial_capital, bt_cfg.risk_per_trade
            )
            cat_eq_traces.append(
                {
                    "name": f"{SETUP_LABELS[cat]} (n={len(sim)})",
                    "x": pd.to_datetime(sim["exit_time"])
                    .dt.strftime("%Y-%m-%d %H:%M")
                    .tolist(),
                    "y": np.round(sim["cum_r"], 2).tolist(),
                }
            )

        ml_payload = None
        ml_boost_pct = None
        if cat_ml is not None:
            if ml_threshold in cat_ml.filtered_metrics:
                ml_boost_pct = round(
                    float(cat_ml.filtered_metrics[ml_threshold]["win_rate_pct"])
                    - float(cat_ml.baseline_metrics["win_rate_pct"]),
                    2,
                )
            ml_comp = [{"strategy": f"{SETUP_LABELS[cat]} Raw (OOS)", **cat_ml.baseline_metrics}]
            for t, m in sorted(cat_ml.filtered_metrics.items()):
                ml_comp.append({"strategy": f"ML Filtered (p >= {t:.2f})", **m})
            top_f = cat_ml.feature_importances.head(12).iloc[::-1]
            ml_payload = {
                "auc": cat_ml.classifier_auc,
                "reg_mae": cat_ml.regressor_mae,
                "ml_boost_pct": ml_boost_pct,
                "ml_threshold": ml_threshold,
                "comparison": ml_comp,
                "feature_importances": {
                    "features": top_f["feature"].tolist(),
                    "scores": [float(v) for v in top_f["importance"].tolist()],
                },
            }

        strategies_payload[cat] = {
            "setup_type": cat,
            "label": SETUP_LABELS[cat],
            "metrics": {
                **cat_opt,
                "ml_boost_pct": ml_boost_pct,
                "ml_threshold": ml_threshold,
            },
            "rr_curve": rr_curve,
            "mfe_bins": mfe_bins,
            "chart_matrix": cat_chart_matrix,
            "equity_traces": cat_eq_traces,
            "ml": ml_payload,
        }

    # Merge each strategy's independent OOS ML predictions onto trade log
    if oos_frames_for_log:
        all_oos = pd.concat(oos_frames_for_log, ignore_index=True)
        trade_df_export = evaluated.merge(
            all_oos,
            on=["symbol", "timeframe", "setup_type", "entry_time"],
            how="left",
        )
    else:
        trade_df_export = evaluated.copy()

    trade_log = []
    for _, r in trade_df_export.sort_values("entry_time", ascending=False).head(1500).iterrows():
        trade_log.append(
            {
                "entry_time": str(r["entry_time"])[:16],
                "symbol": str(r["symbol"]),
                "timeframe": str(r["timeframe"]),
                "setup_type": str(r["setup_type"]),
                "setup_label": SETUP_LABELS.get(str(r["setup_type"]), str(r["setup_type"])),
                "outcome": str(r["outcome"]).upper(),
                "rr_target": round(float(r["rr_target"]), 2),
                "max_rr": round(float(r["max_rr"]), 2),
                "net_r": round(float(r["net_r"]), 2),
                "entry_price": round(float(r["entry_price"]), 6),
                "sl_price": round(float(r["sl_price"]), 6),
                "tp_price": round(float(r["tp_price"]), 6),
                "ml_prob": round(float(r["ml_prob"]), 3)
                if "ml_prob" in r and pd.notna(r["ml_prob"])
                else None,
                "ml_pred_max_rr": round(float(r["ml_pred_max_rr"]), 2)
                if "ml_pred_max_rr" in r and pd.notna(r["ml_pred_max_rr"])
                else None,
            }
        )

    elapsed = round(time.perf_counter() - t_start, 2)
    cpu_cores = os.cpu_count() or 1
    summary_log = (
        f"Completed {len(raw_charts)} charts & 4 strategy pipelines in "
        f"{elapsed:.2f}s using {cpu_cores} CPU cores"
    )
    print(f"[Pipeline] {summary_log}")

    return JSONResponse(
        {
            "strategies": strategies_payload,
            "optimization_summary": optimization_summary,
            "mfe_bin_labels": MFE_BIN_LABELS,
            "trade_log": trade_log,
            "warnings": warnings,
            "execution_stats": {
                "elapsed_seconds": elapsed,
                "charts_count": len(raw_charts),
                "cpu_cores": cpu_cores,
                "summary_log": summary_log,
            },
        }
    )

"""
Lightweight FastAPI web server for CandleSetupBacktester.
Serves static/index.html and exposes /api/config and /api/run-backtest.

Launch with:
    uvicorn server:app --host 127.0.0.1 --port 8000 --reload
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import numpy as np
import pandas as pd

from src.backtester import (
    BacktestConfig,
    backtest_portfolio,
    compute_metrics,
    evaluate_fixed_rr_on_trades,
    simulate_equity_curve,
)
from src.data_fetcher import (
    SUPPORTED_TIMEFRAMES,
    TOP_10_COINS,
    DataFetcher,
    parse_ohlcv_csv,
)
from src.ml_pipeline import MLPipelineResult, run_walk_forward_ml
from src.optimizer import optimize_rr
from src.strategy import (
    SETUP_CATEGORIES,
    SETUP_LABELS,
    DhamnixSetupStrategy,
    StrategyConfig,
)


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="CandleSetupBacktester API", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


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
    try:
        symbol_list: list[str] = json.loads(symbols)
        tf_list: list[str] = json.loads(timeframes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid symbols/timeframes JSON: {exc}")

    days = max(7, min(365, int(days)))
    ml_threshold = round(max(0.50, min(0.80, float(ml_threshold))), 2)
    fee_rate = max(0.0, float(fee_pct)) / 100.0

    fetcher = DataFetcher(data_dir=BASE_DIR / "data")
    raw_charts: dict[tuple[str, str], pd.DataFrame] = {}
    warnings: list[str] = []

    for sym in symbol_list:
        for tf in tf_list:
            try:
                raw_charts[(sym, tf)] = fetcher.fetch_ohlcv(
                    symbol=sym,
                    timeframe=tf,
                    days=days,
                    force_refresh=force_refresh,
                )
            except Exception as exc:
                warnings.append(f"Skipped {sym} ({tf}): {exc}")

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

    strat_cfg = StrategyConfig(
        main_wick_mult=float(main_wick_mult),
        opp_wick_max=float(opp_wick_max),
        slope_bars=int(slope_bars),
        max_trigger_wait_bars=int(max_trigger_wait_bars),
    )
    strategy = DhamnixSetupStrategy(config=strat_cfg)
    enriched_charts = {k: strategy.generate_signals(df) for k, df in raw_charts.items()}

    bt_cfg = BacktestConfig(
        max_trigger_wait_bars=int(max_trigger_wait_bars),
        fee_rate=fee_rate,
    )
    active_trades, setups_df = backtest_portfolio(enriched_charts, bt_cfg)
    if active_trades.empty:
        raise HTTPException(
            status_code=400,
            detail="No active triggered trades were generated for the selected range/parameters.",
        )

    opt_df, optimal_by_setup = optimize_rr(
        active_trades=active_trades,
        setups_df=setups_df,
        config=bt_cfg,
        min_trades=15,
    )
    opt_rr_map = {cat: optimal_by_setup[cat]["rr_target"] for cat in SETUP_CATEGORIES}
    evaluated = evaluate_fixed_rr_on_trades(
        active_trades, target_rr=opt_rr_map, fee_rate=bt_cfg.fee_rate
    )

    ml_res: MLPipelineResult | None = None
    if len(evaluated) >= 30:
        thresholds = tuple(sorted({0.50, 0.55, 0.60, ml_threshold}))
        ml_res = run_walk_forward_ml(
            evaluated,
            model_type=ml_model_type,  # type: ignore[arg-type]
            thresholds=thresholds,
            initial_capital=bt_cfg.initial_capital,
            risk_per_trade=bt_cfg.risk_per_trade,
        )
    else:
        warnings.append(
            f"ML skipped: only {len(evaluated)} active trades (minimum 30 required)."
        )

    overall_m = compute_metrics(
        evaluated,
        initial_capital=bt_cfg.initial_capital,
        risk_per_trade=bt_cfg.risk_per_trade,
    )
    best_cat = max(
        SETUP_CATEGORIES,
        key=lambda c: optimal_by_setup.get(c, {}).get("expectancy_r", -999.0),
    )

    ml_boost_pct = None
    if ml_res is not None and ml_threshold in ml_res.filtered_metrics:
        ml_boost_pct = round(
            float(ml_res.filtered_metrics[ml_threshold]["win_rate_pct"])
            - float(ml_res.baseline_metrics["win_rate_pct"]),
            2,
        )

    setup_matrix = [
        {
            "setup_type": cat,
            "label": SETUP_LABELS[cat],
            **optimal_by_setup[cat],
        }
        for cat in SETUP_CATEGORIES
    ]

    rr_curves = {}
    max_rr_hist = {}
    for cat in SETUP_CATEGORIES:
        sub_opt = opt_df[opt_df["setup_type"] == cat].sort_values("rr_target")
        rr_curves[cat] = {
            "label": SETUP_LABELS[cat],
            "rr": sub_opt["rr_target"].tolist(),
            "win_rate": sub_opt["win_rate_pct"].tolist(),
            "expectancy": sub_opt["expectancy_r"].tolist(),
        }
        vals = evaluated.loc[evaluated["setup_type"] == cat, "max_rr"].to_numpy(
            dtype=np.float64
        )
        max_rr_hist[cat] = np.round(np.clip(vals, 0.0, 12.0), 3).tolist()

    chart_matrix = []
    for (sym, tf), sub in evaluated.groupby(["symbol", "timeframe"], sort=True):
        m = compute_metrics(sub, bt_cfg.initial_capital, bt_cfg.risk_per_trade)
        chart_matrix.append(
            {
                "symbol": sym,
                "timeframe": tf,
                **m,
            }
        )

    equity_traces = []
    if ml_res is not None and not ml_res.oos_trades.empty:
        base_sim = simulate_equity_curve(
            ml_res.oos_trades, bt_cfg.initial_capital, bt_cfg.risk_per_trade
        )
        equity_traces.append(
            {
                "name": f"Raw Strategy OOS (n={len(base_sim)})",
                "x": pd.to_datetime(base_sim["exit_time"])
                .dt.strftime("%Y-%m-%d %H:%M")
                .tolist(),
                "y": np.round(base_sim["cum_r"], 2).tolist(),
            }
        )
        filt_df = ml_res.filtered_trades.get(ml_threshold, pd.DataFrame())
        if not filt_df.empty:
            f_sim = simulate_equity_curve(
                filt_df, bt_cfg.initial_capital, bt_cfg.risk_per_trade
            )
            equity_traces.append(
                {
                    "name": f"ML Filtered p≥{ml_threshold:.2f} (n={len(f_sim)})",
                    "x": pd.to_datetime(f_sim["exit_time"])
                    .dt.strftime("%Y-%m-%d %H:%M")
                    .tolist(),
                    "y": np.round(f_sim["cum_r"], 2).tolist(),
                }
            )
    else:
        sim = simulate_equity_curve(
            evaluated, bt_cfg.initial_capital, bt_cfg.risk_per_trade
        )
        equity_traces.append(
            {
                "name": f"Raw Strategy (n={len(sim)})",
                "x": pd.to_datetime(sim["exit_time"])
                .dt.strftime("%Y-%m-%d %H:%M")
                .tolist(),
                "y": np.round(sim["cum_r"], 2).tolist(),
            }
        )

    ml_comparison = []
    feat_imp = {"features": [], "scores": []}
    if ml_res is not None:
        ml_comparison.append(
            {"strategy": "Raw Strategy (OOS)", **ml_res.baseline_metrics}
        )
        for t, m in sorted(ml_res.filtered_metrics.items()):
            ml_comparison.append({"strategy": f"ML Filtered (p >= {t:.2f})", **m})
        top_f = ml_res.feature_importances.head(12).iloc[::-1]
        feat_imp = {
            "features": top_f["feature"].tolist(),
            "scores": [float(v) for v in top_f["importance"].tolist()],
        }

    trade_source = (
        ml_res.oos_trades
        if (ml_res is not None and not ml_res.oos_trades.empty)
        else evaluated
    )
    trade_log = []
    for _, r in trade_source.sort_values("entry_time", ascending=False).head(1000).iterrows():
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

    return JSONResponse(
        {
            "kpis": {
                "total_trades": overall_m["total_trades"],
                "best_setup_key": best_cat,
                "best_setup_label": SETUP_LABELS[best_cat],
                "win_rate_pct": overall_m["win_rate_pct"],
                "avg_max_rr": overall_m["avg_max_rr"],
                "best_opt_rr": optimal_by_setup[best_cat]["rr_target"],
                "net_r_total": overall_m["net_r_total"],
                "net_return_pct": overall_m["net_return_pct"],
                "ml_boost_pct": ml_boost_pct,
                "ml_threshold": ml_threshold,
                "ml_auc": ml_res.classifier_auc if ml_res else None,
                "ml_reg_mae": ml_res.regressor_mae if ml_res else None,
            },
            "setup_matrix": setup_matrix,
            "rr_curves": rr_curves,
            "max_rr_hist": max_rr_hist,
            "chart_matrix": chart_matrix,
            "equity_traces": equity_traces,
            "ml_comparison": ml_comparison,
            "feature_importances": feat_imp,
            "trade_log": trade_log,
            "warnings": warnings,
        }
    )

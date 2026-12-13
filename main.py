"""
Main entrypoint for CandleSetupBacktester ("Setup + Momentum Filter | Dhamnix").

Default behavior:
    Starts the lightweight FastAPI web server and automatically opens the
    HTML/CSS/JS Web GUI in your default browser (`http://127.0.0.1:8000`).

CLI batch mode:
    python main.py --cli --days 365
"""

from __future__ import annotations

import argparse
from pathlib import Path
import threading
import webbrowser

import pandas as pd
import uvicorn

from src.backtester import (
    BacktestConfig,
    backtest_portfolio,
    compute_metrics,
    evaluate_fixed_rr_on_trades,
)
from src.data_fetcher import DEFAULT_SYMBOLS, DEFAULT_TIMEFRAMES, DataFetcher
from src.ml_pipeline import MLPipelineResult, run_walk_forward_ml
from src.optimizer import optimize_rr
from src.report_generator import generate_html_dashboard
from src.strategy import (
    SETUP_CATEGORIES,
    SETUP_LABELS,
    DhamnixSetupStrategy,
    StrategyConfig,
)


def _format_table(df: pd.DataFrame, title: str) -> str:
    sep = "=" * 106
    lines = [f"\n{sep}", f" {title}", sep]
    lines.append(" (No data available)" if df.empty else df.to_string(index=False))
    lines.append(sep)
    return "\n".join(lines)


def build_setup_summary_table(optimal_by_setup: dict[str, dict]) -> pd.DataFrame:
    rows = []
    for cat in SETUP_CATEGORIES:
        o = optimal_by_setup[cat]
        rows.append(
            {
                "Setup Type": cat,
                "Label": SETUP_LABELS[cat],
                "Setups": o["total_setups"],
                "Fill %": o["trigger_fill_rate_pct"],
                "Active": o["total_trades"],
                "Opt R:R": o["rr_target"],
                "Win %": o["win_rate_pct"],
                "Avg MaxR": o["avg_max_rr"],
                "Med MaxR": o["median_max_rr"],
                "P75 MaxR": o["p75_max_rr"],
                "Expectancy": o["expectancy_r"],
                "PF": o["profit_factor"],
                "Net R": o["net_r_total"],
            }
        )
    return pd.DataFrame(rows)


def build_chart_summary_table(
    evaluated_trades: pd.DataFrame,
    initial_capital: float,
    risk_per_trade: float,
) -> pd.DataFrame:
    if evaluated_trades.empty:
        return pd.DataFrame()
    rows = []
    for (sym, tf), sub in evaluated_trades.groupby(["symbol", "timeframe"], sort=True):
        m = compute_metrics(sub, initial_capital, risk_per_trade)
        rows.append(
            {
                "Symbol": sym,
                "TF": tf,
                "Trades": m["total_trades"],
                "Win %": m["win_rate_pct"],
                "Avg MaxR": m["avg_max_rr"],
                "Expectancy": m["expectancy_r"],
                "PF": m["profit_factor"],
                "Max DD %": m["max_drawdown_pct"],
                "Net R": m["net_r_total"],
            }
        )
    return pd.DataFrame(rows).sort_values(["Symbol", "TF"]).reset_index(drop=True)


def build_ml_comparison_table(ml_res: MLPipelineResult) -> pd.DataFrame:
    b = ml_res.baseline_metrics
    rows = [
        {
            "Strategy": "Raw Strategy (OOS)",
            "Trades": b["total_trades"],
            "Win %": b["win_rate_pct"],
            "Avg MaxR": b["avg_max_rr"],
            "Expectancy (R)": b["expectancy_r"],
            "PF": b["profit_factor"],
            "Max DD %": b["max_drawdown_pct"],
            "Net R": b["net_r_total"],
            "Return %": b["net_return_pct"],
        }
    ]
    for thresh, m in sorted(ml_res.filtered_metrics.items()):
        rows.append(
            {
                "Strategy": f"ML Filtered (p >= {thresh:.2f})",
                "Trades": m["total_trades"],
                "Win %": m["win_rate_pct"],
                "Avg MaxR": m["avg_max_rr"],
                "Expectancy (R)": m["expectancy_r"],
                "PF": m["profit_factor"],
                "Max DD %": m["max_drawdown_pct"],
                "Net R": m["net_r_total"],
                "Return %": m["net_return_pct"],
            }
        )
    return pd.DataFrame(rows)


def run_pipeline(
    symbols: list[str],
    timeframes: list[str],
    days: int = 365,
    model_type: str = "lightgbm",
    thresholds: tuple[float, ...] = (0.50, 0.55, 0.60),
    force_refresh: bool = False,
    output_dir: Path = Path("."),
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/5] Fetching/loading OHLCV data ({days} days)...")
    fetcher = DataFetcher(data_dir=output_dir / "data")
    raw_charts = fetcher.load_all_charts(
        symbols=symbols,
        timeframes=timeframes,
        days=days,
        force_refresh=force_refresh,
    )
    if not raw_charts:
        raise RuntimeError("No OHLCV charts could be loaded.")

    print("[2/5] Running user-editable DhamnixSetupStrategy signal detection...")
    strat_cfg = StrategyConfig()
    strategy = DhamnixSetupStrategy(config=strat_cfg)
    enriched_charts = {
        key: strategy.generate_signals(df) for key, df in raw_charts.items()
    }

    print("[3/5] Running pending-order backtest & computing Max R:R (MFE)...")
    bt_cfg = BacktestConfig(
        max_trigger_wait_bars=strat_cfg.max_trigger_wait_bars,
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )
    active_trades, setups_df = backtest_portfolio(enriched_charts, bt_cfg)
    if active_trades.empty:
        raise RuntimeError("No active triggered trades were generated.")

    print("[4/5] Sweeping R:R (1.0 - 10.0) across all 4 setup categories...")
    opt_df, optimal_by_setup = optimize_rr(
        active_trades=active_trades,
        setups_df=setups_df,
        config=bt_cfg,
        min_trades=20,
    )
    opt_csv = output_dir / "rr_optimization.csv"
    opt_df.to_csv(opt_csv, index=False)

    opt_rr_map = {cat: optimal_by_setup[cat]["rr_target"] for cat in SETUP_CATEGORIES}
    evaluated_trades = evaluate_fixed_rr_on_trades(
        active_trades, target_rr=opt_rr_map, fee_rate=bt_cfg.fee_rate
    )

    print(_format_table(build_setup_summary_table(optimal_by_setup), "1. 4-SETUP COMPARISON MATRIX (OPTIMAL R:R)"))
    print(_format_table(build_chart_summary_table(evaluated_trades, initial_capital, risk_per_trade), "2. PERFORMANCE BY SYMBOL & TIMEFRAME"))

    ml_res: MLPipelineResult | None = None
    if len(evaluated_trades) >= 30:
        print(f"[5/5] Running Dual-Task Walk-Forward ML Pipeline ({model_type})...")
        ml_res = run_walk_forward_ml(
            evaluated_trades,
            model_type=model_type,  # type: ignore[arg-type]
            thresholds=thresholds,
            initial_capital=initial_capital,
            risk_per_trade=risk_per_trade,
        )
        print(_format_table(build_ml_comparison_table(ml_res), f"3. RAW VS ML-FILTERED (AUC={ml_res.classifier_auc}, Reg MAE={ml_res.regressor_mae}R)"))
        print(_format_table(ml_res.feature_importances.head(10), "4. TOP 10 ML FEATURE IMPORTANCES"))

        trades_export = evaluated_trades.merge(
            ml_res.oos_trades[
                ["symbol", "timeframe", "entry_time", "ml_prob", "ml_pred_max_rr"]
            ],
            on=["symbol", "timeframe", "entry_time"],
            how="left",
        )
    else:
        print(f"[5/5] Skipping ML pipeline (only {len(evaluated_trades)} trades).")
        trades_export = evaluated_trades.copy()

    trades_csv = output_dir / "trades_report.csv"
    trades_export.to_csv(trades_csv, index=False)

    dash_path = generate_html_dashboard(
        evaluated_trades=evaluated_trades,
        opt_df=opt_df,
        optimal_by_setup=optimal_by_setup,
        ml_res=ml_res,
        output_path=output_dir / "dashboard.html",
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    print(
        f"\nArtifacts saved:\n"
        f"  - Interactive Dashboard: {dash_path.resolve()}\n"
        f"  - Trade Report CSV:      {trades_csv.resolve()}\n"
        f"  - R:R Optimization CSV:  {opt_csv.resolve()}"
    )


def launch_web_ui(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    """Start the FastAPI web server and automatically open the HTML UI in the browser."""
    url = f"http://{host}:{port}"
    print(f"Starting CandleSetupBacktester Web UI at {url} ...")
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run("src.server:app", host=host, port=port, reload=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CandleSetupBacktester — Web UI Launcher & CLI Pipeline"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run headless CLI backtest pipeline instead of launching the HTML Web UI",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Web UI host")
    parser.add_argument("--port", type=int, default=8000, help="Web UI port")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the browser when starting the Web UI",
    )
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS)
    parser.add_argument("--timeframes", nargs="+", default=DEFAULT_TIMEFRAMES)
    parser.add_argument("--days", type=int, default=365, help="Historical days (7-365)")
    parser.add_argument(
        "--model",
        choices=["lightgbm", "random_forest"],
        default="lightgbm",
    )
    parser.add_argument(
        "--thresholds",
        nargs="+",
        type=float,
        default=[0.50, 0.55, 0.60],
    )
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.cli:
        run_pipeline(
            symbols=args.symbols,
            timeframes=args.timeframes,
            days=args.days,
            model_type=args.model,
            thresholds=tuple(args.thresholds),
            force_refresh=args.refresh,
            output_dir=args.output_dir,
        )
    else:
        launch_web_ui(
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
        )

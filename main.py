"""
Main orchestration script for the "Setup + Momentum Filter | Dhamnix"
research, backtesting, R:R optimization, and ML filtering pipeline.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from backtester import (
    BacktestConfig,
    backtest_portfolio,
    compute_metrics,
    simulate_equity_curve,
)
from data_loader import DEFAULT_SYMBOLS, DEFAULT_TIMEFRAMES, MarketDataLoader
from indicators import (
    SETUP_CATEGORIES,
    SETUP_LABELS,
    StrategyParams,
    compute_indicators_and_signals,
)
from ml_model import MLPipelineResult, run_walk_forward_ml
from optimizer import optimize_rr_and_sl


def _format_table(df: pd.DataFrame, title: str) -> str:
    sep = "=" * 96
    lines = [f"\n{sep}", f" {title}", sep]
    if df.empty:
        lines.append(" (No data available)")
    else:
        lines.append(df.to_string(index=False))
    lines.append(sep)
    return "\n".join(lines)


def build_setup_summary_table(
    trades_df: pd.DataFrame,
    optimal_by_setup: dict[str, dict],
    initial_capital: float,
    risk_per_trade: float,
) -> pd.DataFrame:
    rows = []
    for cat in SETUP_CATEGORIES:
        sub = trades_df[trades_df["setup_type"] == cat] if not trades_df.empty else pd.DataFrame()
        m = compute_metrics(sub, initial_capital=initial_capital, risk_per_trade=risk_per_trade)
        opt = optimal_by_setup.get(cat, {})
        rows.append(
            {
                "Setup Type": cat,
                "Label": SETUP_LABELS[cat],
                "Opt R:R": opt.get("rr_ratio", 2.0),
                "Opt SL Buf": opt.get("sl_param", 0.25),
                "Trades": m["total_trades"],
                "Win %": m["win_rate_pct"],
                "Avg Win R": m["avg_win_r"],
                "Expectancy (R)": m["expectancy_r"],
                "Profit Factor": m["profit_factor"],
                "Max DD %": m["max_drawdown_pct"],
                "Net Profit ($)": m["net_profit"],
            }
        )
    return pd.DataFrame(rows)


def build_chart_summary_table(
    trades_df: pd.DataFrame,
    initial_capital: float,
    risk_per_trade: float,
) -> pd.DataFrame:
    if trades_df.empty:
        return pd.DataFrame()
    rows = []
    for (symbol, timeframe), sub in trades_df.groupby(["symbol", "timeframe"], sort=True):
        m = compute_metrics(sub, initial_capital=initial_capital, risk_per_trade=risk_per_trade)
        rows.append(
            {
                "Symbol": symbol,
                "Timeframe": timeframe,
                "Trades": m["total_trades"],
                "Win %": m["win_rate_pct"],
                "Expectancy (R)": m["expectancy_r"],
                "Profit Factor": m["profit_factor"],
                "Max DD %": m["max_drawdown_pct"],
                "Net Profit ($)": m["net_profit"],
                "Return %": m["net_return_pct"],
            }
        )
    return pd.DataFrame(rows).sort_values(["Symbol", "Timeframe"]).reset_index(drop=True)


def build_ml_comparison_table(ml_res: MLPipelineResult) -> pd.DataFrame:
    rows = []
    b = ml_res.baseline_metrics
    rows.append(
        {
            "Strategy": "Baseline (OOS Window)",
            "Trades": b["total_trades"],
            "Win %": b["win_rate_pct"],
            "Avg Win R": b["avg_win_r"],
            "Expectancy (R)": b["expectancy_r"],
            "Profit Factor": b["profit_factor"],
            "Max DD %": b["max_drawdown_pct"],
            "Net Profit ($)": b["net_profit"],
            "Return %": b["net_return_pct"],
        }
    )
    for thresh, m in sorted(ml_res.filtered_metrics.items()):
        rows.append(
            {
                "Strategy": f"ML Filtered (p >= {thresh:.2f})",
                "Trades": m["total_trades"],
                "Win %": m["win_rate_pct"],
                "Avg Win R": m["avg_win_r"],
                "Expectancy (R)": m["expectancy_r"],
                "Profit Factor": m["profit_factor"],
                "Max DD %": m["max_drawdown_pct"],
                "Net Profit ($)": m["net_profit"],
                "Return %": m["net_return_pct"],
            }
        )
    return pd.DataFrame(rows)


def plot_equity_curves(
    trades_df: pd.DataFrame,
    ml_res: MLPipelineResult | None,
    output_path: Path,
    initial_capital: float,
    risk_per_trade: float,
) -> None:
    """Save equity curve comparison plots (Baseline vs ML-Filtered & by Setup Category)."""
    sns.set_theme(style="darkgrid")
    fig, axes = plt.subplots(2, 1, figsize=(13, 10), dpi=140)

    # Panel 1: Baseline vs ML-Filtered (Out-of-Sample Window)
    ax1 = axes[0]
    if ml_res is not None and not ml_res.oos_trades.empty:
        base_sim = simulate_equity_curve(
            ml_res.oos_trades, initial_capital=initial_capital, risk_per_trade=risk_per_trade
        )
        ax1.plot(
            pd.to_datetime(base_sim["exit_time"]),
            base_sim["equity"],
            label=f"Baseline OOS (n={len(base_sim)}, Net=${ml_res.baseline_metrics['net_profit']:,.0f})",
            linewidth=2.0,
            color="#4C72B0",
        )
        palette = ["#55A868", "#DD8452", "#C44E52"]
        for idx, (thresh, f_df) in enumerate(sorted(ml_res.filtered_trades.items())):
            if f_df.empty:
                continue
            f_sim = simulate_equity_curve(
                f_df, initial_capital=initial_capital, risk_per_trade=risk_per_trade
            )
            m = ml_res.filtered_metrics[thresh]
            ax1.plot(
                pd.to_datetime(f_sim["exit_time"]),
                f_sim["equity"],
                label=f"ML p>={thresh:.2f} (n={len(f_sim)}, Net=${m['net_profit']:,.0f})",
                linewidth=2.0,
                color=palette[idx % len(palette)],
            )
        ax1.set_title(
            f"Out-of-Sample Walk-Forward Equity Curve: Baseline vs ML-Filtered ({ml_res.model_type})",
            fontsize=12,
            fontweight="bold",
        )
    elif not trades_df.empty:
        sim = simulate_equity_curve(
            trades_df, initial_capital=initial_capital, risk_per_trade=risk_per_trade
        )
        ax1.plot(pd.to_datetime(sim["exit_time"]), sim["equity"], label="Baseline", linewidth=2.0)
        ax1.set_title("Portfolio Equity Curve (Baseline)", fontsize=12, fontweight="bold")

    ax1.axhline(initial_capital, color="gray", linestyle="--", linewidth=1.0, alpha=0.7)
    ax1.set_ylabel("Equity ($)")
    ax1.legend(loc="best")

    # Panel 2: Equity Curve per Setup Category
    ax2 = axes[1]
    cat_colors = {
        "long_green": "#2CA02C",
        "long_yellow": "#BCBD22",
        "short_red": "#D62728",
        "short_yellow": "#FF7F0E",
    }
    for cat in SETUP_CATEGORIES:
        sub = trades_df[trades_df["setup_type"] == cat] if not trades_df.empty else pd.DataFrame()
        if sub.empty:
            continue
        sub_sim = simulate_equity_curve(
            sub, initial_capital=initial_capital, risk_per_trade=risk_per_trade
        )
        ax2.plot(
            pd.to_datetime(sub_sim["exit_time"]),
            sub_sim["equity"],
            label=f"{SETUP_LABELS[cat]} ({cat}, n={len(sub_sim)})",
            linewidth=1.8,
            color=cat_colors[cat],
        )

    ax2.axhline(initial_capital, color="gray", linestyle="--", linewidth=1.0, alpha=0.7)
    ax2.set_title(
        "Equity Curves by Setup Category (Optimal R:R & SL per Category)",
        fontsize=12,
        fontweight="bold",
    )
    ax2.set_xlabel("Date (UTC)")
    ax2.set_ylabel("Equity ($)")
    ax2.legend(loc="best")

    plt.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def run_pipeline(
    symbols: list[str],
    timeframes: list[str],
    exchange: str = "binance",
    limit_candles: int = 2500,
    sl_mode: str = "candle_wick",
    model_type: str = "lightgbm",
    thresholds: tuple[float, ...] = (0.50, 0.55, 0.60),
    force_refresh: bool = False,
    output_dir: Path = Path("."),
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    params = StrategyParams()

    print(f"[1/5] Loading historical OHLCV data from {exchange}...")
    loader = MarketDataLoader(exchange_id=exchange)
    raw_charts = loader.load_all_charts(
        symbols=symbols,
        timeframes=timeframes,
        limit_candles=limit_candles,
        force_refresh=force_refresh,
    )
    if not raw_charts:
        raise RuntimeError("No charts could be loaded. Check network or symbol names.")

    print("[2/5] Computing TradingView-parity indicators & Pine Script v6 signals...")
    enriched_charts = {
        key: compute_indicators_and_signals(df, params=params)
        for key, df in raw_charts.items()
    }

    base_cfg = BacktestConfig(
        sl_mode=sl_mode,  # type: ignore[arg-type]
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    print("[3/5] Running R:R & SL Buffer Optimization across all 4 setup categories...")
    opt_df, optimal_by_setup = optimize_rr_and_sl(
        enriched_charts,
        base_config=base_cfg,
        min_trades=20,
    )
    opt_csv_path = output_dir / "rr_optimization.csv"
    opt_df.to_csv(opt_csv_path, index=False)

    # Build optimal portfolio config using per-setup-type optimal R:R and SL
    opt_rr_map = {cat: optimal_by_setup[cat]["rr_ratio"] for cat in SETUP_CATEGORIES}
    opt_sl_map = {cat: optimal_by_setup[cat]["sl_param"] for cat in SETUP_CATEGORIES}
    optimal_cfg = BacktestConfig(
        sl_mode=sl_mode,  # type: ignore[arg-type]
        rr_ratio=opt_rr_map,
        sl_buffer_by_setup=opt_sl_map,
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    print("[4/5] Running portfolio backtest with optimal per-category parameters...")
    trades_df = backtest_portfolio(enriched_charts, optimal_cfg)

    setup_table = build_setup_summary_table(
        trades_df, optimal_by_setup, initial_capital, risk_per_trade
    )
    chart_table = build_chart_summary_table(trades_df, initial_capital, risk_per_trade)

    print(_format_table(setup_table, "1. PERFORMANCE BY SETUP CATEGORY (OPTIMAL R:R)"))
    print(_format_table(chart_table, "2. PERFORMANCE BY SYMBOL & TIMEFRAME"))

    ml_res: MLPipelineResult | None = None
    if len(trades_df) >= 30:
        print(f"[5/5] Running Walk-Forward ML Pipeline ({model_type})...")
        ml_res = run_walk_forward_ml(
            trades_df,
            model_type=model_type,  # type: ignore[arg-type]
            thresholds=thresholds,
            initial_capital=initial_capital,
            risk_per_trade=risk_per_trade,
        )
        ml_table = build_ml_comparison_table(ml_res)
        print(_format_table(ml_table, "3. BASELINE VS ML-FILTERED (WALK-FORWARD OOS)"))
        print(
            _format_table(
                ml_res.feature_importances.head(10),
                "4. TOP 10 ML FEATURE IMPORTANCES",
            )
        )

        # Merge OOS ML probabilities into trades_df for export
        trades_export = trades_df.merge(
            ml_res.oos_trades[["symbol", "timeframe", "entry_time", "ml_prob"]],
            on=["symbol", "timeframe", "entry_time"],
            how="left",
        )
    else:
        print(
            f"[5/5] Skipping ML pipeline (only {len(trades_df)} trades; need >= 30)."
        )
        trades_export = trades_df.copy()

    trades_csv_path = output_dir / "trades_report.csv"
    trades_export.to_csv(trades_csv_path, index=False)

    equity_png_path = output_dir / "equity_curves.png"
    plot_equity_curves(
        trades_df=trades_df,
        ml_res=ml_res,
        output_path=equity_png_path,
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    print(
        f"\nArtifacts saved:\n"
        f"  - Trade log:        {trades_csv_path.resolve()}\n"
        f"  - R:R optimization: {opt_csv_path.resolve()}\n"
        f"  - Equity curves:    {equity_png_path.resolve()}"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Setup + Momentum Filter | Dhamnix — Backtester, Optimizer & ML Pipeline"
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=DEFAULT_SYMBOLS,
        help="Trading pairs to fetch (e.g. BTC/USDT ETH/USDT)",
    )
    parser.add_argument(
        "--timeframes",
        nargs="+",
        default=DEFAULT_TIMEFRAMES,
        help="Timeframes to fetch (e.g. 15m 1h 4h)",
    )
    parser.add_argument("--exchange", default="binance", help="ccxt exchange id")
    parser.add_argument(
        "--candles", type=int, default=2500, help="Candles per chart to load"
    )
    parser.add_argument(
        "--sl-mode",
        choices=["candle_wick", "atr"],
        default="candle_wick",
        help="Stop-loss calculation mode",
    )
    parser.add_argument(
        "--model",
        choices=["lightgbm", "random_forest"],
        default="lightgbm",
        help="ML classifier for signal filtering",
    )
    parser.add_argument(
        "--thresholds",
        nargs="+",
        type=float,
        default=[0.50, 0.55, 0.60],
        help="ML probability thresholds to evaluate",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-download from exchange instead of using local cache",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory for CSV reports and equity curve plot",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(
        symbols=args.symbols,
        timeframes=args.timeframes,
        exchange=args.exchange,
        limit_candles=args.candles,
        sl_mode=args.sl_mode,
        model_type=args.model,
        thresholds=tuple(args.thresholds),
        force_refresh=args.refresh,
        output_dir=args.output_dir,
    )

"""
Interactive Web GUI (Streamlit + Plotly) for CandleSetupBacktester
("Setup + Momentum Filter | Dhamnix").

Launch with:
    streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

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


SETUP_COLORS = {
    "long_green": "#22c55e",
    "long_yellow": "#eab308",
    "short_red": "#ef4444",
    "short_yellow": "#f97316",
}

DURATION_PRESETS = {
    "1 Week": 7,
    "1 Month": 30,
    "3 Months": 90,
    "6 Months": 180,
    "1 Year": 365,
}


def _configure_page() -> None:
    st.set_page_config(
        page_title="CandleSetupBacktester | Dhamnix",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        .stApp { background-color: #0b0f19; color: #e2e8f0; }
        div[data-testid="stMetric"] {
            background-color: #131a2a;
            border: 1px solid #1e293b;
            border-radius: 10px;
            padding: 12px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_sidebar() -> dict:
    with st.sidebar:
        st.title("⚙️ Strategy & Backtest Controls")

        # --- Coin / Asset Selector ---
        st.subheader("1. Coins / Assets")
        select_all = st.toggle("Select All Top 10 Coins", value=False)
        default_coins = TOP_10_COINS if select_all else ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
        selected_coins = st.multiselect(
            "Top 10 Crypto Coins (excl. stablecoins)",
            options=TOP_10_COINS,
            default=default_coins,
        )
        custom_sym_raw = st.text_input(
            "Custom Symbols (comma-separated)",
            placeholder="e.g. SUI/USDT, PEPE/USDT",
        )
        custom_symbols = [
            s.strip().upper() for s in custom_sym_raw.split(",") if s.strip()
        ]
        all_symbols = list(dict.fromkeys([*selected_coins, *custom_symbols]))

        uploaded_csvs = st.file_uploader(
            "Upload Custom OHLCV CSV(s)",
            type=["csv"],
            accept_multiple_files=True,
            help="Filename format: SYMBOL_QUOTE_TF.csv (e.g. SUI_USDT_1h.csv) with timestamp, open, high, low, close, volume.",
        )

        # --- Timeframe Selector ---
        st.subheader("2. Timeframes")
        selected_tfs = st.multiselect(
            "Select Timeframe(s)",
            options=SUPPORTED_TIMEFRAMES,
            default=["1h", "4h"],
        )

        # --- Backtest Duration (Bounded 7 to 365 days) ---
        st.subheader("3. Backtest Duration")
        preset_choice = st.radio(
            "Quick Presets",
            options=list(DURATION_PRESETS.keys()),
            index=2,
            horizontal=True,
        )
        days = st.slider(
            "Duration (Days: 7 to 365)",
            min_value=7,
            max_value=365,
            value=DURATION_PRESETS[preset_choice],
            step=1,
        )

        # --- Strategy & Execution Tuning ---
        defaults = StrategyConfig()
        with st.expander("4. Strategy & Execution Tuning", expanded=False):
            main_wick_mult = st.number_input(
                "main_wick_mult",
                min_value=1.0,
                max_value=5.0,
                value=float(defaults.main_wick_mult),
                step=0.1,
            )
            opp_wick_max = st.number_input(
                "opp_wick_max",
                min_value=0.5,
                max_value=5.0,
                value=float(defaults.opp_wick_max),
                step=0.1,
            )
            slope_bars = st.number_input(
                "slope_bars",
                min_value=1,
                max_value=10,
                value=int(defaults.slope_bars),
                step=1,
            )
            max_trigger_wait_bars = st.number_input(
                "max_trigger_wait_bars",
                min_value=1,
                max_value=10,
                value=int(defaults.max_trigger_wait_bars),
                step=1,
            )
            fee_pct = st.slider(
                "Taker Fee per Side (%)",
                min_value=0.00,
                max_value=0.20,
                value=0.05,
                step=0.01,
            )
            ml_threshold = st.slider(
                "ML Confidence Threshold",
                min_value=0.50,
                max_value=0.80,
                value=0.55,
                step=0.01,
            )
            ml_model_type = st.selectbox(
                "ML Model",
                options=["lightgbm", "random_forest"],
                index=0,
            )
            force_refresh = st.checkbox("Force Re-Download Data", value=False)

        run_clicked = st.button(
            "🚀 Run Backtest & Train ML",
            type="primary",
            use_container_width=True,
        )

    return {
        "symbols": all_symbols,
        "uploaded_csvs": uploaded_csvs,
        "timeframes": selected_tfs,
        "days": days,
        "main_wick_mult": main_wick_mult,
        "opp_wick_max": opp_wick_max,
        "slope_bars": slope_bars,
        "max_trigger_wait_bars": max_trigger_wait_bars,
        "fee_rate": fee_pct / 100.0,
        "ml_threshold": ml_threshold,
        "ml_model_type": ml_model_type,
        "force_refresh": force_refresh,
        "run_clicked": run_clicked,
    }


def _execute_pipeline(cfg: dict) -> dict:
    progress = st.progress(0, text="Initializing data fetcher...")
    fetcher = DataFetcher(data_dir="data")

    raw_charts: dict[tuple[str, str], pd.DataFrame] = {}
    pairs = [(sym, tf) for sym in cfg["symbols"] for tf in cfg["timeframes"]]
    total_pairs = max(1, len(pairs))

    for idx, (sym, tf) in enumerate(pairs):
        pct = int(5 + (40 * (idx + 1) / total_pairs))
        progress.progress(pct, text=f"Loading {sym} ({tf}) [{idx + 1}/{len(pairs)}]...")
        try:
            raw_charts[(sym, tf)] = fetcher.fetch_ohlcv(
                symbol=sym,
                timeframe=tf,
                days=cfg["days"],
                force_refresh=cfg["force_refresh"],
            )
        except Exception as exc:
            st.warning(f"Skipped {sym} ({tf}): {exc}")

    for up_file in cfg["uploaded_csvs"] or []:
        try:
            key, df = parse_ohlcv_csv(up_file, up_file.name)
            raw_charts[key] = df
        except Exception as exc:
            st.warning(f"Skipped uploaded CSV {up_file.name}: {exc}")

    if not raw_charts:
        raise RuntimeError("No chart data loaded. Select at least one symbol & timeframe or upload a CSV.")

    progress.progress(55, text="Detecting Pine Script v6 setups & indicators...")
    strat_cfg = StrategyConfig(
        main_wick_mult=cfg["main_wick_mult"],
        opp_wick_max=cfg["opp_wick_max"],
        slope_bars=cfg["slope_bars"],
        max_trigger_wait_bars=cfg["max_trigger_wait_bars"],
    )
    strategy = DhamnixSetupStrategy(config=strat_cfg)
    enriched_charts = {k: strategy.generate_signals(df) for k, df in raw_charts.items()}

    progress.progress(70, text="Running pending-trigger backtest & Max R:R (MFE)...")
    bt_cfg = BacktestConfig(
        max_trigger_wait_bars=cfg["max_trigger_wait_bars"],
        fee_rate=cfg["fee_rate"],
    )
    active_trades, setups_df = backtest_portfolio(enriched_charts, bt_cfg)
    if active_trades.empty:
        raise RuntimeError("No active triggered trades were generated for the selected range/parameters.")

    progress.progress(82, text="Sweeping R:R (1.0 - 10.0) across all 4 setup categories...")
    opt_df, optimal_by_setup = optimize_rr(
        active_trades=active_trades,
        setups_df=setups_df,
        config=bt_cfg,
        min_trades=15,
    )
    opt_rr_map = {cat: optimal_by_setup[cat]["rr_target"] for cat in SETUP_CATEGORIES}
    evaluated_trades = evaluate_fixed_rr_on_trades(
        active_trades, target_rr=opt_rr_map, fee_rate=bt_cfg.fee_rate
    )

    progress.progress(92, text=f"Training Walk-Forward ML ({cfg['ml_model_type']})...")
    ml_res: MLPipelineResult | None = None
    if len(evaluated_trades) >= 30:
        thresholds = tuple(sorted({0.50, 0.55, 0.60, round(cfg["ml_threshold"], 2)}))
        ml_res = run_walk_forward_ml(
            evaluated_trades,
            model_type=cfg["ml_model_type"],
            thresholds=thresholds,
            initial_capital=bt_cfg.initial_capital,
            risk_per_trade=bt_cfg.risk_per_trade,
        )

    progress.progress(100, text="Complete!")
    return {
        "evaluated_trades": evaluated_trades,
        "opt_df": opt_df,
        "optimal_by_setup": optimal_by_setup,
        "ml_res": ml_res,
        "ml_threshold": round(cfg["ml_threshold"], 2),
        "bt_cfg": bt_cfg,
    }


def _render_results(res: dict) -> None:
    evaluated: pd.DataFrame = res["evaluated_trades"]
    opt_df: pd.DataFrame = res["opt_df"]
    opt_map: dict[str, dict] = res["optimal_by_setup"]
    ml_res: MLPipelineResult | None = res["ml_res"]
    ml_thresh: float = res["ml_threshold"]
    bt_cfg: BacktestConfig = res["bt_cfg"]

    overall_m = compute_metrics(
        evaluated,
        initial_capital=bt_cfg.initial_capital,
        risk_per_trade=bt_cfg.risk_per_trade,
    )
    best_cat = max(
        SETUP_CATEGORIES,
        key=lambda c: opt_map.get(c, {}).get("expectancy_r", -999.0),
    )

    ml_boost_str = "N/A"
    if ml_res is not None and ml_thresh in ml_res.filtered_metrics:
        base_wr = ml_res.baseline_metrics["win_rate_pct"]
        filt_wr = ml_res.filtered_metrics[ml_thresh]["win_rate_pct"]
        ml_boost_str = f"{filt_wr - base_wr:+.2f}% (p≥{ml_thresh:.2f})"

    # --- Top KPI Metric Cards ---
    k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
    k1.metric("Triggered Trades", f"{overall_m['total_trades']}")
    k2.metric("Best Setup", SETUP_LABELS[best_cat])
    k3.metric("Overall Win Rate", f"{overall_m['win_rate_pct']}%")
    k4.metric("Avg Max R:R (MFE)", f"{overall_m['avg_max_rr']}R")
    k5.metric("Best Opt R:R", f"{opt_map[best_cat]['rr_target']}R")
    k6.metric("Net Profit (R)", f"{overall_m['net_r_total']:+.2f}R")
    k7.metric("ML Win Rate Boost", ml_boost_str)

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "4-Setup Comparison",
            "Max R:R & Expectancy Curve",
            "Coin & Timeframe + ML",
            "Trade Explorer & Export",
        ]
    )

    # --- Tab 1: 4-Setup Comparison ---
    with tab1:
        setup_rows = []
        for cat in SETUP_CATEGORIES:
            o = opt_map[cat]
            setup_rows.append(
                {
                    "Setup Key": cat,
                    "Setup Category": SETUP_LABELS[cat],
                    "Total Setups": o["total_setups"],
                    "Fill Rate (%)": o["trigger_fill_rate_pct"],
                    "Active Trades": o["total_trades"],
                    "Optimal R:R": o["rr_target"],
                    "Win Rate (%)": o["win_rate_pct"],
                    "Avg Max R:R": o["avg_max_rr"],
                    "Median Max R:R": o["median_max_rr"],
                    "75th Pct Max R:R": o["p75_max_rr"],
                    "Expectancy (R)": o["expectancy_r"],
                    "Profit Factor": o["profit_factor"],
                    "Net R": o["net_r_total"],
                }
            )
        setup_df = pd.DataFrame(setup_rows)
        st.dataframe(setup_df, use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            fig_mfe = px.bar(
                setup_df,
                x="Setup Category",
                y=["Avg Max R:R", "Median Max R:R", "Optimal R:R"],
                barmode="group",
                template="plotly_dark",
                title="Max R:R (MFE) vs. Optimal Target R:R",
            )
            st.plotly_chart(fig_mfe, use_container_width=True)
        with c2:
            fig_exp = px.bar(
                setup_df,
                x="Setup Category",
                y="Expectancy (R)",
                color="Setup Key",
                color_discrete_map=SETUP_COLORS,
                template="plotly_dark",
                title="Mathematical Expectancy per Trade (R)",
            )
            st.plotly_chart(fig_exp, use_container_width=True)

    # --- Tab 2: Max R:R Distribution & Expectancy Curve ---
    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            hist_df = evaluated.copy()
            hist_df["max_rr_clipped"] = np.clip(hist_df["max_rr"], 0.0, 12.0)
            hist_df["Setup"] = hist_df["setup_type"].map(SETUP_LABELS)
            fig_hist = px.histogram(
                hist_df,
                x="max_rr_clipped",
                color="setup_type",
                color_discrete_map=SETUP_COLORS,
                nbins=24,
                barmode="overlay",
                opacity=0.65,
                template="plotly_dark",
                title="Max R:R (MFE) Distribution Before Stop-Loss (Clipped at 12R)",
                labels={"max_rr_clipped": "Max R:R Reached"},
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        with c2:
            fig_rr = px.line(
                opt_df,
                x="rr_target",
                y="win_rate_pct",
                color="setup_type",
                color_discrete_map=SETUP_COLORS,
                template="plotly_dark",
                title="Win Rate (%) vs. Target R:R (1.0 – 10.0)",
                labels={"rr_target": "Target R:R", "win_rate_pct": "Win Rate (%)"},
            )
            st.plotly_chart(fig_rr, use_container_width=True)

        fig_exp_curve = px.line(
            opt_df,
            x="rr_target",
            y="expectancy_r",
            color="setup_type",
            color_discrete_map=SETUP_COLORS,
            template="plotly_dark",
            title="Mathematical Expectancy (R) vs. Target R:R",
            labels={"rr_target": "Target R:R", "expectancy_r": "Expectancy (R)"},
        )
        fig_exp_curve.add_hline(y=0.0, line_dash="dash", line_color="gray")
        st.plotly_chart(fig_exp_curve, use_container_width=True)

    # --- Tab 3: Coin & Timeframe Breakdown + ML ---
    with tab3:
        chart_rows = []
        for (sym, tf), sub in evaluated.groupby(["symbol", "timeframe"], sort=True):
            m = compute_metrics(sub, bt_cfg.initial_capital, bt_cfg.risk_per_trade)
            chart_rows.append(
                {
                    "Symbol": sym,
                    "Timeframe": tf,
                    "Trades": m["total_trades"],
                    "Win Rate (%)": m["win_rate_pct"],
                    "Avg Max R:R": m["avg_max_rr"],
                    "Expectancy (R)": m["expectancy_r"],
                    "Net R": m["net_r_total"],
                }
            )
        chart_df = pd.DataFrame(chart_rows)

        c1, c2 = st.columns(2)
        with c1:
            piv = chart_df.pivot(index="Symbol", columns="Timeframe", values="Net R").fillna(0.0)
            fig_hm = px.imshow(
                piv,
                text_auto=".1f",
                color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0.0,
                template="plotly_dark",
                title="Net R Heatmap (Symbol × Timeframe)",
            )
            st.plotly_chart(fig_hm, use_container_width=True)

        with c2:
            fig_eq = go.Figure()
            if ml_res is not None and not ml_res.oos_trades.empty:
                base_sim = simulate_equity_curve(
                    ml_res.oos_trades, bt_cfg.initial_capital, bt_cfg.risk_per_trade
                )
                fig_eq.add_trace(
                    go.Scatter(
                        x=base_sim["exit_time"],
                        y=base_sim["cum_r"],
                        mode="lines",
                        name=f"Raw OOS (n={len(base_sim)})",
                    )
                )
                filt_df = ml_res.filtered_trades.get(ml_thresh, pd.DataFrame())
                if not filt_df.empty:
                    f_sim = simulate_equity_curve(
                        filt_df, bt_cfg.initial_capital, bt_cfg.risk_per_trade
                    )
                    fig_eq.add_trace(
                        go.Scatter(
                            x=f_sim["exit_time"],
                            y=f_sim["cum_r"],
                            mode="lines",
                            name=f"ML Filtered p≥{ml_thresh:.2f} (n={len(f_sim)})",
                        )
                    )
            else:
                sim = simulate_equity_curve(
                    evaluated, bt_cfg.initial_capital, bt_cfg.risk_per_trade
                )
                fig_eq.add_trace(
                    go.Scatter(
                        x=sim["exit_time"],
                        y=sim["cum_r"],
                        mode="lines",
                        name="Raw Strategy",
                    )
                )
            fig_eq.update_layout(
                template="plotly_dark",
                title="Cumulative R Equity Curve (Raw vs. ML-Filtered OOS)",
                xaxis_title="Exit Time (UTC)",
                yaxis_title="Cumulative R",
            )
            st.plotly_chart(fig_eq, use_container_width=True)

        if ml_res is not None:
            st.subheader(
                f"Walk-Forward ML Performance ({ml_res.model_type} | AUC={ml_res.classifier_auc}, Reg MAE={ml_res.regressor_mae}R)"
            )
            ml_rows = [
                {
                    "Strategy": "Raw Strategy (OOS)",
                    **ml_res.baseline_metrics,
                }
            ]
            for t, m in sorted(ml_res.filtered_metrics.items()):
                ml_rows.append({"Strategy": f"ML Filtered (p >= {t:.2f})", **m})
            st.dataframe(pd.DataFrame(ml_rows), use_container_width=True, hide_index=True)

            top_f = ml_res.feature_importances.head(12).iloc[::-1]
            fig_fi = px.bar(
                top_f,
                x="importance",
                y="feature",
                orientation="h",
                template="plotly_dark",
                title="Top ML Feature Importances",
            )
            st.plotly_chart(fig_fi, use_container_width=True)

    # --- Tab 4: Trade Explorer & CSV Export ---
    with tab4:
        display_df = (
            ml_res.oos_trades
            if (ml_res is not None and not ml_res.oos_trades.empty)
            else evaluated
        ).copy()

        f1, f2, f3, f4 = st.columns(4)
        sym_filter = f1.multiselect(
            "Filter Symbol", options=sorted(display_df["symbol"].unique())
        )
        tf_filter = f2.multiselect(
            "Filter Timeframe", options=sorted(display_df["timeframe"].unique())
        )
        setup_filter = f3.multiselect(
            "Filter Setup", options=sorted(display_df["setup_type"].unique())
        )
        outcome_filter = f4.multiselect("Filter Outcome", options=["win", "loss"])

        if sym_filter:
            display_df = display_df[display_df["symbol"].isin(sym_filter)]
        if tf_filter:
            display_df = display_df[display_df["timeframe"].isin(tf_filter)]
        if setup_filter:
            display_df = display_df[display_df["setup_type"].isin(setup_filter)]
        if outcome_filter:
            display_df = display_df[display_df["outcome"].isin(outcome_filter)]

        cols_to_show = [
            "entry_time",
            "symbol",
            "timeframe",
            "setup_type",
            "outcome",
            "rr_target",
            "max_rr",
            "net_r",
            "entry_price",
            "sl_price",
            "tp_price",
        ]
        if "ml_prob" in display_df.columns:
            cols_to_show.extend(["ml_prob", "ml_pred_max_rr"])

        st.dataframe(
            display_df[cols_to_show].sort_values("entry_time", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            label="📥 Download CSV",
            data=display_df.to_csv(index=False).encode("utf-8"),
            file_name="trades_report.csv",
            mime="text/csv",
        )


def main() -> None:
    _configure_page()
    st.title("📈 Setup + Momentum Filter | Dhamnix — Research & ML Dashboard")
    st.caption(
        "1:1 TradingView Pine Script v6 Signal Detection • Pending-Trigger Execution • Max R:R (MFE) Optimization • Walk-Forward LightGBM"
    )

    cfg = _render_sidebar()

    if cfg["run_clicked"]:
        try:
            st.session_state["pipeline_results"] = _execute_pipeline(cfg)
        except Exception as exc:
            st.error(f"Pipeline error: {exc}")

    if "pipeline_results" in st.session_state:
        _render_results(st.session_state["pipeline_results"])
    else:
        st.info(
            "Configure your coins, timeframes, and backtest duration (7–365 days) in the sidebar, then click **🚀 Run Backtest & Train ML**."
        )


if __name__ == "__main__":
    main()

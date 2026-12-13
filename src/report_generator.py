"""
Generates a self-contained, modern dark-mode interactive HTML dashboard
(dashboard.html) using Plotly.js via CDN.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.backtester import compute_metrics, simulate_equity_curve
from src.ml_pipeline import MLPipelineResult
from src.strategy import SETUP_CATEGORIES, SETUP_LABELS


def generate_html_dashboard(
    evaluated_trades: pd.DataFrame,
    opt_df: pd.DataFrame,
    optimal_by_setup: dict[str, dict],
    ml_res: MLPipelineResult | None,
    output_path: str | Path = "dashboard.html",
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> Path:
    """Build and write standalone interactive dashboard.html."""
    out_path = Path(output_path)

    overall_m = compute_metrics(
        evaluated_trades,
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    # Best performing setup by expectancy
    best_setup_key = max(
        SETUP_CATEGORIES,
        key=lambda c: optimal_by_setup.get(c, {}).get("expectancy_r", -999.0),
    )
    best_setup_label = SETUP_LABELS[best_setup_key]
    best_setup_rr = optimal_by_setup[best_setup_key]["rr_target"]

    # ML Lift calculation (best filtered threshold vs baseline OOS)
    ml_lift_text = "N/A"
    if ml_res is not None and ml_res.filtered_metrics:
        best_thresh = max(
            ml_res.filtered_metrics.keys(),
            key=lambda t: ml_res.filtered_metrics[t]["expectancy_r"],
        )
        base_exp = ml_res.baseline_metrics["expectancy_r"]
        filt_exp = ml_res.filtered_metrics[best_thresh]["expectancy_r"]
        diff = filt_exp - base_exp
        ml_lift_text = f"{diff:+.3f} R (p≥{best_thresh:.2f})"

    # 1. Setup Comparison Matrix Data
    setup_matrix = []
    for cat in SETUP_CATEGORIES:
        o = optimal_by_setup[cat]
        setup_matrix.append(
            {
                "setup_type": cat,
                "label": SETUP_LABELS[cat],
                "total_setups": o["total_setups"],
                "fill_rate": o["trigger_fill_rate_pct"],
                "trades": o["total_trades"],
                "opt_rr": o["rr_target"],
                "win_rate": o["win_rate_pct"],
                "avg_max_rr": o["avg_max_rr"],
                "median_max_rr": o["median_max_rr"],
                "p75_max_rr": o["p75_max_rr"],
                "expectancy_r": o["expectancy_r"],
                "profit_factor": o["profit_factor"],
                "net_r": o["net_r_total"],
            }
        )

    # 2. R:R Curve (Win Rate & Expectancy vs Target R:R per setup)
    rr_curves = {}
    for cat in SETUP_CATEGORIES:
        sub = opt_df[opt_df["setup_type"] == cat].sort_values("rr_target")
        rr_curves[cat] = {
            "label": SETUP_LABELS[cat],
            "rr": sub["rr_target"].tolist(),
            "win_rate": sub["win_rate_pct"].tolist(),
            "expectancy": sub["expectancy_r"].tolist(),
        }

    # 3. Max R:R Histogram values (clipped at 12R for clean visualization)
    max_rr_hist = {}
    for cat in SETUP_CATEGORIES:
        if not evaluated_trades.empty:
            vals = evaluated_trades.loc[
                evaluated_trades["setup_type"] == cat, "max_rr"
            ].to_numpy(dtype=np.float64)
            max_rr_hist[cat] = np.round(np.clip(vals, 0.0, 12.0), 3).tolist()
        else:
            max_rr_hist[cat] = []

    # 4. Equity Curves (Cumulative R: Baseline vs ML-Filtered)
    equity_traces = []
    if ml_res is not None and not ml_res.oos_trades.empty:
        base_sim = simulate_equity_curve(
            ml_res.oos_trades, initial_capital, risk_per_trade
        )
        equity_traces.append(
            {
                "name": f"Baseline OOS (n={len(base_sim)})",
                "x": pd.to_datetime(base_sim["exit_time"]).dt.strftime("%Y-%m-%d %H:%M").tolist(),
                "y": np.round(base_sim["cum_r"], 2).tolist(),
            }
        )
        for thresh, f_df in sorted(ml_res.filtered_trades.items()):
            if f_df.empty:
                continue
            f_sim = simulate_equity_curve(f_df, initial_capital, risk_per_trade)
            equity_traces.append(
                {
                    "name": f"ML Filtered p≥{thresh:.2f} (n={len(f_sim)})",
                    "x": pd.to_datetime(f_sim["exit_time"]).dt.strftime("%Y-%m-%d %H:%M").tolist(),
                    "y": np.round(f_sim["cum_r"], 2).tolist(),
                }
            )
    elif not evaluated_trades.empty:
        sim = simulate_equity_curve(evaluated_trades, initial_capital, risk_per_trade)
        equity_traces.append(
            {
                "name": f"Baseline (n={len(sim)})",
                "x": pd.to_datetime(sim["exit_time"]).dt.strftime("%Y-%m-%d %H:%M").tolist(),
                "y": np.round(sim["cum_r"], 2).tolist(),
            }
        )

    # 5. Symbol & Timeframe Breakdown
    chart_rows = []
    if not evaluated_trades.empty:
        for (sym, tf), sub in evaluated_trades.groupby(["symbol", "timeframe"], sort=True):
            m = compute_metrics(sub, initial_capital, risk_per_trade)
            chart_rows.append(
                {
                    "chart": f"{sym} ({tf})",
                    "trades": m["total_trades"],
                    "win_rate": m["win_rate_pct"],
                    "avg_max_rr": m["avg_max_rr"],
                    "expectancy": m["expectancy_r"],
                    "net_r": m["net_r_total"],
                }
            )

    # 6. Feature Importances
    feat_imp = {"features": [], "scores": []}
    if ml_res is not None and not ml_res.feature_importances.empty:
        top_f = ml_res.feature_importances.head(12).iloc[::-1]
        feat_imp = {
            "features": top_f["feature"].tolist(),
            "scores": top_f["importance"].tolist(),
        }

    # 7. Trade Log Explorer (latest 500 trades for fast browser rendering)
    trade_source = (
        ml_res.oos_trades
        if (ml_res is not None and not ml_res.oos_trades.empty)
        else evaluated_trades
    )
    trade_log = []
    if not trade_source.empty:
        recent = trade_source.sort_values("entry_time", ascending=False).head(500)
        for _, r in recent.iterrows():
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
                    "ml_prob": round(float(r["ml_prob"]), 3)
                    if "ml_prob" in r and pd.notna(r["ml_prob"])
                    else None,
                    "ml_pred_max_rr": round(float(r["ml_pred_max_rr"]), 2)
                    if "ml_pred_max_rr" in r and pd.notna(r["ml_pred_max_rr"])
                    else None,
                }
            )

    payload = {
        "setup_matrix": setup_matrix,
        "rr_curves": rr_curves,
        "max_rr_hist": max_rr_hist,
        "equity_traces": equity_traces,
        "chart_rows": chart_rows,
        "feat_imp": feat_imp,
        "trade_log": trade_log,
    }
    payload_json = json.dumps(payload)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CandleSetupBacktester — Setup + Momentum Filter | Dhamnix</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --bg: #0b0f19;
      --card: #131a2a;
      --border: #1e293b;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --green: #22c55e;
      --yellow: #eab308;
      --red: #ef4444;
      --orange: #f97316;
      --blue: #3b82f6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 24px;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    h1, h2, h3 {{ margin: 0 0 12px 0; font-weight: 600; }}
    .subtitle {{ color: var(--muted); margin-bottom: 24px; font-size: 14px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .kpi-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }}
    .kpi-label {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
    .kpi-value {{ font-size: 22px; font-weight: 700; margin-top: 6px; }}
    .section {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 24px;
    }}
    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
      gap: 20px;
      margin-bottom: 24px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      text-align: left;
    }}
    th {{ color: var(--muted); font-weight: 600; background: #0f1624; }}
    tr:hover {{ background: rgba(255,255,255,0.03); }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
    }}
    .b-long_green {{ background: rgba(34,197,94,0.18); color: #4ade80; }}
    .b-long_yellow {{ background: rgba(234,179,8,0.18); color: #facc15; }}
    .b-short_red {{ background: rgba(239,68,68,0.18); color: #f87171; }}
    .b-short_yellow {{ background: rgba(249,115,22,0.18); color: #fb923c; }}
    .b-win {{ color: #4ade80; font-weight: 700; }}
    .b-loss {{ color: #f87171; font-weight: 700; }}
    .controls {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}
    input, select {{
      background: #0f1624;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 8px 12px;
      font-size: 13px;
    }}
    .table-wrap {{ max-height: 440px; overflow-y: auto; }}
  </style>
</head>
<body>
  <h1>Setup + Momentum Filter | Dhamnix — Research Dashboard</h1>
  <div class="subtitle">Pending-Trigger Backtest, Max R:R (MFE) Analysis, R:R Optimization (1.0–10.0) &amp; Walk-Forward ML</div>

  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">Active Trades</div>
      <div class="kpi-value">{overall_m['total_trades']}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Best Setup Type</div>
      <div class="kpi-value" style="font-size:18px;color:#4ade80;">{best_setup_label}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Overall Win Rate</div>
      <div class="kpi-value">{overall_m['win_rate_pct']}%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Avg Max R:R (MFE)</div>
      <div class="kpi-value">{overall_m['avg_max_rr']}R</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Best Setup Opt R:R</div>
      <div class="kpi-value">{best_setup_rr}R</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Net Profit (R / %)</div>
      <div class="kpi-value">{overall_m['net_r_total']:+.1f}R / {overall_m['net_return_pct']:+.1f}%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">ML Expectancy Lift</div>
      <div class="kpi-value" style="font-size:18px;color:#60a5fa;">{ml_lift_text}</div>
    </div>
  </div>

  <div class="section">
    <h2>4-Setup Comparison Matrix (Optimal R:R per Category)</h2>
    <div class="table-wrap">
      <table id="setupTable">
        <thead>
          <tr>
            <th>Setup Type</th><th>Total Setups</th><th>Fill Rate</th><th>Active Trades</th>
            <th>Opt R:R</th><th>Win Rate</th><th>Avg Max R:R</th><th>Median Max R:R</th>
            <th>75th Pct Max R:R</th><th>Expectancy</th><th>Profit Factor</th><th>Net R</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <div class="grid-2">
    <div class="section">
      <h3>Setup Expectancy &amp; Avg Max R:R</h3>
      <div id="setupBarChart" style="height:360px;"></div>
    </div>
    <div class="section">
      <h3>Max R:R (MFE) Distribution Histogram</h3>
      <div id="mfeHistChart" style="height:360px;"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="section">
      <h3>Win Rate vs. Target R:R Curve (1.0 – 10.0)</h3>
      <div id="rrCurveChart" style="height:360px;"></div>
    </div>
    <div class="section">
      <h3>Cumulative R Equity Curve (Baseline vs. ML-Filtered OOS)</h3>
      <div id="equityChart" style="height:360px;"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="section">
      <h3>Symbol &amp; Timeframe Net R Breakdown</h3>
      <div id="chartBreakdown" style="height:360px;"></div>
    </div>
    <div class="section">
      <h3>ML Top Feature Importances</h3>
      <div id="featImpChart" style="height:360px;"></div>
    </div>
  </div>

  <div class="section">
    <h2>Trade Log Explorer (Latest 500 Trades)</h2>
    <div class="controls">
      <input type="text" id="searchInput" placeholder="Filter symbol or timeframe (e.g. BTC, 1h)..." />
      <select id="setupFilter">
        <option value="">All Setup Types</option>
        <option value="long_green">Green Box Long</option>
        <option value="long_yellow">Yellow Box Long</option>
        <option value="short_red">Red Box Short</option>
        <option value="short_yellow">Yellow Box Short</option>
      </select>
      <select id="outcomeFilter">
        <option value="">All Outcomes</option>
        <option value="WIN">WIN</option>
        <option value="LOSS">LOSS</option>
      </select>
    </div>
    <div class="table-wrap">
      <table id="tradeTable">
        <thead>
          <tr>
            <th>Entry Time (UTC)</th><th>Symbol</th><th>TF</th><th>Setup</th>
            <th>Outcome</th><th>Target R:R</th><th>Max R:R</th><th>Net R</th>
            <th>ML Prob</th><th>ML Pred Max R:R</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <script>
    const DATA = {payload_json};
    const DARK_LAYOUT = {{
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: {{ color: "#e2e8f0" }},
      xaxis: {{ gridcolor: "#1e293b" }},
      yaxis: {{ gridcolor: "#1e293b" }},
      margin: {{ t: 20, r: 20, b: 45, l: 55 }}
    }};
    const COLORS = {{
      long_green: "#22c55e",
      long_yellow: "#eab308",
      short_red: "#ef4444",
      short_yellow: "#f97316"
    }};

    // 1. Setup Matrix Table
    const setupBody = document.querySelector("#setupTable tbody");
    DATA.setup_matrix.forEach(r => {{
      setupBody.innerHTML += `<tr>
        <td><span class="badge b-${{r.setup_type}}">${{r.label}}</span></td>
        <td>${{r.total_setups}}</td>
        <td>${{r.fill_rate}}%</td>
        <td>${{r.trades}}</td>
        <td><b>${{r.opt_rr}}R</b></td>
        <td>${{r.win_rate}}%</td>
        <td>${{r.avg_max_rr}}R</td>
        <td>${{r.median_max_rr}}R</td>
        <td>${{r.p75_max_rr}}R</td>
        <td>${{r.expectancy_r >= 0 ? "+" : ""}}${{r.expectancy_r}}R</td>
        <td>${{r.profit_factor}}</td>
        <td>${{r.net_r >= 0 ? "+" : ""}}${{r.net_r}}R</td>
      </tr>`;
    }});

    // 2. Setup Grouped Bar Chart
    Plotly.newPlot("setupBarChart", [
      {{
        name: "Avg Max R:R",
        x: DATA.setup_matrix.map(r => r.label),
        y: DATA.setup_matrix.map(r => r.avg_max_rr),
        type: "bar",
        marker: {{ color: "#3b82f6" }}
      }},
      {{
        name: "Expectancy (R)",
        x: DATA.setup_matrix.map(r => r.label),
        y: DATA.setup_matrix.map(r => r.expectancy_r),
        type: "bar",
        marker: {{ color: "#22c55e" }}
      }}
    ], {{ ...DARK_LAYOUT, barmode: "group" }}, {{ responsive: true }});

    // 3. Max R:R Histogram
    const histTraces = Object.keys(DATA.max_rr_hist).map(cat => ({{
      name: cat,
      x: DATA.max_rr_hist[cat],
      type: "histogram",
      opacity: 0.55,
      marker: {{ color: COLORS[cat] }},
      xbins: {{ start: 0, end: 12, size: 0.5 }}
    }}));
    Plotly.newPlot("mfeHistChart", histTraces, {{
      ...DARK_LAYOUT,
      barmode: "overlay",
      xaxis: {{ title: "Max R:R Reached (MFE)", gridcolor: "#1e293b" }},
      yaxis: {{ title: "Trade Count", gridcolor: "#1e293b" }}
    }}, {{ responsive: true }});

    // 4. Win Rate vs Target R:R Curve
    const rrTraces = Object.keys(DATA.rr_curves).map(cat => ({{
      name: DATA.rr_curves[cat].label,
      x: DATA.rr_curves[cat].rr,
      y: DATA.rr_curves[cat].win_rate,
      mode: "lines",
      line: {{ width: 2.5, color: COLORS[cat] }}
    }}));
    Plotly.newPlot("rrCurveChart", rrTraces, {{
      ...DARK_LAYOUT,
      xaxis: {{ title: "Target R:R", gridcolor: "#1e293b" }},
      yaxis: {{ title: "Win Rate (%)", gridcolor: "#1e293b" }}
    }}, {{ responsive: true }});

    // 5. Equity Curves
    const eqTraces = DATA.equity_traces.map(t => ({{
      name: t.name,
      x: t.x,
      y: t.y,
      mode: "lines",
      line: {{ width: 2.2 }}
    }}));
    Plotly.newPlot("equityChart", eqTraces, {{
      ...DARK_LAYOUT,
      xaxis: {{ title: "Date (UTC)", gridcolor: "#1e293b" }},
      yaxis: {{ title: "Cumulative R", gridcolor: "#1e293b" }}
    }}, {{ responsive: true }});

    // 6. Symbol/Timeframe Net R
    Plotly.newPlot("chartBreakdown", [{{
      x: DATA.chart_rows.map(r => r.chart),
      y: DATA.chart_rows.map(r => r.net_r),
      type: "bar",
      marker: {{
        color: DATA.chart_rows.map(r => r.net_r >= 0 ? "#22c55e" : "#ef4444")
      }}
    }}], {{
      ...DARK_LAYOUT,
      margin: {{ t: 20, r: 20, b: 95, l: 55 }},
      yaxis: {{ title: "Net R", gridcolor: "#1e293b" }}
    }}, {{ responsive: true }});

    // 7. Feature Importances
    Plotly.newPlot("featImpChart", [{{
      x: DATA.feat_imp.scores,
      y: DATA.feat_imp.features,
      type: "bar",
      orientation: "h",
      marker: {{ color: "#60a5fa" }}
    }}], {{
      ...DARK_LAYOUT,
      margin: {{ t: 20, r: 20, b: 40, l: 155 }}
    }}, {{ responsive: true }});

    // 8. Trade Log Filter
    const tradeBody = document.querySelector("#tradeTable tbody");
    function renderTrades() {{
      const q = document.getElementById("searchInput").value.toLowerCase();
      const s = document.getElementById("setupFilter").value;
      const o = document.getElementById("outcomeFilter").value;
      const filtered = DATA.trade_log.filter(r =>
        (!q || r.symbol.toLowerCase().includes(q) || r.timeframe.toLowerCase().includes(q)) &&
        (!s || r.setup_type === s) &&
        (!o || r.outcome === o)
      );
      tradeBody.innerHTML = filtered.map(r => `<tr>
        <td>${{r.entry_time}}</td>
        <td>${{r.symbol}}</td>
        <td>${{r.timeframe}}</td>
        <td><span class="badge b-${{r.setup_type}}">${{r.setup_label}}</span></td>
        <td class="b-${{r.outcome.toLowerCase()}}">${{r.outcome}}</td>
        <td>${{r.rr_target}}R</td>
        <td>${{r.max_rr}}R</td>
        <td>${{r.net_r >= 0 ? "+" : ""}}${{r.net_r}}R</td>
        <td>${{r.ml_prob !== null ? (r.ml_prob * 100).toFixed(1) + "%" : "—"}}</td>
        <td>${{r.ml_pred_max_rr !== null ? r.ml_pred_max_rr + "R" : "—"}}</td>
      </tr>`).join("");
    }}
    document.getElementById("searchInput").addEventListener("input", renderTrades);
    document.getElementById("setupFilter").addEventListener("change", renderTrades);
    document.getElementById("outcomeFilter").addEventListener("change", renderTrades);
    renderTrades();
  </script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")
    return out_path

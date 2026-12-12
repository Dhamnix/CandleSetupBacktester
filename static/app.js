const SETUP_COLORS = {
  long_green: "#22c55e",
  long_yellow: "#eab308",
  short_red: "#ef4444",
  short_yellow: "#f97316",
};

const DARK_LAYOUT = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#e2e8f0" },
  xaxis: { gridcolor: "#1e293b" },
  yaxis: { gridcolor: "#1e293b" },
  margin: { t: 40, r: 20, b: 50, l: 55 },
};

let lastTradeLog = [];

async function initConfig() {
  const res = await fetch("/api/config");
  const cfg = await res.json();

  const coinGrid = document.getElementById("coinGrid");
  cfg.top_10_coins.forEach((sym) => {
    const checked = cfg.defaults.symbols.includes(sym) ? "checked" : "";
    coinGrid.innerHTML += `
      <label class="coin-item">
        <input type="checkbox" name="coin" value="${sym}" ${checked} />
        <span>${sym}</span>
      </label>`;
  });

  const tfGrid = document.getElementById("timeframeGrid");
  cfg.supported_timeframes.forEach((tf) => {
    const checked = cfg.defaults.timeframes.includes(tf) ? "checked" : "";
    tfGrid.innerHTML += `
      <label class="tf-pill">
        <input type="checkbox" name="tf" value="${tf}" ${checked} />
        <span>${tf}</span>
      </label>`;
  });
}

function setupControls() {
  document.getElementById("selectAllCoinsBtn").addEventListener("click", () => {
    const boxes = document.querySelectorAll('input[name="coin"]');
    const allChecked = Array.from(boxes).every((b) => b.checked);
    boxes.forEach((b) => (b.checked = !allChecked));
  });

  const slider = document.getElementById("daysSlider");
  const daysVal = document.getElementById("daysValue");
  const presetBtns = document.querySelectorAll(".preset-btn");

  slider.addEventListener("input", () => {
    daysVal.textContent = `${slider.value} days`;
    presetBtns.forEach((b) =>
      b.classList.toggle("active", b.dataset.days === slider.value)
    );
  });

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      slider.value = btn.dataset.days;
      daysVal.textContent = `${slider.value} days`;
      presetBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
      window.dispatchEvent(new Event("resize"));
    });
  });

  ["filterSearch", "filterSetup", "filterOutcome"].forEach((id) => {
    document.getElementById(id).addEventListener("input", renderTradeTable);
  });

  document.getElementById("downloadCsvBtn").addEventListener("click", downloadCSV);
}

document.getElementById("backtestForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const runBtn = document.getElementById("runBtn");
  const loading = document.getElementById("loadingOverlay");
  const errBanner = document.getElementById("errorBanner");
  const warnBanner = document.getElementById("warningBanner");

  errBanner.classList.add("hidden");
  warnBanner.classList.add("hidden");
  loading.classList.remove("hidden");
  runBtn.disabled = true;

  try {
    const selectedCoins = Array.from(
      document.querySelectorAll('input[name="coin"]:checked')
    ).map((el) => el.value);
    const customRaw = document.getElementById("customSymbols").value;
    const customCoins = customRaw
      .split(",")
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
    const allSymbols = Array.from(new Set([...selectedCoins, ...customCoins]));

    const selectedTfs = Array.from(
      document.querySelectorAll('input[name="tf"]:checked')
    ).map((el) => el.value);

    const formData = new FormData();
    formData.append("symbols", JSON.stringify(allSymbols));
    formData.append("timeframes", JSON.stringify(selectedTfs));
    formData.append("days", document.getElementById("daysSlider").value);
    formData.append("main_wick_mult", document.getElementById("mainWickMult").value);
    formData.append("opp_wick_max", document.getElementById("oppWickMax").value);
    formData.append("slope_bars", document.getElementById("slopeBars").value);
    formData.append("max_trigger_wait_bars", document.getElementById("maxWaitBars").value);
    formData.append("fee_pct", document.getElementById("feePct").value);
    formData.append("ml_threshold", document.getElementById("mlThreshold").value);
    formData.append("ml_model_type", document.getElementById("mlModelType").value);
    formData.append("force_refresh", document.getElementById("forceRefresh").checked);

    const files = document.getElementById("customFiles").files;
    for (const file of files) {
      formData.append("custom_files", file);
    }

    const resp = await fetch("/api/run-backtest", { method: "POST", body: formData });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.detail || "Backtest request failed");
    }

    if (data.warnings && data.warnings.length > 0) {
      warnBanner.textContent = data.warnings.join(" | ");
      warnBanner.classList.remove("hidden");
    }

    document.getElementById("emptyState").classList.add("hidden");
    document.getElementById("resultsContainer").classList.remove("hidden");
    renderDashboard(data);
  } catch (err) {
    errBanner.textContent = `Error: ${err.message}`;
    errBanner.classList.remove("hidden");
  } finally {
    loading.classList.add("hidden");
    runBtn.disabled = false;
  }
});

function renderDashboard(data) {
  const k = data.kpis;
  const mlBoost =
    k.ml_boost_pct !== null
      ? `${k.ml_boost_pct >= 0 ? "+" : ""}${k.ml_boost_pct}% (p≥${k.ml_threshold})`
      : "N/A";

  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Triggered Trades</div><div class="kpi-val">${k.total_trades}</div></div>
    <div class="kpi-card"><div class="kpi-label">Best Setup</div><div class="kpi-val" style="color:#4ade80;font-size:17px;">${k.best_setup_label}</div></div>
    <div class="kpi-card"><div class="kpi-label">Overall Win Rate</div><div class="kpi-val">${k.win_rate_pct}%</div></div>
    <div class="kpi-card"><div class="kpi-label">Avg Max R:R (MFE)</div><div class="kpi-val">${k.avg_max_rr}R</div></div>
    <div class="kpi-card"><div class="kpi-label">Best Opt R:R</div><div class="kpi-val">${k.best_opt_rr}R</div></div>
    <div class="kpi-card"><div class="kpi-label">Net Profit (R)</div><div class="kpi-val">${k.net_r_total >= 0 ? "+" : ""}${k.net_r_total}R</div></div>
    <div class="kpi-card"><div class="kpi-label">ML Win Rate Boost</div><div class="kpi-val" style="color:#60a5fa;font-size:17px;">${mlBoost}</div></div>
  `;

  // Setup Table
  const setupBody = document.querySelector("#setupTable tbody");
  setupBody.innerHTML = data.setup_matrix
    .map(
      (r) => `<tr>
      <td><span class="badge b-${r.setup_type}">${r.label}</span></td>
      <td>${r.total_setups}</td>
      <td>${r.trigger_fill_rate_pct}%</td>
      <td>${r.total_trades}</td>
      <td><b>${r.rr_target}R</b></td>
      <td>${r.win_rate_pct}%</td>
      <td>${r.avg_max_rr}R</td>
      <td>${r.median_max_rr}R</td>
      <td>${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
      <td>${r.profit_factor}</td>
      <td>${r.net_r_total >= 0 ? "+" : ""}${r.net_r_total}R</td>
    </tr>`
    )
    .join("");

  Plotly.newPlot(
    "setupBarChart",
    [
      {
        name: "Avg Max R:R",
        x: data.setup_matrix.map((r) => r.label),
        y: data.setup_matrix.map((r) => r.avg_max_rr),
        type: "bar",
        marker: { color: "#3b82f6" },
      },
      {
        name: "Optimal R:R",
        x: data.setup_matrix.map((r) => r.label),
        y: data.setup_matrix.map((r) => r.rr_target),
        type: "bar",
        marker: { color: "#22c55e" },
      },
    ],
    { ...DARK_LAYOUT, barmode: "group", title: "Avg Max R:R (MFE) vs. Optimal R:R" },
    { responsive: true }
  );

  Plotly.newPlot(
    "setupExpChart",
    [
      {
        x: data.setup_matrix.map((r) => r.label),
        y: data.setup_matrix.map((r) => r.expectancy_r),
        type: "bar",
        marker: { color: data.setup_matrix.map((r) => SETUP_COLORS[r.setup_type]) },
      },
    ],
    { ...DARK_LAYOUT, title: "Expectancy per Trade (R) by Setup" },
    { responsive: true }
  );

  // MFE Histogram & R:R Curves
  const histTraces = Object.keys(data.max_rr_hist).map((cat) => ({
    name: cat,
    x: data.max_rr_hist[cat],
    type: "histogram",
    opacity: 0.55,
    marker: { color: SETUP_COLORS[cat] },
    xbins: { start: 0, end: 12, size: 0.5 },
  }));
  Plotly.newPlot(
    "mfeHistChart",
    histTraces,
    { ...DARK_LAYOUT, barmode: "overlay", title: "Max R:R (MFE) Distribution" },
    { responsive: true }
  );

  const winTraces = Object.keys(data.rr_curves).map((cat) => ({
    name: data.rr_curves[cat].label,
    x: data.rr_curves[cat].rr,
    y: data.rr_curves[cat].win_rate,
    mode: "lines",
    line: { color: SETUP_COLORS[cat], width: 2.5 },
  }));
  Plotly.newPlot(
    "rrWinChart",
    winTraces,
    { ...DARK_LAYOUT, title: "Win Rate (%) vs. Target R:R" },
    { responsive: true }
  );

  const expTraces = Object.keys(data.rr_curves).map((cat) => ({
    name: data.rr_curves[cat].label,
    x: data.rr_curves[cat].rr,
    y: data.rr_curves[cat].expectancy,
    mode: "lines",
    line: { color: SETUP_COLORS[cat], width: 2.5 },
  }));
  Plotly.newPlot(
    "rrExpChart",
    expTraces,
    { ...DARK_LAYOUT, title: "Mathematical Expectancy (R) vs. Target R:R" },
    { responsive: true }
  );

  // Heatmap & Equity Curve
  const syms = Array.from(new Set(data.chart_matrix.map((r) => r.symbol))).sort();
  const tfs = Array.from(new Set(data.chart_matrix.map((r) => r.timeframe)));
  const z = syms.map((s) =>
    tfs.map((tf) => {
      const found = data.chart_matrix.find((r) => r.symbol === s && r.timeframe === tf);
      return found ? found.net_r_total : 0;
    })
  );
  Plotly.newPlot(
    "heatmapChart",
    [{ z, x: tfs, y: syms, type: "heatmap", colorscale: "RdYlGn", zmid: 0 }],
    { ...DARK_LAYOUT, title: "Net R Heatmap (Symbol × Timeframe)" },
    { responsive: true }
  );

  const eqTraces = data.equity_traces.map((t) => ({
    name: t.name,
    x: t.x,
    y: t.y,
    mode: "lines",
    line: { width: 2.2 },
  }));
  Plotly.newPlot(
    "equityChart",
    eqTraces,
    { ...DARK_LAYOUT, title: "Cumulative R Equity Curve (Raw vs. ML-Filtered)" },
    { responsive: true }
  );

  // ML Table & Feature Importance
  document.getElementById("mlTitle").textContent =
    k.ml_auc !== null
      ? `Walk-Forward ML Comparison (AUC=${k.ml_auc}, Reg MAE=${k.ml_reg_mae}R)`
      : "Walk-Forward ML Comparison";
  document.querySelector("#mlTable tbody").innerHTML = data.ml_comparison
    .map(
      (r) => `<tr>
      <td><b>${r.strategy}</b></td>
      <td>${r.total_trades}</td>
      <td>${r.win_rate_pct}%</td>
      <td>${r.avg_max_rr}R</td>
      <td>${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
      <td>${r.profit_factor}</td>
      <td>${r.max_drawdown_pct}%</td>
      <td>${r.net_r_total >= 0 ? "+" : ""}${r.net_r_total}R</td>
      <td>${r.net_return_pct >= 0 ? "+" : ""}${r.net_return_pct}%</td>
    </tr>`
    )
    .join("");

  Plotly.newPlot(
    "featImpChart",
    [
      {
        x: data.feature_importances.scores,
        y: data.feature_importances.features,
        type: "bar",
        orientation: "h",
        marker: { color: "#60a5fa" },
      },
    ],
    { ...DARK_LAYOUT, margin: { t: 40, r: 20, b: 40, l: 160 }, title: "Top ML Feature Importances" },
    { responsive: true }
  );

  lastTradeLog = data.trade_log || [];
  renderTradeTable();
}

function renderTradeTable() {
  const q = document.getElementById("filterSearch").value.toLowerCase();
  const s = document.getElementById("filterSetup").value;
  const o = document.getElementById("filterOutcome").value;

  const filtered = lastTradeLog.filter(
    (r) =>
      (!q || r.symbol.toLowerCase().includes(q) || r.timeframe.toLowerCase().includes(q)) &&
      (!s || r.setup_type === s) &&
      (!o || r.outcome === o)
  );

  document.querySelector("#tradeTable tbody").innerHTML = filtered
    .map(
      (r) => `<tr>
      <td>${r.entry_time}</td>
      <td>${r.symbol}</td>
      <td>${r.timeframe}</td>
      <td><span class="badge b-${r.setup_type}">${r.setup_label}</span></td>
      <td class="${r.outcome === "WIN" ? "win-txt" : "loss-txt"}">${r.outcome}</td>
      <td>${r.rr_target}R</td>
      <td>${r.max_rr}R</td>
      <td>${r.net_r >= 0 ? "+" : ""}${r.net_r}R</td>
      <td>${r.ml_prob !== null ? (r.ml_prob * 100).toFixed(1) + "%" : "—"}</td>
      <td>${r.ml_pred_max_rr !== null ? r.ml_pred_max_rr + "R" : "—"}</td>
    </tr>`
    )
    .join("");
}

function downloadCSV() {
  if (!lastTradeLog.length) return;
  const headers = Object.keys(lastTradeLog[0]);
  const rows = [
    headers.join(","),
    ...lastTradeLog.map((r) => headers.map((h) => JSON.stringify(r[h] ?? "")).join(",")),
  ];
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "trades_report.csv";
  a.click();
  URL.revokeObjectURL(url);
}

initConfig();
setupControls();

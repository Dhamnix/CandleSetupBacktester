const SETUP_COLORS = {
  long_green: "#10b981",
  long_yellow: "#f59e0b",
  short_red: "#ef4444",
  short_yellow: "#fbbf24",
};

const SETUP_BADGE_TEXT = {
  long_green: "LONG GREEN",
  long_yellow: "LONG YELLOW",
  short_red: "SHORT RED",
  short_yellow: "SHORT YELLOW",
};

const DARK_LAYOUT = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#e2e8f0", family: "JetBrains Mono, monospace", size: 11 },
  xaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.08)" },
  yaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.08)" },
  margin: { t: 44, r: 20, b: 50, l: 55 },
};

let lastTradeLog = [];

async function initConfig() {
  const res = await fetch("/api/config");
  const cfg = await res.json();

  const coinGrid = document.getElementById("coinGrid");
  cfg.top_10_coins.forEach((sym) => {
    const isChecked = cfg.defaults.symbols.includes(sym);
    const shortSym = sym.replace("/USDT", "");
    coinGrid.innerHTML += `
      <label class="coin-item ${isChecked ? "active" : ""}">
        <input type="checkbox" name="coin" value="${sym}" ${isChecked ? "checked" : ""} />
        <span class="coin-dot"></span>
        <span>${shortSym}</span>
      </label>`;
  });

  const tfGrid = document.getElementById("timeframeGrid");
  cfg.supported_timeframes.forEach((tf) => {
    const isChecked = cfg.defaults.timeframes.includes(tf);
    tfGrid.innerHTML += `
      <label class="tf-pill ${isChecked ? "active" : ""}">
        <input type="checkbox" name="tf" value="${tf}" ${isChecked ? "checked" : ""} />
        <span>${tf}</span>
      </label>`;
  });

  coinGrid.addEventListener("change", (e) => {
    if (e.target.name === "coin") {
      e.target.closest(".coin-item").classList.toggle("active", e.target.checked);
      updateTopBarSummary();
    }
  });
  tfGrid.addEventListener("change", (e) => {
    if (e.target.name === "tf") {
      e.target.closest(".tf-pill").classList.toggle("active", e.target.checked);
      updateTopBarSummary();
    }
  });

  updateSliderFill();
  updateTopBarSummary();
}

function updateSliderFill() {
  const slider = document.getElementById("daysSlider");
  const pct = ((slider.value - slider.min) / (slider.max - slider.min)) * 100;
  slider.style.setProperty("--slider-pct", `${pct.toFixed(1)}%`);
  document.getElementById("daysValue").textContent = `${slider.value} DAYS`;
}

function updateTopBarSummary() {
  const coins = document.querySelectorAll('input[name="coin"]:checked').length;
  const custom = document.getElementById("customSymbols").value.split(",").filter((s) => s.trim()).length;
  const tfs = document.querySelectorAll('input[name="tf"]:checked').length;
  const days = document.getElementById("daysSlider").value;
  document.getElementById("configSummary").textContent =
    `${coins + custom} Assets • ${tfs} Timeframes • ${days} Days`;
}

function setupControls() {
  const selectAllBtn = document.getElementById("selectAllCoinsBtn");
  selectAllBtn.addEventListener("click", () => {
    const boxes = document.querySelectorAll('input[name="coin"]');
    const allChecked = Array.from(boxes).every((b) => b.checked);
    boxes.forEach((b) => {
      b.checked = !allChecked;
      b.closest(".coin-item").classList.toggle("active", b.checked);
    });
    selectAllBtn.textContent = allChecked ? "Select All (10)" : "Clear";
    updateTopBarSummary();
  });

  document.getElementById("customSymbols").addEventListener("input", updateTopBarSummary);

  const slider = document.getElementById("daysSlider");
  const presetBtns = document.querySelectorAll(".preset-btn");

  slider.addEventListener("input", () => {
    updateSliderFill();
    updateTopBarSummary();
    presetBtns.forEach((b) =>
      b.classList.toggle("active", b.dataset.days === slider.value)
    );
  });

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      slider.value = btn.dataset.days;
      updateSliderFill();
      updateTopBarSummary();
      presetBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });

  // Drag & Drop CSV Upload Zone
  const dropZone = document.getElementById("dropZone");
  const fileInput = document.getElementById("customFiles");
  const fileBadges = document.getElementById("fileListBadge");

  const renderFileBadges = (files) => {
    if (!files || files.length === 0) {
      fileBadges.classList.add("hidden");
      fileBadges.innerHTML = "";
      return;
    }
    fileBadges.classList.remove("hidden");
    fileBadges.innerHTML = Array.from(files)
      .map((f) => `<span class="file-badge">${f.name}</span>`)
      .join("");
  };

  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => renderFileBadges(fileInput.files));
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      fileInput.files = e.dataTransfer.files;
      renderFileBadges(fileInput.files);
    }
  });

  // Tabs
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
  document.getElementById("topExportBtn").addEventListener("click", downloadCSV);
  document.getElementById("quickRunBtn").addEventListener("click", () => {
    document.getElementById("backtestForm").requestSubmit();
  });
}

document.getElementById("backtestForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const runBtn = document.getElementById("runBtn");
  const btnSpinner = document.getElementById("btnSpinner");
  const btnLabel = document.getElementById("btnLabel");
  const loading = document.getElementById("loadingOverlay");
  const errBanner = document.getElementById("errorBanner");
  const warnBanner = document.getElementById("warningBanner");

  errBanner.classList.add("hidden");
  warnBanner.classList.add("hidden");
  loading.classList.remove("hidden");
  btnSpinner.classList.remove("hidden");
  btnLabel.textContent = "Running Pipeline...";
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
    document.getElementById("topExportBtn").disabled = false;
    renderDashboard(data);
  } catch (err) {
    errBanner.textContent = `Error: ${err.message}`;
    errBanner.classList.remove("hidden");
  } finally {
    loading.classList.add("hidden");
    btnSpinner.classList.add("hidden");
    btnLabel.textContent = "Run Backtest & Train ML";
    runBtn.disabled = false;
  }
});

function renderDashboard(data) {
  const k = data.kpis;
  const mlBoost =
    k.ml_boost_pct !== null
      ? `${k.ml_boost_pct >= 0 ? "+" : ""}${k.ml_boost_pct}%`
      : "N/A";
  const mlSub = k.ml_boost_pct !== null ? `Threshold p≥${k.ml_threshold}` : "Need ≥30 trades";

  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Triggered Trades</div>
      <div class="kpi-val">${k.total_trades}</div>
      <div class="kpi-sub">Active pending fills</div>
    </div>
    <div class="kpi-card accent-green">
      <div class="kpi-label">Best Setup</div>
      <div class="kpi-val" style="color:#10b981;font-size:17px;">${k.best_setup_label}</div>
      <div class="kpi-sub">Opt R:R ${k.best_opt_rr}R</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Overall Win Rate</div>
      <div class="kpi-val">${k.win_rate_pct}%</div>
      <div class="kpi-sub">Across all setups</div>
    </div>
    <div class="kpi-card accent-amber">
      <div class="kpi-label">Avg Max R:R (MFE)</div>
      <div class="kpi-val">${k.avg_max_rr}R</div>
      <div class="kpi-sub">Pre-SL excursion</div>
    </div>
    <div class="kpi-card ${k.net_r_total >= 0 ? "accent-green" : ""}">
      <div class="kpi-label">Net Profit (R)</div>
      <div class="kpi-val" style="color:${k.net_r_total >= 0 ? "#10b981" : "#ef4444"};">${k.net_r_total >= 0 ? "+" : ""}${k.net_r_total}R</div>
      <div class="kpi-sub">${k.net_return_pct >= 0 ? "+" : ""}${k.net_return_pct}% return</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">ML Win Boost</div>
      <div class="kpi-val" style="color:#60a5fa;">${mlBoost}</div>
      <div class="kpi-sub">${mlSub}</div>
    </div>
  `;

  // 1. Setup Matrix
  document.querySelector("#setupTable tbody").innerHTML = data.setup_matrix
    .map(
      (r) => `<tr>
      <td><span class="badge b-${r.setup_type}">${SETUP_BADGE_TEXT[r.setup_type] || r.label}</span></td>
      <td>${r.total_setups}</td>
      <td>${r.trigger_fill_rate_pct}%</td>
      <td>${r.total_trades}</td>
      <td><b>${r.rr_target}R</b></td>
      <td>${r.win_rate_pct}%</td>
      <td>${r.avg_max_rr}R</td>
      <td>${r.median_max_rr}R</td>
      <td style="color:${r.expectancy_r >= 0 ? "#10b981" : "#ef4444"}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
      <td>${r.profit_factor}</td>
      <td style="color:${r.net_r_total >= 0 ? "#10b981" : "#ef4444"}">${r.net_r_total >= 0 ? "+" : ""}${r.net_r_total}R</td>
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
        marker: { color: "#10b981" },
      },
    ],
    { ...DARK_LAYOUT, barmode: "group", title: "Avg Max R:R (MFE) vs. Optimal Target R:R" },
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
    { ...DARK_LAYOUT, title: "Mathematical Expectancy (R) by Setup" },
    { responsive: true }
  );

  // 2. MFE & R:R Curves
  const histTraces = Object.keys(data.max_rr_hist).map((cat) => ({
    name: SETUP_BADGE_TEXT[cat] || cat,
    x: data.max_rr_hist[cat],
    type: "histogram",
    opacity: 0.6,
    marker: { color: SETUP_COLORS[cat] },
    xbins: { start: 0, end: 12, size: 0.5 },
  }));
  Plotly.newPlot(
    "mfeHistChart",
    histTraces,
    { ...DARK_LAYOUT, barmode: "overlay", title: "Max R:R (MFE) Distribution Before SL" },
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
    { ...DARK_LAYOUT, title: "Win Rate (%) vs. Target R:R (1.0 – 10.0)" },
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
    { ...DARK_LAYOUT, title: "Expectancy (R) vs. Target R:R" },
    { responsive: true }
  );

  // 3. Heatmap & Equity Curve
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
    { ...DARK_LAYOUT, title: "Net R Heatmap (Asset × Timeframe)" },
    { responsive: true }
  );

  const eqTraces = data.equity_traces.map((t, idx) => ({
    name: t.name,
    x: t.x,
    y: t.y,
    mode: "lines",
    line: { width: 2.3, color: idx === 0 ? "#3b82f6" : "#10b981" },
  }));
  Plotly.newPlot(
    "equityChart",
    eqTraces,
    { ...DARK_LAYOUT, title: "Cumulative R Equity Curve (Raw vs. ML-Filtered)" },
    { responsive: true }
  );

  // 4. ML Insights
  document.getElementById("mlTitle").textContent =
    k.ml_auc !== null
      ? `Walk-Forward ML Comparison (Classifier AUC=${k.ml_auc} • Regressor MAE=${k.ml_reg_mae}R)`
      : "Walk-Forward ML Comparison";
  document.querySelector("#mlTable tbody").innerHTML = data.ml_comparison
    .map(
      (r) => `<tr>
      <td><b>${r.strategy}</b></td>
      <td>${r.total_trades}</td>
      <td>${r.win_rate_pct}%</td>
      <td>${r.avg_max_rr}R</td>
      <td style="color:${r.expectancy_r >= 0 ? "#10b981" : "#ef4444"}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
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
        marker: { color: "#3b82f6" },
      },
    ],
    { ...DARK_LAYOUT, margin: { t: 44, r: 20, b: 40, l: 170 }, title: "Top ML Feature Importances" },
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
      <td><b>${r.symbol}</b></td>
      <td>${r.timeframe}</td>
      <td><span class="badge b-${r.setup_type}">${SETUP_BADGE_TEXT[r.setup_type] || r.setup_label}</span></td>
      <td class="${r.outcome === "WIN" ? "win-txt" : "loss-txt"}">${r.outcome}</td>
      <td>${r.rr_target}R</td>
      <td>${r.max_rr}R</td>
      <td class="${r.net_r >= 0 ? "win-txt" : "loss-txt"}">${r.net_r >= 0 ? "+" : ""}${r.net_r}R</td>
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

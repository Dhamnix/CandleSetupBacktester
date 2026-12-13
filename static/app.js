const DARK_LAYOUT = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#e2e8f0", family: "JetBrains Mono, monospace", size: 11 },
  xaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.08)" },
  yaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.08)" },
  margin: { t: 44, r: 20, b: 50, l: 55 },
};

let discoveredStrategies = [];
let lastPayload = null;
let lastTradeLog = [];
let activeStrategyFilter = "all";

function hexToRgba(hex, alpha) {
  const clean = (hex || "#3b82f6").replace("#", "");
  const r = parseInt(clean.substring(0, 2), 16) || 59;
  const g = parseInt(clean.substring(2, 4), 16) || 130;
  const b = parseInt(clean.substring(4, 6), 16) || 246;
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function strategyBadgeHtml(name, color) {
  return `<span class="badge" style="background:${hexToRgba(color, 0.16)};color:${color};border:1px solid ${hexToRgba(color, 0.4)};">${name}</span>`;
}

async function initConfig() {
  const [cfgRes, stratRes] = await Promise.all([
    fetch("/api/config"),
    fetch("/api/strategies"),
  ]);
  const cfg = await cfgRes.json();
  const stratData = await stratRes.json();
  discoveredStrategies = stratData.strategies || [];

  // Render Dynamic Strategy Selector grouped by `group`
  const stratContainer = document.getElementById("strategySelector");
  const groups = {};
  discoveredStrategies.forEach((s) => {
    if (!groups[s.group]) groups[s.group] = [];
    groups[s.group].push(s);
  });

  stratContainer.innerHTML = Object.entries(groups)
    .map(
      ([grp, items]) => `
      <div>
        <div class="strat-group-title">${grp}</div>
        <div class="strat-group-list">
          ${items
            .map(
              (s) => `
            <label class="strat-check active" title="${s.description}">
              <input type="checkbox" name="strategy" value="${s.strategy_id}" checked />
              <span class="strat-color-dot" style="background:${s.color};box-shadow:0 0 8px ${s.color};"></span>
              <span>${s.name}</span>
            </label>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");

  stratContainer.addEventListener("change", (e) => {
    if (e.target.name === "strategy") {
      e.target.closest(".strat-check").classList.toggle("active", e.target.checked);
      updateTopBarSummary();
    }
  });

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
  const strats = document.querySelectorAll('input[name="strategy"]:checked').length;
  const coins = document.querySelectorAll('input[name="coin"]:checked').length;
  const custom = document.getElementById("customSymbols").value.split(",").filter((s) => s.trim()).length;
  const tfs = document.querySelectorAll('input[name="tf"]:checked').length;
  const days = document.getElementById("daysSlider").value;
  document.getElementById("configSummary").textContent =
    `${strats} Strategies • ${coins + custom} Assets • ${tfs} Timeframes • ${days} Days`;
}

function setupControls() {
  const selectAllStratBtn = document.getElementById("selectAllStrategiesBtn");
  selectAllStratBtn.addEventListener("click", () => {
    const boxes = document.querySelectorAll('input[name="strategy"]');
    const allChecked = Array.from(boxes).every((b) => b.checked);
    boxes.forEach((b) => {
      b.checked = !allChecked;
      b.closest(".strat-check").classList.toggle("active", b.checked);
    });
    selectAllStratBtn.textContent = allChecked ? "Select All" : "Clear";
    updateTopBarSummary();
  });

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
  btnLabel.textContent = "Running Parallel Pipeline...";
  runBtn.disabled = true;

  try {
    const selectedStrategies = Array.from(
      document.querySelectorAll('input[name="strategy"]:checked')
    ).map((el) => el.value);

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
    formData.append("strategy_ids", JSON.stringify(selectedStrategies));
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

    lastPayload = data;
    lastTradeLog = data.trade_log || [];
    activeStrategyFilter = "all";

    if (data.execution_stats) {
      const badge = document.getElementById("execTimeBadge");
      badge.textContent = `⚡ ${data.execution_stats.elapsed_seconds}s • ${data.execution_stats.charts_count} Charts • ${data.execution_stats.strategies_count} Strategies • ${data.execution_stats.cpu_cores} Cores`;
      badge.classList.remove("hidden");
    }

    document.getElementById("emptyState").classList.add("hidden");
    document.getElementById("resultsContainer").classList.remove("hidden");
    document.getElementById("topExportBtn").disabled = false;

    renderVerdictBanner(data);
    renderScorecardGrid(data);
    renderFilterPillBar(data);
    populateTradeSetupFilter(data);
    renderFilteredViews(data);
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

function renderVerdictBanner(data) {
  const s = data.optimization_summary;
  if (!s) return;
  const el = document.getElementById("verdictBanner");
  const netColor = s.combined_net_r >= 0 ? "#10b981" : "#ef4444";
  const winner = s.winner;

  const pillsHtml = Object.entries(s.per_strategy_best_rr)
    .map(([sid, item]) => {
      const isWin = winner && winner.strategy_id === sid;
      return `<span class="verdict-pill" style="background:${hexToRgba(item.color, 0.14)};color:${item.color};border-color:${hexToRgba(item.color, 0.4)};">${isWin ? "🏆 " : ""}${item.label}: <b>${item.best_rr}R</b></span>`;
    })
    .join("");

  const winnerHtml = winner
    ? `<div class="verdict-stat">
        <span class="verdict-stat-label">#1 Winning Strategy</span>
        <span class="verdict-stat-val" style="color:${winner.color};font-size:17px;">🏆 ${winner.name}</span>
        <span class="verdict-stat-sub">Opt ${winner.rr_target}R • ${winner.net_r_total >= 0 ? "+" : ""}${winner.net_r_total}R (${winner.expectancy_r >= 0 ? "+" : ""}${winner.expectancy_r}R/trade)</span>
      </div>`
    : "";

  el.innerHTML = `
    <div class="verdict-left">
      <span class="verdict-kicker">POST-BACKTEST OPTIMIZATION SUMMARY</span>
      <h3 class="verdict-title">Final Optimization Verdict — Optimal R:R for Maximum Profit</h3>
      <div class="verdict-pills">${pillsHtml}</div>
    </div>
    <div class="verdict-right">
      ${winnerHtml}
      <div class="verdict-stat">
        <span class="verdict-stat-label">Avg Optimal R:R</span>
        <span class="verdict-stat-val" style="color:#60a5fa;">${s.weighted_avg_rr}R</span>
        <span class="verdict-stat-sub">Weighted • Simple Mean: ${s.simple_mean_rr}R</span>
      </div>
      <div class="verdict-stat">
        <span class="verdict-stat-label">Combined Net Profit</span>
        <span class="verdict-stat-val" style="color:${netColor};">${s.combined_net_r >= 0 ? "+" : ""}${s.combined_net_r}R</span>
        <span class="verdict-stat-sub">${s.profitable_strategies_count}/${s.total_strategies_count} Profitable • WR ${s.combined_win_rate_pct}%</span>
      </div>
    </div>
  `;
}

function renderScorecardGrid(data) {
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const grid = document.getElementById("scorecardGrid");
  grid.innerHTML = leaderboard
    .map((entry) => {
      const sid = entry.strategy_id;
      const s = data.strategies[sid];
      const m = s.metrics;
      const mlBoost =
        m.ml_boost_pct !== null && m.ml_boost_pct !== undefined
          ? `${m.ml_boost_pct >= 0 ? "+" : ""}${m.ml_boost_pct}%`
          : "N/A";
      const netColor = m.net_r_total >= 0 ? "#10b981" : "#ef4444";
      const expColor = m.expectancy_r >= 0 ? "#10b981" : "#ef4444";
      const rankBadge = entry.rank === 1 ? "🏆 #1" : `#${entry.rank}`;

      return `
      <div class="strat-card" style="border-top: 3px solid ${s.color};">
        <div class="strat-card-head">
          ${strategyBadgeHtml(`${rankBadge} ${s.name}`, s.color)}
          <span class="strat-opt-rr">Opt ${m.rr_target}R</span>
        </div>
        <div class="strat-metrics">
          <div class="sm-item">
            <span class="sm-label">Triggered Trades</span>
            <span class="sm-val">${m.total_trades} <small style="color:#8b949e;font-weight:400;">(${m.trigger_fill_rate_pct}%)</small></span>
          </div>
          <div class="sm-item">
            <span class="sm-label">Win Rate</span>
            <span class="sm-val">${m.win_rate_pct}%</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">Avg Max R:R</span>
            <span class="sm-val">${m.avg_max_rr}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">Net Profit (R)</span>
            <span class="sm-val" style="color:${netColor}">${m.net_r_total >= 0 ? "+" : ""}${m.net_r_total}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">Expectancy</span>
            <span class="sm-val" style="color:${expColor}">${m.expectancy_r >= 0 ? "+" : ""}${m.expectancy_r}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">ML Win Boost</span>
            <span class="sm-val" style="color:#60a5fa">${mlBoost}</span>
          </div>
        </div>
      </div>`;
    })
    .join("");
}

function renderFilterPillBar(data) {
  const bar = document.getElementById("strategyFilterBar");
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const pills = [
    `<button type="button" class="strat-pill active" data-strategy="all">All Strategies (${leaderboard.length})</button>`,
    ...leaderboard.map(
      (entry) =>
        `<button type="button" class="strat-pill" data-strategy="${entry.strategy_id}" style="border-color:${hexToRgba(entry.color, 0.35)};">${entry.name}</button>`
    ),
  ];
  bar.innerHTML = `<span class="filter-label">Active View:</span>${pills.join("")}`;

  bar.querySelectorAll(".strat-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      bar.querySelectorAll(".strat-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      activeStrategyFilter = pill.dataset.strategy;
      if (lastPayload) renderFilteredViews(lastPayload);
    });
  });
}

function populateTradeSetupFilter(data) {
  const sel = document.getElementById("filterSetup");
  const opts = Object.values(data.strategies).map(
    (s) => `<option value="${s.strategy_id}">${s.name}</option>`
  );
  sel.innerHTML = `<option value="">All Strategies</option>${opts.join("")}`;
}

function renderFilteredViews(data) {
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const filteredBoard =
    activeStrategyFilter === "all"
      ? leaderboard
      : leaderboard.filter((e) => e.strategy_id === activeStrategyFilter);
  const activeKeys = filteredBoard.map((e) => e.strategy_id);

  // 1. Leaderboard Table & Bar Charts
  document.querySelector("#setupTable tbody").innerHTML = filteredBoard
    .map((r) => {
      const rankStr = r.rank === 1 ? "🏆 #1" : `#${r.rank}`;
      return `<tr>
        <td><b>${rankStr}</b></td>
        <td>${strategyBadgeHtml(r.name, r.color)}</td>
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
      </tr>`;
    })
    .join("");

  Plotly.newPlot(
    "setupBarChart",
    [
      {
        name: "Avg Max R:R",
        x: activeKeys.map((k) => data.strategies[k].name),
        y: activeKeys.map((k) => data.strategies[k].metrics.avg_max_rr),
        type: "bar",
        marker: { color: "#3b82f6" },
      },
      {
        name: "Optimal R:R",
        x: activeKeys.map((k) => data.strategies[k].name),
        y: activeKeys.map((k) => data.strategies[k].metrics.rr_target),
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
        x: activeKeys.map((k) => data.strategies[k].name),
        y: activeKeys.map((k) => data.strategies[k].metrics.expectancy_r),
        type: "bar",
        marker: { color: activeKeys.map((k) => data.strategies[k].color) },
      },
    ],
    { ...DARK_LAYOUT, title: "Mathematical Expectancy (R) per Strategy" },
    { responsive: true }
  );

  // 2. Fixed Numeric Histogram Bins for Max R:R (MFE) Distribution
  const binLabels = data.mfe_bin_labels;
  const histTraces = activeKeys.map((k) => ({
    name: data.strategies[k].name,
    x: binLabels,
    y: data.strategies[k].mfe_bins.counts,
    type: "bar",
    marker: { color: data.strategies[k].color },
  }));
  Plotly.newPlot(
    "mfeHistChart",
    histTraces,
    {
      ...DARK_LAYOUT,
      barmode: activeKeys.length > 1 ? "group" : "stack",
      title: "Max R:R (MFE) Distribution Before SL",
      xaxis: {
        ...DARK_LAYOUT.xaxis,
        type: "category",
        categoryorder: "array",
        categoryarray: binLabels,
        title: "Max R:R Bucket",
      },
      yaxis: { ...DARK_LAYOUT.yaxis, title: "Trades" },
    },
    { responsive: true }
  );

  const winTraces = activeKeys.map((k) => ({
    name: data.strategies[k].name,
    x: data.strategies[k].rr_curve.rr,
    y: data.strategies[k].rr_curve.win_rate,
    mode: "lines",
    line: { color: data.strategies[k].color, width: 2.5 },
  }));
  Plotly.newPlot(
    "rrWinChart",
    winTraces,
    { ...DARK_LAYOUT, title: "Win Rate (%) vs. Target R:R (1.0 – 10.0)" },
    { responsive: true }
  );

  const expTraces = activeKeys.map((k) => ({
    name: data.strategies[k].name,
    x: data.strategies[k].rr_curve.rr,
    y: data.strategies[k].rr_curve.expectancy,
    mode: "lines",
    line: { color: data.strategies[k].color, width: 2.5 },
  }));
  Plotly.newPlot(
    "rrExpChart",
    expTraces,
    { ...DARK_LAYOUT, title: "Expectancy (R) vs. Target R:R" },
    { responsive: true }
  );

  // 3. Heatmap & Equity Curves
  const aggMap = new Map();
  activeKeys.forEach((k) => {
    (data.strategies[k].chart_matrix || []).forEach((row) => {
      const id = `${row.symbol}||${row.timeframe}`;
      aggMap.set(id, (aggMap.get(id) || 0) + row.net_r_total);
    });
  });
  const syms = Array.from(new Set(Array.from(aggMap.keys()).map((x) => x.split("||")[0]))).sort();
  const tfs = Array.from(new Set(Array.from(aggMap.keys()).map((x) => x.split("||")[1])));
  const z = syms.map((s) => tfs.map((tf) => Number((aggMap.get(`${s}||${tf}`) || 0).toFixed(2))));

  Plotly.newPlot(
    "heatmapChart",
    [{ z, x: tfs, y: syms, type: "heatmap", colorscale: "RdYlGn", zmid: 0 }],
    {
      ...DARK_LAYOUT,
      title:
        activeStrategyFilter === "all"
          ? "Net R Heatmap Across Selected Strategies"
          : `${data.strategies[activeStrategyFilter].name} — Net R Heatmap`,
    },
    { responsive: true }
  );

  let eqTraces = [];
  if (activeStrategyFilter === "all") {
    eqTraces = activeKeys.flatMap((k) => {
      const rawTrace = data.strategies[k].equity_traces[0];
      if (!rawTrace) return [];
      return [
        {
          name: rawTrace.name,
          x: rawTrace.x,
          y: rawTrace.y,
          mode: "lines",
          line: { width: 2.2, color: data.strategies[k].color },
        },
      ];
    });
  } else {
    eqTraces = data.strategies[activeStrategyFilter].equity_traces.map((t, idx) => ({
      name: t.name,
      x: t.x,
      y: t.y,
      mode: "lines",
      line: { width: 2.4, color: idx === 0 ? "#3b82f6" : "#10b981" },
    }));
  }

  Plotly.newPlot(
    "equityChart",
    eqTraces,
    {
      ...DARK_LAYOUT,
      title:
        activeStrategyFilter === "all"
          ? "Independent Strategy Cumulative R Equity Curves"
          : `${data.strategies[activeStrategyFilter].name} — Raw vs. ML-Filtered OOS Equity`,
    },
    { responsive: true }
  );

  // 4. Independent ML Insights
  const mlRows = [];
  const mlTitleParts = [];
  let featImpData = { features: [], scores: [] };

  activeKeys.forEach((k) => {
    const strat = data.strategies[k];
    const ml = strat.ml;
    if (!ml) return;
    mlTitleParts.push(`${strat.name} AUC=${ml.auc} (MAE=${ml.reg_mae}R)`);
    ml.comparison.forEach((r) => {
      mlRows.push({ stratName: strat.name, stratColor: strat.color, ...r });
    });
    if (activeStrategyFilter !== "all" || featImpData.features.length === 0) {
      featImpData = ml.feature_importances;
    }
  });

  document.getElementById("mlTitle").textContent =
    mlTitleParts.length > 0
      ? `Independent Walk-Forward ML (${mlTitleParts.join(" • ")})`
      : "Walk-Forward ML (Need ≥ 25 trades per strategy)";

  document.querySelector("#mlTable tbody").innerHTML = mlRows
    .map(
      (r) => `<tr>
      <td>${strategyBadgeHtml(r.stratName, r.stratColor)} <b style="margin-left:6px;">${r.strategy}</b></td>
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
        x: featImpData.scores,
        y: featImpData.features,
        type: "bar",
        orientation: "h",
        marker: {
          color:
            activeStrategyFilter === "all"
              ? "#3b82f6"
              : data.strategies[activeStrategyFilter].color,
        },
      },
    ],
    {
      ...DARK_LAYOUT,
      margin: { t: 44, r: 20, b: 40, l: 170 },
      title:
        activeStrategyFilter === "all"
          ? "Top ML Feature Importances"
          : `${data.strategies[activeStrategyFilter].name} — Top ML Feature Importances`,
    },
    { responsive: true }
  );

  document.getElementById("filterSetup").value =
    activeStrategyFilter === "all" ? "" : activeStrategyFilter;
  renderTradeTable();
}

function renderTradeTable() {
  const q = document.getElementById("filterSearch").value.toLowerCase();
  const s = document.getElementById("filterSetup").value;
  const o = document.getElementById("filterOutcome").value;

  const filtered = lastTradeLog.filter(
    (r) =>
      (!q || r.symbol.toLowerCase().includes(q) || r.timeframe.toLowerCase().includes(q)) &&
      (!s || r.strategy_id === s) &&
      (!o || r.outcome === o)
  );

  document.querySelector("#tradeTable tbody").innerHTML = filtered
    .map(
      (r) => `<tr>
      <td>${r.entry_time}</td>
      <td><b>${r.symbol}</b></td>
      <td>${r.timeframe}</td>
      <td>${strategyBadgeHtml(r.strategy_name, r.color)}</td>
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
  const rowsToExport =
    activeStrategyFilter === "all"
      ? lastTradeLog
      : lastTradeLog.filter((r) => r.strategy_id === activeStrategyFilter);
  if (!rowsToExport.length) return;
  const headers = Object.keys(rowsToExport[0]);
  const rows = [
    headers.join(","),
    ...rowsToExport.map((r) => headers.map((h) => JSON.stringify(r[h] ?? "")).join(",")),
  ];
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download =
    activeStrategyFilter === "all"
      ? "trades_report.csv"
      : `trades_${activeStrategyFilter}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

initConfig();
setupControls();

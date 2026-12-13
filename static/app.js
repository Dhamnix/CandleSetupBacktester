const TRANSLATIONS = {
  en: {
    brandSub: "Setup + Momentum Filter | Dhamnix",
    strategiesLabel: "Strategies (Auto-Discovered)",
    clearBtn: "Clear",
    selectAllBtn: "Select All",
    coinsLabel: "Coins / Assets",
    selectAllCoins: "Select All (10)",
    customPairsPlaceholder: "Custom pairs: SUI/USDT, PEPE/USDT",
    dropCsvTitle: "Drop custom OHLCV .csv here or click to browse",
    timeframesLabel: "Timeframes",
    durationLabel: "Backtest Duration",
    daysUnit: "DAYS",
    tuningSummary: "Strategy & Execution Tuning",
    paramMainWick: "main_wick_mult",
    paramOppWick: "opp_wick_max",
    paramSlopeBars: "slope_bars",
    paramMaxWait: "max_trigger_wait_bars",
    paramFee: "Taker Fee (%)",
    paramMlThresh: "ML Threshold (0.50–0.80)",
    paramMlModel: "ML Model",
    forceRefreshLabel: "Force Re-Download",
    autoTuneLabel: "Advanced Parameter Auto-Tune (Grid/Random Search)",
    runBtn: "Run Backtest & Train ML",
    runningBtn: "Running Parallel Pipeline...",
    ccxtReady: "CCXT Ready",
    exportCsv: "Export CSV",
    downloadCsv: "Download CSV",
    loadingTitle: "Executing Quant Pipeline...",
    loadingSub: "Fetching/caching OHLCV candles, computing MFE (max_rr), sweeping R:R (1.0–10.0), and training Walk-Forward ML.",
    heroKicker: "PINE SCRIPT V6 • PENDING-TRIGGER ENGINE • WALK-FORWARD ML",
    heroTitle: "Ready to Research",
    heroDesc: "Select your strategies, assets, timeframes, and lookback window in the terminal sidebar, or launch the default benchmark immediately.",
    cardGreenTitle: "LONG GREEN",
    cardGreenDesc: "Bullish hammer candle with lower wick ≥ 2× body, SMA7 inside lower wick & rising slope.",
    cardYellowLongTitle: "LONG YELLOW",
    cardYellowLongDesc: "Bearish candle meeting full long wick & SMA7 support criteria — tracked separately.",
    cardRedShortTitle: "SHORT RED",
    cardRedShortDesc: "Bearish shooting star with upper wick ≥ 2× body, SMA7 inside upper wick & falling slope.",
    cardYellowShortTitle: "SHORT YELLOW",
    cardYellowShortDesc: "Bullish candle meeting full short upper-wick & SMA7 resistance criteria.",
    quickRunBtn: "Quick Run Default (BTC/ETH/SOL • 1h/4h)",
    tabLeaderboard: "Strategy Leaderboard & Matrix",
    tabMfe: "Max R:R & Expectancy Curves",
    tabHeatmap: "Strategy × Coin × TF Matrix",
    tabMl: "ML Insights & Feature Importance",
    tabTrades: "Trade Log Explorer",
    gmTitle: "Granular Matrix (Strategy × Coin × TF)",
    gmSortBy: "Sort By:",
    sortNetProfit: "Net Profit (R)",
    sortOptRR: "Optimal R:R",
    sortWinRate: "Win Rate %",
    sortAvgMfe: "Avg Max R:R",
    sortExpectancy: "Expectancy R",
    minTrades0: "Min Trades: All (≥0)",
    minTrades3: "Min Trades: ≥ 3",
    minTrades5: "Min Trades: ≥ 5",
    minTrades10: "Min Trades: ≥ 10",
    minTrades20: "Min Trades: ≥ 20",
    gmProfitableOnly: "Profitable Only (Net > 0)",
    exportMatrixCsv: "Export Matrix CSV",
    optAllSymbols: "All Coins",
    optAllTfs: "All TFs",
    thTradesFill: "Trades (Fill %)",
    thMaxDDR: "Max DD (R)",
    leaderboardTitle: "Global Strategy Leaderboard (Ranked by Net Profit R & Expectancy)",
    leaderboardSub: "Independent Bankrolls • Optimal R:R (1.0–10.0)",
    mlTitleDefault: "Walk-Forward ML Comparison",
    mlSub: "TimeSeriesSplit with Exit-Time Purging",
    searchPlaceholder: "Search symbol or TF...",
    optAllStrategies: "All Strategies",
    optAllOutcomes: "All Outcomes",
    optWin: "WIN",
    optLoss: "LOSS",
    thRank: "Rank",
    thStrategy: "Strategy",
    thSetups: "Setups",
    thCanceled: "Canceled (SL Pre-Trigger)",
    thFillRate: "Fill Rate",
    thActive: "Active",
    thOptRR: "Opt R:R",
    thWinRate: "Win %",
    thAvgMaxRR: "Avg Max R:R",
    thMedMaxRR: "Med Max R:R",
    thExpectancy: "Expectancy",
    thPF: "Profit Factor",
    thNetR: "Net R",
    thTrades: "Trades",
    thMaxDD: "Max DD %",
    thReturnPct: "Return %",
    thEntryTime: "Entry Time",
    thSymbol: "Symbol",
    thTF: "TF",
    thOutcome: "Outcome",
    thTargetRR: "Target R:R",
    thMaxRR: "Max R:R",
    thMlProb: "ML Prob",
    thPredMaxRR: "Pred Max R:R",
    verdictKicker: "POST-BACKTEST OPTIMIZATION SUMMARY",
    verdictTitle: "Final Optimization Verdict — Optimal R:R for Maximum Profit",
    verdictWinner: "#1 Winning Strategy",
    verdictAvgRR: "Recommended Avg R:R",
    verdictNetProfit: "Combined Max Net Profit",
    verdictWeightedSimple: "Weighted • Simple Mean",
    verdictProfitable: "Profitable",
    verdictWR: "Win Rate",
    activeView: "Active View:",
    allStrategiesPill: "All Strategies",
    lblTriggeredTrades: "Triggered Trades",
    lblWinRate: "Win Rate",
    lblAvgMaxRR: "Avg Max R:R (MFE)",
    lblNetProfit: "Net Profit (R)",
    lblExpectancy: "Expectancy",
    lblMlBoost: "ML Win Boost",
    applyBestParams: "Apply Best Params",
    appliedParamsMsg: "Applied winning strategy parameters to sidebar!",
    chartAvgVsOpt: "Avg Max R:R (MFE) vs. Optimal Target R:R",
    chartExpPerStrat: "Mathematical Expectancy (R) per Strategy",
    chartMfeDist: "Max R:R (MFE) Distribution Before SL",
    chartMfeBucket: "Max R:R Bucket",
    chartTrades: "Trades",
    chartWinVsRR: "Win Rate (%) vs. Target R:R (1.0 – 10.0)",
    chartExpVsRR: "Expectancy (R) vs. Target R:R",
    chartHeatmapAll: "Net R Heatmap Across Selected Strategies",
    chartHeatmapSingle: "Net R Heatmap",
    chartEquityAll: "Independent Strategy Cumulative R Equity Curves",
    chartEquitySingle: "Raw vs. ML-Filtered OOS Equity",
    chartFeatImp: "Top ML Feature Importances",
    summaryFmt: (s, c, t, d) => `${s} Strategies • ${c} Assets • ${t} Timeframes • ${d} Days`,
    execFmt: (e) => `${e.elapsed_seconds}s • ${e.charts_count} Charts • ${e.strategies_count} Strategies • ${e.cpu_cores} Cores`,
  },
  fa: {
    brandSub: "فیلتر مومنتوم و ستاپ کندلی | Dhamnix",
    strategiesLabel: "استراتژی‌ها (شناسایی خودکار)",
    clearBtn: "پاک کردن",
    selectAllBtn: "انتخاب همه",
    coinsLabel: "رمزارزها / دارایی‌ها",
    selectAllCoins: "انتخاب همه (۱۰)",
    customPairsPlaceholder: "جفت‌ارز دلخواه: SUI/USDT, PEPE/USDT",
    dropCsvTitle: "فایل CSV دلخواه را اینجا بکشید یا کلیک کنید",
    timeframesLabel: "تایم‌فریم‌ها",
    durationLabel: "بازه زمانی بکتست",
    daysUnit: "روز",
    tuningSummary: "تنظیمات استراتژی و اجرا",
    paramMainWick: "ضریب شدوی اصلی (main_wick_mult)",
    paramOppWick: "حداکثر شدوی مخالف (opp_wick_max)",
    paramSlopeBars: "تعداد کندل شیب (slope_bars)",
    paramMaxWait: "حداکثر انتظار تریگر (بار)",
    paramFee: "کارمزد تیکر (%)",
    paramMlThresh: "آستانه اطمینان ML",
    paramMlModel: "مدل یادگیری ماشین",
    forceRefreshLabel: "دانلود مجدد داده‌ها",
    autoTuneLabel: "تست پیشرفته و بهینه‌سازی خودکار پارامترها",
    runBtn: "اجرای بکتست و آموزش هوش مصنوعی",
    runningBtn: "در حال اجرای موازی...",
    ccxtReady: "CCXT آماده",
    exportCsv: "خروجی CSV",
    downloadCsv: "دانلود CSV",
    loadingTitle: "در حال اجرای پایپ‌لاین کوانت...",
    loadingSub: "دریافت کندل‌ها، محاسبه MFE (max_rr)، بهینه‌سازی R:R و آموزش مدل Walk-Forward ML.",
    heroKicker: "پاین اسکریپت ۶ • موتور سفارش شرطی • یادگیری ماشین سری زمانی",
    heroTitle: "آماده برای تحلیل و تحقیق",
    heroDesc: "استراتژی‌ها، رمزارزها، تایم‌فریم‌ها و بازه زمانی را از منوی کناری انتخاب کنید یا تست پیش‌فرض را فوراً اجرا نمایید.",
    cardGreenTitle: "لانگ باکس سبز",
    cardGreenDesc: "کندل صعودی با شدوی پایینی ≥ ۲ برابر بدنه، SMA7 داخل شدوی پایینی و شیب صعودی.",
    cardYellowLongTitle: "لانگ باکس زرد",
    cardYellowLongDesc: "کندل نزولی با همان شروط شدوی پایینی و حمایت SMA7 — تحلیل مستقل.",
    cardRedShortTitle: "شرت باکس قرمز",
    cardRedShortDesc: "کندل نزولی با شدوی بالایی ≥ ۲ برابر بدنه، SMA7 داخل شدوی بالایی و شیب نزولی.",
    cardYellowShortTitle: "شرت باکس زرد",
    cardYellowShortDesc: "کندل صعودی با همان شروط شدوی بالایی و مقاومت SMA7.",
    quickRunBtn: "اجرای سریع پیش‌فرض (BTC/ETH/SOL • 1h/4h)",
    tabLeaderboard: "جدول رتبه‌بندی و ماتریس استراتژی‌ها",
    tabMfe: "توزیع Max R:R و منحنی امید ریاضی",
    tabHeatmap: "ماتریس استراتژی × ارز × تایم‌فریم",
    tabMl: "تحلیل ML و اهمیت ویژگی‌ها",
    tabTrades: "کاوشگر معاملات و خروجی",
    gmTitle: "ماتریس جامع (استراتژی × ارز × تایم‌فریم)",
    gmSortBy: "مرتب‌سازی:",
    sortNetProfit: "سود خالص (R)",
    sortOptRR: "R:R بهینه",
    sortWinRate: "وین‌ریت %",
    sortAvgMfe: "میانگین Max R:R",
    sortExpectancy: "امید ریاضی",
    minTrades0: "حداقل معامله: همه (≥۰)",
    minTrades3: "حداقل معامله: ≥ ۳",
    minTrades5: "حداقل معامله: ≥ ۵",
    minTrades10: "حداقل معامله: ≥ ۱۰",
    minTrades20: "حداقل معامله: ≥ ۲۰",
    gmProfitableOnly: "فقط سودده‌ها (Net > 0)",
    exportMatrixCsv: "خروجی CSV ماتریس",
    optAllSymbols: "همه ارزها",
    optAllTfs: "همه تایم‌فریم‌ها",
    thTradesFill: "معاملات (نرخ پر شدن)",
    thMaxDDR: "حداکثر افت (R)",
    leaderboardTitle: "رتبه‌بندی جامع استراتژی‌ها (بر اساس سود خالص R و امید ریاضی)",
    leaderboardSub: "سرمایه مستقل برای هر استراتژی • R:R بهینه (۱.۰ تا ۱۰.۰)",
    mlTitleDefault: "مقایسه یادگیری ماشین Walk-Forward",
    mlSub: "اعتبارسنجی TimeSeriesSplit با حذف نشت آینده",
    searchPlaceholder: "جستجوی نماد یا تایم‌فریم...",
    optAllStrategies: "همه استراتژی‌ها",
    optAllOutcomes: "همه نتایج",
    optWin: "سود (WIN)",
    optLoss: "ضرر (LOSS)",
    thRank: "رتبه",
    thStrategy: "استراتژی",
    thSetups: "کل ستاپ‌ها",
    thCanceled: "لغو (SL پیش از ورود)",
    thFillRate: "نرخ فعال‌سازی",
    thActive: "معاملات فعال",
    thOptRR: "R:R بهینه",
    thWinRate: "وین‌ریت %",
    thAvgMaxRR: "میانگین Max R:R",
    thMedMaxRR: "میانه Max R:R",
    thExpectancy: "امید ریاضی",
    thPF: "ضریب سود",
    thNetR: "سود خالص (R)",
    thTrades: "تعداد",
    thMaxDD: "حداکثر افت %",
    thReturnPct: "بازدهی %",
    thEntryTime: "زمان ورود",
    thSymbol: "نماد",
    thTF: "تایم‌فریم",
    thOutcome: "نتیجه",
    thTargetRR: "R:R هدف",
    thMaxRR: "Max R:R",
    thMlProb: "احتمال ML",
    thPredMaxRR: "پیش‌بینی Max R:R",
    verdictKicker: "خلاصه نهایی بهینه‌سازی پس از بکتست",
    verdictTitle: "نتیجه نهایی بهینه‌سازی — میانگین R:R بهینه برای حداکثر سود",
    verdictWinner: "استراتژی برتر (#۱)",
    verdictAvgRR: "میانگین R:R بهینه پیشنهادی",
    verdictNetProfit: "سود خالص تجمیعی",
    verdictWeightedSimple: "وزنی • میانگین ساده",
    verdictProfitable: "سودده",
    verdictWR: "وین‌ریت کل",
    activeView: "نمای فعال:",
    allStrategiesPill: "همه استراتژی‌ها",
    lblTriggeredTrades: "معاملات فعال‌شده",
    lblWinRate: "وین‌ریت",
    lblAvgMaxRR: "میانگین حداکثر R:R",
    lblNetProfit: "سود خالص (R)",
    lblExpectancy: "امید ریاضی",
    lblMlBoost: "بهبود وین‌ریت با ML",
    applyBestParams: "اعمال بهترین پارامترها",
    appliedParamsMsg: "بهترین پارامترهای استراتژی برتر در پنل اعمال شد!",
    chartAvgVsOpt: "میانگین Max R:R (MFE) در برابر R:R بهینه",
    chartExpPerStrat: "امید ریاضی هر معامله (R) به تفکیک استراتژی",
    chartMfeDist: "توزیع Max R:R (MFE) پیش از حد ضرر",
    chartMfeBucket: "بازه Max R:R",
    chartTrades: "تعداد معاملات",
    chartWinVsRR: "وین‌ریت (%) در برابر R:R هدف (۱.۰ – ۱۰.۰)",
    chartExpVsRR: "امید ریاضی (R) در برابر R:R هدف",
    chartHeatmapAll: "نقشه حرارتی سود خالص (R) در همه استراتژی‌ها",
    chartHeatmapSingle: "نقشه حرارتی سود خالص (R)",
    chartEquityAll: "منحنی رشد سرمایه مستقل هر استراتژی (R)",
    chartEquitySingle: "منحنی سرمایه خام در برابر فیلتر ML",
    chartFeatImp: "مهم‌ترین ویژگی‌های مدل یادگیری ماشین",
    summaryFmt: (s, c, t, d) => `${s} استراتژی • ${c} دارایی • ${t} تایم‌فریم • ${d} روز`,
    execFmt: (e) => `${e.elapsed_seconds} ثانیه • ${e.charts_count} چارت • ${e.strategies_count} استراتژی • ${e.cpu_cores} هسته`,
  },
};

const STRATEGY_NAME_FA = {
  setup_long_green: "لانگ باکس سبز",
  setup_long_yellow: "لانگ باکس زرد",
  setup_short_red: "شرت باکس قرمز",
  setup_short_yellow: "شرت باکس زرد",
};

const DARK_LAYOUT = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: { color: "#9ca3af", family: "Inter, sans-serif", size: 11.5 },
  title: { font: { color: "#e6e8ec", size: 13.5, family: "Inter, sans-serif" } },
  xaxis: {
    gridcolor: "rgba(255,255,255,0.04)",
    zerolinecolor: "rgba(255,255,255,0.08)",
    tickfont: { family: "JetBrains Mono, monospace", size: 10.5 },
  },
  yaxis: {
    gridcolor: "rgba(255,255,255,0.04)",
    zerolinecolor: "rgba(255,255,255,0.08)",
    tickfont: { family: "JetBrains Mono, monospace", size: 10.5 },
  },
  margin: { t: 44, r: 20, b: 48, l: 55 },
};

let currentLang = localStorage.getItem("candle_lang") === "fa" ? "fa" : "en";
let discoveredStrategies = [];
let lastPayload = null;
let lastTradeLog = [];
let activeStrategyFilter = "all";
let gmSortCol = "net_profit_r";
let gmSortDir = "desc";
let lastFilteredMatrix = [];

function t(key) {
  return (TRANSLATIONS[currentLang] && TRANSLATIONS[currentLang][key]) || TRANSLATIONS.en[key] || key;
}

function stratDisplayName(sid, fallbackName) {
  if (currentLang === "fa" && STRATEGY_NAME_FA[sid]) {
    return STRATEGY_NAME_FA[sid];
  }
  return fallbackName || sid;
}

function applyLanguage(lang) {
  currentLang = lang === "fa" ? "fa" : "en";
  localStorage.setItem("candle_lang", currentLang);
  document.documentElement.lang = currentLang;
  document.documentElement.dir = currentLang === "fa" ? "rtl" : "ltr";

  document.querySelectorAll(".lang-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.lang === currentLang);
  });

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (TRANSLATIONS[currentLang][key] !== undefined) {
      el.textContent = t(key);
    }
  });

  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (TRANSLATIONS[currentLang][key] !== undefined) {
      el.placeholder = t(key);
    }
  });

  // Update dynamic strategy names in sidebar
  document.querySelectorAll(".strat-name-span").forEach((el) => {
    el.textContent = stratDisplayName(el.dataset.sid, el.dataset.orig);
  });

  updateSliderFill();
  updateTopBarSummary();

  if (lastPayload) {
    if (lastPayload.execution_stats) {
      document.getElementById("execTimeBadge").textContent = t("execFmt")(lastPayload.execution_stats);
    }
    renderVerdictBanner(lastPayload);
    renderScorecardGrid(lastPayload);
    renderFilterPillBar(lastPayload);
    populateTradeSetupFilter(lastPayload);
    populateGranularFilters(lastPayload);
    renderFilteredViews(lastPayload);
  }
}

function hexToRgba(hex, alpha) {
  const clean = (hex || "#3b82f6").replace("#", "");
  const r = parseInt(clean.substring(0, 2), 16) || 59;
  const g = parseInt(clean.substring(2, 4), 16) || 130;
  const b = parseInt(clean.substring(4, 6), 16) || 246;
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function strategyBadgeHtml(name, color) {
  return `<span class="strat-inline"><span class="strat-color-dot" style="background:${color};"></span><span>${name}</span></span>`;
}

async function initConfig() {
  const [cfgRes, stratRes] = await Promise.all([
    fetch("/api/config"),
    fetch("/api/strategies"),
  ]);
  const cfg = await cfgRes.json();
  const stratData = await stratRes.json();
  discoveredStrategies = stratData.strategies || [];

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
              <span class="strat-name-span" data-sid="${s.strategy_id}" data-orig="${s.name}">${stratDisplayName(s.strategy_id, s.name)}</span>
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

  applyLanguage(currentLang);
}

function updateSliderFill() {
  const slider = document.getElementById("daysSlider");
  const pct = ((slider.value - slider.min) / (slider.max - slider.min)) * 100;
  slider.style.setProperty("--slider-pct", `${pct.toFixed(1)}%`);
  document.getElementById("daysValue").textContent = `${slider.value} ${t("daysUnit")}`;
}

function updateTopBarSummary() {
  const strats = document.querySelectorAll('input[name="strategy"]:checked').length;
  const coins = document.querySelectorAll('input[name="coin"]:checked').length;
  const custom = document.getElementById("customSymbols").value.split(",").filter((s) => s.trim()).length;
  const tfs = document.querySelectorAll('input[name="tf"]:checked').length;
  const days = document.getElementById("daysSlider").value;
  document.getElementById("configSummary").textContent = t("summaryFmt")(strats, coins + custom, tfs, days);
}

function setupControls() {
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyLanguage(btn.dataset.lang));
  });

  const selectAllStratBtn = document.getElementById("selectAllStrategiesBtn");
  selectAllStratBtn.addEventListener("click", () => {
    const boxes = document.querySelectorAll('input[name="strategy"]');
    const allChecked = Array.from(boxes).every((b) => b.checked);
    boxes.forEach((b) => {
      b.checked = !allChecked;
      b.closest(".strat-check").classList.toggle("active", b.checked);
    });
    selectAllStratBtn.textContent = allChecked ? t("selectAllBtn") : t("clearBtn");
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
    selectAllBtn.textContent = allChecked ? t("selectAllCoins") : t("clearBtn");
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

  document.querySelectorAll(".gm-sort-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      const col = pill.dataset.sort;
      if (gmSortCol === col) {
        gmSortDir = gmSortDir === "desc" ? "asc" : "desc";
      } else {
        gmSortCol = col;
        gmSortDir = "desc";
      }
      renderGranularMatrix();
    });
  });

  document.querySelectorAll("#granularTable th.sortable").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.sort;
      if (gmSortCol === col) {
        gmSortDir = gmSortDir === "desc" ? "asc" : "desc";
      } else {
        gmSortCol = col;
        gmSortDir = "desc";
      }
      renderGranularMatrix();
    });
  });

  ["gmFilterStrategy", "gmFilterSymbol", "gmFilterTf", "gmMinTrades", "gmProfitableOnly"].forEach((id) => {
    document.getElementById(id).addEventListener("change", renderGranularMatrix);
  });

  document.getElementById("exportMatrixCsvBtn").addEventListener("click", downloadMatrixCSV);
  document.getElementById("downloadCsvBtn").addEventListener("click", downloadCSV);
  document.getElementById("topExportBtn").addEventListener("click", downloadCSV);
  document.getElementById("quickRunBtn").addEventListener("click", () => {
    document.getElementById("backtestForm").requestSubmit();
  });
}

function updateProgressUI(pct, message) {
  document.getElementById("progressBarFill").style.width = `${pct}%`;
  document.getElementById("progressPct").textContent = `${pct}%`;
  if (message) {
    document.getElementById("progressStageText").textContent = message;
  }
}

function applyBestParamsToSidebar(params) {
  if (!params) return;
  if (params.main_wick_mult !== undefined) document.getElementById("mainWickMult").value = params.main_wick_mult;
  if (params.opp_wick_max !== undefined) document.getElementById("oppWickMax").value = params.opp_wick_max;
  if (params.slope_bars !== undefined) document.getElementById("slopeBars").value = params.slope_bars;
  if (params.max_trigger_wait_bars !== undefined) document.getElementById("maxWaitBars").value = params.max_trigger_wait_bars;
  const warnBanner = document.getElementById("warningBanner");
  warnBanner.textContent = t("appliedParamsMsg");
  warnBanner.classList.remove("hidden");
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
  updateProgressUI(2, t("loadingTitle"));
  loading.classList.remove("hidden");
  btnSpinner.classList.remove("hidden");
  btnLabel.textContent = t("runningBtn");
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
    formData.append("auto_tune", document.getElementById("autoTuneToggle").checked);

    const files = document.getElementById("customFiles").files;
    for (const file of files) {
      formData.append("custom_files", file);
    }

    const startResp = await fetch("/api/start-backtest", { method: "POST", body: formData });
    const startData = await startResp.json();
    if (!startResp.ok) {
      throw new Error(startData.detail || "Failed to start backtest job");
    }

    const jobId = startData.job_id;
    let data = null;

    while (true) {
      await new Promise((r) => setTimeout(r, 400));
      const progResp = await fetch(`/api/progress/${jobId}`);
      const prog = await progResp.json();
      if (!progResp.ok) {
        throw new Error(prog.detail || "Progress polling failed");
      }
      const msg = currentLang === "fa" ? prog.message_fa : prog.message_en;
      updateProgressUI(prog.percent ?? 0, msg);

      if (prog.status === "done") {
        data = prog.result;
        break;
      }
      if (prog.status === "error") {
        throw new Error(prog.error || "Backtest job failed");
      }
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
      badge.textContent = t("execFmt")(data.execution_stats);
      badge.classList.remove("hidden");
    }

    document.getElementById("emptyState").classList.add("hidden");
    document.getElementById("resultsContainer").classList.remove("hidden");
    document.getElementById("topExportBtn").disabled = false;

    renderVerdictBanner(data);
    renderScorecardGrid(data);
    renderFilterPillBar(data);
    populateTradeSetupFilter(data);
    populateGranularFilters(data);
    renderFilteredViews(data);
  } catch (err) {
    errBanner.textContent = `Error: ${err.message}`;
    errBanner.classList.remove("hidden");
  } finally {
    loading.classList.add("hidden");
    btnSpinner.classList.add("hidden");
    btnLabel.textContent = t("runBtn");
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
      const dName = stratDisplayName(sid, item.label);
      return `<span class="verdict-pill"><span class="strat-color-dot" style="background:${item.color};"></span><span>${dName}:</span><b class="ltr-num">${item.best_rr}R</b></span>`;
    })
    .join("");

  const winnerHtml = winner
    ? `<div class="verdict-stat">
        <span class="verdict-stat-label">${t("verdictWinner")}</span>
        <span class="verdict-stat-val" style="font-size:16px;"><span class="strat-inline"><span class="strat-color-dot" style="background:${winner.color};"></span><span>${stratDisplayName(winner.strategy_id, winner.name)}</span></span></span>
        <span class="verdict-stat-sub ltr-num">Opt ${winner.rr_target}R • ${winner.net_r_total >= 0 ? "+" : ""}${winner.net_r_total}R (${winner.expectancy_r >= 0 ? "+" : ""}${winner.expectancy_r}R/trade)</span>
        ${winner.best_params ? `<button type="button" id="applyBestParamsBtn" class="btn-apply-params">${t("applyBestParams")}</button>` : ""}
      </div>`
    : "";

  el.innerHTML = `
    <div class="verdict-left">
      <span class="verdict-kicker">${t("verdictKicker")}</span>
      <h3 class="verdict-title">${t("verdictTitle")}</h3>
      <div class="verdict-pills">${pillsHtml}</div>
    </div>
    <div class="verdict-right">
      ${winnerHtml}
      <div class="verdict-stat">
        <span class="verdict-stat-label">${t("verdictAvgRR")}</span>
        <span class="verdict-stat-val ltr-num" style="color:#60a5fa;">${s.weighted_avg_rr}R</span>
        <span class="verdict-stat-sub ltr-num">${t("verdictWeightedSimple")}: ${s.simple_mean_rr}R</span>
      </div>
      <div class="verdict-stat">
        <span class="verdict-stat-label">${t("verdictNetProfit")}</span>
        <span class="verdict-stat-val ltr-num" style="color:${netColor};">${s.combined_net_r >= 0 ? "+" : ""}${s.combined_net_r}R</span>
        <span class="verdict-stat-sub">${s.profitable_strategies_count}/${s.total_strategies_count} ${t("verdictProfitable")} • ${t("verdictWR")} ${s.combined_win_rate_pct}%</span>
      </div>
    </div>
  `;

  const applyBtn = document.getElementById("applyBestParamsBtn");
  if (applyBtn && winner && winner.best_params) {
    applyBtn.addEventListener("click", () => applyBestParamsToSidebar(winner.best_params));
  }
}

function renderScorecardGrid(data) {
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const grid = document.getElementById("scorecardGrid");
  grid.innerHTML = leaderboard
    .map((entry) => {
      const sid = entry.strategy_id;
      const s = data.strategies[sid];
      const m = s.metrics;
      const dName = stratDisplayName(sid, s.name);
      const mlBoost =
        m.ml_boost_pct !== null && m.ml_boost_pct !== undefined
          ? `${m.ml_boost_pct >= 0 ? "+" : ""}${m.ml_boost_pct}%`
          : "N/A";
      const netColor = m.net_r_total >= 0 ? "var(--pos)" : "var(--neg)";
      const expColor = m.expectancy_r >= 0 ? "var(--pos)" : "var(--neg)";
      const rankTag = `<span class="rank-tag ${entry.rank === 1 ? "top" : ""}">#${entry.rank}</span>`;

      return `
      <div class="strat-card">
        <div class="strat-card-head">
          <span class="strat-name-wrap"><span class="strat-color-dot" style="background:${s.color};"></span><span>${dName}</span>${rankTag}</span>
          <span class="strat-opt-rr">${m.rr_target}R</span>
        </div>
        <div class="strat-metrics">
          <div class="sm-item">
            <span class="sm-label">${t("lblTriggeredTrades")}</span>
            <span class="sm-val">${m.total_trades} <small style="color:#8b949e;font-weight:400;">(${m.trigger_fill_rate_pct}%)</small></span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblWinRate")}</span>
            <span class="sm-val">${m.win_rate_pct}%</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblAvgMaxRR")}</span>
            <span class="sm-val">${m.avg_max_rr}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblNetProfit")}</span>
            <span class="sm-val" style="color:${netColor}">${m.net_r_total >= 0 ? "+" : ""}${m.net_r_total}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblExpectancy")}</span>
            <span class="sm-val" style="color:${expColor}">${m.expectancy_r >= 0 ? "+" : ""}${m.expectancy_r}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblMlBoost")}</span>
            <span class="sm-val" style="color:#60a5fa">${mlBoost}</span>
          </div>
        </div>
        ${s.best_params ? `<div class="best-params-row">wick:${s.best_params.main_wick_mult} • opp:${s.best_params.opp_wick_max} • slope:${s.best_params.slope_bars} • wait:${s.best_params.max_trigger_wait_bars} • Opt:${m.rr_target}R</div>` : ""}
      </div>`;
    })
    .join("");
}

function renderFilterPillBar(data) {
  const bar = document.getElementById("strategyFilterBar");
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const pills = [
    `<button type="button" class="strat-pill ${activeStrategyFilter === "all" ? "active" : ""}" data-strategy="all">${t("allStrategiesPill")} (${leaderboard.length})</button>`,
    ...leaderboard.map(
      (entry) =>
        `<button type="button" class="strat-pill ${activeStrategyFilter === entry.strategy_id ? "active" : ""}" data-strategy="${entry.strategy_id}"><span class="strat-color-dot" style="background:${entry.color};"></span><span>${stratDisplayName(entry.strategy_id, entry.name)}</span></button>`
    ),
  ];
  bar.innerHTML = `<span class="filter-label">${t("activeView")}</span>${pills.join("")}`;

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
    (s) => `<option value="${s.strategy_id}">${stratDisplayName(s.strategy_id, s.name)}</option>`
  );
  sel.innerHTML = `<option value="">${t("optAllStrategies")}</option>${opts.join("")}`;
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
      const dName = stratDisplayName(r.strategy_id, r.name);
      return `<tr>
        <td><span class="rank-tag ${r.rank === 1 ? "top" : ""}">#${r.rank}</span></td>
        <td>${strategyBadgeHtml(dName, r.color)}</td>
        <td class="num-cell">${r.total_setups}</td>
        <td class="num-cell">${r.canceled_sl_breached ?? 0}</td>
        <td class="num-cell">${r.trigger_fill_rate_pct}%</td>
        <td class="num-cell">${r.total_trades}</td>
        <td class="num-cell"><b>${r.rr_target}R</b></td>
        <td class="num-cell">${r.win_rate_pct}%</td>
        <td class="num-cell">${r.avg_max_rr}R</td>
        <td class="num-cell">${r.median_max_rr}R</td>
        <td class="${r.expectancy_r >= 0 ? "win-txt" : "loss-txt"}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
        <td class="num-cell">${r.profit_factor}</td>
        <td class="${r.net_r_total >= 0 ? "win-txt" : "loss-txt"}">${r.net_r_total >= 0 ? "+" : ""}${r.net_r_total}R</td>
      </tr>`;
    })
    .join("");

  Plotly.newPlot(
    "setupBarChart",
    [
      {
        name: t("thAvgMaxRR"),
        x: activeKeys.map((k) => stratDisplayName(k, data.strategies[k].name)),
        y: activeKeys.map((k) => data.strategies[k].metrics.avg_max_rr),
        type: "bar",
        marker: { color: "#3b82f6" },
      },
      {
        name: t("thOptRR"),
        x: activeKeys.map((k) => stratDisplayName(k, data.strategies[k].name)),
        y: activeKeys.map((k) => data.strategies[k].metrics.rr_target),
        type: "bar",
        marker: { color: "#10b981" },
      },
    ],
    { ...DARK_LAYOUT, barmode: "group", title: t("chartAvgVsOpt") },
    { responsive: true }
  );

  Plotly.newPlot(
    "setupExpChart",
    [
      {
        x: activeKeys.map((k) => stratDisplayName(k, data.strategies[k].name)),
        y: activeKeys.map((k) => data.strategies[k].metrics.expectancy_r),
        type: "bar",
        marker: { color: activeKeys.map((k) => data.strategies[k].color) },
      },
    ],
    { ...DARK_LAYOUT, title: t("chartExpPerStrat") },
    { responsive: true }
  );

  // 2. Fixed Numeric Histogram Bins
  const binLabels = data.mfe_bin_labels;
  const histTraces = activeKeys.map((k) => ({
    name: stratDisplayName(k, data.strategies[k].name),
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
      title: t("chartMfeDist"),
      xaxis: {
        ...DARK_LAYOUT.xaxis,
        type: "category",
        categoryorder: "array",
        categoryarray: binLabels,
        title: t("chartMfeBucket"),
      },
      yaxis: { ...DARK_LAYOUT.yaxis, title: t("chartTrades") },
    },
    { responsive: true }
  );

  const winTraces = activeKeys.map((k) => ({
    name: stratDisplayName(k, data.strategies[k].name),
    x: data.strategies[k].rr_curve.rr,
    y: data.strategies[k].rr_curve.win_rate,
    mode: "lines",
    line: { color: data.strategies[k].color, width: 2.5 },
  }));
  Plotly.newPlot(
    "rrWinChart",
    winTraces,
    { ...DARK_LAYOUT, title: t("chartWinVsRR") },
    { responsive: true }
  );

  const expTraces = activeKeys.map((k) => ({
    name: stratDisplayName(k, data.strategies[k].name),
    x: data.strategies[k].rr_curve.rr,
    y: data.strategies[k].rr_curve.expectancy,
    mode: "lines",
    line: { color: data.strategies[k].color, width: 2.5 },
  }));
  Plotly.newPlot(
    "rrExpChart",
    expTraces,
    { ...DARK_LAYOUT, title: t("chartExpVsRR") },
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
          ? t("chartHeatmapAll")
          : `${stratDisplayName(activeStrategyFilter, data.strategies[activeStrategyFilter].name)} — ${t("chartHeatmapSingle")}`,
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
          name: stratDisplayName(k, data.strategies[k].name),
          x: rawTrace.x,
          y: rawTrace.y,
          mode: "lines",
          line: { width: 2.2, color: data.strategies[k].color },
        },
      ];
    });
  } else {
    eqTraces = data.strategies[activeStrategyFilter].equity_traces.map((tr, idx) => ({
      name: tr.name,
      x: tr.x,
      y: tr.y,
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
          ? t("chartEquityAll")
          : `${stratDisplayName(activeStrategyFilter, data.strategies[activeStrategyFilter].name)} — ${t("chartEquitySingle")}`,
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
    mlTitleParts.push(`${stratDisplayName(k, strat.name)} AUC=${ml.auc} (MAE=${ml.reg_mae}R)`);
    ml.comparison.forEach((r) => {
      mlRows.push({ sid: k, stratName: stratDisplayName(k, strat.name), stratColor: strat.color, ...r });
    });
    if (activeStrategyFilter !== "all" || featImpData.features.length === 0) {
      featImpData = ml.feature_importances;
    }
  });

  document.getElementById("mlTitle").textContent =
    mlTitleParts.length > 0
      ? `${t("mlTitleDefault")} (${mlTitleParts.join(" • ")})`
      : t("mlTitleDefault");

  document.querySelector("#mlTable tbody").innerHTML = mlRows
    .map(
      (r) => `<tr>
      <td>${strategyBadgeHtml(r.stratName, r.stratColor)} <span style="color:var(--text-secondary);margin-inline-start:6px;">${r.strategy}</span></td>
      <td class="num-cell">${r.total_trades}</td>
      <td class="num-cell">${r.win_rate_pct}%</td>
      <td class="num-cell">${r.avg_max_rr}R</td>
      <td class="${r.expectancy_r >= 0 ? "win-txt" : "loss-txt"}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
      <td class="num-cell">${r.profit_factor}</td>
      <td class="num-cell">${r.max_drawdown_pct}%</td>
      <td class="${r.net_r_total >= 0 ? "win-txt" : "loss-txt"}">${r.net_r_total >= 0 ? "+" : ""}${r.net_r_total}R</td>
      <td class="num-cell">${r.net_return_pct >= 0 ? "+" : ""}${r.net_return_pct}%</td>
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
          ? t("chartFeatImp")
          : `${stratDisplayName(activeStrategyFilter, data.strategies[activeStrategyFilter].name)} — ${t("chartFeatImp")}`,
    },
    { responsive: true }
  );

  document.getElementById("filterSetup").value =
    activeStrategyFilter === "all" ? "" : activeStrategyFilter;
  const gmStratSel = document.getElementById("gmFilterStrategy");
  if (gmStratSel) {
    gmStratSel.value = activeStrategyFilter === "all" ? "" : activeStrategyFilter;
  }
  renderGranularMatrix();
  renderTradeTable();
}

function populateGranularFilters(data) {
  const rows = data.granular_matrix || [];
  const stratSel = document.getElementById("gmFilterStrategy");
  const symSel = document.getElementById("gmFilterSymbol");
  const tfSel = document.getElementById("gmFilterTf");

  const stratOpts = Object.values(data.strategies).map(
    (s) => `<option value="${s.strategy_id}">${stratDisplayName(s.strategy_id, s.name)}</option>`
  );
  stratSel.innerHTML = `<option value="">${t("optAllStrategies")}</option>${stratOpts.join("")}`;

  const syms = Array.from(new Set(rows.map((r) => r.symbol))).sort();
  symSel.innerHTML = `<option value="">${t("optAllSymbols")}</option>${syms.map((s) => `<option value="${s}">${s}</option>`).join("")}`;

  const tfs = Array.from(new Set(rows.map((r) => r.timeframe)));
  tfSel.innerHTML = `<option value="">${t("optAllTfs")}</option>${tfs.map((tf) => `<option value="${tf}">${tf}</option>`).join("")}`;
}

function renderGranularMatrix() {
  if (!lastPayload) return;
  const rows = lastPayload.granular_matrix || [];
  const sFilter = document.getElementById("gmFilterStrategy").value;
  const symFilter = document.getElementById("gmFilterSymbol").value;
  const tfFilter = document.getElementById("gmFilterTf").value;
  const minTrades = parseInt(document.getElementById("gmMinTrades").value || "0", 10);
  const profOnly = document.getElementById("gmProfitableOnly").checked;

  let filtered = rows.filter(
    (r) =>
      (!sFilter || r.strategy_id === sFilter) &&
      (!symFilter || r.symbol === symFilter) &&
      (!tfFilter || r.timeframe === tfFilter) &&
      r.triggered_trades >= minTrades &&
      (!profOnly || r.net_profit_r > 0)
  );

  filtered = filtered.slice().sort((a, b) => {
    const va = a[gmSortCol];
    const vb = b[gmSortCol];
    if (typeof va === "string" && typeof vb === "string") {
      return gmSortDir === "asc" ? va.localeCompare(vb) : vb.localeCompare(va);
    }
    return gmSortDir === "asc" ? (va ?? 0) - (vb ?? 0) : (vb ?? 0) - (va ?? 0);
  });

  lastFilteredMatrix = filtered;
  document.getElementById("gmCountBadge").textContent = `${filtered.length} / ${rows.length}`;

  const arrow = gmSortDir === "desc" ? "▼" : "▲";
  document.querySelectorAll(".gm-sort-pill").forEach((pill) => {
    const isAct = pill.dataset.sort === gmSortCol;
    pill.classList.toggle("active", isAct);
    const baseTxt = t(pill.getAttribute("data-i18n"));
    pill.textContent = isAct ? `${baseTxt} ${arrow}` : baseTxt;
  });

  document.querySelectorAll("#granularTable th.sortable").forEach((th) => {
    const key = th.getAttribute("data-i18n");
    const baseTxt = t(key);
    th.textContent = th.dataset.sort === gmSortCol ? `${baseTxt} ${arrow}` : baseTxt;
  });

  document.querySelector("#granularTable tbody").innerHTML = filtered
    .map((r) => {
      const dName = stratDisplayName(r.strategy_id, r.strategy_name);
      const netCls = r.net_profit_r >= 0 ? "win-txt" : "loss-txt";
      const expCls = r.expectancy_r >= 0 ? "win-txt" : "loss-txt";
      return `<tr>
        <td>${strategyBadgeHtml(dName, r.strategy_color)}</td>
        <td><b>${r.symbol}</b></td>
        <td class="num-cell">${r.timeframe}</td>
        <td class="num-cell">${r.triggered_trades} <small style="color:var(--muted);">(${r.fill_rate_pct}%)</small></td>
        <td class="num-cell"><b>${r.optimal_rr}R</b></td>
        <td class="num-cell">${r.win_rate_pct}%</td>
        <td class="num-cell">${r.avg_max_rr}R</td>
        <td class="${expCls}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
        <td class="num-cell">${r.profit_factor}</td>
        <td class="num-cell">-${r.max_drawdown_r}R</td>
        <td class="${netCls}">${r.net_profit_r >= 0 ? "+" : ""}${r.net_profit_r}R</td>
      </tr>`;
    })
    .join("");
}

function downloadMatrixCSV() {
  if (!lastFilteredMatrix.length) return;
  const cols = [
    "strategy_id", "strategy_name", "symbol", "timeframe",
    "total_setups", "canceled_sl_breached", "triggered_trades", "fill_rate_pct",
    "optimal_rr", "win_rate_pct", "avg_max_rr", "expectancy_r",
    "profit_factor", "max_drawdown_r", "net_profit_r",
  ];
  const rows = [
    cols.join(","),
    ...lastFilteredMatrix.map((r) => cols.map((c) => JSON.stringify(r[c] ?? "")).join(",")),
  ];
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "granular_matrix.csv";
  a.click();
  URL.revokeObjectURL(url);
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
      <td class="num-cell">${r.entry_time}</td>
      <td><b>${r.symbol}</b></td>
      <td class="num-cell">${r.timeframe}</td>
      <td>${strategyBadgeHtml(stratDisplayName(r.strategy_id, r.strategy_name), r.color)}</td>
      <td class="${r.outcome === "WIN" ? "win-txt" : "loss-txt"}">${r.outcome}</td>
      <td class="num-cell">${r.rr_target}R</td>
      <td class="num-cell">${r.max_rr}R</td>
      <td class="${r.net_r >= 0 ? "win-txt" : "loss-txt"}">${r.net_r >= 0 ? "+" : ""}${r.net_r}R</td>
      <td class="num-cell">${r.ml_prob !== null ? (r.ml_prob * 100).toFixed(1) + "%" : "—"}</td>
      <td class="num-cell">${r.ml_pred_max_rr !== null ? r.ml_pred_max_rr + "R" : "—"}</td>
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

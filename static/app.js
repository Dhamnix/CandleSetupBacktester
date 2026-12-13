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
    paramMinSlope: "min_slope_atr",
    paramEntryBuffer: "entry_buffer_atr",
    paramMinAdx: "min_adx",
    paramBeTrig: "be_trigger_rr",
    paramTp1Rr: "tp1_rr",
    paramTp1Pct: "tp1_close_%",
    paramTp2Rr: "tp2_rr",
    blockSessionLabel: "Block Dead Session (00:00–06:00 UTC)",
    paramMaxWait: "max_trigger_wait_bars",
    thMinSlope: "min_slope",
    thExitPlan: "Exit Plan",
    thScore: "Score",
    sortScore: "Score ▼",
    sortLowestDD: "Lowest Drawdown",
    lblMaxDDR: "Max DD (R)",
    lblRecoveryFactor: "Recovery",
    highDdWarn: "High DD",
    scoreTooltip: "Risk-adjusted score (0–100) rewarding Net Profit & Expectancy while heavily penalizing Max Drawdown > 10R and low sample sizes",
    chartBeLabel: "BE Trigger",
    chartTp1Label: "TP1 (Partial)",
    chartTp2Label: "TP2 (Final)",
    autoTuneActiveTitle: "Auto-Tune Grid Active",
    paramFee: "Taker Fee (%)",
    paramMlThresh: "ML Threshold (0.50–0.80)",
    paramMlModel: "ML Model",
    forceRefreshLabel: "Force Re-Download",
    autoTuneLabel: "Advanced Parameter Auto-Tune (Grid/Random Search)",
    runBtn: "Run Backtest & Train ML",
    runningBtn: "Running Parallel Pipeline...",
    ccxtReady: "CCXT Ready",
    viewLogBtn: "View Diagnostic Log",
    copyAiLogBtn: "📋 Copy Log for AI",
    diagLogTitle: "AI Diagnostic Audit Log",
    cacheHitFmt: (sec, h) => `⚡ Cached Result (${sec}s) • Hash: #${(h || "").slice(0, 8)}`,
    copyToast: "Diagnostic log copied — paste it to AI for analysis",
    exportCsv: "Export CSV",
    downloadCsv: "Download CSV",
    loadingTitle: "Executing Quant Pipeline...",
    heroKicker: "PINE SCRIPT V6 • PENDING-TRIGGER ENGINE • WALK-FORWARD ML",
    heroTitle: "Ready to Research",
    heroDesc: "Select your strategies, assets, timeframes, and lookback window in the terminal sidebar, or launch the default benchmark immediately.",
    cardGreenTitle: "Green Box Long",
    cardGreenDesc: "Bullish hammer candle with lower wick ≥ 2× body, SMA7 inside lower wick & rising slope.",
    cardYellowLongTitle: "Yellow Box Long",
    cardYellowLongDesc: "Bearish candle meeting full long wick & SMA7 support criteria — tracked separately.",
    cardRedShortTitle: "Red Box Short",
    cardRedShortDesc: "Bearish shooting star with upper wick ≥ 2× body, SMA7 inside upper wick & falling slope.",
    cardYellowShortTitle: "Yellow Box Short",
    cardYellowShortDesc: "Bullish candle meeting full short upper-wick & SMA7 resistance criteria.",
    quickRunBtn: "Quick Run Default (BTC/ETH/SOL • 1h/4h)",
    tabOverview: "Overview & Matrix",
    tabAutoTune: "Auto-Tune Lab",
    tabMfe: "R:R & MFE Curves",
    tabMl: "ML Insights",
    tabTrades: "Trade Log",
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
    optAllStrategies: "All Strategies",
    optAllSymbols: "All Coins",
    optAllTfs: "All TFs",
    optAllOutcomes: "All Outcomes",
    optWin: "WIN",
    optLoss: "LOSS",
    leaderboardTitle: "Global Strategy Leaderboard",
    mlTitleDefault: "Walk-Forward ML Comparison",
    searchPlaceholder: "Search symbol or TF...",
    thSearchPlaceholder: "Filter by wick / wait / ID...",
    autoTuneEmptyMsg: "Enable \"Advanced Parameter Auto-Tune\" in the sidebar and run a backtest to populate the Auto-Tune Lab.",
    autoTuneBestTitle: "Best Discovered Parameters per Strategy",
    tuneHistoryTitle: "What Was Tested — Complete Parameter Combinations Log",
    applyToManual: "Apply to Manual Inputs",
    appliedParamsMsg: "Applied winning strategy parameters to sidebar manual inputs!",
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
    thTradesFill: "Trades (Fill %)",
    thMaxDD: "Max DD %",
    thMaxDDR: "Max DD (R)",
    thReturnPct: "Return %",
    thEntryTime: "Entry Time",
    thSymbol: "Symbol",
    thTF: "TF",
    thOutcome: "Outcome",
    thTargetRR: "Target R:R",
    thMaxRR: "Max R:R",
    thMlProb: "ML Prob",
    thPredMaxRR: "Pred Max R:R",
    lblTrades: "Trades",
    lblOptRR: "Optimal R:R",
    lblWinRate: "Win Rate",
    lblAvgMaxRR: "Avg Max R:R",
    lblNetProfit: "Net Profit (R)",
    chartAvgVsOpt: "Avg Max R:R (MFE) vs. Optimal Target R:R",
    chartExpPerStrat: "Mathematical Expectancy (R) per Strategy",
    chartMfeDist: "Max R:R (MFE) Distribution Before SL",
    chartMfeBucket: "Max R:R Bucket",
    chartTrades: "Trades",
    chartWinVsRR: "Win Rate (%) vs. Target R:R (1.0 – 10.0)",
    chartExpVsRR: "Expectancy (R) vs. Target R:R",
    chartHeatmapAll: "Net R Heatmap Across Selected Strategies",
    chartEquityAll: "Independent Strategy Cumulative R Equity Curves",
    chartFeatImp: "Top ML Feature Importances",
    peakKicker: "GLOBAL FIXED R:R PROFIT PEAK OPTIMIZER",
    peakTitle: "Single Universal Fixed R:R (R*) for Maximum Profit",
    peakSub: "Close ALL trades at this exact fixed R:R for Maximum Profit",
    peakLblRR: "Universal Fixed R:R (R*)",
    peakLblNet: "Total Net Profit at R*",
    peakLblWR: "Win Rate at R*",
    peakEarly: "Early Exit",
    peakAt: "Peak",
    peakLate: "Hold Longer",
    chartPeakTitle: "Total Net Profit (R) vs. Fixed Target R:R (1.0 – 10.0, Step 0.1)",
    chartPeakY: "Total Net Profit (R)",
    chartPeakX: "Fixed Target R:R",
    chartPeakPortfolio: "All Portfolio Trades",
    prevBtn: "Prev",
    nextBtn: "Next",
    telSetupTime: "Setup Time",
    telEntryPrice: "Entry Price",
    telSlPrice: "SL Price",
    telTpPrice: "TP Price",
    telRiskPct: "Risk (%)",
    telMaxRR: "Max R:R Reached",
    telNetR: "Realized Net R",
    telMlProb: "ML Confidence",
    comboTradesTitle: "Combination Trades",
    aiAdvisorTitle: "AI Strategy Optimization Recommendations",
    aiAdvisorSub: "Counterfactual Diagnostics • Decision Tree Rules • Exit & HTF Simulations",
    aiHealthTitle: "1. Health & Overfitting Guardrails (SQN)",
    aiRulesTitle: "2. Top Suggested Filter Rules (IF / THEN)",
    aiSessionTitle: "3. Session, Volatility & HTF Alignment",
    aiExitTitle: "4. Exit Management & 0.05×ATR Entry Buffer",
    aiNoRules: "No single shallow rule beat the baseline by > 1R.",
    aiStatusRobust: "Robust",
    aiStatusModerate: "Moderate",
    aiStatusLowSample: "Low Sample (<30)",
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
    paramMainWick: "main_wick_mult",
    paramOppWick: "opp_wick_max",
    paramSlopeBars: "slope_bars",
    paramMinSlope: "حداقل قدرت شیب (ATR)",
    paramEntryBuffer: "بافر ورود (ATR)",
    paramMinAdx: "حداقل ADX",
    paramBeTrig: "تریگر سربه‌سر (R)",
    paramTp1Rr: "تارگت اول TP1 (R)",
    paramTp1Pct: "درصد خروج TP1",
    paramTp2Rr: "تارگت نهایی TP2 (R)",
    blockSessionLabel: "مسدودسازی سشن کم‌حجم (00–06 UTC)",
    paramMaxWait: "max_trigger_wait_bars",
    thMinSlope: "حداقل شیب",
    thExitPlan: "پلن خروج",
    thScore: "امتیاز",
    sortScore: "امتیاز ▼",
    sortLowestDD: "کمترین دراودان",
    lblMaxDDR: "حداکثر دراودان",
    lblRecoveryFactor: "ضریب ریکاوری",
    highDdWarn: "دراودان بالا",
    scoreTooltip: "امتیاز تعدیل‌شده با ریسک (۰ تا ۱۰۰) با پاداش به سود و امید ریاضی و جریمه سنگین برای دراودان بالای 10R و تعداد ترید کم",
    chartBeLabel: "نقطه سربه‌سر",
    chartTp1Label: "تارگت ۱ (خروج جزئی)",
    chartTp2Label: "تارگت ۲ (نهایی)",
    autoTuneActiveTitle: "جستجوی خودکار پارامترها فعال است",
    paramFee: "کارمزد تیکر (%)",
    paramMlThresh: "آستانه اطمینان ML",
    paramMlModel: "مدل یادگیری ماشین",
    forceRefreshLabel: "دانلود مجدد داده‌ها",
    autoTuneLabel: "تست پیشرفته و بهینه‌سازی خودکار پارامترها",
    runBtn: "اجرای بکتست و آموزش هوش مصنوعی",
    runningBtn: "در حال اجرای موازی...",
    ccxtReady: "CCXT آماده",
    viewLogBtn: "مشاهده لاگ تشخیصی",
    copyAiLogBtn: "📋 کپی لاگ برای هوش مصنوعی",
    diagLogTitle: "لاگ تشخیصی و ممیزی هوش مصنوعی",
    cacheHitFmt: (sec, h) => `⚡ نتیجه از کش بازیابی شد (${sec}s) • #${(h || "").slice(0, 8)}`,
    copyToast: "لاگ تشخیصی کپی شد — برای تحلیل در چت پیست کنید",
    exportCsv: "خروجی CSV",
    downloadCsv: "دانلود CSV",
    loadingTitle: "در حال اجرای پایپ‌لاین کوانت...",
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
    tabOverview: "نمای کلی و ماتریس",
    tabAutoTune: "آزمایشگاه بهینه‌سازی",
    tabMfe: "منحنی‌های R:R و MFE",
    tabMl: "تحلیل هوش مصنوعی",
    tabTrades: "تاریخچه معاملات",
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
    optAllStrategies: "همه استراتژی‌ها",
    optAllSymbols: "همه ارزها",
    optAllTfs: "همه تایم‌فریم‌ها",
    optAllOutcomes: "همه نتایج",
    optWin: "سود (WIN)",
    optLoss: "ضرر (LOSS)",
    leaderboardTitle: "رتبه‌بندی جامع استراتژی‌ها",
    mlTitleDefault: "مقایسه یادگیری ماشین Walk-Forward",
    searchPlaceholder: "جستجوی نماد یا تایم‌فریم...",
    thSearchPlaceholder: "جستجو بر اساس شدو / انتظار / شناسه...",
    autoTuneEmptyMsg: "برای مشاهده آزمایشگاه بهینه‌سازی، گزینه «تست پیشرفته و بهینه‌سازی خودکار پارامترها» را در منوی کناری فعال کرده و اجرا کنید.",
    autoTuneBestTitle: "بهترین پارامترهای کشف‌شده برای هر استراتژی",
    tuneHistoryTitle: "لاگ کامل تمام ترکیب‌های تست‌شده",
    applyToManual: "اعمال در ورودی‌های دستی",
    appliedParamsMsg: "بهترین پارامترهای انتخاب‌شده در ورودی‌های دستی اعمال شد!",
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
    thTradesFill: "معاملات (نرخ پر شدن)",
    thMaxDD: "حداکثر افت %",
    thMaxDDR: "حداکثر افت (R)",
    thReturnPct: "بازدهی %",
    thEntryTime: "زمان ورود",
    thSymbol: "نماد",
    thTF: "تایم‌فریم",
    thOutcome: "نتیجه",
    thTargetRR: "R:R هدف",
    thMaxRR: "Max R:R",
    thMlProb: "احتمال ML",
    thPredMaxRR: "پیش‌بینی Max R:R",
    lblTrades: "معاملات",
    lblOptRR: "R:R بهینه",
    lblWinRate: "وین‌ریت",
    lblAvgMaxRR: "میانگین Max R:R",
    lblNetProfit: "سود خالص (R)",
    chartAvgVsOpt: "میانگین Max R:R (MFE) در برابر R:R بهینه",
    chartExpPerStrat: "امید ریاضی هر معامله (R) به تفکیک استراتژی",
    chartMfeDist: "توزیع Max R:R (MFE) پیش از حد ضرر",
    chartMfeBucket: "بازه Max R:R",
    chartTrades: "تعداد معاملات",
    chartWinVsRR: "وین‌ریت (%) در برابر R:R هدف (۱.۰ – ۱۰.۰)",
    chartExpVsRR: "امید ریاضی (R) در برابر R:R هدف",
    chartHeatmapAll: "نقشه حرارتی سود خالص (R)",
    chartEquityAll: "منحنی رشد سرمایه مستقل هر استراتژی (R)",
    chartFeatImp: "مهم‌ترین ویژگی‌های مدل یادگیری ماشین",
    peakKicker: "بهینه‌ساز قله سود با R:R ثابت سراسری",
    peakTitle: "تک‌نسبت ثابت سراسری (R*) برای حداکثر سود",
    peakSub: "تمام معاملات را دقیقاً در این R:R ثابت ببندید تا حداکثر سود حاصل شود",
    peakLblRR: "R:R ثابت سراسری (R*)",
    peakLblNet: "سود خالص کل در R*",
    peakLblWR: "وین‌ریت در R*",
    peakEarly: "خروج زودتر",
    peakAt: "قله سود",
    peakLate: "نگهداری بیشتر",
    chartPeakTitle: "نمودار سود خالص کل (R) در برابر R:R ثابت هدف (۱.۰ تا ۱۰.۰ با گام ۰.۱)",
    chartPeakY: "سود خالص کل (R)",
    chartPeakX: "R:R ثابت هدف",
    chartPeakPortfolio: "کل پورتفوی معاملات",
    prevBtn: "قبلی",
    nextBtn: "بعدی",
    telSetupTime: "زمان ستاپ",
    telEntryPrice: "قیمت ورود",
    telSlPrice: "حد ضرر (SL)",
    telTpPrice: "حد سود (TP)",
    telRiskPct: "ریسک (%)",
    telMaxRR: "حداکثر R:R",
    telNetR: "سود خالص (R)",
    telMlProb: "اطمینان ML",
    comboTradesTitle: "معاملات این ترکیب پارامتر",
    aiAdvisorTitle: "پیشنهادهای هوشمند بهینه‌سازی استراتژی",
    aiAdvisorSub: "تحلیل بیش‌برازش • استخراج قوانین درخت تصمیم • شبیه‌سازی خروج و تایم‌فریم بالاتر",
    aiHealthTitle: "۱. سلامت آماری و کنترل بیش‌برازش (SQN)",
    aiRulesTitle: "۲. قوانین فیلتر پیشنهادی (IF / THEN)",
    aiSessionTitle: "۳. سشن‌های معاملاتی، نوسان و هم‌راستایی HTF",
    aiExitTitle: "۴. مقایسه استراتژی‌های خروج و بافر ورود ۰.۰۵ ATR",
    aiNoRules: "هیچ قانون ساده‌ای بیشتر از ۱R بهبود نسبت به پایه ایجاد نکرد.",
    aiStatusRobust: "پایدار (Robust)",
    aiStatusModerate: "متوسط",
    aiStatusLowSample: "نمونه کم (<۳۰)",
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
let gmSortCol = "strategy_score";
let gmSortDir = "desc";
let lastFilteredMatrix = [];
let thSortCol = "strategy_score";
let thSortDir = "desc";
let lastFilteredTrades = [];
let modalTradesList = [];
let modalTradeIdx = 0;
let tvChartInstance = null;

function t(key) {
  return (TRANSLATIONS[currentLang] && TRANSLATIONS[currentLang][key]) || TRANSLATIONS.en[key] || key;
}

function stratDisplayName(sid, fallbackName) {
  if (currentLang === "fa" && STRATEGY_NAME_FA[sid]) {
    return STRATEGY_NAME_FA[sid];
  }
  return fallbackName || sid;
}

function strategyBadgeHtml(name, color) {
  return `<span class="strat-inline"><span class="strat-color-dot" style="background:${color};"></span><span>${name}</span></span>`;
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === tabId);
  });
  window.dispatchEvent(new Event("resize"));
}

function syncAutoTuneInputs() {
  const isOn = document.getElementById("autoTuneToggle").checked;
  document.querySelectorAll(".manual-input-wrap").forEach((el) => {
    el.classList.toggle("dimmed", isOn);
    const inp = el.querySelector("input");
    if (inp) inp.disabled = isOn;
  });
  document.getElementById("autoTuneRangesBox").classList.toggle("hidden", !isOn);
}

function applyManualParams(params) {
  if (!params) return;
  if (params.main_wick_mult !== undefined) document.getElementById("mainWickMult").value = params.main_wick_mult;
  if (params.opp_wick_max !== undefined) document.getElementById("oppWickMax").value = params.opp_wick_max;
  if (params.slope_bars !== undefined) document.getElementById("slopeBars").value = params.slope_bars;
  if (params.min_slope_atr !== undefined) document.getElementById("minSlopeAtr").value = params.min_slope_atr;
  if (params.entry_buffer_atr !== undefined) document.getElementById("entryBufferAtr").value = params.entry_buffer_atr;
  if (params.min_adx !== undefined) document.getElementById("minAdx").value = params.min_adx;
  if (params.be_trigger_rr !== undefined) document.getElementById("beTriggerRr").value = params.be_trigger_rr;
  if (params.tp1_rr !== undefined && params.tp1_rr > 0) document.getElementById("tp1Rr").value = params.tp1_rr;
  if (params.tp1_close_pct !== undefined) document.getElementById("tp1ClosePct").value = Math.round(params.tp1_close_pct * 100);
  if (params.tp2_rr !== undefined) document.getElementById("tp2Rr").value = params.tp2_rr;
  if (params.max_trigger_wait_bars !== undefined) document.getElementById("maxWaitBars").value = params.max_trigger_wait_bars;
  document.getElementById("autoTuneToggle").checked = false;
  syncAutoTuneInputs();
  const warnBanner = document.getElementById("warningBanner");
  warnBanner.textContent = t("appliedParamsMsg");
  warnBanner.classList.remove("hidden");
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

  document.querySelectorAll(".strat-name-span").forEach((el) => {
    el.textContent = stratDisplayName(el.dataset.sid, el.dataset.orig);
  });

  updateSliderFill();
  updateTopBarSummary();

  if (lastPayload) {
    if (lastPayload.execution_stats) {
      document.getElementById("execTimeBadge").textContent = t("execFmt")(lastPayload.execution_stats);
    }
    if (lastPayload.from_cache) {
      document.getElementById("cacheBadge").textContent = t("cacheHitFmt")(
        lastPayload.execution_stats?.elapsed_seconds ?? "0.00",
        lastPayload.run_hash
      );
    }
    renderScorecardGrid(lastPayload);
    renderPeakBanner(lastPayload);
    populateTradeSetupFilter(lastPayload);
    populateGranularFilters(lastPayload);
    populateTuneHistoryFilters(lastPayload);
    renderAutoTuneLab(lastPayload);
    renderOverviewAndCharts(lastPayload);
  }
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
              <span class="strat-color-dot" style="background:${s.color};"></span>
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
  syncAutoTuneInputs();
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

  document.getElementById("autoTuneToggle").addEventListener("change", syncAutoTuneInputs);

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
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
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
        gmSortDir = col === "max_drawdown_r" ? "asc" : "desc";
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
        gmSortDir = col === "max_drawdown_r" ? "asc" : "desc";
      }
      renderGranularMatrix();
    });
  });

  ["gmFilterStrategy", "gmFilterSymbol", "gmFilterTf", "gmMinTrades", "gmProfitableOnly"].forEach((id) => {
    document.getElementById(id).addEventListener("change", renderGranularMatrix);
  });

  document.querySelectorAll("#tuneHistoryTable th.sortable").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.sort;
      if (thSortCol === col) {
        thSortDir = thSortDir === "desc" ? "asc" : "desc";
      } else {
        thSortCol = col;
        thSortDir = "desc";
      }
      renderTuneHistoryTable();
    });
  });

  document.getElementById("thFilterStrategy").addEventListener("change", renderTuneHistoryTable);
  document.getElementById("thFilterSearch").addEventListener("input", renderTuneHistoryTable);

  document.getElementById("exportMatrixCsvBtn").addEventListener("click", downloadMatrixCSV);
  document.getElementById("downloadCsvBtn").addEventListener("click", downloadCSV);
  document.getElementById("topExportBtn").addEventListener("click", downloadCSV);
  document.getElementById("copyAiLogBtn").addEventListener("click", copyDiagnosticLog);
  document.getElementById("modalCopyLogBtn").addEventListener("click", copyDiagnosticLog);
  document.getElementById("viewLogBtn").addEventListener("click", openDiagnosticLogModal);
  document.getElementById("closeLogModalBtn").addEventListener("click", () => {
    document.getElementById("diagnosticLogModal").classList.add("hidden");
  });
  document.getElementById("diagnosticLogModal").addEventListener("click", (e) => {
    if (e.target.id === "diagnosticLogModal") {
      document.getElementById("diagnosticLogModal").classList.add("hidden");
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.getElementById("diagnosticLogModal").classList.add("hidden");
    }
  });
  document.getElementById("quickRunBtn").addEventListener("click", () => {
    document.getElementById("backtestForm").requestSubmit();
  });

  // Modals & Keyboard navigation
  document.getElementById("closeChartModalBtn").addEventListener("click", closeTradeChartModal);
  document.getElementById("closeComboModalBtn").addEventListener("click", () => {
    document.getElementById("comboTradesModal").classList.add("hidden");
  });
  document.getElementById("prevTradeBtn").addEventListener("click", () => navigateModalTrade(-1));
  document.getElementById("nextTradeBtn").addEventListener("click", () => navigateModalTrade(1));

  document.getElementById("tradeChartModal").addEventListener("click", (e) => {
    if (e.target.id === "tradeChartModal") closeTradeChartModal();
  });
  document.getElementById("comboTradesModal").addEventListener("click", (e) => {
    if (e.target.id === "comboTradesModal") e.target.classList.add("hidden");
  });

  document.addEventListener("keydown", (e) => {
    const modal = document.getElementById("tradeChartModal");
    if (modal.classList.contains("hidden")) return;
    if (e.key === "Escape") closeTradeChartModal();
    if (e.key === "ArrowLeft") navigateModalTrade(-1);
    if (e.key === "ArrowRight") navigateModalTrade(1);
  });
}

function updateProgressUI(pct, message) {
  document.getElementById("progressBarFill").style.width = `${pct}%`;
  document.getElementById("progressPct").textContent = `${pct}%`;
  if (message) {
    document.getElementById("progressStageText").textContent = message;
  }
}

document.getElementById("backtestForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const runBtn = document.getElementById("runBtn");
  const btnSpinner = document.getElementById("btnSpinner");
  const btnLabel = document.getElementById("btnLabel");
  const loading = document.getElementById("loadingOverlay");
  const errBanner = document.getElementById("errorBanner");
  const warnBanner = document.getElementById("warningBanner");

  // Hide empty state immediately when execution starts
  document.getElementById("emptyState").classList.add("hidden");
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
    formData.append("min_slope_atr", document.getElementById("minSlopeAtr").value);
    formData.append("entry_buffer_atr", document.getElementById("entryBufferAtr").value);
    formData.append("min_adx", document.getElementById("minAdx").value);
    formData.append("block_dead_session", document.getElementById("blockDeadSession").checked);
    formData.append("be_trigger_rr", document.getElementById("beTriggerRr").value);
    formData.append("tp1_rr", document.getElementById("tp1Rr").value);
    formData.append("tp1_close_pct", document.getElementById("tp1ClosePct").value);
    formData.append("tp2_rr", document.getElementById("tp2Rr").value);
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

    if (data.execution_stats) {
      const badge = document.getElementById("execTimeBadge");
      badge.textContent = t("execFmt")(data.execution_stats);
      badge.classList.remove("hidden");
    }
    const cacheBadge = document.getElementById("cacheBadge");
    if (data.from_cache) {
      cacheBadge.textContent = t("cacheHitFmt")(
        data.execution_stats?.elapsed_seconds ?? "0.00",
        data.run_hash
      );
      cacheBadge.classList.remove("hidden");
    } else {
      cacheBadge.classList.add("hidden");
    }

    document.getElementById("resultsContainer").classList.remove("hidden");
    document.getElementById("topExportBtn").disabled = false;
    document.getElementById("viewLogBtn").disabled = false;
    document.getElementById("copyAiLogBtn").disabled = false;

    renderScorecardGrid(data);
    renderPeakBanner(data);
    populateTradeSetupFilter(data);
    populateGranularFilters(data);
    populateTuneHistoryFilters(data);
    renderAutoTuneLab(data);
    renderOverviewAndCharts(data);

    // Auto-switch to Auto-Tune Lab when Auto-Tune was run
    if (data.auto_tuned) {
      switchTab("tabAutoTune");
    } else {
      switchTab("tabOverview");
    }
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

function renderPeakBanner(data) {
  const p = data.universal_peak;
  const el = document.getElementById("peakBanner");
  if (!p || !el) return;
  const netColor = p.peak_net_profit_r >= 0 ? "var(--pos)" : "var(--neg)";
  const d = p.dropoff || {};

  el.innerHTML = `
    <div class="verdict-left">
      <span class="verdict-kicker">${t("peakKicker")}</span>
      <h3 class="verdict-title">${t("peakTitle")}</h3>
      <span class="card-sub">${t("peakSub")}</span>
      <div class="verdict-dropoff">
        <span class="dropoff-item">${t("peakEarly")} (<b class="ltr-num">${d.early_rr}R</b>): <b class="ltr-num" style="color:${d.early_net_r >= 0 ? "var(--pos)" : "var(--neg)"};">${d.early_net_r >= 0 ? "+" : ""}${d.early_net_r}R</b></span>
        <span class="dropoff-item is-peak">${t("peakAt")} (<b class="ltr-num">${p.universal_peak_rr}R</b>): <b class="ltr-num" style="color:${netColor};">${p.peak_net_profit_r >= 0 ? "+" : ""}${p.peak_net_profit_r}R</b></span>
        <span class="dropoff-item">${t("peakLate")} (<b class="ltr-num">${d.late_rr}R</b>): <b class="ltr-num" style="color:${d.late_net_r >= 0 ? "var(--pos)" : "var(--neg)"};">${d.late_net_r >= 0 ? "+" : ""}${d.late_net_r}R</b></span>
      </div>
    </div>
    <div class="verdict-right">
      <div class="verdict-stat">
        <span class="verdict-stat-label">${t("peakLblRR")}</span>
        <span class="verdict-stat-val ltr-num" style="color:var(--brand);">${p.universal_peak_rr}R</span>
        <span class="verdict-stat-sub ltr-num">${p.total_trades} ${t("lblTrades")}</span>
      </div>
      <div class="verdict-stat">
        <span class="verdict-stat-label">${t("peakLblNet")}</span>
        <span class="verdict-stat-val ltr-num" style="color:${netColor};">${p.peak_net_profit_r >= 0 ? "+" : ""}${p.peak_net_profit_r}R</span>
        <span class="verdict-stat-sub ltr-num">${t("thExpectancy")}: ${p.peak_expectancy_r >= 0 ? "+" : ""}${p.peak_expectancy_r}R</span>
      </div>
      <div class="verdict-stat">
        <span class="verdict-stat-label">${t("peakLblWR")}</span>
        <span class="verdict-stat-val ltr-num">${p.peak_win_rate_pct}%</span>
        <span class="verdict-stat-sub ltr-num">${t("thMaxDDR")}: -${p.peak_max_drawdown_r}R</span>
      </div>
    </div>
  `;
}

function scoreBadgeHtml(score, grade, ddR = 0, showLong = false) {
  const s = Number(score ?? 0).toFixed(1);
  const g = String(grade || "F");
  const clsMap = { "A+": "score-aplus", "A": "score-a", "B": "score-b", "C": "score-c", "D": "score-d", "F": "score-f" };
  const cls = clsMap[g] || "score-f";
  const warn = ddR > 20 && Number(score ?? 0) < 35 ? ` (${t("highDdWarn")})` : "";
  const label = showLong ? `Score: ${s} • ${g}${warn}` : `${s} • ${g}`;
  return `<span class="score-pill ${cls}" title="${t("scoreTooltip")}">${label}</span>`;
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
      const netColor = m.net_r_total >= 0 ? "var(--pos)" : "var(--neg)";
      const rankTag = `<span class="rank-tag ${entry.rank === 1 ? "top" : ""}">#${entry.rank}</span>`;

      return `
      <div class="strat-card">
        <div class="strat-card-head">
          <span class="strat-name-wrap"><span class="strat-color-dot" style="background:${s.color};"></span><span>${dName}</span>${rankTag}</span>
          ${scoreBadgeHtml(m.strategy_score, m.strategy_grade, m.max_drawdown_r, true)}
        </div>
        <div class="strat-metrics">
          <div class="sm-item">
            <span class="sm-label">${t("lblTrades")}</span>
            <span class="sm-val">${m.total_trades}</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblOptRR")}</span>
            <span class="sm-val">${m.rr_target}R</span>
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
            <span class="sm-label">${t("lblMaxDDR")}</span>
            <span class="sm-val loss-txt">-${m.max_drawdown_r}R</span>
          </div>
          <div class="sm-item">
            <span class="sm-label">${t("lblRecoveryFactor")}</span>
            <span class="sm-val">${m.recovery_factor ?? 0}×</span>
          </div>
          <div class="sm-item" style="grid-column: span 2;">
            <span class="sm-label">${t("lblNetProfit")}</span>
            <span class="sm-val" style="color:${netColor}">${m.net_r_total >= 0 ? "+" : ""}${m.net_r_total}R</span>
          </div>
          ${s.exit_plan ? `<div class="sm-item" style="grid-column: span 2; margin-top:4px; border-top:1px solid var(--border); padding-top:6px;">
            <span class="sm-label">${t("thExitPlan")} (${s.exit_plan.net_r_total >= 0 ? "+" : ""}${s.exit_plan.net_r_total}R)</span>
            <span class="sm-val ltr-num" style="font-size:11px;">${s.exit_plan.exit_plan_label}</span>
          </div>` : ""}
        </div>
      </div>`;
    })
    .join("");
}

function renderAutoTuneLab(data) {
  const emptyEl = document.getElementById("autoTuneEmpty");
  const contentEl = document.getElementById("autoTuneContent");
  const history = data.tune_history || [];

  if (!data.auto_tuned || history.length === 0) {
    emptyEl.classList.remove("hidden");
    contentEl.classList.add("hidden");
    return;
  }

  emptyEl.classList.add("hidden");
  contentEl.classList.remove("hidden");

  const leaderboard = data.optimization_summary?.leaderboard || [];
  document.getElementById("autoTuneBestGrid").innerHTML = leaderboard
    .map((entry) => {
      const sid = entry.strategy_id;
      const s = data.strategies[sid];
      const bp = s.best_params || {};
      const m = s.metrics;
      const dName = stratDisplayName(sid, s.name);
      const netColor = m.net_r_total >= 0 ? "var(--pos)" : "var(--neg)";

      return `
      <div class="strat-card">
        <div class="strat-card-head">
          <span class="strat-name-wrap"><span class="strat-color-dot" style="background:${s.color};"></span><span>${dName}</span></span>
          ${scoreBadgeHtml(m.strategy_score, m.strategy_grade, m.max_drawdown_r, true)}
        </div>
        <div class="autotune-param-grid">
          <div class="sm-item"><span class="sm-label">wick_mult</span><span class="sm-val">${bp.main_wick_mult ?? "—"}</span></div>
          <div class="sm-item"><span class="sm-label">opp_max</span><span class="sm-val">${bp.opp_wick_max ?? "—"}</span></div>
          <div class="sm-item"><span class="sm-label">slope</span><span class="sm-val">${bp.slope_bars ?? "—"}</span></div>
          <div class="sm-item"><span class="sm-label">${t("thMinSlope")}</span><span class="sm-val">${bp.min_slope_atr ?? "—"}</span></div>
          <div class="sm-item"><span class="sm-label">wait_bars</span><span class="sm-val">${bp.max_trigger_wait_bars ?? "—"}</span></div>
          <div class="sm-item"><span class="sm-label">${t("lblOptRR")}</span><span class="sm-val">${m.rr_target}R</span></div>
          <div class="sm-item"><span class="sm-label">${t("lblWinRate")}</span><span class="sm-val">${m.win_rate_pct}%</span></div>
          ${bp.exit_plan_label ? `<div class="sm-item" style="grid-column: span 2;"><span class="sm-label">${t("thExitPlan")} (${bp.exit_net_r >= 0 ? "+" : ""}${bp.exit_net_r}R)</span><span class="sm-val ltr-num" style="font-size:11px;">${bp.exit_plan_label}</span></div>` : ""}
        </div>
        <button type="button" class="btn-apply-params" data-apply-sid="${sid}">${t("applyToManual")}</button>
      </div>`;
    })
    .join("");

  document.querySelectorAll("[data-apply-sid]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sid = btn.getAttribute("data-apply-sid");
      const bp = data.strategies[sid]?.best_params;
      applyManualParams(bp);
    });
  });

  renderTuneHistoryTable();
}

function populateTuneHistoryFilters(data) {
  const sel = document.getElementById("thFilterStrategy");
  const opts = Object.values(data.strategies).map(
    (s) => `<option value="${s.strategy_id}">${stratDisplayName(s.strategy_id, s.name)}</option>`
  );
  sel.innerHTML = `<option value="">${t("optAllStrategies")}</option>${opts.join("")}`;
}

function renderTuneHistoryTable() {
  if (!lastPayload) return;
  const rows = lastPayload.tune_history || [];
  const sFilter = document.getElementById("thFilterStrategy").value;
  const q = document.getElementById("thFilterSearch").value.toLowerCase().trim();

  let filtered = rows.filter((r) => {
    if (sFilter && r.strategy_id !== sFilter) return false;
    if (!q) return true;
    const blob = `${r.combination_id} ${r.main_wick_mult} ${r.opp_wick_max} ${r.slope_bars} ${r.min_slope_atr ?? ""} ${r.max_trigger_wait_bars}`.toLowerCase();
    return blob.includes(q);
  });

  filtered = filtered.slice().sort((a, b) => {
    const va = a[thSortCol];
    const vb = b[thSortCol];
    if (typeof va === "string" && typeof vb === "string") {
      return thSortDir === "asc" ? va.localeCompare(vb) : vb.localeCompare(va);
    }
    return thSortDir === "asc" ? (va ?? 0) - (vb ?? 0) : (vb ?? 0) - (va ?? 0);
  });

  document.getElementById("tuneHistoryCount").textContent = `${filtered.length} / ${rows.length}`;
  const tbody = document.querySelector("#tuneHistoryTable tbody");
  const visible = filtered.slice(0, 500);
  tbody.innerHTML = visible
    .map((r, idx) => {
      const dName = stratDisplayName(r.strategy_id, r.strategy_name);
      const netCls = r.net_profit_r >= 0 ? "win-txt" : "loss-txt";
      const expCls = r.expectancy_r >= 0 ? "win-txt" : "loss-txt";
      return `<tr class="clickable-row" data-combo-idx="${idx}">
        <td class="num-cell">#${r.combination_id}</td>
        <td>${strategyBadgeHtml(dName, r.strategy_color)}</td>
        <td>${scoreBadgeHtml(r.strategy_score, r.strategy_grade, r.max_drawdown_r)}</td>
        <td class="num-cell">${r.main_wick_mult}</td>
        <td class="num-cell">${r.opp_wick_max}</td>
        <td class="num-cell">${r.slope_bars}</td>
        <td class="num-cell">${r.min_slope_atr ?? "—"}</td>
        <td class="num-cell">${r.max_trigger_wait_bars}</td>
        <td class="num-cell"><b>${r.optimal_rr}R</b></td>
        <td class="num-cell" style="font-size:11px; color:var(--text-secondary);">${r.exit_plan_label || "—"}</td>
        <td class="num-cell">${r.trades_count}</td>
        <td class="num-cell">${r.win_rate_pct}%</td>
        <td class="num-cell">${r.avg_max_rr}R</td>
        <td class="${expCls}">${r.expectancy_r >= 0 ? "+" : ""}${r.expectancy_r}R</td>
        <td class="${netCls}">${r.net_profit_r >= 0 ? "+" : ""}${r.net_profit_r}R</td>
      </tr>`;
    })
    .join("");

  tbody.querySelectorAll("tr.clickable-row").forEach((tr) => {
    tr.addEventListener("click", () => {
      const idx = parseInt(tr.getAttribute("data-combo-idx"), 10);
      openCombinationTradesModal(visible[idx]);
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
        <td>${scoreBadgeHtml(r.strategy_score, r.strategy_grade, r.max_drawdown_r)}</td>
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

function renderOverviewAndCharts(data) {
  const leaderboard = data.optimization_summary?.leaderboard || [];
  const activeKeys = leaderboard.map((e) => e.strategy_id);

  renderGranularMatrix();
  renderAiAdvisor(data);

  document.querySelector("#setupTable tbody").innerHTML = leaderboard
    .map((r) => {
      const dName = stratDisplayName(r.strategy_id, r.name);
      return `<tr>
        <td><span class="rank-tag ${r.rank === 1 ? "top" : ""}">#${r.rank}</span></td>
        <td>${strategyBadgeHtml(dName, r.color)}</td>
        <td>${scoreBadgeHtml(r.strategy_score, r.strategy_grade, r.max_drawdown_r)}</td>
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

  // Heatmap & Equity Curves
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
    { ...DARK_LAYOUT, title: t("chartHeatmapAll") },
    { responsive: true }
  );

  const eqTraces = activeKeys.flatMap((k) => {
    const rawTrace = data.strategies[k].equity_traces[0];
    if (!rawTrace) return [];
    return [
      {
        name: stratDisplayName(k, data.strategies[k].name),
        x: rawTrace.x,
        y: rawTrace.y,
        mode: "lines",
        line: { width: 2, color: data.strategies[k].color },
      },
    ];
  });
  Plotly.newPlot(
    "equityChart",
    eqTraces,
    { ...DARK_LAYOUT, title: t("chartEquityAll") },
    { responsive: true }
  );

  // Profit Peak Curve (0.1 step, R:R 1.0 - 10.0)
  const up = data.universal_peak;
  if (up && up.universal_rr_curve) {
    const c = up.universal_rr_curve;
    const peakTraces = [
      {
        name: t("chartPeakPortfolio"),
        x: c.rr,
        y: c.net_profit_r,
        mode: "lines",
        line: { color: "#4f7df3", width: 2.8 },
      },
      ...activeKeys.flatMap((k) => {
        const sp = up.per_strategy_peaks?.[k];
        if (!sp) return [];
        return [
          {
            name: stratDisplayName(k, sp.name),
            x: sp.curve.rr,
            y: sp.curve.net_profit_r,
            mode: "lines",
            line: { color: sp.color, width: 1.5, dash: "dot" },
            opacity: 0.75,
          },
        ];
      }),
      {
        name: `R* = ${up.universal_peak_rr}R`,
        x: [up.universal_peak_rr],
        y: [up.peak_net_profit_r],
        mode: "markers+text",
        marker: { color: "#34d399", size: 11, line: { color: "#111318", width: 2 } },
        text: [`R* ${up.universal_peak_rr}R (${up.peak_net_profit_r >= 0 ? "+" : ""}${up.peak_net_profit_r}R)`],
        textposition: "top center",
        textfont: { color: "#34d399", family: "JetBrains Mono, monospace", size: 11 },
      },
    ];
    Plotly.newPlot(
      "profitPeakChart",
      peakTraces,
      {
        ...DARK_LAYOUT,
        title: t("chartPeakTitle"),
        xaxis: { ...DARK_LAYOUT.xaxis, title: t("chartPeakX") },
        yaxis: { ...DARK_LAYOUT.yaxis, title: t("chartPeakY") },
        shapes: [
          {
            type: "line",
            x0: up.universal_peak_rr,
            x1: up.universal_peak_rr,
            y0: 0,
            y1: 1,
            xref: "x",
            yref: "paper",
            line: { color: "#34d399", width: 1.5, dash: "dash" },
          },
        ],
      },
      { responsive: true }
    );
  }

  // R:R & MFE Curves Tab
  Plotly.newPlot(
    "setupBarChart",
    [
      {
        name: t("thAvgMaxRR"),
        x: activeKeys.map((k) => stratDisplayName(k, data.strategies[k].name)),
        y: activeKeys.map((k) => data.strategies[k].metrics.avg_max_rr),
        type: "bar",
        marker: { color: "#4f7df3" },
      },
      {
        name: t("thOptRR"),
        x: activeKeys.map((k) => stratDisplayName(k, data.strategies[k].name)),
        y: activeKeys.map((k) => data.strategies[k].metrics.rr_target),
        type: "bar",
        marker: { color: "#34d399" },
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

  const binLabels = data.mfe_bin_labels;
  Plotly.newPlot(
    "mfeHistChart",
    activeKeys.map((k) => ({
      name: stratDisplayName(k, data.strategies[k].name),
      x: binLabels,
      y: data.strategies[k].mfe_bins.counts,
      type: "bar",
      marker: { color: data.strategies[k].color },
    })),
    {
      ...DARK_LAYOUT,
      barmode: "group",
      title: t("chartMfeDist"),
      xaxis: { ...DARK_LAYOUT.xaxis, type: "category", categoryorder: "array", categoryarray: binLabels, title: t("chartMfeBucket") },
      yaxis: { ...DARK_LAYOUT.yaxis, title: t("chartTrades") },
    },
    { responsive: true }
  );

  Plotly.newPlot(
    "rrWinChart",
    activeKeys.map((k) => ({
      name: stratDisplayName(k, data.strategies[k].name),
      x: data.strategies[k].rr_curve.rr,
      y: data.strategies[k].rr_curve.win_rate,
      mode: "lines",
      line: { color: data.strategies[k].color, width: 2 },
    })),
    { ...DARK_LAYOUT, title: t("chartWinVsRR") },
    { responsive: true }
  );

  Plotly.newPlot(
    "rrExpChart",
    activeKeys.map((k) => ({
      name: stratDisplayName(k, data.strategies[k].name),
      x: data.strategies[k].rr_curve.rr,
      y: data.strategies[k].rr_curve.expectancy,
      mode: "lines",
      line: { color: data.strategies[k].color, width: 2 },
    })),
    { ...DARK_LAYOUT, title: t("chartExpVsRR") },
    { responsive: true }
  );

  // ML Insights Tab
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
    if (featImpData.features.length === 0) {
      featImpData = ml.feature_importances;
    }
  });

  document.getElementById("mlTitle").textContent =
    mlTitleParts.length > 0 ? `${t("mlTitleDefault")} (${mlTitleParts.join(" • ")})` : t("mlTitleDefault");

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
    [{ x: featImpData.scores, y: featImpData.features, type: "bar", orientation: "h", marker: { color: "#4f7df3" } }],
    { ...DARK_LAYOUT, margin: { t: 44, r: 20, b: 40, l: 170 }, title: t("chartFeatImp") },
    { responsive: true }
  );

  renderTradeTable();
}

function renderAiAdvisor(data) {
  const ai = data.ai_recommendations;
  const panel = document.getElementById("aiAdvisorPanel");
  if (!ai || !panel) return;

  const statusLabel = (s) => {
    if (s === "Robust") return `<span class="win-txt">${t("aiStatusRobust")}</span>`;
    if (s === "Low Sample Warning") return `<span class="loss-txt">${t("aiStatusLowSample")}</span>`;
    return `<span style="color:var(--text-secondary);">${t("aiStatusModerate")}</span>`;
  };

  // 1. Health & Guardrails
  const healthHtml = (ai.health_guardrails || [])
    .map(
      (h) => `<div class="advisor-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <span>${strategyBadgeHtml(stratDisplayName(h.strategy_id, h.name), h.color)}</span>
        <span class="rule-meta ltr-num">n=${h.trades} • SQN=${h.sqn} • Robust=${h.robust_rr}R • ${statusLabel(h.status)}</span>
      </div>`
    )
    .join("");

  // 2. Decision Tree Rules
  const rules = ai.decision_tree_rules || [];
  const rulesHtml = rules.length
    ? rules
        .map(
          (r) => `<div class="advisor-item">
          <span class="rule-code">${r.rule}</span>
          <span class="rule-meta ltr-num">${r.net_r_before}R → <b class="win-txt">${r.net_r_after}R</b> (<b class="win-txt">+${r.gain_r}R</b> • WR ${r.win_rate_lift_pct >= 0 ? "+" : ""}${r.win_rate_lift_pct}% • Filtered ${r.trades_filtered_pct}%)</span>
        </div>`
        )
        .join("")
    : `<div class="advisor-item" style="color:var(--muted);">${t("aiNoRules")}</div>`;

  // 3. Sessions, Volatility & HTF Alignment
  const sr = ai.sessions_and_regimes || {};
  const sessHtml = (sr.sessions || [])
    .map(
      (s) => `<div class="advisor-item" style="display:flex;justify-content:space-between;">
        <span>${s.session} (${s.trades})</span>
        <span class="ltr-num ${s.net_r >= 0 ? "win-txt" : "loss-txt"}">${s.net_r >= 0 ? "+" : ""}${s.net_r}R (WR ${s.win_rate_pct}%)</span>
      </div>`
    )
    .join("");
  const htf = ai.entry_buffer_and_htf?.htf_alignment;
  const htfHtml = htf
    ? `<div class="advisor-item">
        <div><b>HTF SMA(7) Alignment</b></div>
        <div class="rule-meta ltr-num">Aligned (${htf.aligned_trades}): <b class="${htf.aligned_net_r >= 0 ? "win-txt" : "loss-txt"}">${htf.aligned_net_r >= 0 ? "+" : ""}${htf.aligned_net_r}R</b> (WR ${htf.aligned_win_rate_pct}%) | Counter (${htf.counter_trades}): <b class="${htf.counter_net_r >= 0 ? "win-txt" : "loss-txt"}">${htf.counter_net_r >= 0 ? "+" : ""}${htf.counter_net_r}R</b> (WR ${htf.counter_win_rate_pct}%)</div>
      </div>`
    : "";

  // 4. Exit Simulations & 0.05*ATR Entry Buffer
  const ex = ai.exit_simulations || {};
  const exitHtml = (ex.styles || [])
    .map((st) => {
      const isBest = st.style === ex.best_style;
      return `<div class="advisor-item" style="display:flex;justify-content:space-between;${isBest ? "border-color:var(--pos);" : ""}">
        <span>${isBest ? "★ " : ""}${st.style}</span>
        <span class="ltr-num"><b class="${st.net_r >= 0 ? "win-txt" : "loss-txt"}">${st.net_r >= 0 ? "+" : ""}${st.net_r}R</b> • WR ${st.win_rate_pct}% • DD -${st.max_drawdown_r}R</span>
      </div>`;
    })
    .join("");
  const buf = ai.entry_buffer_and_htf?.buffer_test;
  const bufHtml = buf
    ? `<div class="advisor-item">
        <div><b>0.05 × ATR Entry Buffer Check</b></div>
        <div class="rule-meta ltr-num">${buf.baseline_net_r}R → ${buf.buffered_net_r}R (${buf.gain_r >= 0 ? "+" : ""}${buf.gain_r}R • ${buf.trades_kept}/${buf.trades_total} trades)</div>
      </div>`
    : "";

  panel.innerHTML = `
    <div class="advisor-block"><h4>${t("aiHealthTitle")}</h4><div class="advisor-list">${healthHtml}</div></div>
    <div class="advisor-block"><h4>${t("aiRulesTitle")}</h4><div class="advisor-list">${rulesHtml}</div></div>
    <div class="advisor-block"><h4>${t("aiSessionTitle")}</h4><div class="advisor-list">${sessHtml}${htfHtml}</div></div>
    <div class="advisor-block"><h4>${t("aiExitTitle")}</h4><div class="advisor-list">${exitHtml}${bufHtml}</div></div>
  `;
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
  lastFilteredTrades = filtered;

  const tbody = document.querySelector("#tradeTable tbody");
  tbody.innerHTML = filtered
    .map(
      (r, idx) => `<tr class="clickable-row" data-trade-idx="${idx}">
      <td class="num-cell">${r.entry_time}</td>
      <td><b>${r.symbol}</b></td>
      <td class="num-cell">${r.timeframe}</td>
      <td>${strategyBadgeHtml(stratDisplayName(r.strategy_id, r.strategy_name), r.color)}</td>
      <td class="${r.outcome === "WIN" ? "win-txt" : "loss-txt"}">${r.outcome}</td>
      <td class="num-cell">${r.rr_target}R</td>
      <td class="num-cell">${r.max_rr}R</td>
      <td class="${r.net_r >= 0 ? "win-txt" : "loss-txt"}">${r.net_r >= 0 ? "+" : ""}${r.net_r}R</td>
      <td class="num-cell">${r.ml_prob !== null ? (r.ml_prob * 100).toFixed(1) + "%" : "—"}</td>
      <td class="num-cell">${r.ml_pred_max_rr !== null ? r.ml_pred_max_rr + "R" : "—"} <span class="row-chart-icon" style="margin-inline-start:6px;">📈</span></td>
    </tr>`
    )
    .join("");

  tbody.querySelectorAll("tr.clickable-row").forEach((tr) => {
    tr.addEventListener("click", () => {
      const idx = parseInt(tr.getAttribute("data-trade-idx"), 10);
      openTradeChartModal(lastFilteredTrades, idx);
    });
  });
}

async function openCombinationTradesModal(comboRow) {
  if (!lastPayload || !lastPayload.job_id || !comboRow) return;
  const modal = document.getElementById("comboTradesModal");
  document.getElementById("comboModalTitle").textContent = `${t("comboTradesTitle")} — #${comboRow.combination_id} (${stratDisplayName(comboRow.strategy_id, comboRow.strategy_name)})`;
  document.getElementById("comboModalSub").textContent =
    `wick:${comboRow.main_wick_mult} • opp:${comboRow.opp_wick_max} • slope:${comboRow.slope_bars} • min_slope:${comboRow.min_slope_atr ?? "—"} • wait:${comboRow.max_trigger_wait_bars} • Opt:${comboRow.optimal_rr}R`;

  const tbody = document.querySelector("#comboTradesTable tbody");
  tbody.innerHTML = `<tr><td colspan="8" style="color:var(--muted);">Loading...</td></tr>`;
  modal.classList.remove("hidden");

  const url = `/api/combination-trades/${lastPayload.job_id}/${comboRow.combination_id}?strategy_id=${encodeURIComponent(comboRow.strategy_id)}`;
  const resp = await fetch(url);
  const data = await resp.json();
  const trades = data.trades || [];

  if (trades.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="color:var(--muted);">No trades recorded for this combination.</td></tr>`;
    return;
  }

  tbody.innerHTML = trades
    .map(
      (r, idx) => `<tr class="clickable-row" data-ct-idx="${idx}">
      <td class="num-cell">${r.entry_time}</td>
      <td><b>${r.symbol}</b></td>
      <td class="num-cell">${r.timeframe}</td>
      <td class="${r.outcome === "WIN" ? "win-txt" : "loss-txt"}">${r.outcome}</td>
      <td class="num-cell">${r.rr_target}R</td>
      <td class="num-cell">${r.max_rr}R</td>
      <td class="${r.net_r >= 0 ? "win-txt" : "loss-txt"}">${r.net_r >= 0 ? "+" : ""}${r.net_r}R</td>
      <td><span class="row-chart-icon">📈</span></td>
    </tr>`
    )
    .join("");

  tbody.querySelectorAll("tr.clickable-row").forEach((tr) => {
    tr.addEventListener("click", () => {
      const idx = parseInt(tr.getAttribute("data-ct-idx"), 10);
      openTradeChartModal(trades, idx);
    });
  });
}

function closeTradeChartModal() {
  document.getElementById("tradeChartModal").classList.add("hidden");
  if (tvChartInstance) {
    tvChartInstance.remove();
    tvChartInstance = null;
  }
}

function navigateModalTrade(delta) {
  if (!modalTradesList.length) return;
  const next = modalTradeIdx + delta;
  if (next >= 0 && next < modalTradesList.length) {
    openTradeChartModal(modalTradesList, next);
  }
}

function toUnixSec(ts) {
  if (ts === null || ts === undefined) return null;
  const n = Number(ts);
  if (!Number.isFinite(n)) return null;
  return n > 1e11 ? Math.floor(n / 1000) : Math.floor(n);
}

async function openTradeChartModal(tradesList, index) {
  modalTradesList = tradesList;
  modalTradeIdx = index;
  const trade = tradesList[index];
  if (!trade) return;

  const modal = document.getElementById("tradeChartModal");
  const container = document.getElementById("tvChartContainer");
  const errEl = document.getElementById("tvChartError");
  errEl.classList.add("hidden");
  modal.classList.remove("hidden");

  document.getElementById("prevTradeBtn").disabled = index <= 0;
  document.getElementById("nextTradeBtn").disabled = index >= tradesList.length - 1;
  document.getElementById("modalSymTf").textContent = `${trade.symbol} • ${trade.timeframe} (${trade.side || "LONG"})`;
  document.getElementById("modalStratBadge").innerHTML = strategyBadgeHtml(
    stratDisplayName(trade.strategy_id, trade.strategy_name),
    trade.color
  );
  const outCls = trade.outcome === "WIN" ? "win-txt" : "loss-txt";
  document.getElementById("modalOutcomeBadge").innerHTML =
    `<span class="${outCls}">${trade.outcome} (${trade.net_r >= 0 ? "+" : ""}${trade.net_r}R)</span>`;

  document.getElementById("modalTelemetry").innerHTML = `
    <div class="tel-item"><span class="tel-label">${t("telSetupTime")}</span><span class="tel-val">${trade.setup_time || trade.entry_time}</span></div>
    <div class="tel-item"><span class="tel-label">${t("telEntryPrice")}</span><span class="tel-val">${trade.entry_price}</span></div>
    <div class="tel-item"><span class="tel-label">${t("telSlPrice")}</span><span class="tel-val" style="color:var(--neg);">${trade.sl_price}</span></div>
    <div class="tel-item"><span class="tel-label">${t("telTpPrice")}</span><span class="tel-val" style="color:var(--pos);">${trade.tp_price}</span></div>
    <div class="tel-item"><span class="tel-label">${t("telRiskPct")}</span><span class="tel-val">${trade.risk_pct ?? "—"}%</span></div>
    <div class="tel-item"><span class="tel-label">${t("telMaxRR")}</span><span class="tel-val">${trade.max_rr}R</span></div>
    <div class="tel-item"><span class="tel-label">${t("telNetR")}</span><span class="tel-val ${outCls}">${trade.net_r >= 0 ? "+" : ""}${trade.net_r}R</span></div>
    <div class="tel-item"><span class="tel-label">${t("telMlProb")}</span><span class="tel-val">${trade.ml_prob !== null && trade.ml_prob !== undefined ? (trade.ml_prob * 100).toFixed(1) + "%" : "—"}</span></div>
  `;

  if (tvChartInstance) {
    tvChartInstance.remove();
    tvChartInstance = null;
  }
  container.innerHTML = "";

  try {
    const parseIsoSec = (s) => {
      if (!s) return null;
      const ms = Date.parse(String(s).replace(" ", "T") + (String(s).includes("Z") ? "" : "Z"));
      return Number.isFinite(ms) ? Math.floor(ms / 1000) : null;
    };
    const setupParam = toUnixSec(trade.setup_ts) ?? parseIsoSec(trade.setup_time) ?? parseIsoSec(trade.entry_time);
    const entryParam = toUnixSec(trade.entry_ts) ?? parseIsoSec(trade.entry_time);
    const exitParam = toUnixSec(trade.exit_ts) ?? parseIsoSec(trade.exit_time) ?? parseIsoSec(trade.entry_time);
    const qs = new URLSearchParams({
      symbol: trade.symbol,
      timeframe: trade.timeframe,
      setup_ts: String(setupParam),
      entry_ts: String(entryParam),
      exit_ts: String(exitParam),
      entry_price: String(trade.entry_price),
      bars_before: "50",
      bars_after: "40",
    });
    const resp = await fetch(`/api/trade-chart?${qs.toString()}`);
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.detail || "Failed to load chart candles");
    }

    const chart = LightweightCharts.createChart(container, {
      width: container.clientWidth,
      height: 520,
      layout: {
        background: { color: "#090b10" },
        textColor: "#9ca3af",
        fontFamily: "JetBrains Mono, monospace",
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.04)" },
        horzLines: { color: "rgba(255,255,255,0.04)" },
      },
      crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: "rgba(255,255,255,0.08)" },
      rightPriceScale: { borderColor: "rgba(255,255,255,0.08)" },
    });
    tvChartInstance = chart;

    const candles = (data.candles || []).map((c) => ({ ...c, time: toUnixSec(c.time) }));
    const sma7Data = (data.sma7 || []).map((p) => ({ ...p, time: toUnixSec(p.time) }));
    const setupTs = toUnixSec(data.setup_ts ?? setupParam);
    const entryTs = toUnixSec(data.entry_ts ?? entryParam);
    const exitTs = toUnixSec(data.exit_ts ?? exitParam);
    const spanCandles = candles.filter((c) => c.time >= entryTs && c.time <= exitTs);

    // Shaded TP & SL Risk/Reward Zones (Entry -> Exit)
    if (spanCandles.length >= 2) {
      const tpZone = chart.addBaselineSeries({
        baseValue: { type: "price", price: trade.entry_price },
        topFillColor1: "rgba(16, 185, 129, 0.14)",
        topFillColor2: "rgba(16, 185, 129, 0.14)",
        topLineColor: "rgba(16, 185, 129, 0)",
        bottomFillColor1: "rgba(16, 185, 129, 0.14)",
        bottomFillColor2: "rgba(16, 185, 129, 0.14)",
        bottomLineColor: "rgba(16, 185, 129, 0)",
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
      });
      tpZone.setData(spanCandles.map((c) => ({ time: c.time, value: trade.tp_price })));

      const slZone = chart.addBaselineSeries({
        baseValue: { type: "price", price: trade.entry_price },
        topFillColor1: "rgba(239, 68, 68, 0.14)",
        topFillColor2: "rgba(239, 68, 68, 0.14)",
        topLineColor: "rgba(239, 68, 68, 0)",
        bottomFillColor1: "rgba(239, 68, 68, 0.14)",
        bottomFillColor2: "rgba(239, 68, 68, 0.14)",
        bottomLineColor: "rgba(239, 68, 68, 0)",
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
      });
      slZone.setData(spanCandles.map((c) => ({ time: c.time, value: trade.sl_price })));
    }

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#10b981",
      downColor: "#ef4444",
      borderUpColor: "#10b981",
      borderDownColor: "#ef4444",
      wickUpColor: "#10b981",
      wickDownColor: "#ef4444",
    });
    candleSeries.setData(candles);

    if (sma7Data.length > 0) {
      const smaSeries = chart.addLineSeries({
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: false,
      });
      smaSeries.setData(sma7Data);
    }

    // Horizontal Price Lines
    candleSeries.createPriceLine({
      price: trade.entry_price,
      color: "#4f7df3",
      lineWidth: 1,
      lineStyle: LightweightCharts.LineStyle.Dashed,
      axisLabelVisible: true,
      title: `Entry: ${trade.entry_price}`,
    });
    candleSeries.createPriceLine({
      price: trade.sl_price,
      color: "#ef4444",
      lineWidth: 2,
      lineStyle: LightweightCharts.LineStyle.Solid,
      axisLabelVisible: true,
      title: `SL: ${trade.sl_price}`,
    });
    candleSeries.createPriceLine({
      price: trade.tp_price,
      color: "#10b981",
      lineWidth: 2,
      lineStyle: LightweightCharts.LineStyle.Solid,
      axisLabelVisible: true,
      title: `TP (${trade.rr_target}R): ${trade.tp_price}`,
    });
    if (trade.be_trigger_price) {
      candleSeries.createPriceLine({
        price: trade.be_trigger_price,
        color: "#38bdf8",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
        title: `${t("chartBeLabel")}: ${trade.be_trigger_price}`,
      });
    }
    if (trade.tp1_price) {
      candleSeries.createPriceLine({
        price: trade.tp1_price,
        color: "#34d399",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        axisLabelVisible: true,
        title: `${t("chartTp1Label")}: ${trade.tp1_price}`,
      });
    }
    if (trade.tp2_price) {
      candleSeries.createPriceLine({
        price: trade.tp2_price,
        color: "#059669",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dotted,
        axisLabelVisible: true,
        title: `${t("chartTp2Label")}: ${trade.tp2_price}`,
      });
    }
    if (trade.max_rr_price) {
      candleSeries.createPriceLine({
        price: trade.max_rr_price,
        color: "#f59e0b",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dotted,
        axisLabelVisible: true,
        title: `MFE (${trade.max_rr}R)`,
      });
    }

    // Markers (Setup on bar i, Entry on bar j >= i+1, Exit on bar k >= j)
    const isLong = (trade.side || "LONG") === "LONG";
    const markers = [];
    if (setupTs) {
      markers.push({
        time: setupTs,
        position: isLong ? "belowBar" : "aboveBar",
        color: "#f59e0b",
        shape: isLong ? "arrowUp" : "arrowDown",
        text: "SETUP (CLOSED)",
      });
    }
    if (entryTs) {
      markers.push({
        time: entryTs,
        position: isLong ? "belowBar" : "aboveBar",
        color: "#4f7df3",
        shape: "circle",
        text: `ENTRY @ ${trade.entry_price}`,
      });
    }
    if (exitTs) {
      markers.push({
        time: exitTs,
        position: isLong ? "aboveBar" : "belowBar",
        color: trade.outcome === "WIN" ? "#10b981" : "#ef4444",
        shape: isLong ? "arrowDown" : "arrowUp",
        text: trade.outcome === "WIN" ? `TP HIT (+${trade.net_r}R)` : `SL HIT (-1R)`,
      });
    }
    markers.sort((a, b) => a.time - b.time);
    candleSeries.setMarkers(markers);

    chart.timeScale().fitContent();
  } catch (err) {
    errEl.textContent = `Chart Error: ${err.message}`;
    errEl.classList.remove("hidden");
  }
}

function openDiagnosticLogModal() {
  if (!lastPayload) return;
  document.getElementById("diagLogHashBadge").textContent = `#${(lastPayload.run_hash || "").slice(0, 12)}`;
  document.getElementById("diagnosticLogPre").textContent = lastPayload.diagnostic_log || "";
  document.getElementById("diagnosticLogModal").classList.remove("hidden");
}

async function copyDiagnosticLog() {
  if (!lastPayload || !lastPayload.diagnostic_log) return;
  try {
    await navigator.clipboard.writeText(lastPayload.diagnostic_log);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = lastPayload.diagnostic_log;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
  }
  const toast = document.getElementById("toastBanner");
  toast.textContent = t("copyToast");
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 2800);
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

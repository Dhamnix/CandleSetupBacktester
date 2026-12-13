# `description.md` — AI-Context Architectural Blueprint

> **Purpose:** This document is the single-source technical reference for `CandleSetupBacktester`. Any AI coding assistant or developer reading `description.md` in a new session can immediately understand the plugin architecture, mathematical trading rules, parallel execution flow, API contract, bilingual frontend, and safe modification boundaries.

---

## 1. Project Overview & Core Purpose

`CandleSetupBacktester` is a **plugin-based, strategy-agnostic** Python algorithmic trading research, backtesting, Risk-to-Reward (R:R) optimization, and Machine Learning platform. It ships with a 1:1 TradingView Pine Script v6 implementation of **"Setup + Momentum Filter | Dhamnix"** decomposed into 4 completely independent strategies, and supports dropping in new `BaseStrategy` plugins with zero core engine or UI edits.

### Tech Stack
- **Language:** Python 3.10+ (verified on Python 3.14.3 in `.venv`)
- **Data & Numerics:** `pandas`, `numpy`, `ccxt` (public OHLCV endpoints, no API keys required)
- **Concurrency:** `concurrent.futures.ThreadPoolExecutor` (network I/O) & `concurrent.futures.ProcessPoolExecutor` (CPU-bound backtesting, R:R sweeps, ML)
- **Machine Learning:** `lightgbm` (`LGBMClassifier`, `LGBMRegressor`) + `scikit-learn` (`RandomForestClassifier`, `RandomForestRegressor`, `TimeSeriesSplit`, `roc_auc_score`, `mean_absolute_error`)
- **Web Backend:** `FastAPI` + `uvicorn` + `python-multipart`
- **Web Frontend:** Pure HTML5 + CSS3 + Vanilla JavaScript (`static/`) + `Plotly.js v2.35.2` (CDN), bilingual `EN | فا` RTL/LTR with `Inter`, `Vazirmatn`, and `JetBrains Mono`

---

## 2. Directory Structure & File Responsibilities

```text
AutoBackTester/
├── AGENTS.md                        # Non-negotiable engineering, TradingView parity, and Git workflow rules
├── README.md                        # User quickstart & launch commands
├── description.md                   # This AI-Context Blueprint
├── requirements.txt                 # Python dependencies
├── .gitignore                       # Ignores .venv/, data/, outputs/, __pycache__/
├── main.py                          # Default launcher (starts FastAPI + opens browser) & --cli batch mode
├── strategies/                      # Layer 2: Pluggable Strategy Plugins
│   ├── __init__.py
│   ├── base_strategy.py             # Strict Abstract Base Class (BaseStrategy)
│   ├── _example_template.py         # Ignored template (_ prefix) showing how to write a new strategy
│   └── setupstrategy/
│       ├── __init__.py
│       ├── setup_common.py          # Shared 1:1 Pine Script v6 indicator & candle anatomy logic
│       └── setup_strategies.py      # 4 standalone BaseStrategy classes (green/yellow long, red/yellow short)
├── src/                             # Layer 1: Strategy-Agnostic Core Engine
│   ├── __init__.py
│   ├── strategy_registry.py         # Dynamic auto-discovery loader scanning strategies/
│   ├── indicators.py                # Exact TradingView RMA/EMA/SMA/RSI/ATR/ADX implementations
│   ├── data_fetcher.py              # Multithreaded ccxt downloader, pagination, /data/ cache, CSV parser
│   ├── backtester.py                # Generic STOP & MARKET simulator, MFE (max_rr), ProcessPoolExecutor
│   ├── optimizer.py                 # Generic R:R (1.0–10.0) sweep, Leaderboard & Final Verdict summary
│   ├── ml_pipeline.py               # Dynamic feature discovery & per-strategy Walk-Forward ML
│   └── server.py                    # FastAPI server (/api/strategies, /api/config, /api/run-backtest)
├── static/
│   ├── index.html                   # Institutional dark-mode terminal UI + EN|فا toggle + 5-tab workspace
│   ├── style.css                    # Obsidian/glassmorphic styling + RTL/LTR logical CSS
│   └── app.js                       # i18n dictionary, dynamic strategy selector, Plotly charts, CSV export
├── tests/
│   └── test_strategy.py             # Unit & integration tests (indicators, registry, MFE, ML, FastAPI)
└── data/                            # Local OHLCV CSV cache + data/custom/ for user CSVs (gitignored)
```

---

## 3. Plugin Architecture (`strategies/` & `src/strategy_registry.py`)

### `BaseStrategy` Contract (`strategies/base_strategy.py`)
Every strategy subclass must define:
- **Metadata:** `strategy_id: str`, `name: str`, `group: str`, `color: str`, `description: str`
- **`get_default_params() -> dict`:** Default parameters exposed automatically to the API/UI.
- **`get_custom_feature_names() -> list[str]` (optional):** Custom zero-lookahead ML feature names.
- **`generate_signals(df, params) -> pd.DataFrame`:** Must output standardized columns:
  - `signal`: `1` (Long), `-1` (Short), `0` (None)
  - `order_type`: `"STOP"` (pending trigger) or `"MARKET"` (next-bar open)
  - `entry_price`: trigger price for `"STOP"`, or `NaN` for `"MARKET"`
  - `sl_price`: exact Stop-Loss level
  - `max_wait_bars`: pending validity window for `"STOP"` orders
  - Optional `feat_*` columns for strategy-specific ML features.

### Auto-Discovery (`src/strategy_registry.py`)
- `discover_strategies()` recursively scans `strategies/` (skipping `base_strategy.py` and any file/folder starting with `_`), imports each module, instantiates concrete `BaseStrategy` subclasses, and returns `dict[str, BaseStrategy]`.

---

## 4. Built-In `setupstrategy` Rules (1:1 Pine Script v6 Specification)

Implemented in `strategies/setupstrategy/setup_common.py` and `setup_strategies.py`:

### Indicators (`src/indicators.py`)
- `sma7 = tv_sma(close, 7)`, `vol_ma = tv_sma(volume, 20)`
- `rsi = tv_rsi(close, 14)` (SMA-seeded Wilder's `tv_rma`)
- `atr = tv_atr(high, low, close, 14)` (`tv_rma` of True Range)
- `adx = tv_adx(high, low, close, 14)` (`ta.dmi` ADX via `tv_rma`)
- `ema50 = tv_ema(close, 50)`, `ema200 = tv_ema(close, 200)`

### 4 Independent Strategies
1. **`setup_long_green` (`#10b981`):** `body > 0` & `lower_wick >= main_wick_mult * body` & `upper_wick < opp_wick_max * body` & `(low <= sma7 <= min(open, close))` & `sma7 > sma7.shift(slope_bars)` & `close > open`
2. **`setup_long_yellow` (`#f59e0b`):** Same long wick & rising SMA7 conditions, but `close < open`
3. **`setup_short_red` (`#ef4444`):** `body > 0` & `upper_wick >= main_wick_mult * body` & `lower_wick < opp_wick_max * body` & `(max(open, close) <= sma7 <= high)` & `sma7 < sma7.shift(slope_bars)` & `close < open`
4. **`setup_short_yellow` (`#eab308`):** Same short wick & falling SMA7 conditions, but `close > open`

### Pending Trigger Execution & `max_rr` (MFE) (`src/backtester.py`)
- **Long STOP:** `entry_price = high[i] + 0.01 * atr[i]`, `sl_price = low[i] - 0.05 * atr[i]`.
- **Short STOP:** `entry_price = low[i] - 0.01 * atr[i]`, `sl_price = high[i] + 0.05 * atr[i]`.
- Evaluates `i + 1 .. i + max_wait_bars` (`3`): `invalidated` if SL hit before trigger; `expired` if unfilled; conservatively `active` + stopped out (`max_rr = 0.0`) if a single candle crosses both `entry_price` and `sl_price`.
- Tracks `max_rr` (MFE in R-multiples) strictly prior to SL hit (bar where SL hits does not contribute highs/lows to `max_rr`).
- Runs across all `(strategy, symbol, timeframe)` combinations in parallel via `ProcessPoolExecutor`.

---

## 5. Data Pipeline, Optimization & ML Pipeline

- **Data Fetching (`src/data_fetcher.py`):** `DataFetcher.fetch_pairs_parallel` uses `ThreadPoolExecutor(max_workers=8)` with thread-local `ccxt` instances (`binance` -> `bybit` -> `okx`), pagination, duration-aware `/data/{SYMBOL}_{QUOTE}_{TF}.csv` caching, and `parse_ohlcv_csv()` for `data/custom/` and UI uploads.
- **Optimization & Leaderboard (`src/optimizer.py`):**
  - `optimize_strategies` sweeps R:R `1.0–10.0` (step `0.25`) in parallel per strategy, maximizing `net_r_total` and `expectancy_r`.
  - `build_strategy_leaderboard` ranks all tested strategies head-to-head.
  - `compute_final_optimization_summary` computes `weighted_avg_rr`, `simple_mean_rr`, `combined_net_r`, `combined_win_rate_pct`, and `winner`.
- **Dual-Task Walk-Forward ML (`src/ml_pipeline.py`):**
  - `extract_feature_columns` dynamically collects `mkt_*` (7 standard market features attached by `backtester.py`) + strategy `feat_*` columns.
  - `run_per_strategy_walk_forward_ml` trains independent `LightGBM`/`RandomForest` Classifiers + Regressors per strategy in parallel using `TimeSeriesSplit` with exit-time purging.

---

## 6. API Contract & Bilingual Frontend

### FastAPI Endpoints (`src/server.py`)
- `GET /` -> `static/index.html`
- `GET /api/strategies` -> `{"strategies": [...]}` (auto-discovered metadata)
- `GET /api/config` -> `top_10_coins`, `supported_timeframes`, `strategies`, `defaults`
- `POST /api/run-backtest` (`multipart/form-data`) -> accepts `strategy_ids`, `symbols`, `timeframes`, `days` (`7..365`), tuning params, `ml_threshold`, `ml_model_type`, `force_refresh`, `custom_files`. Returns `strategies` (per-strategy metrics, `rr_curve`, `mfe_bins`, `chart_matrix`, `equity_traces`, `ml`), `optimization_summary` (`winner`, `leaderboard`, `weighted_avg_rr`, `simple_mean_rr`, `combined_net_r`, `combined_win_rate_pct`, `per_strategy_best_rr`), `mfe_bin_labels`, `trade_log`, `execution_stats`, `warnings`.

### Frontend (`static/index.html`, `static/style.css`, `static/app.js`)
- Institutional dark-mode terminal (`#090b10` obsidian, `#111520` glassmorphic cards).
- Instant `EN | فا` bilingual switcher persisted in `localStorage` (`candle_lang`), switching `dir="rtl"`/`dir="ltr"` and `Vazirmatn`/`Inter` while keeping `JetBrains Mono` + `dir="ltr"` on numbers, R:R ratios, tickers, and Plotly charts.
- Dynamic sidebar strategy selector, Top 10 coin chips, drag-and-drop CSV zone, timeframe pills, duration slider (`7–365` days), Final Optimization Verdict banner, ranked Strategy Scorecards, Strategy Filter Pill Bar, and 5 interactive tabs.

---

## 7. How to Run & Modify

```powershell
# Launch Web Terminal (auto-opens http://127.0.0.1:8000)
.\.venv\Scripts\python.exe main.py

# Headless CLI batch mode
.\.venv\Scripts\python.exe main.py --cli --days 365

# Run unit & integration tests
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- **Add/Edit Strategies:** Add or edit files in `strategies/` subclassing `BaseStrategy`.
- **Edit Core Engine:** Modify `src/backtester.py`, `src/optimizer.py`, `src/ml_pipeline.py`, or `src/indicators.py`.
- **Edit UI / Translations:** Modify `static/index.html`, `static/style.css`, and `TRANSLATIONS` in `static/app.js`.
- **Git Rule (`AGENTS.md`):** Always run tests, commit, and `git push origin main` after each stage.

# `description.md` — AI-Context Architectural Blueprint

> **Purpose:** This document is a complete technical reference for `CandleSetupBacktester` (**"Setup + Momentum Filter | Dhamnix"**). Any AI coding assistant or developer reading this file can understand the entire system, its mathematical rules, data flow, API contract, and modification boundaries without reading every source file first.

---

## 1. Project Overview & Core Purpose

`CandleSetupBacktester` is a modular Python algorithmic trading research, backtesting, Risk-to-Reward (R:R) optimization, and Machine Learning filtering system built as a **1:1 translation** of the TradingView Pine Script v6 strategy **"Setup + Momentum Filter | Dhamnix"**.

### Tech Stack
- **Language:** Python 3.10+ (verified on Python 3.14.3 in `.venv`)
- **Data & Numerics:** `pandas`, `numpy`, `ccxt` (public OHLCV endpoints, no API keys required)
- **Machine Learning:** `lightgbm` (`LGBMClassifier`, `LGBMRegressor`) + `scikit-learn` (`RandomForestClassifier`, `RandomForestRegressor`, `TimeSeriesSplit`, `roc_auc_score`, `mean_absolute_error`)
- **Web Backend:** `FastAPI` + `uvicorn` + `python-multipart`
- **Web Frontend (Primary):** Pure HTML5 + CSS3 + Vanilla JavaScript (`static/`) + `Plotly.js v2.35.2` (via CDN)
- **Alternative UI & Reporting:** `Streamlit` + `Plotly` (`app.py`), standalone HTML generator (`report_generator.py` -> `dashboard.html`), and `matplotlib` / `seaborn`

---

## 2. Directory Structure & File Responsibilities

```text
AutoBackTester/
├── AGENTS.md                 # Non-negotiable engineering, TradingView parity, and Git workflow rules
├── README.md                 # User quickstart & launch commands
├── description.md            # This AI-Context Blueprint
├── requirements.txt          # Python dependencies
├── .gitignore                # Ignores .venv/, data/, data_cache/, __pycache__/, generated reports
├── strategy.py               # [USER-EDITABLE] Pine Script v6 signal rules, SL/trigger levels, expiry
├── indicators.py             # Exact TradingView RMA/EMA/SMA/RSI/ATR/ADX implementations
├── data_fetcher.py           # ccxt multi-exchange OHLCV downloader, pagination, /data/ cache, CSV parser
├── backtester.py             # Pending-trigger execution engine, MFE (max_rr), fixed-R:R & equity metrics
├── optimizer.py              # R:R (1.0–10.0, step 0.25) & Expectancy sweep per setup category
├── ml_pipeline.py            # Dual-task Walk-Forward ML (Classifier + Regressor) with exit-time purging
├── server.py                 # FastAPI web server (serves static/ + /api/config + /api/run-backtest)
├── static/
│   ├── index.html            # Dark-mode control panel & 4-tab interactive Plotly dashboard
│   ├── style.css             # Responsive dark-mode styling
│   └── app.js                # Vanilla JS state, FormData API calls, Plotly charts, CSV export, table filters
├── app.py                    # Alternative Streamlit + Plotly Web GUI (streamlit run app.py)
├── report_generator.py       # Standalone dark-mode HTML dashboard generator (dashboard.html)
├── main.py                   # Default launcher (starts FastAPI + opens browser) & --cli batch mode
├── tests/
│   └── test_strategy.py      # Unit & integration tests (indicators, MFE, ML, FastAPI TestClient)
├── data/                     # Local OHLCV CSV cache + data/custom/ for user CSVs (gitignored)
├── data_loader.py            # [Legacy v1] Superseded by data_fetcher.py
└── ml_model.py               # [Legacy v1] Superseded by ml_pipeline.py
```

### Detailed Module Breakdown

| File | Main Classes / Functions | Inputs | Outputs |
| :--- | :--- | :--- | :--- |
| `strategy.py` | `StrategyConfig`, `DhamnixSetupStrategy.generate_signals(df)`, `SETUP_CATEGORIES`, `SETUP_LABELS` | Raw OHLCV `DataFrame` | Enriched `DataFrame` with indicators, 4 setup booleans, `setup_type`, `direction`, `trigger_price`, `sl_price`, and ML features |
| `indicators.py` | `tv_sma`, `tv_ema`, `tv_rma`, `tv_rsi`, `tv_tr`, `tv_atr`, `tv_adx` | `pd.Series` price/volume | `pd.Series` matching TradingView Pine Script v6 |
| `data_fetcher.py` | `DataFetcher` (`fetch_ohlcv`, `load_all_charts`, `load_custom_csvs`), `parse_ohlcv_csv`, `TOP_10_COINS`, `SUPPORTED_TIMEFRAMES` | Symbols, timeframes, `days` (7–365), CSV files | `dict[tuple[str, str], pd.DataFrame]` (UTC timestamps) |
| `backtester.py` | `BacktestConfig`, `backtest_chart`, `backtest_portfolio`, `evaluate_fixed_rr_on_trades`, `simulate_equity_curve`, `compute_metrics`, `ML_FEATURE_COLUMNS` | Enriched chart(s) + `BacktestConfig` | `(active_trades_df, setups_df)`, evaluated trades with `net_r`, portfolio metrics dict |
| `optimizer.py` | `optimize_rr`, `compute_fill_rates`, `DEFAULT_RR_GRID` | `active_trades`, `setups_df`, `BacktestConfig` | `(opt_df, optimal_by_setup)` across R:R `1.0..10.0` |
| `ml_pipeline.py` | `MLPipelineResult`, `run_walk_forward_ml` | Evaluated trades `DataFrame` | `MLPipelineResult` (`oos_trades` with `ml_prob` & `ml_pred_max_rr`, `baseline_metrics`, `filtered_metrics`, `feature_importances`, `classifier_auc`, `regressor_mae`) |
| `server.py` | `app` (`FastAPI`), `serve_index`, `get_config`, `run_backtest_endpoint` | HTTP `GET`/`POST` (`multipart/form-data`) | `static/index.html`, config JSON, full backtest/ML JSON |
| `app.py` | `main`, `_render_sidebar`, `_execute_pipeline`, `_render_results` | Streamlit UI state | Interactive Streamlit + Plotly web app |
| `report_generator.py` | `generate_html_dashboard` | Evaluated trades, `opt_df`, `optimal_by_setup`, `ml_res` | Standalone `dashboard.html` |
| `main.py` | `launch_web_ui`, `run_pipeline`, `parse_args` | CLI flags (`--cli`, `--host`, `--port`, `--no-browser`, `--days`, etc.) | Launches FastAPI + browser by default, or runs headless CLI pipeline with `--cli` |

---

## 3. Exact Strategy & Trading Rules (1:1 Specification)

All signal detection, indicator parameters, and pending-order rules live in `strategy.py` (`StrategyConfig` and `DhamnixSetupStrategy`).

### A. Indicator Formulas (`indicators.py`)
- **`sma7`:** `tv_sma(close, 7)` — simple moving average over 7 bars.
- **`vol_ma`:** `tv_sma(volume, 20)` — simple moving average of volume over 20 bars.
- **`rsi`:** `tv_rsi(close, 14)` — Wilder's smoothing (`tv_rma`) seeded with the SMA of the first 14 values of `up = max(diff, 0)` and `down = max(-diff, 0)`, then recursive `rma[i] = (x[i] + 13 * rma[i-1]) / 14`.
- **`atr`:** `tv_atr(high, low, close, 14)` — `tv_rma(tv_tr(high, low, close), 14)`.
- **`adx`:** `tv_adx(high, low, close, 14)` — TradingView `ta.dmi(14, 14)` ADX using `tv_rma`.
- **`ema50`, `ema200`:** `tv_ema(close, 50)` and `tv_ema(close, 200)` — SMA-seeded exponential moving averages.

### B. SMA 7 Slope & Candle Anatomy
- `sma7_slope_up = sma7 > sma7.shift(slope_bars)` (default `slope_bars = 1`)
- `sma7_slope_down = sma7 < sma7.shift(slope_bars)`
- `body = abs(close - open)`
- `lower_wick = min(open, close) - low`
- `upper_wick = high - max(open, close)`
- `valid_body = body > 0`

### C. 4 Distinct Setup Categories (Tracked Separately)
1. **`long_green` (Green Box Long):**
   `valid_body` AND `lower_wick >= main_wick_mult * body` AND `upper_wick < opp_wick_max * body` AND `(low <= sma7 <= min(open, close))` AND `sma7_slope_up` AND `close > open`
2. **`long_yellow` (Yellow Box Long):**
   Same `long_setup` conditions as above, with `close < open` (bearish candle)
3. **`short_red` (Red Box Short):**
   `valid_body` AND `upper_wick >= main_wick_mult * body` AND `lower_wick < opp_wick_max * body` AND `(max(open, close) <= sma7 <= high)` AND `sma7_slope_down` AND `close < open`
4. **`short_yellow` (Yellow Box Short):**
   Same `short_setup` conditions as above, with `close > open` (bullish candle)

*(Defaults: `main_wick_mult = 2.0`, `opp_wick_max = 2.0`.)*

### D. Confirmation Flags
- `rsi_long`: `(rsi > 70) & (rsi.shift(1) <= 70)`
- `rsi_short`: `(rsi < 30) & (rsi.shift(1) >= 30)`
- `vol_up`: `volume > volume.shift(1)`
- `ma_vol_up`: `volume > vol_ma`
- `rsi_flag`: `rsi_long` for long setups, `rsi_short` for short setups.

### E. Pending Trigger Entry, Stop-Loss & `max_rr` (MFE) Mechanics
When a setup candle closes at index `i`:
- **Long (`long_green`, `long_yellow`):**
  - Buy Stop trigger: `entry_price = high[i] + tick_buffer_atr * atr[i]` (default `tick_buffer_atr = 0.01`)
  - Stop Loss: `sl_price = low[i] - sl_buffer_atr * atr[i]` (default `sl_buffer_atr = 0.05`)
- **Short (`short_red`, `short_yellow`):**
  - Sell Stop trigger: `entry_price = low[i] - tick_buffer_atr * atr[i]`
  - Stop Loss: `sl_price = high[i] + sl_buffer_atr * atr[i]`
- **Activation & Invalidation (`j` in `i + 1 .. i + max_trigger_wait_bars`, default `3`):**
  - If `sl_price` is touched **before** `entry_price` is triggered -> setup is `invalidated` (no trade).
  - If neither is touched within `max_trigger_wait_bars` -> setup is `expired` (no trade).
  - If a single candle crosses **both** `entry_price` and `sl_price` -> conservatively treated as `active`, triggered, and stopped out immediately (`max_rr = 0.0`).
  - Otherwise, when `entry_price` is crossed, the trade becomes `active`.
- **`max_rr` (MFE) Calculation:**
  - `1R = abs(entry_price - sl_price)`.
  - Starting from `trigger_idx`, track favorable excursion in R-multiples bar-by-bar until `sl_price` is touched.
  - On the exact bar `k > trigger_idx` where `sl_price` is touched, highs/lows on bar `k` are **not** counted toward `max_rr` (conservative intrabar rule).
  - Non-overlapping positions per `(symbol, timeframe)` chart by default (`allow_overlapping = False`).

---

## 4. Data Pipeline & Caching Architecture

- **Public `ccxt` Endpoints (`data_fetcher.py`):** No API keys required. Automatic exchange fallback order:
  1. `binance`
  2. `bybit`
  3. `okx`
- **Default Coins (`TOP_10_COINS`):** `BTC/USDT`, `ETH/USDT`, `XRP/USDT`, `BNB/USDT`, `SOL/USDT`, `DOGE/USDT`, `ADA/USDT`, `TRX/USDT`, `AVAX/USDT`, `LINK/USDT`.
- **Supported Timeframes:** `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `1d`.
- **Pagination:** `DataFetcher._fetch_paginated_from_exchange` loops `fetch_ohlcv(..., limit=1000)` advancing `since_ms = last_ts + tf_ms`, deduplicates timestamps, sorts ascending in UTC, and drops the final still-forming candle.
- **Local Cache (`/data/`):**
  - Naming convention: `data/{SYMBOL}_{QUOTE}_{TIMEFRAME}.csv` (e.g. `data/BTC_USDT_1h.csv`).
  - Smart duration check: if cached span covers `>= 85%` of requested `days`, slices locally without network calls; otherwise re-fetches.
  - Custom CSVs: any `.csv` placed in `data/custom/` or uploaded via the GUI is parsed by `parse_ohlcv_csv()` (expects `timestamp`/`date`/`time`, `open`, `high`, `low`, `close`, `volume`).

---

## 5. Optimization & Machine Learning Pipeline

### R:R Sweep Optimizer (`optimizer.py`)
- Sweeps `rr_target` from `1.0` to `10.0` (step `0.25`, 37 levels) independently for each of the 4 setup categories using `evaluate_fixed_rr_on_trades()` (vectorized check `max_rr >= rr_target`, deducting `fee_rate` on both entry and exit notional).
- Computes Trigger Fill Rate (`active / total_setups * 100`), Mean/Median/75th-percentile `max_rr`, Win Rate (%), Profit Factor, Max Drawdown (%), Net R, and Mathematical Expectancy:
  $$\text{Expectancy} = \text{mean}(\text{net\_r}) \approx (\text{Win Rate} \times \text{Target R}) - ((1 - \text{Win Rate}) \times 1) - \text{Fees}$$
- Selects Optimal `rr_target` per category maximizing `expectancy_r` (with `min_trades` guard).

### Dual-Task Walk-Forward ML (`ml_pipeline.py`)
- **Validation:** Strictly chronological `TimeSeriesSplit(n_splits=5)` sorted by `entry_time` with **exit-time purging** (`train_trade.exit_time <= test_start_time`) so no future outcome leaks into training folds.
- **Tasks:**
  1. **Classifier (`LGBMClassifier` / `RandomForestClassifier`):** Predicts `ml_prob = P(max_rr >= optimal_R)` (`target = 1` if Win, `0` if Loss). Evaluated via ROC-AUC and threshold filtering (`0.50`, `0.55`, `0.60`, plus GUI slider threshold).
  2. **Regressor (`LGBMRegressor` / `RandomForestRegressor`):** Predicts `ml_pred_max_rr` (expected `max_rr`, clipped `[0, 15]`). Evaluated via MAE.
- **19 Zero-Lookahead Features (`ML_FEATURE_COLUMNS`, computed strictly at candle `i` close):**
  - Setup one-hot: `cat_long_green`, `cat_long_yellow`, `cat_short_red`, `cat_short_yellow`
  - Confirmation flags: `rsi_flag`, `vol_up`, `ma_vol_up`
  - Geometry & volume: `lower_wick_body_ratio`, `upper_wick_body_ratio`, `body_atr_ratio`, `setup_risk_atr`, `vol_ma_ratio`
  - Trend & wick position: `sma7_slope_norm`, `sma7_wick_pos`
  - Market regime: `rsi`, `adx`, `dist_ema50_atr`, `dist_ema200_atr`, `hour_of_day`

---

## 6. API Contract & Frontend Architecture

### FastAPI Endpoints (`server.py`)
- `GET /` -> Serves `static/index.html`.
- `GET /api/config` -> Returns `top_10_coins`, `supported_timeframes`, and `defaults` from `StrategyConfig`.
- `POST /api/run-backtest` (`multipart/form-data`):
  - **Request Fields:** `symbols` (JSON array string), `timeframes` (JSON array string), `days` (int `7..365`), `main_wick_mult`, `opp_wick_max`, `slope_bars`, `max_trigger_wait_bars`, `fee_pct`, `ml_threshold` (`0.50..0.80`), `ml_model_type` (`"lightgbm"` | `"random_forest"`), `force_refresh` (bool), `custom_files` (optional uploaded `.csv` files).
  - **Response JSON:**
    - `kpis`: `{total_trades, best_setup_key, best_setup_label, win_rate_pct, avg_max_rr, best_opt_rr, net_r_total, net_return_pct, ml_boost_pct, ml_threshold, ml_auc, ml_reg_mae}`
    - `setup_matrix`: 4-category summary list
    - `rr_curves`: per-category `{label, rr[], win_rate[], expectancy[]}`
    - `max_rr_hist`: per-category `max_rr` arrays (clipped at 12R)
    - `chart_matrix`: per-`(symbol, timeframe)` metrics
    - `equity_traces`: cumulative R series (`Raw Strategy OOS` vs `ML Filtered`)
    - `ml_comparison`: baseline vs threshold metrics
    - `feature_importances`: `{features[], scores[]}`
    - `trade_log`: latest 1,000 trades with `entry_time`, `symbol`, `timeframe`, `setup_type`, `outcome`, `rr_target`, `max_rr`, `net_r`, `ml_prob`, `ml_pred_max_rr`
    - `warnings`: list of non-fatal warnings

### Frontend Rendering (`static/app.js`)
- `initConfig()` populates coin checkboxes and timeframe pills from `/api/config`.
- Form submit sends `FormData` to `POST /api/run-backtest` while displaying `#loadingOverlay`.
- `renderDashboard(data)` populates `#kpiGrid`, `#setupTable`, Plotly charts (`setupBarChart`, `setupExpChart`, `mfeHistChart`, `rrWinChart`, `rrExpChart`, `heatmapChart`, `equityChart`, `featImpChart`), `#mlTable`, and `renderTradeTable()` with live JS search/setup/outcome filters and client-side `downloadCSV()`.

---

## 7. How to Run & How to Modify (Developer Cheat Sheet)

### Setup & Launch
```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch Web UI (auto-opens http://127.0.0.1:8000 in browser)
.\.venv\Scripts\python.exe main.py

# Alternative UI / Modes:
.\.venv\Scripts\python.exe main.py --cli --days 365   # Headless CLI + dashboard.html + CSVs
.\.venv\Scripts\streamlit.exe run app.py              # Alternative Streamlit GUI
.\.venv\Scripts\python.exe -m unittest discover -s tests -v  # Run test suite
```

### Safe Modification Boundaries
- **Edit Strategy Rules / Trigger / SL / Expiry:** Modify `strategy.py` (`StrategyConfig` and `DhamnixSetupStrategy.generate_signals`). Keep `setup_type`, `direction`, `trigger_price`, `sl_price`, and `SETUP_CATEGORIES` intact.
- **Edit Indicator Math:** Modify `indicators.py` (preserve `tv_rma` Wilder's smoothing for TradingView parity).
- **Edit ML Features:** Add new zero-lookahead columns in `strategy.py`, expose them in `backtester.py` (`backtest_chart` + `ML_FEATURE_COLUMNS`), and `ml_pipeline.py` will automatically include them.
- **Edit UI Controls / Charts:** Modify `static/index.html`, `static/style.css`, and `static/app.js` (and `server.py` if adding new form fields).
- **Git Rule (`AGENTS.md`):** Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`, then commit and `git push origin main` after every completed stage.

# AGENTS.md

Guidelines for AI coding agents working in `CandleSetupBacktester`.

## Project Overview

This repository implements a 1:1 Python translation of the TradingView Pine Script v6 strategy **"Setup + Momentum Filter | Dhamnix"**, along with multi-chart `ccxt` data loading, pending-trigger zero-lookahead backtesting, Max R:R (MFE) optimization, walk-forward dual-task ML filtering, and an interactive HTML dashboard.

## Key Modules

- `src/strategy.py`: User-editable `StrategyConfig` and `DhamnixSetupStrategy` (signal detection, 4 setup categories, pending trigger/SL placement, `max_trigger_wait_bars`).
- `src/indicators.py`: TradingView-parity `tv_sma`, `tv_ema`, `tv_rma`, `tv_rsi`, `tv_atr`, `tv_adx`.
- `src/data_fetcher.py`: `DataFetcher` using public `ccxt` endpoints with automatic exchange fallback (`binance`, `bybit`, `okx`), pagination, local CSV caching under `data/`, and custom CSV loading from `data/custom/`.
- `src/backtester.py`: Pending-order `BacktestConfig`, `backtest_chart`, `backtest_portfolio`, `evaluate_fixed_rr_on_trades`, `simulate_equity_curve`, and `compute_metrics` with `max_rr` (MFE).
- `src/optimizer.py`: `optimize_rr` sweeping R:R (`1.0` to `10.0`, step `0.25`) per setup category (`long_green`, `long_yellow`, `short_red`, `short_yellow`).
- `src/ml_pipeline.py`: Dual-task `run_walk_forward_ml` (classifier + regressor) using chronological `TimeSeriesSplit` with exit-time purging.
- `src/app.py`: Interactive `Streamlit` + `Plotly` Web GUI (`streamlit run src/app.py`).
- `src/server.py` & `static/`: Lightweight `FastAPI` backend + pure HTML/CSS/JS + Plotly.js Web GUI (`uvicorn src.server:app --host 127.0.0.1 --port 8000`).
- `src/report_generator.py`: `generate_html_dashboard` producing standalone dark-mode `dashboard.html`.
- `main.py`: Default Web UI launcher (`uvicorn` + browser) and `--cli` mode.
- `tests/test_strategy.py`: Unit and integration tests.

## Non-Negotiable Strategy & Engineering Rules

1. **Zero Lookahead Bias:**
   - Setup detection uses only candle `i` (and earlier) data.
   - Pending trigger orders only evaluate on future candles `j >= i + 1`.
   - ML features must be computed strictly at candle `i` close.
   - ML validation must remain strictly chronological (`TimeSeriesSplit` with exit-time purging); never randomly shuffle trades.
2. **TradingView Parity:**
   - Keep `tv_rma` (SMA-seeded Wilder's moving average) for RSI, ATR, and ADX. Do not replace with `ewm(adjust=True)` or mismatched smoothing.
3. **Conservative Intrabar Execution:**
   - If a candle crosses both `entry_price` and `sl_price`, treat it as triggered and stopped out.
   - On the candle where `sl_price` is hit, do not count new highs/lows toward `max_rr`.
4. **4 Setup Categories:**
   - Always track `long_green`, `long_yellow`, `short_red`, and `short_yellow` separately.
5. **Environment & Verification:**
   - Use `.venv\Scripts\python.exe` on Windows.
   - After any code change, run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
6. **Git Workflow (Commit & Push Every Stage):**
   - At the end of every completed stage/milestone (after tests pass), stage the changes, create a clear `git commit`, and `git push origin main` so GitHub stays up to date after each stage.

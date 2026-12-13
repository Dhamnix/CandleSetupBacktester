# AGENTS.md

Guidelines for AI coding agents working in `CandleSetupBacktester`.

## Project Overview

This repository implements a 1:1 Python translation of the TradingView Pine Script v6 strategy **"Setup + Momentum Filter | Dhamnix"**, along with multi-chart `ccxt` data loading, pending-trigger zero-lookahead backtesting, Max R:R (MFE) optimization, walk-forward dual-task ML filtering, and an interactive HTML dashboard.

## Key Modules

- `strategies/base_strategy.py`: Strict `BaseStrategy` abstract template (`strategy_id`, `name`, `group`, `color`, `description`, `get_default_params`, `generate_signals`).
- `strategies/setupstrategy/`: 4 independent `BaseStrategy` plugins (`setup_long_green`, `setup_long_yellow`, `setup_short_red`, `setup_short_yellow`).
- `src/strategy_registry.py`: Dynamic auto-discovery loader scanning `strategies/` (ignoring `_`-prefixed files).
- `src/indicators.py`: TradingView-parity `tv_sma`, `tv_ema`, `tv_rma`, `tv_rsi`, `tv_atr`, `tv_adx`.
- `src/data_fetcher.py`: Multithreaded `DataFetcher` using public `ccxt` endpoints (`binance`, `bybit`, `okx`), pagination, `/data/` cache, and custom CSV loading.
- `src/backtester.py`: Strategy-agnostic STOP & MARKET engine with `max_rr` (MFE) and `ProcessPoolExecutor` parallelization across `(strategy, symbol, timeframe)`.
- `src/optimizer.py`: Strategy-agnostic R:R (`1.0`–`10.0`, step `0.25`) sweep + Strategy Leaderboard ranking & `compute_final_optimization_summary`.
- `src/ml_pipeline.py`: Strategy-agnostic dual-task `run_per_strategy_walk_forward_ml` (`TimeSeriesSplit` + exit-time purging).
- `src/server.py` & `static/`: Lightweight `FastAPI` backend (`/api/strategies`, `/api/config`, `/api/run-backtest`) + pure HTML/CSS/JS + Plotly.js terminal UI.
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

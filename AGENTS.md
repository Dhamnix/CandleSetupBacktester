# AGENTS.md

Guidelines for AI coding agents working in `CandleSetupBacktester`.

## Project Overview

This repository implements a 1:1 Python translation of the TradingView Pine Script v6 strategy **"Setup + Momentum Filter | Dhamnix"**, along with multi-chart `ccxt` data loading, zero-lookahead backtesting, R:R optimization, and walk-forward ML filtering.

## Key Modules

- `indicators.py`: TradingView-parity `tv_sma`, `tv_ema`, `tv_rma`, `tv_rsi`, `tv_atr`, `tv_adx`, and `compute_indicators_and_signals`.
- `data_loader.py`: `MarketDataLoader` using `ccxt` with local CSV caching under `data_cache/`.
- `backtester.py`: `BacktestConfig`, `backtest_chart`, `backtest_portfolio`, `simulate_equity_curve`, and `compute_metrics`.
- `optimizer.py`: `optimize_rr_and_sl` sweeping R:R and SL buffers per setup category (`long_green`, `long_yellow`, `short_red`, `short_yellow`).
- `ml_model.py`: `run_walk_forward_ml` using chronological `TimeSeriesSplit` with exit-time purging.
- `main.py`: CLI entrypoint, console reporting, CSV exports, and `equity_curves.png` generation.
- `tests/test_strategy.py`: Unit and integration tests.

## Non-Negotiable Strategy & Engineering Rules

1. **Zero Lookahead Bias:**
   - Setup detection uses only candle `i` (and earlier) data.
   - Trade entry always occurs at `open[i + 1]`.
   - ML features must be computed strictly at candle `i` close.
   - ML validation must remain strictly chronological (`TimeSeriesSplit` with exit-time purging); never randomly shuffle trades.
2. **TradingView Parity:**
   - Keep `tv_rma` (SMA-seeded Wilder's moving average) for RSI, ATR, and ADX. Do not replace with `ewm(adjust=True)` or mismatched smoothing.
3. **Conservative Intrabar Execution:**
   - If both SL and TP are breached on the same future candle `j >= i + 1`, always assume SL was hit first.
4. **4 Setup Categories:**
   - Always track `long_green`, `long_yellow`, `short_red`, and `short_yellow` separately.
5. **Environment & Verification:**
   - Use `.venv\Scripts\python.exe` on Windows.
   - After any code change, run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

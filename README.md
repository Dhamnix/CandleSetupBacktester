# CandleSetupBacktester ("Setup + Momentum Filter | Dhamnix")

A plugin-based, strategy-agnostic Python algorithmic trading research, backtesting, Risk-to-Reward (R:R) optimization, and Walk-Forward Machine Learning platform with an institutional dark-mode **Bilingual (`EN | فا`) Web Terminal**.

## Key Features

- **Plugin-Based Strategy Architecture (`strategies/` & `src/strategy_registry.py`):**
  - Strict `BaseStrategy` abstract template (`strategies/base_strategy.py`) supporting both `STOP` (pending trigger breakout) and `MARKET` (next-bar open) orders.
  - Automatic discovery of any `BaseStrategy` subclass placed in `strategies/` (files/folders prefixed with `_` such as `strategies/_example_template.py` are ignored).
  - Includes the 1:1 TradingView Pine Script v6 **"Setup + Momentum Filter | Dhamnix"** family (`strategies/setupstrategy/`) as **4 completely independent strategies**:
    - `setup_long_green` (**Green Box Long**)
    - `setup_long_yellow` (**Yellow Box Long**)
    - `setup_short_red` (**Red Box Short**)
    - `setup_short_yellow` (**Yellow Box Short**)
- **High-Speed Parallel Execution:**
  - **Multithreaded Data Fetching (`src/data_fetcher.py`):** Public `ccxt` endpoints (`binance` -> `bybit` -> `okx` fallback) with `ThreadPoolExecutor`, pagination, duration-aware local CSV caching in `data/`, and custom CSV loading (`data/custom/` or UI drag-and-drop).
  - **Multiprocessing Backtest, Optimization & ML:** `ProcessPoolExecutor` across `(strategy, symbol, timeframe)` combinations (`src/backtester.py`), per-strategy R:R sweeps (`src/optimizer.py`), and independent per-strategy ML pipelines (`src/ml_pipeline.py`).
- **Max R:R (MFE) & Strategy Leaderboard (`src/optimizer.py`):**
  - Tracks exact `max_rr` strictly before Stop-Loss hit, sweeps R:R `1.0` to `10.0` (step `0.25`) net of fees, ranks all strategies in a **Global Strategy Leaderboard**, and computes the **Final Optimization Verdict** (Trade-Weighted & Simple Mean Optimal R:R for Maximum Profit).
- **Dual-Task Walk-Forward ML (`src/ml_pipeline.py`):**
  - Trains independent `LightGBM` (or `RandomForest`) Classifiers (`P(max_rr >= optimal_R)`) and Regressors (`expected max_rr`) per strategy using chronological `TimeSeriesSplit` with exit-time purging.
- **Bilingual (`EN | فا`) Web Terminal (`src/server.py` + `static/`):**
  - FastAPI backend + pure HTML5/CSS3/Vanilla JS + Plotly.js frontend with instant `EN | فا` RTL/LTR switching (`Vazirmatn` + `Inter` + `JetBrains Mono`), 4-strategy scorecards, strategy filter pills, numeric MFE histograms, heatmaps, equity curves, and CSV export.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

### Launch Web Terminal (Default)

Running `main.py` starts the FastAPI server and automatically opens `http://127.0.0.1:8000` in your browser:

```powershell
.\.venv\Scripts\python.exe main.py
```

Or run `uvicorn` directly:

```powershell
.\.venv\Scripts\uvicorn.exe src.server:app --host 127.0.0.1 --port 8000
```

### Headless CLI Mode

```powershell
.\.venv\Scripts\python.exe main.py --cli --days 365
```

Outputs `outputs/trades_report.csv` and `outputs/rr_optimization.csv`.

## Adding a New Strategy

1. Copy `strategies/_example_template.py` to `strategies/my_strategy.py`.
2. Subclass `BaseStrategy` with a unique `strategy_id`, `name`, `group`, `color`, and `generate_signals(df, params)`.
3. Restart the server—the new strategy is auto-discovered and appears in the UI sidebar automatically.

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

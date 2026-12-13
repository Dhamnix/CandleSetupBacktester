# CandleSetupBacktester ("Setup + Momentum Filter | Dhamnix")

A modular Python algorithmic trading research, backtesting, Risk-to-Reward (R:R) optimization, and Walk-Forward Machine Learning filtering system built as a 1:1 translation of the **Setup + Momentum Filter | Dhamnix** TradingView Pine Script v6 strategy.

## Features

- **1:1 Pine Script v6 Indicator Parity (`indicators.py`):**
  - Exact TradingView Wilder's smoothing (`ta.rma`) for `RSI(14)`, `ATR(14)`, and `ADX(14)`, plus `SMA(7)`, `SMA(20)` (volume), `EMA(50)`, and `EMA(200)`.
  - Tracks all 4 setup categories independently:
    - `long_green` (**Green Long**): bullish candle with lower wick `>= 2x` body, upper wick `< 2x` body, `SMA(7)` inside lower wick, rising `SMA(7)` slope.
    - `long_yellow` (**Yellow Long**): bearish candle meeting the same long wick & `SMA(7)` criteria.
    - `short_red` (**Red/Regular Short**): bearish candle with upper wick `>= 2x` body, lower wick `< 2x` body, `SMA(7)` inside upper wick, falling `SMA(7)` slope.
    - `short_yellow` (**Yellow Short**): bullish candle meeting the same short wick & `SMA(7)` criteria.
  - Confirmation flags: `rsi_long` (`RSI` crosses over 70), `rsi_short` (`RSI` crosses under 30), `vol_up`, and `ma_vol_up`.
- **Multi-Chart Data Loader (`data_loader.py`):**
  - Fetches paginated historical OHLCV data across multiple symbols and timeframes via `ccxt` with local CSV caching in `data_cache/`.
- **Zero-Lookahead Backtester (`backtester.py`):**
  - Enters at `open[i + 1]` after setup candle `i` closes.
  - Supports `candle_wick` (setup candle low/high +/- ATR buffer) and `atr` stop-loss modes.
  - Includes taker fees (`0.05%` per side), slippage (`0.02%` per side), and conservative intrabar SL-before-TP resolution.
- **R:R & SL Optimizer (`optimizer.py`):**
  - Sweeps `R:R` from `1.0` to `5.0` (step `0.25`) and SL buffers independently for each of the 4 setup categories.
- **Walk-Forward ML Filter (`ml_model.py`):**
  - Trains `LightGBM` (or `RandomForestClassifier`) using chronological `TimeSeriesSplit` with exit-time purging to prevent data leakage.
  - Evaluates Baseline vs. ML-filtered strategies across probability thresholds (`0.50`, `0.55`, `0.60`).

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

### Lightweight HTML/CSS/JS Web GUI (FastAPI — Default)

Running `main.py` automatically starts the FastAPI server and opens the HTML UI in your browser (`http://127.0.0.1:8000`):

```powershell
.\.venv\Scripts\python.exe main.py
```

Or launch `uvicorn` directly:

```powershell
.\.venv\Scripts\uvicorn.exe src.server:app --host 127.0.0.1 --port 8000
```

### Interactive Web GUI (Streamlit)

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run src/app.py
```

### CLI Pipeline (Headless)

Run the headless CLI pipeline with `--cli`:

```powershell
.\.venv\Scripts\python.exe main.py --cli --days 365
```

```powershell
python main.py --candles 2500 --sl-mode candle_wick --model lightgbm
```

Useful flags:
- `--symbols BTC/USDT ETH/USDT` — custom trading pairs
- `--timeframes 15m 1h 4h` — custom timeframes
- `--sl-mode candle_wick|atr` — stop-loss calculation mode
- `--model lightgbm|random_forest` — ML classifier
- `--refresh` — bypass `data_cache/` and re-download from exchange

Generated artifacts:
- `trades_report.csv` — full trade log with setup categories, realized R, and OOS ML probabilities
- `rr_optimization.csv` — full R:R and SL buffer sweep results
- `equity_curves.png` — out-of-sample Baseline vs. ML-filtered and per-category equity curves

## Running Tests

```powershell
python -m unittest discover -s tests -v
```

"""
Multi-chart OHLCV data loader using ccxt with local CSV caching.
"""

from __future__ import annotations

from pathlib import Path
import time
from typing import Iterable

import ccxt
import pandas as pd


DEFAULT_SYMBOLS = [
    "BTC/USDT",
    "ETH/USDT",
    "SOL/USDT",
    "BNB/USDT",
    "XRP/USDT",
]
DEFAULT_TIMEFRAMES = ["15m", "1h", "4h"]

TIMEFRAME_MS = {
    "1m": 60_000,
    "3m": 180_000,
    "5m": 300_000,
    "15m": 900_000,
    "30m": 1_800_000,
    "1h": 3_600_000,
    "2h": 7_200_000,
    "4h": 14_400_000,
    "6h": 21_600_000,
    "12h": 43_200_000,
    "1d": 86_400_000,
}


class MarketDataLoader:
    """Fetches and caches historical OHLCV data across multiple symbols and timeframes."""

    def __init__(
        self,
        exchange_id: str = "binance",
        cache_dir: str | Path = "data_cache",
        rate_limit: bool = True,
    ) -> None:
        self.exchange_id = exchange_id
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        exchange_cls = getattr(ccxt, exchange_id)
        self.exchange: ccxt.Exchange = exchange_cls(
            {
                "enableRateLimit": rate_limit,
                "timeout": 20_000,
            }
        )

    def _cache_path(self, symbol: str, timeframe: str) -> Path:
        safe_symbol = symbol.replace("/", "_").replace(":", "_")
        return self.cache_dir / f"{self.exchange_id}_{safe_symbol}_{timeframe}.csv"

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit_candles: int = 3000,
        force_refresh: bool = False,
    ) -> pd.DataFrame:
        """
        Load OHLCV data for a single (symbol, timeframe) pair from local cache
        or fetch from the exchange via ccxt with pagination.
        """
        cache_path = self._cache_path(symbol, timeframe)
        if cache_path.exists() and not force_refresh:
            df = pd.read_csv(cache_path)
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
            if len(df) >= min(limit_candles, 500):
                return df.tail(limit_candles).reset_index(drop=True)

        tf_ms = TIMEFRAME_MS.get(timeframe)
        if tf_ms is None:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        now_ms = int(time.time() * 1000)
        since_ms = now_ms - (limit_candles + 5) * tf_ms
        all_rows: list[list[float]] = []
        batch_limit = 1000

        while len(all_rows) < limit_candles:
            batch = self.exchange.fetch_ohlcv(
                symbol,
                timeframe=timeframe,
                since=since_ms,
                limit=batch_limit,
            )
            if not batch:
                break

            all_rows.extend(batch)
            last_ts = int(batch[-1][0])
            next_since = last_ts + tf_ms
            if next_since <= since_ms or last_ts >= now_ms - tf_ms:
                break
            since_ms = next_since

            if len(batch) < batch_limit and last_ts >= now_ms - 2 * tf_ms:
                break

        if not all_rows:
            raise RuntimeError(f"No OHLCV data returned for {symbol} {timeframe}")

        df = pd.DataFrame(
            all_rows,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
        df = (
            df.drop_duplicates(subset=["timestamp"])
            .sort_values("timestamp")
            .reset_index(drop=True)
        )

        # Drop the very last candle if it is still forming
        if len(df) > 1:
            last_open_ms = int(df["timestamp"].iloc[-1].timestamp() * 1000)
            if now_ms - last_open_ms < tf_ms:
                df = df.iloc[:-1].reset_index(drop=True)

        df = df.tail(limit_candles).reset_index(drop=True)
        df.to_csv(cache_path, index=False)
        return df

    def load_all_charts(
        self,
        symbols: Iterable[str] = DEFAULT_SYMBOLS,
        timeframes: Iterable[str] = DEFAULT_TIMEFRAMES,
        limit_candles: int = 3000,
        force_refresh: bool = False,
    ) -> dict[tuple[str, str], pd.DataFrame]:
        """Load OHLCV DataFrames for all (symbol, timeframe) combinations."""
        charts: dict[tuple[str, str], pd.DataFrame] = {}
        for symbol in symbols:
            for timeframe in timeframes:
                try:
                    df = self.fetch_ohlcv(
                        symbol=symbol,
                        timeframe=timeframe,
                        limit_candles=limit_candles,
                        force_refresh=force_refresh,
                    )
                    charts[(symbol, timeframe)] = df
                    print(
                        f"[DataLoader] Loaded {symbol} ({timeframe}): {len(df)} candles"
                    )
                except Exception as exc:
                    print(
                        f"[DataLoader] Warning: failed to load {symbol} ({timeframe}): {exc}"
                    )
        return charts

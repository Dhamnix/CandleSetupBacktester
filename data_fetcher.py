"""
Automatic historical OHLCV data downloader & local cache manager.
Uses public ccxt endpoints (no API keys required) with automatic fallback
between binance, bybit, and okx, plus custom CSV loading from data/custom/.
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
    "DOGE/USDT",
    "AVAX/USDT",
    "LINK/USDT",
]
DEFAULT_TIMEFRAMES = ["15m", "1h", "4h"]
DEFAULT_EXCHANGE_PRIORITY = ("binance", "bybit", "okx")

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


class DataFetcher:
    """Downloads, paginates, and caches multi-symbol/timeframe OHLCV data."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        exchange_priority: tuple[str, ...] = DEFAULT_EXCHANGE_PRIORITY,
        rate_limit: bool = True,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.custom_dir = self.data_dir / "custom"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.custom_dir.mkdir(parents=True, exist_ok=True)
        self.exchange_priority = exchange_priority
        self.rate_limit = rate_limit
        self._exchanges: dict[str, ccxt.Exchange] = {}

    def _get_exchange(self, exchange_id: str) -> ccxt.Exchange:
        if exchange_id not in self._exchanges:
            cls = getattr(ccxt, exchange_id)
            self._exchanges[exchange_id] = cls(
                {
                    "enableRateLimit": self.rate_limit,
                    "timeout": 20_000,
                }
            )
        return self._exchanges[exchange_id]

    def _cache_path(self, symbol: str, timeframe: str) -> Path:
        safe_symbol = symbol.replace("/", "_").replace(":", "_")
        return self.data_dir / f"{safe_symbol}_{timeframe}.csv"

    def _fetch_paginated_from_exchange(
        self,
        exchange_id: str,
        symbol: str,
        timeframe: str,
        days: int,
    ) -> pd.DataFrame:
        tf_ms = TIMEFRAME_MS.get(timeframe)
        if tf_ms is None:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        ex = self._get_exchange(exchange_id)
        now_ms = int(time.time() * 1000)
        since_ms = now_ms - days * 86_400_000
        all_rows: list[list[float]] = []
        batch_limit = 1000

        while since_ms < now_ms - tf_ms:
            batch = ex.fetch_ohlcv(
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

            if len(batch) < 2:
                break

        if not all_rows:
            raise RuntimeError(
                f"No OHLCV data returned from {exchange_id} for {symbol} {timeframe}"
            )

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

        # Drop still-forming final candle
        if len(df) > 1:
            last_open_ms = int(df["timestamp"].iloc[-1].timestamp() * 1000)
            if now_ms - last_open_ms < tf_ms:
                df = df.iloc[:-1].reset_index(drop=True)

        return df

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        days: int = 365,
        force_refresh: bool = False,
    ) -> pd.DataFrame:
        """
        Load OHLCV data from local /data cache if available, otherwise download
        using automatic exchange fallback (binance -> bybit -> okx).
        """
        cache_path = self._cache_path(symbol, timeframe)
        if cache_path.exists() and not force_refresh:
            df = pd.read_csv(cache_path)
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
            if len(df) > 100:
                return df

        last_err: Exception | None = None
        for exchange_id in self.exchange_priority:
            try:
                df = self._fetch_paginated_from_exchange(
                    exchange_id=exchange_id,
                    symbol=symbol,
                    timeframe=timeframe,
                    days=days,
                )
                df.to_csv(cache_path, index=False)
                return df
            except Exception as exc:
                last_err = exc
                print(
                    f"[DataFetcher] {exchange_id} failed for {symbol} ({timeframe}): {exc}. Trying next..."
                )

        raise RuntimeError(
            f"All exchanges failed for {symbol} ({timeframe}). Last error: {last_err}"
        )

    def load_custom_csvs(self) -> dict[tuple[str, str], pd.DataFrame]:
        """
        Load any user-supplied CSV files placed in data/custom/.
        Expected columns: timestamp (or date/time), open, high, low, close, volume.
        """
        custom_charts: dict[tuple[str, str], pd.DataFrame] = {}
        for csv_path in sorted(self.custom_dir.glob("*.csv")):
            try:
                df = pd.read_csv(csv_path)
                cols_lower = {c.lower(): c for c in df.columns}
                ts_col = (
                    cols_lower.get("timestamp")
                    or cols_lower.get("date")
                    or cols_lower.get("time")
                )
                if ts_col is None:
                    raise ValueError("Missing timestamp/date/time column")
                rename_map = {ts_col: "timestamp"}
                for req in ("open", "high", "low", "close", "volume"):
                    if req not in cols_lower:
                        raise ValueError(f"Missing column '{req}'")
                    rename_map[cols_lower[req]] = req
                df = df.rename(columns=rename_map)[
                    ["timestamp", "open", "high", "low", "close", "volume"]
                ].copy()
                df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
                df = df.sort_values("timestamp").reset_index(drop=True)

                stem_parts = csv_path.stem.split("_")
                if len(stem_parts) >= 3:
                    symbol = f"{stem_parts[0]}/{stem_parts[1]}"
                    timeframe = stem_parts[2]
                elif len(stem_parts) == 2:
                    symbol = stem_parts[0]
                    timeframe = stem_parts[1]
                else:
                    symbol = csv_path.stem
                    timeframe = "custom"

                custom_charts[(symbol, timeframe)] = df
                print(
                    f"[DataFetcher] Loaded custom CSV {csv_path.name} -> {symbol} ({timeframe}): {len(df)} candles"
                )
            except Exception as exc:
                print(f"[DataFetcher] Warning: skipped custom CSV {csv_path.name}: {exc}")
        return custom_charts

    def load_all_charts(
        self,
        symbols: Iterable[str] = DEFAULT_SYMBOLS,
        timeframes: Iterable[str] = DEFAULT_TIMEFRAMES,
        days: int = 365,
        force_refresh: bool = False,
        include_custom: bool = True,
    ) -> dict[tuple[str, str], pd.DataFrame]:
        """Load OHLCV DataFrames for all requested (symbol, timeframe) pairs + custom CSVs."""
        charts: dict[tuple[str, str], pd.DataFrame] = {}
        for symbol in symbols:
            for timeframe in timeframes:
                try:
                    df = self.fetch_ohlcv(
                        symbol=symbol,
                        timeframe=timeframe,
                        days=days,
                        force_refresh=force_refresh,
                    )
                    charts[(symbol, timeframe)] = df
                    print(
                        f"[DataFetcher] Loaded {symbol} ({timeframe}): {len(df)} candles"
                    )
                except Exception as exc:
                    print(
                        f"[DataFetcher] Warning: failed to load {symbol} ({timeframe}): {exc}"
                    )

        if include_custom:
            charts.update(self.load_custom_csvs())
        return charts

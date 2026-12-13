"""
Automatic historical OHLCV data downloader & local cache manager.
Uses public ccxt endpoints (no API keys required) with automatic fallback
between binance, bybit, and okx, plus multithreaded parallel fetching
and custom CSV loading from data/custom/.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import threading
import time
from typing import IO, Iterable

import ccxt
import pandas as pd


TOP_10_COINS = [
    "BTC/USDT",
    "ETH/USDT",
    "XRP/USDT",
    "BNB/USDT",
    "SOL/USDT",
    "DOGE/USDT",
    "ADA/USDT",
    "TRX/USDT",
    "AVAX/USDT",
    "LINK/USDT",
]
DEFAULT_SYMBOLS = TOP_10_COINS
SUPPORTED_TIMEFRAMES = ["5m", "15m", "30m", "1h", "2h", "4h", "1d"]
DEFAULT_TIMEFRAMES = ["1h", "4h"]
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


def parse_ohlcv_csv(
    source: str | Path | IO[bytes] | IO[str],
    name: str,
) -> tuple[tuple[str, str], pd.DataFrame]:
    """
    Parse an OHLCV CSV file path or uploaded file object into ((symbol, timeframe), df).
    Expected columns: timestamp (or date/time), open, high, low, close, volume.
    """
    df = pd.read_csv(source)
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

    stem = Path(name).stem
    stem_parts = stem.split("_")
    if len(stem_parts) >= 3:
        symbol = f"{stem_parts[0]}/{stem_parts[1]}"
        timeframe = stem_parts[2]
    elif len(stem_parts) == 2:
        symbol = stem_parts[0]
        timeframe = stem_parts[1]
    else:
        symbol = stem
        timeframe = "custom"

    return (symbol, timeframe), df


class DataFetcher:
    """Thread-safe parallel OHLCV downloader and local CSV cache manager."""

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
        self._thread_local = threading.local()
        self._file_locks: dict[Path, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    def _get_file_lock(self, path: Path) -> threading.Lock:
        with self._locks_guard:
            if path not in self._file_locks:
                self._file_locks[path] = threading.Lock()
            return self._file_locks[path]

    def _get_exchange(self, exchange_id: str) -> ccxt.Exchange:
        # One ccxt exchange instance per thread for thread-safe rate limiting
        if not hasattr(self._thread_local, "exchanges"):
            self._thread_local.exchanges = {}
        exchanges: dict[str, ccxt.Exchange] = self._thread_local.exchanges
        if exchange_id not in exchanges:
            cls = getattr(ccxt, exchange_id)
            exchanges[exchange_id] = cls(
                {
                    "enableRateLimit": self.rate_limit,
                    "timeout": 20_000,
                }
            )
        return exchanges[exchange_id]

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
        Load OHLCV data from local /data cache if it covers the requested `days`
        duration, otherwise download using automatic exchange fallback.
        """
        cache_path = self._cache_path(symbol, timeframe)
        file_lock = self._get_file_lock(cache_path)

        with file_lock:
            if cache_path.exists() and not force_refresh:
                df = pd.read_csv(cache_path)
                df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
                if len(df) > 50:
                    span_sec = (
                        df["timestamp"].max() - df["timestamp"].min()
                    ).total_seconds()
                    if span_sec >= 0.85 * days * 86_400:
                        cutoff = df["timestamp"].max() - pd.Timedelta(days=days)
                        return df[df["timestamp"] >= cutoff].reset_index(drop=True)

        last_err: Exception | None = None
        for exchange_id in self.exchange_priority:
            try:
                df = self._fetch_paginated_from_exchange(
                    exchange_id=exchange_id,
                    symbol=symbol,
                    timeframe=timeframe,
                    days=days,
                )
                with file_lock:
                    df.to_csv(cache_path, index=False)
                return df
            except Exception as exc:
                last_err = exc

        raise RuntimeError(
            f"All exchanges failed for {symbol} ({timeframe}). Last error: {last_err}"
        )

    def fetch_pairs_parallel(
        self,
        pairs: list[tuple[str, str]],
        days: int = 365,
        force_refresh: bool = False,
        max_workers: int = 8,
    ) -> tuple[dict[tuple[str, str], pd.DataFrame], list[str]]:
        """Fetch multiple (symbol, timeframe) pairs concurrently via ThreadPoolExecutor."""
        charts: dict[tuple[str, str], pd.DataFrame] = {}
        warnings: list[str] = []
        if not pairs:
            return charts, warnings

        workers = min(max_workers, len(pairs))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_map = {
                executor.submit(
                    self.fetch_ohlcv, sym, tf, days, force_refresh
                ): (sym, tf)
                for sym, tf in pairs
            }
            for fut in as_completed(future_map):
                sym, tf = future_map[fut]
                try:
                    charts[(sym, tf)] = fut.result()
                except Exception as exc:
                    warnings.append(f"Skipped {sym} ({tf}): {exc}")

        return charts, warnings

    def load_custom_csvs(self) -> dict[tuple[str, str], pd.DataFrame]:
        """Load any user-supplied CSV files placed in data/custom/."""
        custom_charts: dict[tuple[str, str], pd.DataFrame] = {}
        for csv_path in sorted(self.custom_dir.glob("*.csv")):
            try:
                key, df = parse_ohlcv_csv(csv_path, csv_path.name)
                custom_charts[key] = df
            except Exception as exc:
                print(
                    f"[DataFetcher] Warning: skipped custom CSV {csv_path.name}: {exc}"
                )
        return custom_charts

    def load_all_charts(
        self,
        symbols: Iterable[str] = DEFAULT_SYMBOLS,
        timeframes: Iterable[str] = DEFAULT_TIMEFRAMES,
        days: int = 365,
        force_refresh: bool = False,
        include_custom: bool = True,
        max_workers: int = 8,
    ) -> dict[tuple[str, str], pd.DataFrame]:
        """Load OHLCV DataFrames concurrently for all (symbol, timeframe) pairs."""
        pairs = [(sym, tf) for sym in symbols for tf in timeframes]
        charts, warnings = self.fetch_pairs_parallel(
            pairs=pairs,
            days=days,
            force_refresh=force_refresh,
            max_workers=max_workers,
        )
        for w in warnings:
            print(f"[DataFetcher] Warning: {w}")

        if include_custom:
            charts.update(self.load_custom_csvs())
        return charts

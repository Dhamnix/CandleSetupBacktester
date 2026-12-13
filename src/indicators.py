"""
Technical indicators (1:1 TradingView Pine Script v6 parity) and exact
"Setup + Momentum Filter | Dhamnix" signal detection.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd


SETUP_CATEGORIES = (
    "long_green",
    "long_yellow",
    "short_red",
    "short_yellow",
)

SETUP_LABELS = {
    "long_green": "Green Long",
    "long_yellow": "Yellow Long",
    "short_red": "Red/Regular Short",
    "short_yellow": "Yellow Short",
}


@dataclass(frozen=True)
class StrategyParams:
    """Parameters matching the Pine Script v6 strategy."""

    rsi_length: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0
    vol_ma_length: int = 20
    sma_length: int = 7
    atr_length: int = 14
    adx_length: int = 14
    ema_fast_length: int = 50
    ema_slow_length: int = 200
    main_wick_mult: float = 2.0
    opp_wick_max: float = 2.0
    slope_bars: int = 1


def tv_sma(series: pd.Series, length: int) -> pd.Series:
    """TradingView ta.sma(source, length)."""
    return series.rolling(window=length, min_periods=length).mean()


def tv_rma(series: pd.Series, length: int) -> pd.Series:
    """
    TradingView ta.rma(source, length) (Wilder's moving average).
    Seeded with the SMA of the first `length` non-NaN values, then
    rma[i] = (x[i] + (length - 1) * rma[i - 1]) / length.
    """
    values = series.to_numpy(dtype=np.float64, copy=False)
    n = len(values)
    out = np.full(n, np.nan, dtype=np.float64)
    if length <= 0 or n < length:
        return pd.Series(out, index=series.index, dtype=np.float64)

    # Find first valid index where we have `length` consecutive non-NaN values
    valid_mask = ~np.isnan(values)
    first_valid = -1
    consec = 0
    for i in range(n):
        if valid_mask[i]:
            consec += 1
            if consec == length:
                first_valid = i
                break
        else:
            consec = 0

    if first_valid == -1:
        return pd.Series(out, index=series.index, dtype=np.float64)

    start = first_valid - length + 1
    out[first_valid] = np.mean(values[start : first_valid + 1])
    alpha = 1.0 / length
    one_minus_alpha = 1.0 - alpha

    for i in range(first_valid + 1, n):
        val = values[i]
        if np.isnan(val):
            out[i] = out[i - 1]
        else:
            out[i] = alpha * val + one_minus_alpha * out[i - 1]

    return pd.Series(out, index=series.index, dtype=np.float64)


def tv_ema(series: pd.Series, length: int) -> pd.Series:
    """
    TradingView ta.ema(source, length).
    Seeded with the SMA of the first `length` valid values, then alpha = 2 / (length + 1).
    """
    values = series.to_numpy(dtype=np.float64, copy=False)
    n = len(values)
    out = np.full(n, np.nan, dtype=np.float64)
    if length <= 0 or n < length:
        return pd.Series(out, index=series.index, dtype=np.float64)

    valid_mask = ~np.isnan(values)
    first_valid = -1
    consec = 0
    for i in range(n):
        if valid_mask[i]:
            consec += 1
            if consec == length:
                first_valid = i
                break
        else:
            consec = 0

    if first_valid == -1:
        return pd.Series(out, index=series.index, dtype=np.float64)

    start = first_valid - length + 1
    out[first_valid] = np.mean(values[start : first_valid + 1])
    alpha = 2.0 / (length + 1.0)
    one_minus_alpha = 1.0 - alpha

    for i in range(first_valid + 1, n):
        val = values[i]
        if np.isnan(val):
            out[i] = out[i - 1]
        else:
            out[i] = alpha * val + one_minus_alpha * out[i - 1]

    return pd.Series(out, index=series.index, dtype=np.float64)


def tv_rsi(close: pd.Series, length: int = 14) -> pd.Series:
    """TradingView ta.rsi(close, length) using exact Wilder's RMA."""
    delta = close.diff()
    up = delta.clip(lower=0.0)
    down = (-delta).clip(lower=0.0)

    avg_up = tv_rma(up, length)
    avg_down = tv_rma(down, length)

    rsi = np.full(len(close), np.nan, dtype=np.float64)
    au = avg_up.to_numpy()
    ad = avg_down.to_numpy()

    valid = (~np.isnan(au)) & (~np.isnan(ad))
    both_zero = valid & (au == 0.0) & (ad == 0.0)
    down_zero = valid & (ad == 0.0) & (au > 0.0)
    up_zero = valid & (au == 0.0) & (ad > 0.0)
    normal = valid & (au > 0.0) & (ad > 0.0)

    rsi[both_zero] = 50.0
    rsi[down_zero] = 100.0
    rsi[up_zero] = 0.0
    rs = au[normal] / ad[normal]
    rsi[normal] = 100.0 - (100.0 / (1.0 + rs))

    return pd.Series(rsi, index=close.index, dtype=np.float64)


def tv_tr(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """TradingView ta.tr(handle_na=true)."""
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr


def tv_atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """TradingView ta.atr(length) = ta.rma(ta.tr(true), length)."""
    tr = tv_tr(high, low, close)
    return tv_rma(tr, length)


def tv_adx(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """TradingView ta.dmi(length, length) ADX component."""
    up_move = high - high.shift(1)
    down_move = low.shift(1) - low

    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0.0), up_move, 0.0),
        index=high.index,
        dtype=np.float64,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0.0), down_move, 0.0),
        index=high.index,
        dtype=np.float64,
    )
    # Preserve NaN on first bar
    plus_dm.iloc[0] = np.nan
    minus_dm.iloc[0] = np.nan

    tr_rma = tv_rma(tv_tr(high, low, close), length)
    plus_di = 100.0 * tv_rma(plus_dm, length) / tr_rma.replace(0.0, np.nan)
    minus_di = 100.0 * tv_rma(minus_dm, length) / tr_rma.replace(0.0, np.nan)

    di_sum = plus_di + minus_di
    dx = np.where(
        di_sum > 0.0,
        100.0 * (plus_di - minus_di).abs() / di_sum.replace(0.0, np.nan),
        0.0,
    )
    dx_series = pd.Series(dx, index=high.index, dtype=np.float64)
    dx_series[plus_di.isna() | minus_di.isna()] = np.nan
    return tv_rma(dx_series, length)


def compute_indicators_and_signals(
    df: pd.DataFrame,
    params: StrategyParams | None = None,
) -> pd.DataFrame:
    """
    Compute all indicators, exact Pine Script v6 setup categories,
    confirmation flags, and zero-lookahead ML features on OHLCV data.

    Expected columns: ['timestamp', 'open', 'high', 'low', 'close', 'volume']
    (or datetime index).
    """
    if params is None:
        params = StrategyParams()

    out = df.copy()

    open_ = out["open"].astype(np.float64)
    high = out["high"].astype(np.float64)
    low = out["low"].astype(np.float64)
    close = out["close"].astype(np.float64)
    volume = out["volume"].astype(np.float64)

    # Core indicators
    out["sma7"] = tv_sma(close, params.sma_length)
    out["vol_ma"] = tv_sma(volume, params.vol_ma_length)
    out["rsi"] = tv_rsi(close, params.rsi_length)
    out["atr"] = tv_atr(high, low, close, params.atr_length)
    out["adx"] = tv_adx(high, low, close, params.adx_length)
    out["ema50"] = tv_ema(close, params.ema_fast_length)
    out["ema200"] = tv_ema(close, params.ema_slow_length)

    # SMA 7 Slope
    sma7_prev = out["sma7"].shift(params.slope_bars)
    out["sma7_slope_up"] = out["sma7"] > sma7_prev
    out["sma7_slope_down"] = out["sma7"] < sma7_prev

    # Candle Anatomy
    body = (close - open_).abs()
    min_oc = np.minimum(open_, close)
    max_oc = np.maximum(open_, close)
    lower_wick = min_oc - low
    upper_wick = high - max_oc

    out["body"] = body
    out["lower_wick"] = lower_wick
    out["upper_wick"] = upper_wick
    out["valid_body"] = body > 0.0
    out["is_bullish_candle"] = close > open_
    out["is_bearish_candle"] = close < open_

    # Base Setup Conditions (1:1 Pine Script v6)
    out["long_setup"] = (
        out["valid_body"]
        & (lower_wick >= params.main_wick_mult * body)
        & (upper_wick < params.opp_wick_max * body)
        & (out["sma7"] >= low)
        & (out["sma7"] <= min_oc)
        & out["sma7_slope_up"]
    )
    out["short_setup"] = (
        out["valid_body"]
        & (upper_wick >= params.main_wick_mult * body)
        & (lower_wick < params.opp_wick_max * body)
        & (out["sma7"] <= high)
        & (out["sma7"] >= max_oc)
        & out["sma7_slope_down"]
    )

    # 4 Distinct Setup Categories
    out["long_green"] = out["long_setup"] & out["is_bullish_candle"]
    out["long_yellow"] = out["long_setup"] & out["is_bearish_candle"]
    out["short_red"] = out["short_setup"] & out["is_bearish_candle"]
    out["short_yellow"] = out["short_setup"] & out["is_bullish_candle"]

    # Unified setup_type & direction
    conditions = [
        out["long_green"],
        out["long_yellow"],
        out["short_red"],
        out["short_yellow"],
    ]
    out["setup_type"] = np.select(conditions, SETUP_CATEGORIES, default="")
    out["direction"] = np.where(
        out["long_setup"], 1, np.where(out["short_setup"], -1, 0)
    )

    # Confirmation Flags
    rsi_prev = out["rsi"].shift(1)
    out["rsi_long"] = (out["rsi"] > params.rsi_overbought) & (
        rsi_prev <= params.rsi_overbought
    )
    out["rsi_short"] = (out["rsi"] < params.rsi_oversold) & (
        rsi_prev >= params.rsi_oversold
    )
    out["vol_up"] = volume > volume.shift(1)
    out["ma_vol_up"] = volume > out["vol_ma"]

    # Unified RSI confirmation flag relative to setup direction
    out["rsi_flag"] = np.where(
        out["long_setup"],
        out["rsi_long"],
        np.where(out["short_setup"], out["rsi_short"], False),
    )

    # Zero-Lookahead ML Features (computed strictly at candle i close)
    safe_body = body.replace(0.0, np.nan)
    safe_atr = out["atr"].replace(0.0, np.nan)
    safe_vol_ma = out["vol_ma"].replace(0.0, np.nan)
    safe_lower_wick = lower_wick.replace(0.0, np.nan)
    safe_upper_wick = upper_wick.replace(0.0, np.nan)

    out["lower_wick_body_ratio"] = (lower_wick / safe_body).fillna(0.0)
    out["upper_wick_body_ratio"] = (upper_wick / safe_body).fillna(0.0)
    out["body_atr_ratio"] = (body / safe_atr).fillna(0.0)
    out["vol_ma_ratio"] = (volume / safe_vol_ma).fillna(0.0)
    out["sma7_slope_norm"] = ((out["sma7"] - sma7_prev) / safe_atr).fillna(0.0)

    long_wick_pos = ((out["sma7"] - low) / safe_lower_wick).fillna(0.0)
    short_wick_pos = ((high - out["sma7"]) / safe_upper_wick).fillna(0.0)
    out["sma7_wick_pos"] = np.where(
        out["long_setup"],
        long_wick_pos,
        np.where(out["short_setup"], short_wick_pos, 0.0),
    )

    out["dist_ema50_atr"] = ((close - out["ema50"]) / safe_atr).fillna(0.0)
    out["dist_ema200_atr"] = ((close - out["ema200"]) / safe_atr).fillna(0.0)

    if "timestamp" in out.columns:
        ts = pd.to_datetime(out["timestamp"], utc=True)
        out["hour_of_day"] = ts.dt.hour
    elif isinstance(out.index, pd.DatetimeIndex):
        out["hour_of_day"] = out.index.hour
    else:
        out["hour_of_day"] = 0

    return out

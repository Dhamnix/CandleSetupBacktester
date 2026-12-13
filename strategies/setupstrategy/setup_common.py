"""
Shared Pine Script v6 indicator, candle anatomy, confirmation flag, and
custom ML feature computation for the `setupstrategy` family.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.indicators import tv_adx, tv_atr, tv_ema, tv_rsi, tv_sma


DEFAULT_SETUP_PARAMS: dict[str, Any] = {
    "rsi_length": 14,
    "rsi_overbought": 70.0,
    "rsi_oversold": 30.0,
    "vol_ma_length": 20,
    "sma_length": 7,
    "atr_length": 14,
    "adx_length": 14,
    "ema_fast_length": 50,
    "ema_slow_length": 200,
    "main_wick_mult": 2.0,
    "opp_wick_max": 2.0,
    "slope_bars": 1,
    "min_slope_atr": 0.05,
    "entry_buffer_atr": 0.05,
    "sl_buffer_atr": 0.0,
    "min_adx": 18.0,
    "block_dead_session": True,
    "dead_session_start_utc": 0,
    "dead_session_end_utc": 6,
    "max_trigger_wait_bars": 3,
}

SETUP_CUSTOM_FEATURES = [
    "feat_rsi_flag",
    "feat_vol_up",
    "feat_ma_vol_up",
    "feat_lower_wick_body_ratio",
    "feat_upper_wick_body_ratio",
    "feat_setup_risk_atr",
    "feat_sma7_slope_norm",
    "feat_sma7_wick_pos",
]


def compute_setup_signals(
    df: pd.DataFrame,
    setup_key: str,
    params: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """
    Compute exact Pine Script v6 setup signals & standardized BaseStrategy
    columns for one of:
      'setup_long_green', 'setup_long_yellow',
      'setup_short_red', 'setup_short_yellow'.
    """
    cfg = {**DEFAULT_SETUP_PARAMS, **(params or {})}
    out = df.copy()

    open_ = out["open"].astype(np.float64)
    high = out["high"].astype(np.float64)
    low = out["low"].astype(np.float64)
    close = out["close"].astype(np.float64)
    volume = out["volume"].astype(np.float64)

    # Core indicators (TradingView RMA parity)
    sma7 = tv_sma(close, int(cfg["sma_length"]))
    vol_ma = tv_sma(volume, int(cfg["vol_ma_length"]))
    rsi = tv_rsi(close, int(cfg["rsi_length"]))
    atr = tv_atr(high, low, close, int(cfg["atr_length"]))
    adx = tv_adx(high, low, close, int(cfg["adx_length"]))
    ema50 = tv_ema(close, int(cfg["ema_fast_length"]))
    ema200 = tv_ema(close, int(cfg["ema_slow_length"]))

    out["sma7"] = sma7
    out["vol_ma"] = vol_ma
    out["rsi"] = rsi
    out["atr"] = atr
    out["adx"] = adx
    out["ema50"] = ema50
    out["ema200"] = ema200

    # SMA7 slope & scale-invariant normalized magnitude
    sma7_prev = sma7.shift(int(cfg["slope_bars"]))
    sma7_diff = sma7 - sma7_prev
    safe_atr = atr.replace(0.0, np.nan)
    norm_slope = sma7_diff.abs() / safe_atr
    min_slope_atr = float(cfg.get("min_slope_atr", 0.05))
    slope_mag_ok = (
        norm_slope >= min_slope_atr
        if min_slope_atr > 0.0
        else pd.Series(True, index=out.index)
    )
    sma7_slope_up = (sma7_diff > 0.0) & slope_mag_ok
    sma7_slope_down = (sma7_diff < 0.0) & slope_mag_ok

    # Candle anatomy
    body = (close - open_).abs()
    min_oc = np.minimum(open_, close)
    max_oc = np.maximum(open_, close)
    lower_wick = min_oc - low
    upper_wick = high - max_oc
    valid_body = body > 0.0
    is_bullish = close > open_
    is_bearish = close < open_

    main_mult = float(cfg["main_wick_mult"])
    opp_max = float(cfg["opp_wick_max"])

    long_setup = (
        valid_body
        & (lower_wick >= main_mult * body)
        & (upper_wick < opp_max * body)
        & (sma7 >= low)
        & (sma7 <= min_oc)
        & sma7_slope_up
    )
    short_setup = (
        valid_body
        & (upper_wick >= main_mult * body)
        & (lower_wick < opp_max * body)
        & (sma7 <= high)
        & (sma7 >= max_oc)
        & sma7_slope_down
    )

    if setup_key == "setup_long_green":
        active_sig = long_setup & is_bullish
        sig_dir = 1
    elif setup_key == "setup_long_yellow":
        active_sig = long_setup & is_bearish
        sig_dir = 1
    elif setup_key == "setup_short_red":
        active_sig = short_setup & is_bearish
        sig_dir = -1
    elif setup_key == "setup_short_yellow":
        active_sig = short_setup & is_bullish
        sig_dir = -1
    else:
        raise ValueError(f"Unknown setup_key: {setup_key}")

    # Trend Strength (ADX >= min_adx) & Low-Liquidity Session Filter (00:00-06:00 UTC)
    raw_pre_filter = active_sig.copy()
    min_adx = float(cfg.get("min_adx", 18.0))
    adx_ok = (adx >= min_adx) if min_adx > 0.0 else pd.Series(True, index=out.index)

    block_dead = bool(cfg.get("block_dead_session", True))
    if block_dead and "timestamp" in out.columns:
        hrs = pd.to_datetime(out["timestamp"], utc=True).dt.hour
        s_start = int(cfg.get("dead_session_start_utc", 0))
        s_end = int(cfg.get("dead_session_end_utc", 6))
        if s_start < s_end:
            session_ok = ~((hrs >= s_start) & (hrs < s_end))
        else:
            session_ok = ~((hrs >= s_start) | (hrs < s_end))
    else:
        session_ok = pd.Series(True, index=out.index)

    out["raw_setup_pre_filter"] = raw_pre_filter.astype(np.int64)
    out["filtered_by_adx"] = (raw_pre_filter & (~adx_ok)).astype(np.int64)
    out["filtered_by_session"] = (raw_pre_filter & adx_ok & (~session_ok)).astype(np.int64)
    active_sig = raw_pre_filter & adx_ok & session_ok

    # Confirmation flags
    rsi_prev = rsi.shift(1)
    rsi_long = (rsi > float(cfg["rsi_overbought"])) & (
        rsi_prev <= float(cfg["rsi_overbought"])
    )
    rsi_short = (rsi < float(cfg["rsi_oversold"])) & (
        rsi_prev >= float(cfg["rsi_oversold"])
    )
    vol_up = volume > volume.shift(1)
    ma_vol_up = volume > vol_ma

    # Standardized BaseStrategy outputs (entry buffer + opposite-wick SL)
    if params and "entry_buffer_atr" in params:
        entry_buf_mult = float(params["entry_buffer_atr"])
    elif params and "tick_buffer_atr" in params:
        entry_buf_mult = float(params["tick_buffer_atr"])
    else:
        entry_buf_mult = float(cfg.get("entry_buffer_atr", 0.05))
    tick_buf = entry_buf_mult * atr
    sl_buf = float(cfg.get("sl_buffer_atr", 0.0)) * atr

    out["signal"] = np.where(active_sig, sig_dir, 0)
    out["order_type"] = "STOP"
    if sig_dir == 1:
        out["entry_price"] = np.where(active_sig, high + tick_buf, np.nan)
        out["sl_price"] = np.where(active_sig, low - sl_buf, np.nan)
    else:
        out["entry_price"] = np.where(active_sig, low - tick_buf, np.nan)
        out["sl_price"] = np.where(active_sig, high + sl_buf, np.nan)
    out["max_wait_bars"] = int(cfg["max_trigger_wait_bars"])

    # Strategy-specific zero-lookahead custom features (prefixed feat_)
    safe_body = body.replace(0.0, np.nan)
    safe_lw = lower_wick.replace(0.0, np.nan)
    safe_uw = upper_wick.replace(0.0, np.nan)

    out["feat_rsi_flag"] = (rsi_long if sig_dir == 1 else rsi_short).astype(np.int64)
    out["feat_vol_up"] = vol_up.astype(np.int64)
    out["feat_ma_vol_up"] = ma_vol_up.astype(np.int64)
    out["feat_lower_wick_body_ratio"] = (lower_wick / safe_body).fillna(0.0)
    out["feat_upper_wick_body_ratio"] = (upper_wick / safe_body).fillna(0.0)
    out["feat_setup_risk_atr"] = ((high - low) / safe_atr).fillna(0.0)
    out["feat_sma7_slope_norm"] = ((sma7 - sma7_prev) / safe_atr).fillna(0.0)

    if sig_dir == 1:
        wick_pos = ((sma7 - low) / safe_lw).fillna(0.0)
    else:
        wick_pos = ((high - sma7) / safe_uw).fillna(0.0)
    out["feat_sma7_wick_pos"] = np.where(active_sig, wick_pos, 0.0)

    # Preserve compatibility boolean columns for unit tests
    out["long_green"] = long_setup & is_bullish
    out["long_yellow"] = long_setup & is_bearish
    out["short_red"] = short_setup & is_bearish
    out["short_yellow"] = short_setup & is_bullish

    return out

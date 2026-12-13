"""
================================================================================
USER-EDITABLE STRATEGY CONFIGURATION & SIGNAL DETECTION
Strategy: "Setup + Momentum Filter | Dhamnix" (TradingView Pine Script v6)
================================================================================
Edit this file to adjust indicator parameters, setup candle rules, pending
trigger buffers, stop-loss placement, or order expiration without touching
the backtest engine, optimizer, or ML pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

from src.indicators import tv_adx, tv_atr, tv_ema, tv_rsi, tv_sma


SETUP_CATEGORIES = (
    "long_green",
    "long_yellow",
    "short_red",
    "short_yellow",
)

SETUP_LABELS = {
    "long_green": "Green Box Long",
    "long_yellow": "Yellow Box Long",
    "short_red": "Red Box Short",
    "short_yellow": "Yellow Box Short",
}


@dataclass
class StrategyConfig:
    """All user-configurable parameters for signal detection & order placement."""

    # --- Indicator Parameters (1:1 Pine Script v6) ---
    rsi_length: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0
    vol_ma_length: int = 20
    sma_length: int = 7
    atr_length: int = 14
    adx_length: int = 14
    ema_fast_length: int = 50
    ema_slow_length: int = 200

    # --- Candle Anatomy & Setup Rules ---
    main_wick_mult: float = 2.0
    opp_wick_max: float = 2.0
    slope_bars: int = 1

    # --- Pending Stop-Order (Trigger) & Stop-Loss Rules ---
    # Buy Stop:  entry_price = setup_high + tick_buffer_atr * atr
    # Sell Stop: entry_price = setup_low  - tick_buffer_atr * atr
    tick_buffer_atr: float = 0.01

    # Long SL:   sl_price = setup_low  - sl_buffer_atr * atr
    # Short SL:  sl_price = setup_high + sl_buffer_atr * atr
    sl_buffer_atr: float = 0.05

    # Maximum bars after setup candle close to wait for pending trigger fill
    max_trigger_wait_bars: int = 3


class DhamnixSetupStrategy:
    """
    Encapsulates 1:1 Pine Script v6 signal detection, confirmation flags,
    pending order level calculation, and zero-lookahead ML feature extraction.
    """

    def __init__(self, config: StrategyConfig | None = None) -> None:
        self.config = config or StrategyConfig()

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute all technical indicators, 4 setup categories, confirmation flags,
        pending trigger/SL levels, and ML features strictly at candle i close.
        """
        cfg = self.config
        out = df.copy()

        open_ = out["open"].astype(np.float64)
        high = out["high"].astype(np.float64)
        low = out["low"].astype(np.float64)
        close = out["close"].astype(np.float64)
        volume = out["volume"].astype(np.float64)

        # --- Core Indicators (TradingView RMA parity) ---
        out["sma7"] = tv_sma(close, cfg.sma_length)
        out["vol_ma"] = tv_sma(volume, cfg.vol_ma_length)
        out["rsi"] = tv_rsi(close, cfg.rsi_length)
        out["atr"] = tv_atr(high, low, close, cfg.atr_length)
        out["adx"] = tv_adx(high, low, close, cfg.adx_length)
        out["ema50"] = tv_ema(close, cfg.ema_fast_length)
        out["ema200"] = tv_ema(close, cfg.ema_slow_length)

        # --- SMA 7 Slope ---
        sma7_prev = out["sma7"].shift(cfg.slope_bars)
        out["sma7_slope_up"] = out["sma7"] > sma7_prev
        out["sma7_slope_down"] = out["sma7"] < sma7_prev

        # --- Candle Anatomy ---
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

        # --- Base Setup Conditions (1:1 Pine Script v6) ---
        out["long_setup"] = (
            out["valid_body"]
            & (lower_wick >= cfg.main_wick_mult * body)
            & (upper_wick < cfg.opp_wick_max * body)
            & (out["sma7"] >= low)
            & (out["sma7"] <= min_oc)
            & out["sma7_slope_up"]
        )
        out["short_setup"] = (
            out["valid_body"]
            & (upper_wick >= cfg.main_wick_mult * body)
            & (lower_wick < cfg.opp_wick_max * body)
            & (out["sma7"] <= high)
            & (out["sma7"] >= max_oc)
            & out["sma7_slope_down"]
        )

        # --- 4 Distinct Setup Categories ---
        out["long_green"] = out["long_setup"] & out["is_bullish_candle"]
        out["long_yellow"] = out["long_setup"] & out["is_bearish_candle"]
        out["short_red"] = out["short_setup"] & out["is_bearish_candle"]
        out["short_yellow"] = out["short_setup"] & out["is_bullish_candle"]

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

        # --- Confirmation Flags ---
        rsi_prev = out["rsi"].shift(1)
        out["rsi_long"] = (out["rsi"] > cfg.rsi_overbought) & (
            rsi_prev <= cfg.rsi_overbought
        )
        out["rsi_short"] = (out["rsi"] < cfg.rsi_oversold) & (
            rsi_prev >= cfg.rsi_oversold
        )
        out["vol_up"] = volume > volume.shift(1)
        out["ma_vol_up"] = volume > out["vol_ma"]
        out["rsi_flag"] = np.where(
            out["long_setup"],
            out["rsi_long"],
            np.where(out["short_setup"], out["rsi_short"], False),
        )

        # --- Pending Trigger & Stop-Loss Levels (Computed at candle i close) ---
        tick_buf = cfg.tick_buffer_atr * out["atr"]
        sl_buf = cfg.sl_buffer_atr * out["atr"]

        out["trigger_price"] = np.where(
            out["long_setup"],
            high + tick_buf,
            np.where(out["short_setup"], low - tick_buf, np.nan),
        )
        out["sl_price"] = np.where(
            out["long_setup"],
            low - sl_buf,
            np.where(out["short_setup"], high + sl_buf, np.nan),
        )

        # --- Zero-Lookahead ML Features ---
        safe_body = body.replace(0.0, np.nan)
        safe_atr = out["atr"].replace(0.0, np.nan)
        safe_vol_ma = out["vol_ma"].replace(0.0, np.nan)
        safe_lower_wick = lower_wick.replace(0.0, np.nan)
        safe_upper_wick = upper_wick.replace(0.0, np.nan)

        out["lower_wick_body_ratio"] = (lower_wick / safe_body).fillna(0.0)
        out["upper_wick_body_ratio"] = (upper_wick / safe_body).fillna(0.0)
        out["body_atr_ratio"] = (body / safe_atr).fillna(0.0)
        out["setup_risk_atr"] = ((high - low) / safe_atr).fillna(0.0)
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

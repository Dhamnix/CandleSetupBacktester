"""
Example Strategy Template (ignored by auto-discovery due to leading underscore).
Copy this file, remove the leading underscore, and implement `generate_signals`
to plug a brand-new strategy into CandleSetupBacktester automatically.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.indicators import tv_atr, tv_rsi, tv_sma
from strategies.base_strategy import BaseStrategy


class ExampleRsiReversalStrategy(BaseStrategy):
    strategy_id = "example_rsi_reversal"
    name = "Example — RSI Oversold Market Long"
    group = "examples"
    color = "#8b5cf6"
    description = "Buys at next-bar open when RSI(14) crosses above 30 above SMA(50)."

    def get_default_params(self) -> dict:
        return {"rsi_length": 14, "rsi_entry": 30.0, "sl_atr_mult": 1.5}

    def generate_signals(self, df: pd.DataFrame, params: dict | None = None) -> pd.DataFrame:
        cfg = {**self.get_default_params(), **(params or {})}
        out = df.copy()
        rsi = tv_rsi(out["close"], int(cfg["rsi_length"]))
        atr = tv_atr(out["high"], out["low"], out["close"], 14)
        sma50 = tv_sma(out["close"], 50)

        long_sig = (rsi > cfg["rsi_entry"]) & (rsi.shift(1) <= cfg["rsi_entry"]) & (out["close"] > sma50)
        out["signal"] = np.where(long_sig, 1, 0)
        out["order_type"] = "MARKET"
        out["entry_price"] = np.nan
        out["sl_price"] = np.where(long_sig, out["low"] - cfg["sl_atr_mult"] * atr, np.nan)
        out["max_wait_bars"] = 1
        out["feat_rsi"] = rsi.fillna(50.0)
        return out

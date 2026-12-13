"""
Strict Abstract Base Class (BaseStrategy) for all pluggable trading strategies.
Any concrete subclass placed in `strategies/` (or its subfolders) is
automatically discovered by `src/strategy_registry.py` and exposed to the
backtester, optimizer, ML pipeline, API, and Web UI.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


REQUIRED_SIGNAL_COLUMNS = (
    "signal",
    "order_type",
    "entry_price",
    "sl_price",
    "max_wait_bars",
)


class BaseStrategy(ABC):
    """Abstract base class that every pluggable strategy must implement."""

    # --- Required Metadata Attributes ---
    strategy_id: str = ""
    name: str = ""
    group: str = "general"
    color: str = "#3b82f6"
    description: str = ""

    def get_default_params(self) -> dict[str, Any]:
        """Return configurable parameters exposed automatically to the UI/API."""
        return {}

    def get_custom_feature_names(self) -> list[str]:
        """
        Optional list of strategy-specific feature column names produced by
        `generate_signals()` (in addition to any `feat_*` columns) to feed
        into the ML pipeline.
        """
        return []

    @abstractmethod
    def generate_signals(
        self,
        df: pd.DataFrame,
        params: dict[str, Any] | None = None,
    ) -> pd.DataFrame:
        """
        Compute indicators and output standardized signal columns on a copy of `df`:
          - signal:        int (1 = Long, -1 = Short, 0 = None)
          - order_type:    str ("STOP" for pending trigger, "MARKET" for next-bar open)
          - entry_price:   float (trigger price for STOP orders, NaN for MARKET)
          - sl_price:      float (exact Stop-Loss level)
          - max_wait_bars: int (bars a pending STOP order remains valid)
          - custom_features (optional): columns named `feat_*` or listed in
            `get_custom_feature_names()`, computed strictly at candle `i` close.
        """
        raise NotImplementedError

    def to_metadata(self) -> dict[str, Any]:
        """Serialize strategy metadata for /api/strategies and UI rendering."""
        return {
            "strategy_id": self.strategy_id,
            "name": self.name,
            "group": self.group,
            "color": self.color,
            "description": self.description,
            "default_params": self.get_default_params(),
        }

"""
4 independent pluggable BaseStrategy implementations for "Setup + Momentum Filter | Dhamnix".
Automatically discovered by src/strategy_registry.py.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from strategies.base_strategy import BaseStrategy
from strategies.setupstrategy.setup_common import (
    DEFAULT_SETUP_PARAMS,
    SETUP_CUSTOM_FEATURES,
    compute_setup_signals,
)


class _BaseSetupStrategy(BaseStrategy):
    group = "setupstrategy"

    def get_default_params(self) -> dict[str, Any]:
        return dict(DEFAULT_SETUP_PARAMS)

    def get_custom_feature_names(self) -> list[str]:
        return list(SETUP_CUSTOM_FEATURES)


class SetupLongGreenStrategy(_BaseSetupStrategy):
    strategy_id = "setup_long_green"
    name = "Setup Strategy — Green Box Long"
    color = "#10b981"
    description = (
        "Bullish candle with lower wick >= 2x body, upper wick < 2x body, "
        "SMA(7) inside lower wick & rising slope. Buy Stop above high, SL below low."
    )

    def generate_signals(
        self, df: pd.DataFrame, params: dict[str, Any] | None = None
    ) -> pd.DataFrame:
        return compute_setup_signals(df, self.strategy_id, params)


class SetupLongYellowStrategy(_BaseSetupStrategy):
    strategy_id = "setup_long_yellow"
    name = "Setup Strategy — Yellow Box Long"
    color = "#f59e0b"
    description = (
        "Bearish candle meeting full long lower-wick & rising SMA(7) support "
        "criteria. Buy Stop above high, SL below low."
    )

    def generate_signals(
        self, df: pd.DataFrame, params: dict[str, Any] | None = None
    ) -> pd.DataFrame:
        return compute_setup_signals(df, self.strategy_id, params)


class SetupShortRedStrategy(_BaseSetupStrategy):
    strategy_id = "setup_short_red"
    name = "Setup Strategy — Red Box Short"
    color = "#ef4444"
    description = (
        "Bearish candle with upper wick >= 2x body, lower wick < 2x body, "
        "SMA(7) inside upper wick & falling slope. Sell Stop below low, SL above high."
    )

    def generate_signals(
        self, df: pd.DataFrame, params: dict[str, Any] | None = None
    ) -> pd.DataFrame:
        return compute_setup_signals(df, self.strategy_id, params)


class SetupShortYellowStrategy(_BaseSetupStrategy):
    strategy_id = "setup_short_yellow"
    name = "Setup Strategy — Yellow Box Short"
    color = "#eab308"
    description = (
        "Bullish candle meeting full short upper-wick & falling SMA(7) resistance "
        "criteria. Sell Stop below low, SL above high."
    )

    def generate_signals(
        self, df: pd.DataFrame, params: dict[str, Any] | None = None
    ) -> pd.DataFrame:
        return compute_setup_signals(df, self.strategy_id, params)

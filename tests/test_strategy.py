"""
Unit and integration tests for indicators, Pine Script v6 signal parity,
zero-lookahead backtester, R:R optimizer, and walk-forward ML pipeline.
"""

from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from backtester import BacktestConfig, backtest_chart, compute_metrics
from indicators import (
    StrategyParams,
    compute_indicators_and_signals,
    tv_atr,
    tv_rma,
    tv_rsi,
    tv_sma,
)
from ml_model import run_walk_forward_ml
from optimizer import optimize_rr_and_sl


def _make_synthetic_ohlcv(n: int = 800, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC")
    returns = rng.normal(0.0, 0.004, size=n)
    closes = 100.0 * np.exp(np.cumsum(returns))
    opens = np.roll(closes, 1)
    opens[0] = closes[0]

    highs = np.maximum(opens, closes) + rng.uniform(0.05, 0.8, size=n)
    lows = np.minimum(opens, closes) - rng.uniform(0.05, 0.8, size=n)
    volumes = rng.uniform(1000.0, 5000.0, size=n)

    # Inject explicit hammer-like setups every ~25 bars so all 4 categories appear
    for idx in range(30, n - 10, 25):
        if idx % 100 == 30:  # long_green candidate
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] + 0.2
            lows[idx] = opens[idx] - 1.2
            highs[idx] = closes[idx] + 0.05
        elif idx % 100 == 55:  # long_yellow candidate
            opens[idx] = closes[idx - 1] + 0.2
            closes[idx] = opens[idx] - 0.2
            lows[idx] = closes[idx] - 1.2
            highs[idx] = opens[idx] + 0.05
        elif idx % 100 == 80:  # short_red candidate
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] - 0.2
            highs[idx] = opens[idx] + 1.2
            lows[idx] = closes[idx] - 0.05
        else:  # short_yellow candidate
            opens[idx] = closes[idx - 1] - 0.2
            closes[idx] = opens[idx] + 0.2
            highs[idx] = closes[idx] + 1.2
            lows[idx] = opens[idx] - 0.05

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


class TestIndicatorsAndSignals(unittest.TestCase):
    def test_tv_rma_and_rsi_parity(self) -> None:
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
        rma3 = tv_rma(s, 3)
        # First 2 are NaN, index 2 is SMA(1,2,3)=2.0, index 3 is (4 + 2*2)/3 = 8/3
        self.assertTrue(np.isnan(rma3.iloc[1]))
        self.assertAlmostEqual(rma3.iloc[2], 2.0, places=8)
        self.assertAlmostEqual(rma3.iloc[3], 8.0 / 3.0, places=8)

        # Monotonic increasing closes -> RSI == 100.0
        inc = pd.Series(np.arange(1.0, 30.0))
        rsi_inc = tv_rsi(inc, 14)
        self.assertAlmostEqual(rsi_inc.iloc[-1], 100.0, places=6)

        # Monotonic decreasing closes -> RSI == 0.0
        dec = pd.Series(np.arange(30.0, 1.0, -1.0))
        rsi_dec = tv_rsi(dec, 14)
        self.assertAlmostEqual(rsi_dec.iloc[-1], 0.0, places=6)

    def test_exact_four_setup_categories(self) -> None:
        # Construct 10 bars where bar 8 triggers long_green, bar 9 triggers long_yellow
        # SMA(7) rising: closes steadily rise
        closes = [10.0, 10.2, 10.4, 10.6, 10.8, 11.0, 11.2, 11.4, 11.6, 11.5]
        opens = [9.9, 10.1, 10.3, 10.5, 10.7, 10.9, 11.1, 11.3, 11.4, 11.7]
        highs = [10.1, 10.3, 10.5, 10.7, 10.9, 11.1, 11.3, 11.5, 11.65, 11.75]
        lows = [9.8, 10.0, 10.2, 10.4, 10.6, 10.8, 11.0, 11.2, 10.5, 10.5]
        vols = [100.0] * 10
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range("2025-01-01", periods=10, freq="1h", tz="UTC"),
                "open": opens,
                "high": highs,
                "low": lows,
                "close": closes,
                "volume": vols,
            }
        )
        res = compute_indicators_and_signals(df, StrategyParams())
        # Bar 8: body=0.2, lower_wick=11.4-10.5=0.9 (>=0.4), upper_wick=0.05 (<0.4)
        # sma7(8) = mean(10.4..11.6) = 11.0, in [10.5, 11.4], rising -> long_green!
        self.assertTrue(bool(res.loc[8, "long_green"]))
        self.assertFalse(bool(res.loc[8, "long_yellow"]))
        # Bar 9: bearish body=0.2, lower_wick=11.5-10.5=1.0 (>=0.4), upper_wick=0.05
        # sma7(9) = mean(10.6..11.5) = 11.157 > 11.0, in [10.5, 11.5] -> long_yellow!
        self.assertTrue(bool(res.loc[9, "long_yellow"]))
        self.assertFalse(bool(res.loc[9, "long_green"]))


class TestBacktesterOptimizerML(unittest.TestCase):
    def test_conservative_intrabar_sl_wins(self) -> None:
        # Setup on bar 15, bar 16 breaches BOTH SL and TP -> must record LOSS
        n = 20
        closes = [10.0 + 0.1 * i for i in range(n)]
        opens = [c - 0.1 for c in closes]
        highs = [c + 0.05 for c in closes]
        lows = [o - 0.05 for o in opens]
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
                "open": opens,
                "high": highs,
                "low": lows,
                "close": closes,
                "volume": [1000.0] * n,
            }
        )
        # Bar 15: explicit long_green setup where sma7 (~11.2) is inside [low, open]
        df.loc[15, "open"] = 11.4
        df.loc[15, "close"] = 11.6
        df.loc[15, "high"] = 11.65
        df.loc[15, "low"] = 10.5
        # Bar 16 opens at 11.6, drops to 9.0 (hits SL) and spikes to 20.0 (hits TP)
        df.loc[16, "open"] = 11.6
        df.loc[16, "low"] = 9.0
        df.loc[16, "high"] = 20.0

        enriched = compute_indicators_and_signals(df)
        self.assertTrue(bool(enriched.loc[15, "long_green"]))
        cfg = BacktestConfig(sl_mode="candle_wick", sl_atr_buffer=0.0, rr_ratio=2.0)
        trades = backtest_chart(enriched, "TEST/USDT", "1h", cfg)
        t15 = trades[trades["signal_time"] == df.loc[15, "timestamp"]]
        self.assertEqual(len(t15), 1)
        self.assertEqual(t15.iloc[0]["outcome"], "loss")

    def test_optimizer_and_ml_pipeline(self) -> None:
        df = _make_synthetic_ohlcv(800, seed=7)
        enriched = compute_indicators_and_signals(df)
        charts = {("SYNTH/USDT", "1h"): enriched}
        base_cfg = BacktestConfig(sl_mode="candle_wick", rr_ratio=2.0)

        opt_df, opt_map = optimize_rr_and_sl(
            charts,
            base_cfg,
            rr_grid=[1.5, 2.0, 2.5],
            sl_grid=[0.25],
            min_trades=1,
        )
        self.assertFalse(opt_df.empty)
        self.assertEqual(set(opt_map.keys()), {"long_green", "long_yellow", "short_red", "short_yellow"})

        trades = backtest_chart(enriched, "SYNTH/USDT", "1h", base_cfg)
        self.assertGreaterEqual(len(trades), 30)
        ml_res = run_walk_forward_ml(trades, model_type="lightgbm", n_splits=3, thresholds=(0.5,))
        self.assertFalse(ml_res.oos_trades.empty)
        self.assertFalse(ml_res.feature_importances.empty)


if __name__ == "__main__":
    unittest.main()

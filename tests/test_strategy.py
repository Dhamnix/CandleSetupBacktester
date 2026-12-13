"""
Unit and integration tests for strategy.py, indicators.py, pending-order
backtester.py, optimizer.py, ml_pipeline.py, and report_generator.py.
"""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from src.backtester import (
    BacktestConfig,
    backtest_chart,
    evaluate_fixed_rr_on_trades,
)
from src.data_fetcher import parse_ohlcv_csv
from src.indicators import tv_rma, tv_rsi
from src.ml_pipeline import run_walk_forward_ml
from src.optimizer import optimize_rr
from src.report_generator import generate_html_dashboard
from src.strategy import DhamnixSetupStrategy, StrategyConfig


def _make_synthetic_ohlcv(n: int = 1200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC")
    returns = rng.normal(0.0, 0.004, size=n)
    closes = 100.0 * np.exp(np.cumsum(returns))
    opens = np.roll(closes, 1)
    opens[0] = closes[0]

    highs = np.maximum(opens, closes) + rng.uniform(0.05, 0.8, size=n)
    lows = np.minimum(opens, closes) - rng.uniform(0.05, 0.8, size=n)
    volumes = rng.uniform(1000.0, 5000.0, size=n)

    for idx in range(30, n - 10, 20):
        if idx % 80 == 30:  # long_green
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] + 0.2
            lows[idx] = opens[idx] - 1.2
            highs[idx] = closes[idx] + 0.05
        elif idx % 80 == 50:  # long_yellow
            opens[idx] = closes[idx - 1] + 0.2
            closes[idx] = opens[idx] - 0.2
            lows[idx] = closes[idx] - 1.2
            highs[idx] = opens[idx] + 0.05
        elif idx % 80 == 70:  # short_red
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] - 0.2
            highs[idx] = opens[idx] + 1.2
            lows[idx] = closes[idx] - 0.05
        else:  # short_yellow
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


class TestIndicatorsAndStrategy(unittest.TestCase):
    def test_tv_rma_and_rsi_parity(self) -> None:
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
        rma3 = tv_rma(s, 3)
        self.assertTrue(np.isnan(rma3.iloc[1]))
        self.assertAlmostEqual(rma3.iloc[2], 2.0, places=8)
        self.assertAlmostEqual(rma3.iloc[3], 8.0 / 3.0, places=8)

        inc = pd.Series(np.arange(1.0, 30.0))
        self.assertAlmostEqual(tv_rsi(inc, 14).iloc[-1], 100.0, places=6)

        dec = pd.Series(np.arange(30.0, 1.0, -1.0))
        self.assertAlmostEqual(tv_rsi(dec, 14).iloc[-1], 0.0, places=6)

    def test_exact_four_setup_categories(self) -> None:
        closes = [10.0, 10.2, 10.4, 10.6, 10.8, 11.0, 11.2, 11.4, 11.6, 11.5]
        opens = [9.9, 10.1, 10.3, 10.5, 10.7, 10.9, 11.1, 11.3, 11.4, 11.7]
        highs = [10.1, 10.3, 10.5, 10.7, 10.9, 11.1, 11.3, 11.5, 11.65, 11.75]
        lows = [9.8, 10.0, 10.2, 10.4, 10.6, 10.8, 11.0, 11.2, 10.5, 10.5]
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range("2025-01-01", periods=10, freq="1h", tz="UTC"),
                "open": opens,
                "high": highs,
                "low": lows,
                "close": closes,
                "volume": [100.0] * 10,
            }
        )
        res = DhamnixSetupStrategy().generate_signals(df)
        self.assertTrue(bool(res.loc[8, "long_green"]))
        self.assertTrue(bool(res.loc[9, "long_yellow"]))


class TestPendingBacktesterOptimizerML(unittest.TestCase):
    def test_pending_trigger_invalidation_and_mfe(self) -> None:
        n = 25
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
        # Bar 15: long_green setup; high=11.65, low=10.5 -> entry~11.65, sl~10.5, 1R~1.15
        df.loc[15, "open"] = 11.4
        df.loc[15, "close"] = 11.6
        df.loc[15, "high"] = 11.65
        df.loc[15, "low"] = 10.5
        # Bar 16 triggers entry cleanly (high=12.0 > 11.65, low=11.4 > 10.5)
        df.loc[16, "open"] = 11.5
        df.loc[16, "high"] = 12.0
        df.loc[16, "low"] = 11.4
        # Bar 17 reaches 15.1 (~3R), Bar 18 hits SL (low=9.0) -> max_rr ~ 3.0
        df.loc[17, "high"] = 15.1
        df.loc[17, "low"] = 11.5
        df.loc[18, "high"] = 20.0  # must NOT count because SL is hit on bar 18!
        df.loc[18, "low"] = 9.0

        cfg = StrategyConfig(tick_buffer_atr=0.0, sl_buffer_atr=0.0, max_trigger_wait_bars=3)
        enriched = DhamnixSetupStrategy(cfg).generate_signals(df)
        trades, setups = backtest_chart(enriched, "TEST/USDT", "1h", BacktestConfig())
        t15 = trades[trades["signal_time"] == df.loc[15, "timestamp"]]
        self.assertEqual(len(t15), 1)
        # (15.1 - 11.65) / 1.15 = 3.0
        self.assertAlmostEqual(float(t15.iloc[0]["max_rr"]), 3.0, places=5)

    def test_optimizer_ml_and_dashboard(self) -> None:
        df = _make_synthetic_ohlcv(2500, seed=9)
        enriched = DhamnixSetupStrategy().generate_signals(df)
        bt_cfg = BacktestConfig(max_trigger_wait_bars=3)
        trades, setups = backtest_chart(enriched, "SYNTH/USDT", "1h", bt_cfg)
        self.assertGreaterEqual(len(trades), 30)

        opt_df, opt_map = optimize_rr(
            trades, setups, bt_cfg, rr_grid=[1.0, 2.0, 3.0], min_trades=1
        )
        self.assertFalse(opt_df.empty)
        self.assertEqual(set(opt_map.keys()), {"long_green", "long_yellow", "short_red", "short_yellow"})

        evaluated = evaluate_fixed_rr_on_trades(trades, target_rr=2.0, fee_rate=bt_cfg.fee_rate)
        ml_res = run_walk_forward_ml(evaluated, model_type="lightgbm", n_splits=3, thresholds=(0.5,))
        self.assertFalse(ml_res.oos_trades.empty)
        self.assertIn("ml_pred_max_rr", ml_res.oos_trades.columns)

        with tempfile.TemporaryDirectory() as tmpdir:
            dash = generate_html_dashboard(
                evaluated_trades=evaluated,
                opt_df=opt_df,
                optimal_by_setup=opt_map,
                ml_res=ml_res,
                output_path=Path(tmpdir) / "dashboard.html",
            )
            self.assertTrue(dash.exists())
            self.assertIn("CandleSetupBacktester", dash.read_text(encoding="utf-8"))

            csv_path = Path(tmpdir) / "SUI_USDT_1h.csv"
            df.head(50).to_csv(csv_path, index=False)
            (sym, tf), parsed_df = parse_ohlcv_csv(csv_path, csv_path.name)
            self.assertEqual(sym, "SUI/USDT")
            self.assertEqual(tf, "1h")
            self.assertEqual(len(parsed_df), 50)

        import src.app  # noqa: F401 - verify Streamlit GUI module imports cleanly

    def test_fastapi_server_endpoints(self) -> None:
        from fastapi.testclient import TestClient
        import src.server as server

        client = TestClient(server.app)
        res_root = client.get("/")
        self.assertEqual(res_root.status_code, 200)
        self.assertIn("CandleSetup", res_root.text)

        res_cfg = client.get("/api/config")
        self.assertEqual(res_cfg.status_code, 200)
        cfg_json = res_cfg.json()
        self.assertEqual(len(cfg_json["top_10_coins"]), 10)

        df = _make_synthetic_ohlcv(2500, seed=9)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        res_run = client.post(
            "/api/run-backtest",
            data={
                "symbols": "[]",
                "timeframes": '["1h"]',
                "days": "90",
            },
            files=[("custom_files", ("SYNTH_USDT_1h.csv", csv_bytes, "text/csv"))],
        )
        self.assertEqual(res_run.status_code, 200)
        payload = res_run.json()
        self.assertIn("strategies", payload)
        self.assertIn("optimization_summary", payload)
        opt_sum = payload["optimization_summary"]
        self.assertIn("weighted_avg_rr", opt_sum)
        self.assertIn("simple_mean_rr", opt_sum)
        self.assertIn("combined_net_r", opt_sum)
        self.assertIn("combined_win_rate_pct", opt_sum)
        self.assertEqual(
            set(opt_sum["per_strategy_best_rr"].keys()),
            {"long_green", "long_yellow", "short_red", "short_yellow"},
        )
        self.assertIn("execution_stats", payload)
        self.assertIn("mfe_bin_labels", payload)
        self.assertEqual(
            set(payload["strategies"].keys()),
            {"long_green", "long_yellow", "short_red", "short_yellow"},
        )
        total_active = sum(
            payload["strategies"][k]["metrics"]["total_trades"]
            for k in payload["strategies"]
        )
        self.assertGreaterEqual(total_active, 30)


if __name__ == "__main__":
    unittest.main()

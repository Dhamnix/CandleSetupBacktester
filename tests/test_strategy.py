"""
Unit and integration tests for the plugin-based strategy platform:
- Dynamic strategy auto-discovery (strategy_registry.py)
- BaseStrategy subclasses (strategies/setupstrategy/ + MARKET & STOP support)
- Strategy-agnostic backtester, optimizer + leaderboard, and ML pipeline
- FastAPI endpoints (/api/strategies, /api/config, /api/run-backtest)
"""

from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from src.backtester import (
    BacktestConfig,
    backtest_strategy_chart,
    evaluate_fixed_rr_on_trades,
    run_parallel_backtest,
)
from src.indicators import tv_rma, tv_rsi
from src.ml_pipeline import run_walk_forward_ml
from src.optimizer import (
    auto_tune_strategies,
    compute_final_optimization_summary,
    optimize_strategies,
)
from src.strategy_registry import discover_strategies
from strategies.setupstrategy.setup_strategies import (
    SetupLongGreenStrategy,
    SetupLongYellowStrategy,
)


def _make_synthetic_ohlcv(n: int = 2500, seed: int = 42) -> pd.DataFrame:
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
        if idx % 80 == 30:  # setup_long_green
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] + 0.2
            lows[idx] = opens[idx] - 1.2
            highs[idx] = closes[idx] + 0.05
        elif idx % 80 == 50:  # setup_long_yellow
            opens[idx] = closes[idx - 1] + 0.2
            closes[idx] = opens[idx] - 0.2
            lows[idx] = closes[idx] - 1.2
            highs[idx] = opens[idx] + 0.05
        elif idx % 80 == 70:  # setup_short_red
            opens[idx] = closes[idx - 1]
            closes[idx] = opens[idx] - 0.2
            highs[idx] = opens[idx] + 1.2
            lows[idx] = closes[idx] - 0.05
        else:  # setup_short_yellow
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


class TestIndicatorsAndRegistry(unittest.TestCase):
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

    def test_auto_discovery_and_setup_signals(self) -> None:
        registry = discover_strategies()
        self.assertEqual(
            set(registry.keys()),
            {
                "setup_long_green",
                "setup_long_yellow",
                "setup_short_red",
                "setup_short_yellow",
            },
        )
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
        res_g = SetupLongGreenStrategy().generate_signals(
            df, params={"min_slope_atr": 0.0, "min_adx": 0.0, "block_dead_session": False}
        )
        res_y = SetupLongYellowStrategy().generate_signals(
            df, params={"min_slope_atr": 0.0, "min_adx": 0.0, "block_dead_session": False}
        )
        self.assertEqual(int(res_g.loc[8, "signal"]), 1)
        self.assertEqual(int(res_y.loc[9, "signal"]), 1)

        # Verify scale-invariant min_slope_atr, entry_buffer_atr, ADX & dead session filters (>= 28 bars for ADX14)
        closes35 = [10.0 + 0.2 * i for i in range(35)]
        opens35 = [c - 0.1 for c in closes35]
        highs35 = [c + 0.1 for c in closes35]
        lows35 = [o - 0.1 for o in opens35]
        opens35[32] = 16.2
        closes35[32] = 16.4
        highs35[32] = 16.45
        lows35[32] = 15.0
        df35 = pd.DataFrame(
            {
                "timestamp": pd.date_range("2025-01-01 00:00", periods=35, freq="1h", tz="UTC"),
                "open": opens35,
                "high": highs35,
                "low": lows35,
                "close": closes35,
                "volume": [100.0] * 35,
            }
        )
        # Bar 32 is 2025-01-02 08:00 UTC (outside 00-06 dead session), ADX14 >= 18 -> passes default filters
        res_default = SetupLongGreenStrategy().generate_signals(df35)
        res_strict = SetupLongGreenStrategy().generate_signals(df35, params={"min_slope_atr": 5.0})
        self.assertEqual(int(res_default.loc[32, "signal"]), 1)
        self.assertGreater(float(res_default.loc[32, "entry_price"]), highs35[32])
        self.assertAlmostEqual(float(res_default.loc[32, "sl_price"]), lows35[32], places=6)
        self.assertEqual(int(res_strict.loc[32, "signal"]), 0)

        # Shift timestamps so bar 32 lands at 02:00 UTC (inside 00:00-06:00 dead session) -> blocked
        df35_night = df35.copy()
        df35_night["timestamp"] = pd.date_range("2025-01-01 18:00", periods=35, freq="1h", tz="UTC")
        res_night = SetupLongGreenStrategy().generate_signals(df35_night)
        self.assertEqual(int(res_night.loc[32, "signal"]), 0)
        self.assertEqual(int(res_night.loc[32, "filtered_by_session"]), 1)


class TestAgnosticEngineAndServer(unittest.TestCase):
    def test_pending_trigger_mfe_and_market_mode(self) -> None:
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
        df.loc[15, "open"] = 11.4
        df.loc[15, "close"] = 11.6
        df.loc[15, "high"] = 11.65
        df.loc[15, "low"] = 10.5
        df.loc[16, "open"] = 11.5
        df.loc[16, "high"] = 12.0
        df.loc[16, "low"] = 11.4
        df.loc[17, "high"] = 15.1
        df.loc[17, "low"] = 11.5
        df.loc[18, "high"] = 20.0
        df.loc[18, "low"] = 9.0

        strat = SetupLongGreenStrategy()
        enriched = strat.generate_signals(
            df, params={"tick_buffer_atr": 0.0, "sl_buffer_atr": 0.0, "min_adx": 0.0}
        )
        trades, _ = backtest_strategy_chart(
            enriched, strat.strategy_id, "TEST/USDT", "1h", BacktestConfig()
        )
        t15 = trades[trades["signal_time"] == df.loc[15, "timestamp"]]
        self.assertEqual(len(t15), 1)
        self.assertAlmostEqual(float(t15.iloc[0]["max_rr"]), 3.0, places=5)

    def test_strict_pre_trigger_sl_invalidation_and_default_fee(self) -> None:
        self.assertAlmostEqual(BacktestConfig().fee_rate, 0.0003, places=8)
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
        # Bar 15: long_green setup; entry~11.65, sl~10.5
        df.loc[15, "open"] = 11.4
        df.loc[15, "close"] = 11.6
        df.loc[15, "high"] = 11.65
        df.loc[15, "low"] = 10.5
        # Bar 16 breaches SL (low=10.4 <= 10.5) WITHOUT triggering entry (high=11.5 < 11.65)
        df.loc[16, "open"] = 11.2
        df.loc[16, "high"] = 11.5
        df.loc[16, "low"] = 10.4
        # Bar 17 spikes above entry (high=13.0) -> MUST NOT trigger because bar 16 canceled it!
        df.loc[17, "high"] = 13.0
        df.loc[17, "low"] = 11.0

        strat = SetupLongGreenStrategy()
        enriched = strat.generate_signals(
            df, params={"tick_buffer_atr": 0.0, "sl_buffer_atr": 0.0, "min_adx": 0.0, "max_trigger_wait_bars": 5}
        )
        trades, setups = backtest_strategy_chart(
            enriched, strat.strategy_id, "TEST/USDT", "1h", BacktestConfig()
        )
        s15 = setups[setups["signal_time"] == df.loc[15, "timestamp"]]
        self.assertEqual(len(s15), 1)
        self.assertEqual(s15.iloc[0]["status"], "CANCELED_SL_BREACHED")
        if not trades.empty:
            self.assertEqual(len(trades[trades["signal_time"] == df.loc[15, "timestamp"]]), 0)

    def test_parallel_optimizer_leaderboard_and_ml(self) -> None:
        registry = discover_strategies()
        df = _make_synthetic_ohlcv(2500, seed=9)
        raw_charts = {("SYNTH/USDT", "1h"): df}
        bt_cfg = BacktestConfig()

        trades, setups = run_parallel_backtest(raw_charts, registry, bt_cfg=bt_cfg)
        self.assertGreaterEqual(len(trades), 30)

        meta = {sid: s.to_metadata() for sid, s in registry.items()}
        opt_df, opt_map = optimize_strategies(
            trades, setups, meta, bt_cfg, rr_grid=[1.0, 2.0, 3.0], min_trades=1
        )
        self.assertFalse(opt_df.empty)
        summary = compute_final_optimization_summary(opt_map, meta)
        self.assertIsNotNone(summary["winner"])
        self.assertEqual(len(summary["leaderboard"]), 4)

        evaluated = evaluate_fixed_rr_on_trades(trades, target_rr=2.0)
        ml_res = run_walk_forward_ml(evaluated, model_type="lightgbm", n_splits=3, thresholds=(0.5,))
        self.assertFalse(ml_res.oos_trades.empty)
        self.assertIn("ml_pred_max_rr", ml_res.oos_trades.columns)

        # Verify auto_tune_strategies returns best_params + tune_history audit log
        base_params = {sid: s.get_default_params() for sid, s in registry.items()}
        best_p, _, tune_hist, combo_trades_map = auto_tune_strategies(
            raw_charts=raw_charts,
            strategies=registry,
            base_params_by_strategy=base_params,
            bt_cfg=bt_cfg,
            max_combos=2,
            min_trades=1,
        )
        self.assertEqual(set(best_p.keys()), set(registry.keys()))
        self.assertEqual(len(tune_hist), 2 * len(registry))
        self.assertEqual(len(combo_trades_map), 2 * len(registry))
        for k in ("combination_id", "strategy_id", "main_wick_mult", "optimal_rr", "net_profit_r"):
            self.assertIn(k, tune_hist[0])

    def test_fastapi_server_endpoints(self) -> None:
        from fastapi.testclient import TestClient
        import src.server as server

        client = TestClient(server.app)
        self.assertEqual(client.get("/").status_code, 200)

        res_strats = client.get("/api/strategies")
        self.assertEqual(res_strats.status_code, 200)
        self.assertEqual(len(res_strats.json()["strategies"]), 4)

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
        self.assertIn("universal_peak", payload)
        up = payload["universal_peak"]
        self.assertIn("universal_peak_rr", up)
        self.assertIn("peak_net_profit_r", up)
        self.assertIn("dropoff", up)
        self.assertEqual(len(up["universal_rr_curve"]["rr"]), 91)
        self.assertEqual(len(up["per_strategy_peaks"]), 4)
        self.assertIn("granular_matrix", payload)
        self.assertIn("ai_recommendations", payload)
        ai = payload["ai_recommendations"]
        for k in (
            "health_guardrails",
            "decision_tree_rules",
            "sessions_and_regimes",
            "exit_simulations",
            "entry_buffer_and_htf",
        ):
            self.assertIn(k, ai)
        self.assertEqual(len(ai["health_guardrails"]), 4)
        self.assertGreaterEqual(len(ai["exit_simulations"]["styles"]), 4)
        self.assertEqual(len(payload["granular_matrix"]), 4)
        gm0 = payload["granular_matrix"][0]
        for key in (
            "strategy_id", "symbol", "timeframe", "triggered_trades",
            "fill_rate_pct", "optimal_rr", "win_rate_pct", "avg_max_rr",
            "net_profit_r", "expectancy_r", "profit_factor", "max_drawdown_r",
        ):
            self.assertIn(key, gm0)
        self.assertIsNotNone(payload["optimization_summary"]["winner"])
        self.assertEqual(len(payload["optimization_summary"]["leaderboard"]), 4)

        # Verify async job progress endpoints (/api/start-backtest + /api/progress/{job_id})
        import time

        res_start = client.post(
            "/api/start-backtest",
            data={
                "symbols": "[]",
                "timeframes": '["1h"]',
                "days": "90",
            },
            files=[("custom_files", ("SYNTH_USDT_1h.csv", csv_bytes, "text/csv"))],
        )
        self.assertEqual(res_start.status_code, 200)
        job_id = res_start.json()["job_id"]
        prog_json = None
        for _ in range(60):
            prog = client.get(f"/api/progress/{job_id}")
            self.assertEqual(prog.status_code, 200)
            prog_json = prog.json()
            if prog_json["status"] in ("done", "error"):
                break
            time.sleep(0.2)
        self.assertIsNotNone(prog_json)
        self.assertEqual(prog_json["status"], "done")
        self.assertEqual(prog_json["percent"], 100)
        self.assertIn("strategies", prog_json["result"])

        # Verify strict next-bar entry & exact historical candle slicing in /api/trade-chart
        t0 = prog_json["result"]["trade_log"][-1]  # earliest trade in log
        self.assertGreater(t0["entry_ts"], t0["setup_ts"])
        self.assertGreaterEqual(t0["exit_ts"], t0["entry_ts"])
        res_chart = client.get(
            "/api/trade-chart",
            params={
                "symbol": t0["symbol"],
                "timeframe": t0["timeframe"],
                "setup_time": str(t0["setup_ts"]),
                "entry_time": str(t0["entry_ts"]),
                "exit_time": str(t0["exit_ts"]),
                "bars_before": 10,
                "bars_after": 10,
            },
        )
        self.assertEqual(res_chart.status_code, 200)
        chart_json = res_chart.json()
        candles = chart_json["candles"]
        self.assertGreater(len(candles), 0)
        self.assertGreater(len(chart_json["sma7"]), 0)
        self.assertLessEqual(candles[0]["time"], chart_json["setup_ts"])
        self.assertGreater(chart_json["entry_ts"], chart_json["setup_ts"])
        self.assertGreaterEqual(candles[-1]["time"], chart_json["exit_ts"])

        # Verify deterministic result cache hit & diagnostic audit log endpoint
        res_cached = client.post(
            "/api/run-backtest",
            data={
                "symbols": "[]",
                "timeframes": '["1h"]',
                "days": "90",
                "force_refresh": "false",
            },
            files=[("custom_files", ("SYNTH_USDT_1h.csv", csv_bytes, "text/csv"))],
        )
        self.assertEqual(res_cached.status_code, 200)
        cached_json = res_cached.json()
        self.assertTrue(cached_json["from_cache"])
        self.assertEqual(cached_json["run_hash"], payload["run_hash"])
        res_log = client.get(f"/api/logs/{payload['run_hash']}")
        self.assertEqual(res_log.status_code, 200)
        log_txt = res_log.json()["log"]
        self.assertIn("[1] RUN FINGERPRINT & CONFIGURATION", log_txt)
        self.assertIn("[2] PER-STRATEGY FUNNEL & EXECUTION AUDIT", log_txt)
        self.assertIn("[3] FAILURE & ANOMALY DIAGNOSTICS", log_txt)

    def test_multistage_exit_simulation(self) -> None:
        from src.backtester import simulate_single_trade_multistage

        # 1) Full TP2 runner: BE @ 2R, 40% @ 5R, 60% @ 10R -> +8.0R gross
        nr_full, stage_full, _ = simulate_single_trade_multistage(
            entry_price=100.0,
            sl_price=99.0,
            one_r=1.0,
            direction=1,
            stopped_on_trigger_bar=False,
            path_fav_r=(1.0, 2.5, 5.2, 10.5),
            path_adv_r=(-0.2, 0.5, 2.0, 4.0),
            be_trigger_rr=2.0,
            tp1_rr=5.0,
            tp1_close_pct=0.40,
            tp2_rr=10.0,
            fee_rate=0.0,
        )
        self.assertEqual(stage_full, "TP2")
        self.assertAlmostEqual(nr_full, 8.0, places=6)

        # 2) BE protection: reaches +2.5R then reverses to SL -> 0.0R net (even with fees)
        nr_be, stage_be, _ = simulate_single_trade_multistage(
            entry_price=100.0,
            sl_price=99.0,
            one_r=1.0,
            direction=1,
            stopped_on_trigger_bar=False,
            path_fav_r=(1.0, 2.5, 0.5),
            path_adv_r=(-0.2, 0.5, -1.0),
            be_trigger_rr=2.0,
            tp1_rr=5.0,
            tp1_close_pct=0.40,
            tp2_rr=10.0,
            fee_rate=0.0003,
        )
        self.assertEqual(stage_be, "BE")
        self.assertAlmostEqual(nr_be, 0.0, places=4)

        # 3) TP1 + BE: reaches +5.5R (closes 40% @ 5R = +2.0R) then reverses -> +2.0R gross
        nr_p1, stage_p1, _ = simulate_single_trade_multistage(
            entry_price=100.0,
            sl_price=99.0,
            one_r=1.0,
            direction=1,
            stopped_on_trigger_bar=False,
            path_fav_r=(1.0, 5.5, 1.0),
            path_adv_r=(-0.2, 0.5, -1.0),
            be_trigger_rr=2.0,
            tp1_rr=5.0,
            tp1_close_pct=0.40,
            tp2_rr=10.0,
            fee_rate=0.0,
        )
        self.assertEqual(stage_p1, "TP1+BE")
        self.assertAlmostEqual(nr_p1, 2.0, places=6)

    def test_drawdown_penalized_strategy_score(self) -> None:
        from src.optimizer import compute_strategy_score

        losing = compute_strategy_score(-5.0, 12.0, -0.1, 0.8, 50)
        self.assertEqual(losing["score"], 0.0)
        self.assertEqual(losing["grade"], "F")

        clean = compute_strategy_score(30.0, 8.0, 0.5, 2.0, 60)
        high_dd = compute_strategy_score(30.0, 60.0, 0.5, 2.0, 60)
        self.assertGreater(clean["score"], high_dd["score"])
        self.assertEqual(clean["dd_penalty"], 1.0)
        self.assertLess(high_dd["dd_penalty"], 0.15)

        low_sample = compute_strategy_score(30.0, 8.0, 0.5, 2.0, 10)
        self.assertLess(low_sample["score"], clean["score"])


if __name__ == "__main__":
    unittest.main()

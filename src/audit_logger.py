"""
Deterministic Run Hashing, Result Caching, and AI Diagnostic Audit Logger.

Generates a SHA-256 fingerprint for every backtest run (including strategy source
file hashes, parameters, symbols, timeframes, duration, and custom CSVs) so
identical runs return instantaneously from `logs/cache/{run_hash}.json` while
always producing a structured AI-readable diagnostic log in `logs/`.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def compute_strategy_code_hashes(strategies_dir: Path) -> dict[str, str]:
    """Return sorted {relative_path: sha256} for all Python files in strategies/."""
    hashes: dict[str, str] = {}
    if not strategies_dir.exists():
        return hashes
    for py_file in sorted(strategies_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        rel = py_file.relative_to(strategies_dir).as_posix()
        hashes[rel] = hashlib.sha256(py_file.read_bytes()).hexdigest()
    return hashes


def compute_run_hash(
    request_payload: dict[str, Any],
    strategy_code_hashes: dict[str, str],
    custom_csv_blobs: list[tuple[str, bytes]] | None = None,
) -> str:
    """Compute a deterministic SHA-256 fingerprint for a backtest configuration."""
    csv_hashes = sorted(
        [
            (name, hashlib.sha256(blob).hexdigest())
            for name, blob in (custom_csv_blobs or [])
        ],
        key=lambda x: x[0],
    )
    canonical = {
        "strategy_ids": sorted(str(s) for s in request_payload.get("strategy_ids", [])),
        "symbols": sorted(str(s) for s in request_payload.get("symbols", [])),
        "timeframes": sorted(str(t) for t in request_payload.get("timeframes", [])),
        "days": int(request_payload.get("days", 90)),
        "main_wick_mult": round(float(request_payload.get("main_wick_mult", 2.0)), 6),
        "opp_wick_max": round(float(request_payload.get("opp_wick_max", 2.0)), 6),
        "slope_bars": int(request_payload.get("slope_bars", 1)),
        "min_slope_atr": round(float(request_payload.get("min_slope_atr", 0.05)), 6),
        "entry_buffer_atr": round(float(request_payload.get("entry_buffer_atr", 0.05)), 6),
        "min_adx": round(float(request_payload.get("min_adx", 18.0)), 6),
        "block_dead_session": bool(request_payload.get("block_dead_session", True)),
        "be_trigger_rr": round(float(request_payload.get("be_trigger_rr", 2.0)), 6),
        "tp1_rr": round(float(request_payload.get("tp1_rr", 5.0)), 6),
        "tp1_close_pct": round(float(request_payload.get("tp1_close_pct", 0.40)), 6),
        "tp2_rr": round(float(request_payload.get("tp2_rr", 10.0)), 6),
        "max_trigger_wait_bars": int(request_payload.get("max_trigger_wait_bars", 3)),
        "fee_pct": round(float(request_payload.get("fee_pct", 0.03)), 6),
        "ml_threshold": round(float(request_payload.get("ml_threshold", 0.55)), 6),
        "ml_model_type": str(request_payload.get("ml_model_type", "lightgbm")),
        "auto_tune": bool(request_payload.get("auto_tune", False)),
        "strategy_code_hashes": strategy_code_hashes,
        "custom_csv_hashes": csv_hashes,
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _cache_paths(logs_dir: Path, run_hash: str) -> tuple[Path, Path, Path]:
    cache_dir = logs_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return (
        cache_dir / f"{run_hash}.json",
        cache_dir / f"{run_hash}.log",
        cache_dir / f"{run_hash}_combos.json",
    )


def load_cached_result(
    logs_dir: Path, run_hash: str
) -> tuple[dict[str, Any] | None, str | None, dict[str, list[dict]]]:
    """Load cached result JSON, diagnostic log, and combo trades if present."""
    json_path, log_path, combos_path = _cache_paths(logs_dir, run_hash)
    if not json_path.exists():
        return None, None, {}
    try:
        result = json.loads(json_path.read_text(encoding="utf-8"))
        log_text = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        combos: dict[str, list[dict]] = {}
        if combos_path.exists():
            combos = json.loads(combos_path.read_text(encoding="utf-8"))
        return result, log_text, combos
    except Exception:
        return None, None, {}


def save_cached_result(
    logs_dir: Path,
    run_hash: str,
    result: dict[str, Any],
    log_text: str,
    combo_trades: dict[str, list[dict]] | None = None,
) -> None:
    """Persist completed result JSON, diagnostic log, and combo trades to cache."""
    json_path, log_path, combos_path = _cache_paths(logs_dir, run_hash)
    json_path.write_text(json.dumps(result, default=str), encoding="utf-8")
    log_path.write_text(log_text, encoding="utf-8")
    if combo_trades:
        combos_path.write_text(json.dumps(combo_trades, default=str), encoding="utf-8")
    elif combos_path.exists():
        combos_path.unlink()


def read_cached_log(logs_dir: Path, run_hash: str) -> str | None:
    """Return cached diagnostic log text for `run_hash` if available."""
    _, log_path, _ = _cache_paths(logs_dir, run_hash)
    if log_path.exists():
        return log_path.read_text(encoding="utf-8")
    # Also search run_*_{hash8}.log fallback
    short = run_hash[:8]
    matches = sorted(logs_dir.glob(f"run_*_{short}.log"), reverse=True)
    if matches:
        return matches[0].read_text(encoding="utf-8")
    return None


def write_run_audit_log(logs_dir: Path, run_hash: str, log_text: str) -> Path:
    """Write a timestamped run audit log file in `logs/`."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    ts_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_path = logs_dir / f"run_{ts_slug}_{run_hash[:8]}.log"
    out_path.write_text(log_text, encoding="utf-8")
    return out_path


def build_diagnostic_audit_log(
    *,
    run_hash: str,
    cache_status: str,
    elapsed_seconds: float,
    cpu_cores: int,
    config_payload: dict[str, Any],
    total_candles_scanned: int,
    setups_df: pd.DataFrame,
    evaluated_df: pd.DataFrame,
    strategies_payload: dict[str, dict[str, Any]],
    granular_matrix: list[dict[str, Any]],
    warnings: list[str],
) -> str:
    """Format a structured human- and AI-readable diagnostic audit report."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines: list[str] = [
        "================================================================================",
        "CANDLESETUP BACKTESTER — AI DIAGNOSTIC AUDIT LOG",
        "================================================================================",
        "[1] RUN FINGERPRINT & CONFIGURATION",
        f"  run_hash        : {run_hash}",
        f"  timestamp       : {now_iso}",
        f"  cache_status    : {cache_status}",
        f"  elapsed_seconds : {elapsed_seconds:.3f}s",
        f"  cpu_cores       : {cpu_cores}",
        f"  candles_scanned : {total_candles_scanned:,}",
        f"  symbols         : {', '.join(config_payload.get('symbols', []))}",
        f"  timeframes      : {', '.join(config_payload.get('timeframes', []))}",
        f"  lookback_days   : {config_payload.get('days')}",
        f"  auto_tune       : {config_payload.get('auto_tune')}",
        (
            "  parameters      : "
            f"main_wick_mult={config_payload.get('main_wick_mult')}, "
            f"opp_wick_max={config_payload.get('opp_wick_max')}, "
            f"slope_bars={config_payload.get('slope_bars')}, "
            f"min_slope_atr={config_payload.get('min_slope_atr')}, "
            f"entry_buffer_atr={config_payload.get('entry_buffer_atr')}, "
            f"min_adx={config_payload.get('min_adx')}, "
            f"block_dead_session={config_payload.get('block_dead_session')}, "
            f"max_trigger_wait_bars={config_payload.get('max_trigger_wait_bars')}, "
            f"fee_pct={config_payload.get('fee_pct')}%, "
            f"ml_threshold={config_payload.get('ml_threshold')}, "
            f"ml_model={config_payload.get('ml_model_type')}"
        ),
        (
            "  exit_plan       : "
            f"BE={config_payload.get('be_trigger_rr')}R, "
            f"TP1={config_payload.get('tp1_rr')}R ({int(round(float(config_payload.get('tp1_close_pct', 0.4))*100))}%), "
            f"TP2={config_payload.get('tp2_rr')}R"
        ),
        "",
        "[2] PER-STRATEGY FUNNEL & EXECUTION AUDIT",
    ]

    for sid, sp in strategies_payload.items():
        m = sp.get("metrics", {})
        s_setups = (
            setups_df[setups_df["strategy_id"] == sid]
            if not setups_df.empty and "strategy_id" in setups_df.columns
            else pd.DataFrame()
        )
        if not s_setups.empty and "status" in s_setups.columns:
            filt_adx = int((s_setups["status"] == "FILTERED_ADX").sum())
            filt_sess = int((s_setups["status"] == "FILTERED_SESSION").sum())
            raw_cnt = int(len(s_setups))
            passed_cnt = max(0, raw_cnt - filt_adx - filt_sess)
            canceled_sl = int((s_setups["status"] == "CANCELED_SL_BREACHED").sum())
            expired_cnt = int((s_setups["status"] == "expired").sum())
            active_cnt = int((s_setups["status"] == "active").sum())
        else:
            filt_adx = int(m.get("filtered_adx", 0))
            filt_sess = int(m.get("filtered_session", 0))
            passed_cnt = int(m.get("total_setups", 0))
            raw_cnt = passed_cnt + filt_adx + filt_sess
            canceled_sl = int(m.get("canceled_sl_breached", 0))
            expired_cnt = max(0, passed_cnt - int(m.get("total_trades", 0)) - canceled_sl)
            active_cnt = int(m.get("total_trades", 0))

        fill_rate = m.get("fill_rate_pct", round((active_cnt / passed_cnt) * 100.0, 2) if passed_cnt else 0.0)
        exit_plan = sp.get("exit_plan") or {}
        exit_line = (
            f"    ExitPlan: {exit_plan.get('exit_plan_label', 'Fixed Optimal R:R')} "
            f"(MultiStage Net={exit_plan.get('net_r_total', '—')}R, MaxDD=-{exit_plan.get('max_drawdown_r', '—')}R)"
            if exit_plan
            else ""
        )
        lines.extend(
            [
                f"  - {sp.get('name', sid)} ({sid})",
                (
                    f"    Funnel  : Candles={total_candles_scanned:,} -> RawAnatomy={raw_cnt} "
                    f"-> FilteredADX={filt_adx} -> FilteredSession={filt_sess} "
                    f"-> PassedSetups={passed_cnt} -> CanceledPreTriggerSL={canceled_sl} "
                    f"-> ExpiredWait={expired_cnt} -> Triggered={active_cnt} (FillRate={fill_rate}%)"
                ),
                (
                    f"    Perf    : Score={m.get('strategy_score', 0.0)}/100 (Grade={m.get('strategy_grade', 'F')}, "
                    f"RF={m.get('recovery_factor', 0.0)}, DDPenalty={m.get('dd_penalty', 1.0)}) | "
                    f"OptRR={m.get('rr_target')}R | WinRate={m.get('win_rate_pct')}% | "
                    f"AvgMaxRR={m.get('avg_max_rr')}R | MedianMaxRR={m.get('median_max_rr')}R | "
                    f"PF={m.get('profit_factor')} | MaxDD=-{m.get('max_drawdown_r')}R | "
                    f"Expectancy={m.get('expectancy_r')}R | NetProfit={m.get('net_r_total')}R"
                ),
                *([exit_line] if exit_line else []),
            ]
        )

    lines.extend(["", "[3] FAILURE & ANOMALY DIAGNOSTICS"])
    if evaluated_df.empty:
        lines.append("  No triggered trades to diagnose.")
    else:
        for sid, sp in strategies_payload.items():
            sub = evaluated_df[evaluated_df["strategy_id"] == sid]
            if sub.empty:
                lines.append(f"  - {sid}: 0 triggered trades (no anomaly stats).")
                continue

            ep = sub["entry_price"].astype(float)
            risk_pct = np.where(ep > 0, (sub["one_r"].astype(float) / ep) * 100.0, 0.0)
            avg_risk = float(np.mean(risk_pct))
            min_risk = float(np.min(risk_pct))
            max_risk = float(np.max(risk_pct))

            # Immediate stop-out: hit SL on entry bar (bars_to_sl == 1) or next bar (bars_to_sl == 2)
            losses = sub[sub["outcome"].astype(str).str.upper() == "LOSS"]
            imm_sl_cnt = int((losses["bars_to_sl"].astype(int) <= 2).sum()) if not losses.empty else 0
            imm_sl_rate = round((imm_sl_cnt / len(sub)) * 100.0, 2)

            if not losses.empty:
                mfe_15 = round(float((losses["max_rr"].astype(float) >= 1.5).mean() * 100.0), 2)
                mfe_20 = round(float((losses["max_rr"].astype(float) >= 2.0).mean() * 100.0), 2)
            else:
                mfe_15 = 0.0
                mfe_20 = 0.0

            lines.extend(
                [
                    f"  - {sid} (n={len(sub)}, losses={len(losses)}):",
                    f"    SL Risk %          : avg={avg_risk:.3f}%, min={min_risk:.3f}%, max={max_risk:.3f}%",
                    f"    Immediate Stop-Out : {imm_sl_cnt}/{len(sub)} ({imm_sl_rate}% of trades hit SL within 1-2 bars)",
                    f"    MFE Left on Table  : {mfe_15}% of losses reached >= 1.5R | {mfe_20}% reached >= 2.0R before SL",
                ]
            )

    if granular_matrix:
        sorted_by_net = sorted(granular_matrix, key=lambda r: r.get("net_profit_r", 0.0))
        worst5 = sorted_by_net[:5]
        best5 = list(reversed(sorted_by_net[-5:]))
        lines.append("  - Top 5 Best (Symbol, Timeframe) Slices:")
        for r in best5:
            lines.append(
                f"      {r['symbol']} {r['timeframe']} [{r['strategy_id']}]: "
                f"trades={r['triggered_trades']}, optRR={r['optimal_rr']}R, "
                f"WR={r['win_rate_pct']}%, NetR={r['net_profit_r']:+.2f}R"
            )
        lines.append("  - Top 5 Worst (Symbol, Timeframe) Slices:")
        for r in worst5:
            lines.append(
                f"      {r['symbol']} {r['timeframe']} [{r['strategy_id']}]: "
                f"trades={r['triggered_trades']}, optRR={r['optimal_rr']}R, "
                f"WR={r['win_rate_pct']}%, NetR={r['net_profit_r']:+.2f}R"
            )

    lines.extend(["", "[4] ML & OVERFITTING FLAGS"])
    for sid, sp in strategies_payload.items():
        n_tr = int(sp.get("metrics", {}).get("total_trades", 0))
        if n_tr < 30:
            lines.append(f"  - [OVERFIT WARNING] {sid}: only {n_tr} triggered trades (< 30 sample threshold).")
        ml_info = sp.get("ml")
        if ml_info:
            fi = ml_info.get("feature_importances", {})
            feats = list(reversed(fi.get("features", [])))[:5]
            scores = list(reversed(fi.get("scores", [])))[:5]
            pairs = ", ".join(f"{f}={round(s, 3)}" for f, s in zip(feats, scores))
            lines.append(
                f"  - {sid} ML: AUC={ml_info.get('auc')}, RegMAE={ml_info.get('reg_mae')}, "
                f"WinBoost={ml_info.get('ml_boost_pct')}%, Top5Features=[{pairs}]"
            )

    if warnings:
        lines.append("  - Runtime Warnings:")
        for w in warnings:
            lines.append(f"      * {w}")

    lines.append("================================================================================")
    return "\n".join(lines)

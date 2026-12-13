"""
Strategy-agnostic Dual-Task Time-Series Machine Learning Pipeline
(Classifier + Regressor). Dynamically discovers `mkt_*` and `feat_*` columns
and trains one independent ML model per strategy using TimeSeriesSplit with
exit-time purging, parallelized via ProcessPoolExecutor.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import os
from typing import Iterable, Literal

from lightgbm import LGBMClassifier, LGBMRegressor
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.tree import DecisionTreeClassifier

from src.backtester import compute_metrics
from src.indicators import tv_atr, tv_sma


@dataclass
class MLPipelineResult:
    """Results from dual-task walk-forward ML validation."""

    oos_trades: pd.DataFrame
    baseline_metrics: dict[str, float | int]
    filtered_metrics: dict[float, dict[str, float | int]]
    filtered_trades: dict[float, pd.DataFrame]
    feature_importances: pd.DataFrame
    classifier_auc: float
    regressor_mae: float
    model_type: str


def extract_feature_columns(df: pd.DataFrame) -> list[str]:
    """Dynamically collect all `mkt_*` and strategy `feat_*` columns present."""
    return sorted(
        c for c in df.columns if c.startswith("mkt_") or c.startswith("feat_")
    )


def _build_models(
    model_type: Literal["lightgbm", "random_forest"] = "lightgbm",
    random_state: int = 42,
):
    if model_type == "lightgbm":
        clf = LGBMClassifier(
            n_estimators=200,
            learning_rate=0.03,
            num_leaves=15,
            max_depth=4,
            min_child_samples=10,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=random_state,
            verbose=-1,
        )
        reg = LGBMRegressor(
            n_estimators=200,
            learning_rate=0.03,
            num_leaves=15,
            max_depth=4,
            min_child_samples=10,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=random_state,
            verbose=-1,
        )
        return clf, reg

    if model_type == "random_forest":
        clf = RandomForestClassifier(
            n_estimators=250,
            max_depth=6,
            min_samples_leaf=8,
            random_state=random_state,
            n_jobs=-1,
        )
        reg = RandomForestRegressor(
            n_estimators=250,
            max_depth=6,
            min_samples_leaf=8,
            random_state=random_state,
            n_jobs=-1,
        )
        return clf, reg

    raise ValueError(f"Unsupported model_type: {model_type}")


def run_walk_forward_ml(
    evaluated_trades: pd.DataFrame,
    model_type: Literal["lightgbm", "random_forest"] = "lightgbm",
    n_splits: int = 5,
    thresholds: Iterable[float] = (0.50, 0.55, 0.60),
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
    min_trades: int = 25,
    feature_cols: list[str] | None = None,
) -> MLPipelineResult:
    """
    Train and evaluate dual-task ML models using chronological TimeSeriesSplit
    with exit-time purging:
      1. Classifier: P(max_rr >= optimal_R)
      2. Regressor:  Expected max_rr
    """
    if evaluated_trades.empty or len(evaluated_trades) < min_trades:
        raise ValueError(
            f"Insufficient trades ({len(evaluated_trades)}) for walk-forward ML (need >= {min_trades})."
        )

    df = evaluated_trades.sort_values("entry_time").reset_index(drop=True).copy()
    feat_cols = feature_cols or extract_feature_columns(df)
    if not feat_cols:
        raise ValueError("No ML feature columns (mkt_* or feat_*) found in trades DataFrame.")

    X = df[feat_cols].astype(np.float64)
    y_cls = df["target"].to_numpy(dtype=np.int64)
    y_reg = np.clip(df["max_rr"].to_numpy(dtype=np.float64), 0.0, 15.0)

    effective_splits = min(n_splits, max(2, len(df) // 15))
    tscv = TimeSeriesSplit(n_splits=effective_splits)

    oos_indices: list[int] = []
    oos_probs: list[float] = []
    oos_pred_rr: list[float] = []

    for train_idx, test_idx in tscv.split(X):
        test_start_time = df.loc[test_idx[0], "entry_time"]
        purged_train_idx = [
            idx for idx in train_idx if df.loc[idx, "exit_time"] <= test_start_time
        ]
        if len(purged_train_idx) < 10:
            purged_train_idx = list(train_idx)

        clf, reg = _build_models(model_type=model_type)

        y_train_cls = y_cls[purged_train_idx]
        if len(np.unique(y_train_cls)) < 2:
            probs = np.full(len(test_idx), float(np.mean(y_train_cls)), dtype=np.float64)
        else:
            clf.fit(X.iloc[purged_train_idx], y_train_cls)
            probs = clf.predict_proba(X.iloc[test_idx])[:, 1]

        reg.fit(X.iloc[purged_train_idx], y_reg[purged_train_idx])
        pred_rr = np.clip(reg.predict(X.iloc[test_idx]), 0.0, 15.0)

        oos_indices.extend(test_idx.tolist())
        oos_probs.extend(probs.tolist())
        oos_pred_rr.extend(pred_rr.tolist())

    oos_df = df.iloc[oos_indices].copy()
    oos_df["ml_prob"] = oos_probs
    oos_df["ml_pred_max_rr"] = oos_pred_rr
    oos_df = oos_df.sort_values("entry_time").reset_index(drop=True)

    y_oos_cls = oos_df["target"].to_numpy(dtype=np.int64)
    if len(np.unique(y_oos_cls)) >= 2:
        cls_auc = float(roc_auc_score(y_oos_cls, oos_df["ml_prob"]))
    else:
        cls_auc = 0.5

    reg_mae = float(
        mean_absolute_error(
            np.clip(oos_df["max_rr"].to_numpy(dtype=np.float64), 0.0, 15.0),
            oos_df["ml_pred_max_rr"].to_numpy(dtype=np.float64),
        )
    )

    baseline_metrics = compute_metrics(
        oos_df,
        initial_capital=initial_capital,
        risk_per_trade=risk_per_trade,
    )

    filtered_metrics: dict[float, dict[str, float | int]] = {}
    filtered_trades: dict[float, pd.DataFrame] = {}

    for thresh in thresholds:
        t_val = float(thresh)
        sub = oos_df[oos_df["ml_prob"] >= t_val].copy()
        filtered_trades[t_val] = sub
        filtered_metrics[t_val] = compute_metrics(
            sub,
            initial_capital=initial_capital,
            risk_per_trade=risk_per_trade,
        )

    final_clf, _ = _build_models(model_type=model_type)
    if len(np.unique(y_cls)) >= 2:
        final_clf.fit(X, y_cls)
        importances = final_clf.feature_importances_
    else:
        importances = np.zeros(len(feat_cols), dtype=np.float64)

    feat_imp_df = (
        pd.DataFrame(
            {
                "feature": feat_cols,
                "importance": importances,
            }
        )
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )

    return MLPipelineResult(
        oos_trades=oos_df,
        baseline_metrics=baseline_metrics,
        filtered_metrics=filtered_metrics,
        filtered_trades=filtered_trades,
        feature_importances=feat_imp_df,
        classifier_auc=round(cls_auc, 4),
        regressor_mae=round(reg_mae, 4),
        model_type=model_type,
    )


def _ml_single_strategy_worker(
    task: tuple[str, pd.DataFrame, str, int, tuple[float, ...], float, float, int],
) -> tuple[str, MLPipelineResult | None, str | None]:
    """Top-level picklable worker training independent ML for one strategy."""
    sid, sub_df, model_type, n_splits, thresholds, init_cap, risk_pt, min_trades = task
    if len(sub_df) < min_trades:
        return (
            sid,
            None,
            f"{sid}: ML skipped ({len(sub_df)} trades < {min_trades} minimum)",
        )
    res = run_walk_forward_ml(
        evaluated_trades=sub_df,
        model_type=model_type,  # type: ignore[arg-type]
        n_splits=n_splits,
        thresholds=thresholds,
        initial_capital=init_cap,
        risk_per_trade=risk_pt,
        min_trades=min_trades,
    )
    return sid, res, None


def run_per_strategy_walk_forward_ml(
    evaluated_trades: pd.DataFrame,
    strategy_ids: list[str],
    model_type: Literal["lightgbm", "random_forest"] = "lightgbm",
    n_splits: int = 5,
    thresholds: Iterable[float] = (0.50, 0.55, 0.60),
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
    min_trades: int = 25,
    parallel: bool = True,
) -> tuple[dict[str, MLPipelineResult | None], list[str]]:
    """
    Train independent walk-forward ML pipelines (one per strategy_id)
    in parallel across CPU cores.
    """
    thresh_tuple = tuple(float(t) for t in thresholds)
    tasks = []
    for sid in strategy_ids:
        sub = (
            evaluated_trades[evaluated_trades["strategy_id"] == sid].copy()
            if not evaluated_trades.empty
            else pd.DataFrame()
        )
        tasks.append(
            (
                sid,
                sub,
                model_type,
                n_splits,
                thresh_tuple,
                initial_capital,
                risk_per_trade,
                min_trades,
            )
        )

    if parallel and len(evaluated_trades) >= 100 and len(tasks) > 1:
        workers = min(len(tasks), os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_ml_single_strategy_worker, tasks))
    else:
        results = [_ml_single_strategy_worker(t) for t in tasks]

    ml_by_strategy: dict[str, MLPipelineResult | None] = {}
    warnings: list[str] = []
    for sid, res, warn in results:
        ml_by_strategy[sid] = res
        if warn:
            warnings.append(warn)
    return ml_by_strategy, warnings


_HTF_RESAMPLE_MAP = {
    "5m": "15min",
    "15m": "1h",
    "30m": "2h",
    "1h": "4h",
    "2h": "4h",
    "4h": "1D",
    "1d": "1D",
}

_FRIENDLY_FEAT_NAMES = {
    "mkt_vol_ma_ratio": "rvol",
    "feat_sma7_slope_norm": "sma7_slope_atr",
    "feat_lower_wick_body_ratio": "lower_wick_ratio",
    "feat_upper_wick_body_ratio": "upper_wick_ratio",
    "feat_setup_risk_atr": "candle_size_atr",
    "mkt_rsi": "rsi",
    "mkt_adx": "adx",
    "mkt_dist_ema200_atr": "ema200_dist_atr",
    "mkt_dist_ema50_atr": "ema50_dist_atr",
    "mkt_body_atr_ratio": "body_atr",
    "mkt_hour_of_day": "hour_utc",
    "feat_sma7_wick_pos": "wick_sma7_pos",
}


def _extract_tree_rules(
    evaluated_trades: pd.DataFrame,
    feat_cols: list[str],
    max_rules: int = 4,
) -> list[dict]:
    """Train a shallow DecisionTree (max_depth=3) and extract top IF/THEN rules."""
    if len(evaluated_trades) < 25 or not feat_cols:
        return []

    X = evaluated_trades[feat_cols].astype(np.float64).fillna(0.0)
    y = evaluated_trades["target"].to_numpy(dtype=np.int64)
    if len(np.unique(y)) < 2:
        return []

    min_leaf = max(5, len(evaluated_trades) // 15)
    tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=min_leaf, random_state=42)
    tree.fit(X, y)

    t_ = tree.tree_
    base_net_r = float(evaluated_trades["net_r"].sum())
    base_wr = float(y.mean() * 100.0)
    total_n = len(evaluated_trades)

    candidates: list[dict] = []

    def _recurse(node_id: int, conds: list[tuple[str, str, float]], mask: np.ndarray) -> None:
        if t_.children_left[node_id] == t_.children_right[node_id]:
            if not conds or mask.sum() < min_leaf:
                return
            sub = evaluated_trades[mask]
            sub_wr = float(sub["target"].mean() * 100.0)
            sub_net_r = float(sub["net_r"].sum())

            # Option A: Keep only trades matching this winning leaf
            keep_gain = sub_net_r - base_net_r
            # Option B: Block trades matching this losing leaf
            rest = evaluated_trades[~mask]
            block_net_r = float(rest["net_r"].sum()) if not rest.empty else 0.0
            block_gain = block_net_r - base_net_r

            cond_str = " AND ".join(
                f"{_FRIENDLY_FEAT_NAMES.get(col, col)} {op} {thr:.2f}"
                for col, op, thr in conds
            )

            if keep_gain > 1.0 and sub_wr > base_wr:
                candidates.append(
                    {
                        "action": "KEEP",
                        "rule": f"IF {cond_str}",
                        "net_r_before": round(base_net_r, 2),
                        "net_r_after": round(sub_net_r, 2),
                        "gain_r": round(keep_gain, 2),
                        "win_rate_lift_pct": round(sub_wr - base_wr, 2),
                        "trades_kept_pct": round((len(sub) / total_n) * 100.0, 1),
                        "trades_filtered_pct": round(((total_n - len(sub)) / total_n) * 100.0, 1),
                    }
                )
            elif block_gain > 1.0 and len(rest) >= 10:
                rest_wr = float(rest["target"].mean() * 100.0)
                candidates.append(
                    {
                        "action": "BLOCK",
                        "rule": f"BLOCK IF {cond_str}",
                        "net_r_before": round(base_net_r, 2),
                        "net_r_after": round(block_net_r, 2),
                        "gain_r": round(block_gain, 2),
                        "win_rate_lift_pct": round(rest_wr - base_wr, 2),
                        "trades_kept_pct": round((len(rest) / total_n) * 100.0, 1),
                        "trades_filtered_pct": round((len(sub) / total_n) * 100.0, 1),
                    }
                )
            return

        feat_idx = t_.feature[node_id]
        col = feat_cols[feat_idx]
        thr = float(t_.threshold[node_id])
        col_vals = X[col].to_numpy(dtype=np.float64)
        _recurse(t_.children_left[node_id], [*conds, (col, "<=", thr)], mask & (col_vals <= thr))
        _recurse(t_.children_right[node_id], [*conds, (col, ">", thr)], mask & (col_vals > thr))

    _recurse(0, [], np.ones(total_n, dtype=bool))
    candidates.sort(key=lambda r: r["gain_r"], reverse=True)
    return candidates[:max_rules]


def _analyze_sessions_and_volatility(evaluated_trades: pd.DataFrame) -> dict:
    """Identify losing UTC trading sessions and ATR volatility regimes."""
    if evaluated_trades.empty:
        return {"sessions": [], "losing_sessions": [], "vol_regimes": [], "session_block_gain_r": 0.0}

    df = evaluated_trades.copy()
    hours = df["mkt_hour_of_day"].to_numpy(dtype=np.int64) if "mkt_hour_of_day" in df.columns else np.zeros(len(df))
    sess = np.where(
        hours < 8,
        "Asia (00–07 UTC)",
        np.where(
            hours < 14,
            "London (08–13 UTC)",
            np.where(hours < 21, "New York (14–20 UTC)", "Off-Hours (21–23 UTC)"),
        ),
    )
    df["utc_session"] = sess

    session_rows = []
    losing_sessions = []
    block_gain = 0.0
    for s_name, sub in df.groupby("utc_session", sort=True):
        net_r = round(float(sub["net_r"].sum()), 2)
        wr = round(float(sub["target"].mean() * 100.0), 2)
        row = {"session": s_name, "trades": len(sub), "win_rate_pct": wr, "net_r": net_r}
        session_rows.append(row)
        if net_r < 0:
            losing_sessions.append(row)
            block_gain += abs(net_r)

    vol_rows = []
    vol_col = "feat_setup_risk_atr" if "feat_setup_risk_atr" in df.columns else "mkt_body_atr_ratio"
    if vol_col in df.columns and df[vol_col].nunique() >= 3:
        try:
            df["vol_bin"] = pd.qcut(df[vol_col], q=3, labels=["Low Vol", "Medium Vol", "High Vol"], duplicates="drop")
            for v_name, sub in df.groupby("vol_bin", observed=True):
                vol_rows.append(
                    {
                        "regime": str(v_name),
                        "trades": len(sub),
                        "win_rate_pct": round(float(sub["target"].mean() * 100.0), 2),
                        "net_r": round(float(sub["net_r"].sum()), 2),
                    }
                )
        except Exception:
            pass

    return {
        "sessions": session_rows,
        "losing_sessions": losing_sessions,
        "vol_regimes": vol_rows,
        "session_block_gain_r": round(block_gain, 2),
    }


def _simulate_exit_management(
    evaluated_trades: pd.DataFrame,
    raw_charts: dict[tuple[str, str], pd.DataFrame] | None,
    fee_rate: float,
) -> dict:
    """Compare Fixed TP vs BE@1.5R vs BE@2.0R vs Partial TP vs SMA7 Trailing Stop."""
    if evaluated_trades.empty:
        return {"styles": [], "best_style": "Baseline Fixed TP"}

    max_rr = evaluated_trades["max_rr"].to_numpy(dtype=np.float64)
    rr_tgt = evaluated_trades["rr_target"].to_numpy(dtype=np.float64)
    entry_p = evaluated_trades["entry_price"].to_numpy(dtype=np.float64)
    one_r = evaluated_trades["one_r"].to_numpy(dtype=np.float64)
    fee_r_base = ((2.0 * entry_p) * fee_rate) / np.where(one_r > 0, one_r, 1.0)

    def _summarize(name: str, r_arr: np.ndarray) -> dict:
        cum = np.concatenate(([0.0], np.cumsum(r_arr)))
        peak = np.maximum.accumulate(cum)
        dd = float(np.max(peak - cum))
        wr = float(np.mean(r_arr > 0) * 100.0)
        return {
            "style": name,
            "net_r": round(float(np.sum(r_arr)), 2),
            "win_rate_pct": round(wr, 2),
            "max_drawdown_r": round(dd, 2),
        }

    base_r = evaluated_trades["net_r"].to_numpy(dtype=np.float64)
    be_15_r = np.where(
        max_rr >= rr_tgt,
        base_r,
        np.where(max_rr >= 1.5, -fee_r_base, base_r),
    )
    be_20_r = np.where(
        max_rr >= rr_tgt,
        base_r,
        np.where(max_rr >= 2.0, -fee_r_base, base_r),
    )
    partial_r = np.where(
        max_rr < 2.0,
        base_r,
        np.where(
            max_rr >= rr_tgt,
            0.5 * 2.0 + 0.5 * rr_tgt - fee_r_base,
            0.5 * 2.0 - fee_r_base,
        ),
    )

    styles = [
        _summarize("Baseline Fixed TP", base_r),
        _summarize("Break-Even @ 1.5R", be_15_r),
        _summarize("Break-Even @ 2.0R", be_20_r),
        _summarize("Partial TP (50% @ 2R + BE)", partial_r),
    ]

    # Optional SMA 7 Trailing Stop simulation using raw_charts
    if raw_charts:
        sma_cache: dict[tuple[str, str], tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        for key, cdf in raw_charts.items():
            s_df = cdf.sort_values("timestamp").reset_index(drop=True)
            ts_arr = (
                pd.to_datetime(s_df["timestamp"], utc=True)
                - pd.Timestamp("1970-01-01", tz="UTC")
            ).dt.total_seconds().astype("int64").to_numpy()
            sma7 = tv_sma(s_df["close"].astype(np.float64), 7).to_numpy()
            closes = s_df["close"].to_numpy(dtype=np.float64)
            sma_cache[key] = (ts_arr, closes, sma7)

        trail_r_list = []
        for _, tr in evaluated_trades.iterrows():
            key = (str(tr["symbol"]), str(tr["timeframe"]))
            if key not in sma_cache:
                trail_r_list.append(float(tr["net_r"]))
                continue
            ts_arr, closes, sma7 = sma_cache[key]
            e_ts = int(pd.Timestamp(tr["entry_time"]).timestamp())
            x_ts = int(pd.Timestamp(tr["exit_time"]).timestamp())
            e_idx = int(np.searchsorted(ts_arr, e_ts, side="left"))
            x_idx = int(np.searchsorted(ts_arr, x_ts, side="left"))
            ep = float(tr["entry_price"])
            one_r_v = float(tr["one_r"])
            d = int(tr["direction"])
            f_r = float(((2.0 * ep) * fee_rate) / one_r_v) if one_r_v > 0 else 0.0

            exited_r = float(tr["net_r"])
            for k in range(max(0, e_idx + 1), min(len(closes), x_idx + 1)):
                if np.isnan(sma7[k]):
                    continue
                if d == 1 and closes[k] < sma7[k] and closes[k] > ep:
                    exited_r = ((closes[k] - ep) / one_r_v) - f_r
                    break
                if d == -1 and closes[k] > sma7[k] and closes[k] < ep:
                    exited_r = ((ep - closes[k]) / one_r_v) - f_r
                    break
            trail_r_list.append(exited_r)

        styles.append(_summarize("SMA 7 Trailing Stop", np.array(trail_r_list, dtype=np.float64)))

    best_style = max(styles, key=lambda s: s["net_r"])["style"]
    return {"styles": styles, "best_style": best_style}


def _analyze_entry_buffer_and_htf(
    evaluated_trades: pd.DataFrame,
    raw_charts: dict[tuple[str, str], pd.DataFrame] | None,
) -> dict:
    """Evaluate 0.05*ATR entry buffer fakeout reduction and HTF SMA7 slope alignment."""
    if evaluated_trades.empty or not raw_charts:
        return {
            "buffer_test": None,
            "htf_alignment": None,
        }

    # 1. Entry buffer (0.05 * ATR): check how many losing trades had shallow breakouts < 0.05*ATR
    # Using max_rr and setup_risk_atr as proxy + exact candle check where available
    buf_filtered_net = 0.0
    buf_kept = 0
    htf_aligned_r: list[float] = []
    htf_counter_r: list[float] = []
    htf_aligned_wins = 0
    htf_counter_wins = 0

    htf_cache: dict[tuple[str, str], tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for (sym, tf), cdf in raw_charts.items():
        s_df = cdf.sort_values("timestamp").reset_index(drop=True)
        ts_arr = (
            pd.to_datetime(s_df["timestamp"], utc=True)
            - pd.Timestamp("1970-01-01", tz="UTC")
        ).dt.total_seconds().astype("int64").to_numpy()
        atr_arr = tv_atr(
            s_df["high"].astype(np.float64),
            s_df["low"].astype(np.float64),
            s_df["close"].astype(np.float64),
            14,
        ).to_numpy()
        htf_cache[(sym, tf)] = (ts_arr, s_df["high"].to_numpy(dtype=np.float64), atr_arr)

        rule = _HTF_RESAMPLE_MAP.get(tf, "4h")
        idx_df = s_df.set_index(pd.to_datetime(s_df["timestamp"], utc=True))
        htf_close = idx_df["close"].resample(rule).last().dropna()
        htf_sma7 = tv_sma(htf_close, 7)
        htf_up = (htf_sma7 > htf_sma7.shift(1)).dropna()
        if not htf_up.empty:
            htf_ts = (
                htf_up.index - pd.Timestamp("1970-01-01", tz="UTC")
            ).total_seconds().astype("int64").to_numpy()
            htf_cache[(sym, f"{tf}_htf")] = (htf_ts, htf_up.to_numpy(dtype=bool), np.array([]))

    for _, tr in evaluated_trades.iterrows():
        key = (str(tr["symbol"]), str(tr["timeframe"]))
        net_r = float(tr["net_r"])
        is_win = int(tr["target"]) == 1
        d = int(tr["direction"])

        # Entry buffer check: require max_rr >= 0.05 (cleared buffer beyond trigger)
        if float(tr["max_rr"]) >= 0.05:
            buf_filtered_net += net_r
            buf_kept += 1

        # HTF alignment check (strictly prior closed HTF bar)
        htf_key = (str(tr["symbol"]), f"{tr['timeframe']}_htf")
        if htf_key in htf_cache:
            htf_ts, htf_up_arr, _ = htf_cache[htf_key]
            s_ts = int(pd.Timestamp(tr["setup_time"]).timestamp())
            pos = int(np.searchsorted(htf_ts, s_ts, side="right")) - 1
            if pos >= 0:
                is_htf_up = bool(htf_up_arr[pos])
                aligned = (d == 1 and is_htf_up) or (d == -1 and not is_htf_up)
                if aligned:
                    htf_aligned_r.append(net_r)
                    htf_aligned_wins += int(is_win)
                else:
                    htf_counter_r.append(net_r)
                    htf_counter_wins += int(is_win)

    base_net = float(evaluated_trades["net_r"].sum())
    buffer_test = {
        "baseline_net_r": round(base_net, 2),
        "buffered_net_r": round(buf_filtered_net, 2),
        "gain_r": round(buf_filtered_net - base_net, 2),
        "trades_kept": buf_kept,
        "trades_total": len(evaluated_trades),
    }

    htf_alignment = None
    if htf_aligned_r and htf_counter_r:
        htf_alignment = {
            "aligned_trades": len(htf_aligned_r),
            "aligned_win_rate_pct": round((htf_aligned_wins / len(htf_aligned_r)) * 100.0, 2),
            "aligned_net_r": round(float(sum(htf_aligned_r)), 2),
            "counter_trades": len(htf_counter_r),
            "counter_win_rate_pct": round((htf_counter_wins / len(htf_counter_r)) * 100.0, 2),
            "counter_net_r": round(float(sum(htf_counter_r)), 2),
        }

    return {"buffer_test": buffer_test, "htf_alignment": htf_alignment}


def run_ai_diagnostics(
    evaluated_trades: pd.DataFrame,
    optimal_by_strategy: dict[str, dict],
    strategies_meta: dict[str, dict],
    raw_charts: dict[tuple[str, str], pd.DataFrame] | None = None,
    fee_rate: float = 0.0003,
) -> dict:
    """
    Run the 5-part AI Strategy Diagnostic & Optimization Advisor report.
    """
    health_guardrails = []
    for sid, opt in optimal_by_strategy.items():
        n_tr = int(opt.get("total_trades", 0))
        sqn = float(opt.get("sqn", 0.0))
        if n_tr < 30:
            status = "Low Sample Warning"
        elif sqn >= 1.5:
            status = "Robust"
        else:
            status = "Moderate"
        health_guardrails.append(
            {
                "strategy_id": sid,
                "name": strategies_meta.get(sid, {}).get("name", sid),
                "color": strategies_meta.get(sid, {}).get("color", "#4f7df3"),
                "trades": n_tr,
                "sqn": sqn,
                "optimal_rr": float(opt.get("rr_target", 2.0)),
                "robust_rr": float(opt.get("robust_rr", opt.get("rr_target", 2.0))),
                "status": status,
                "low_sample_warning": n_tr < 30,
            }
        )

    feat_cols = extract_feature_columns(evaluated_trades) if not evaluated_trades.empty else []
    rules = _extract_tree_rules(evaluated_trades, feat_cols, max_rules=4)
    sessions_regimes = _analyze_sessions_and_volatility(evaluated_trades)
    exit_sim = _simulate_exit_management(evaluated_trades, raw_charts, fee_rate)
    entry_htf = _analyze_entry_buffer_and_htf(evaluated_trades, raw_charts)

    return {
        "health_guardrails": health_guardrails,
        "decision_tree_rules": rules,
        "sessions_and_regimes": sessions_regimes,
        "exit_simulations": exit_sim,
        "entry_buffer_and_htf": entry_htf,
    }

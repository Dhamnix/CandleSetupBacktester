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

from src.backtester import compute_metrics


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

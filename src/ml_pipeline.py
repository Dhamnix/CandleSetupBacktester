"""
Dual-Task Time-Series Machine Learning Pipeline (Classifier + Regressor).
Uses TimeSeriesSplit with exit-time purging to prevent data leakage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

from lightgbm import LGBMClassifier, LGBMRegressor
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit

from src.backtester import ML_FEATURE_COLUMNS, compute_metrics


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
            min_child_samples=15,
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
            min_child_samples=15,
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
            min_samples_leaf=10,
            random_state=random_state,
            n_jobs=-1,
        )
        reg = RandomForestRegressor(
            n_estimators=250,
            max_depth=6,
            min_samples_leaf=10,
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
) -> MLPipelineResult:
    """
    Train and evaluate dual-task ML models using chronological TimeSeriesSplit
    with exit-time purging:
      1. Classifier: P(max_rr >= optimal_R)
      2. Regressor:  Expected max_rr
    """
    if evaluated_trades.empty or len(evaluated_trades) < 30:
        raise ValueError(
            f"Insufficient trades ({len(evaluated_trades)}) for walk-forward ML."
        )

    df = evaluated_trades.sort_values("entry_time").reset_index(drop=True).copy()
    X = df[ML_FEATURE_COLUMNS].astype(np.float64)
    y_cls = df["target"].to_numpy(dtype=np.int64)
    y_reg = np.clip(df["max_rr"].to_numpy(dtype=np.float64), 0.0, 15.0)

    effective_splits = min(n_splits, max(2, len(df) // 25))
    tscv = TimeSeriesSplit(n_splits=effective_splits)

    oos_indices: list[int] = []
    oos_probs: list[float] = []
    oos_pred_rr: list[float] = []

    for train_idx, test_idx in tscv.split(X):
        test_start_time = df.loc[test_idx[0], "entry_time"]
        purged_train_idx = [
            idx for idx in train_idx if df.loc[idx, "exit_time"] <= test_start_time
        ]
        if len(purged_train_idx) < 15:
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

    # Fit final classifier on all trades for global feature importances
    final_clf, _ = _build_models(model_type=model_type)
    if len(np.unique(y_cls)) >= 2:
        final_clf.fit(X, y_cls)
        importances = final_clf.feature_importances_
    else:
        importances = np.zeros(len(ML_FEATURE_COLUMNS), dtype=np.float64)

    feat_imp_df = (
        pd.DataFrame(
            {
                "feature": ML_FEATURE_COLUMNS,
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

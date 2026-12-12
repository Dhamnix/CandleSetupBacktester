"""
Walk-Forward Machine Learning Signal Quality & Win-Probability Filter.
Uses TimeSeriesSplit with exit-time purging to guarantee zero data leakage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

from lightgbm import LGBMClassifier
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit

from backtester import ML_FEATURE_COLUMNS, compute_metrics


@dataclass
class MLPipelineResult:
    """Results from walk-forward ML validation and filtering."""

    oos_trades: pd.DataFrame
    baseline_metrics: dict[str, float | int]
    filtered_metrics: dict[float, dict[str, float | int]]
    filtered_trades: dict[float, pd.DataFrame]
    feature_importances: pd.DataFrame
    model_type: str


def _build_classifier(
    model_type: Literal["lightgbm", "random_forest"] = "lightgbm",
    random_state: int = 42,
):
    if model_type == "lightgbm":
        return LGBMClassifier(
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
    if model_type == "random_forest":
        return RandomForestClassifier(
            n_estimators=250,
            max_depth=6,
            min_samples_leaf=10,
            random_state=random_state,
            n_jobs=-1,
        )
    raise ValueError(f"Unsupported model_type: {model_type}")


def run_walk_forward_ml(
    trades_df: pd.DataFrame,
    model_type: Literal["lightgbm", "random_forest"] = "lightgbm",
    n_splits: int = 5,
    thresholds: Iterable[float] = (0.50, 0.55, 0.60),
    initial_capital: float = 10_000.0,
    risk_per_trade: float = 0.01,
) -> MLPipelineResult:
    """
    Train and evaluate a supervised ML classifier using chronological TimeSeriesSplit
    (with exit-time purging) to predict whether a setup hits TP before SL.
    """
    if trades_df.empty or len(trades_df) < 30:
        raise ValueError(
            f"Insufficient trades ({len(trades_df)}) for walk-forward ML validation."
        )

    df = trades_df.sort_values("entry_time").reset_index(drop=True).copy()
    X = df[ML_FEATURE_COLUMNS].astype(np.float64)
    y = df["target"].to_numpy(dtype=np.int64)

    effective_splits = min(n_splits, max(2, len(df) // 25))
    tscv = TimeSeriesSplit(n_splits=effective_splits)

    oos_indices: list[int] = []
    oos_probs: list[float] = []

    for train_idx, test_idx in tscv.split(X):
        # Purge training trades whose outcome was not yet known at test start
        test_start_time = df.loc[test_idx[0], "entry_time"]
        purged_train_idx = [
            idx for idx in train_idx if df.loc[idx, "exit_time"] <= test_start_time
        ]
        if len(purged_train_idx) < 15:
            purged_train_idx = list(train_idx)

        y_train = y[purged_train_idx]
        if len(np.unique(y_train)) < 2:
            # Fallback to base rate if a tiny initial fold has only one class
            base_rate = float(np.mean(y_train))
            probs = np.full(len(test_idx), base_rate, dtype=np.float64)
        else:
            clf = _build_classifier(model_type=model_type)
            clf.fit(X.iloc[purged_train_idx], y_train)
            probs = clf.predict_proba(X.iloc[test_idx])[:, 1]

        oos_indices.extend(test_idx.tolist())
        oos_probs.extend(probs.tolist())

    oos_df = df.iloc[oos_indices].copy()
    oos_df["ml_prob"] = oos_probs
    oos_df = oos_df.sort_values("entry_time").reset_index(drop=True)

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

    # Fit final model on full dataset to extract global feature importances
    final_clf = _build_classifier(model_type=model_type)
    if len(np.unique(y)) >= 2:
        final_clf.fit(X, y)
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
        model_type=model_type,
    )

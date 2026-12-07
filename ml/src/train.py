"""Train and compare models, then save the best one.

    python -m src.train --features data/features.csv.gz --out models

Model choice uses the validation presentation only. The test presentation is scored once at the end.
"""
import argparse
import json
import os
import platform
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .evaluate import best_f1_threshold, summarize
from .features import FEATURES, SPLIT, TARGET


def reference_values(train_df):
    """The 'typical student' used to explain a prediction: median of each feature on the training data."""
    med = train_df[FEATURES].median()
    return {k: (0.0 if pd.isna(v) else float(v)) for k, v in med.items()}


class BaselineRate:
    """Rule baseline: a student's past late-or-missed rate. No history -> training base rate."""

    def fit(self, X, y):
        self.base_rate_ = float(np.mean(y))
        return self

    def predict_proba(self, X):
        rate = (X["prior_late_rate"] + X["prior_missed_rate"]).clip(upper=1.0)
        p = rate.fillna(self.base_rate_).to_numpy()
        return np.column_stack([1 - p, p])


def candidates(quick=False, seed=42):
    def logreg(C):
        return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                             LogisticRegression(C=C, max_iter=2000))

    def forest(leaf):
        return make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                             RandomForestClassifier(n_estimators=40 if quick else 200, min_samples_leaf=leaf,
                                                    max_leaf_nodes=500, n_jobs=-1, random_state=seed))

    def boost(lr, leaves):
        return HistGradientBoostingClassifier(learning_rate=lr, max_leaf_nodes=leaves, max_iter=100 if quick else 300,
                                              min_samples_leaf=50, l2_regularization=1.0, random_state=seed)

    grid = {
        "logistic_regression": [("C=0.1", lambda: logreg(0.1)), ("C=1", lambda: logreg(1.0))],
        "random_forest": [("leaf=20", lambda: forest(20)), ("leaf=50", lambda: forest(50))],
        "gradient_boosting": [("lr=0.05,leaves=15", lambda: boost(0.05, 15)),
                              ("lr=0.1,leaves=31", lambda: boost(0.1, 31))],
    }
    if quick:
        grid = {k: v[:1] for k, v in grid.items()}
    return grid


def split_data(df):
    parts = {}
    for name, presentations in SPLIT.items():
        part = df[df["code_presentation"].isin(presentations)]
        if part.empty:
            raise ValueError(f"split '{name}' is empty: presentations {presentations} not found")
        parts[name] = part
    return parts


def run(features_path_or_df, out_dir, quick=False, seed=42, verbose=True):
    df = features_path_or_df if isinstance(features_path_or_df, pd.DataFrame) else pd.read_csv(features_path_or_df)
    parts = split_data(df)
    X = {k: v[FEATURES] for k, v in parts.items()}
    y = {k: v[TARGET].to_numpy() for k, v in parts.items()}
    if verbose:
        for k in parts:
            print(f"{k}: {len(parts[k])} rows, late-or-missed share {y[k].mean():.3f}")

    def proba(model, split):
        return model.predict_proba(X[split])[:, 1]

    # Baseline
    baseline = BaselineRate().fit(X["train"], y["train"])
    results = {"baseline": {"config": "past late-or-missed rate"}}
    fitted = {"baseline": baseline}

    # Candidates: pick the best configuration of each family on validation PR-AUC.
    tuning = []
    for family, configs in candidates(quick, seed).items():
        best = None
        for label, factory in configs:
            model = factory().fit(X["train"], y["train"])
            val = summarize(y["validation"], proba(model, "validation"), 0.5)["pr_auc"]
            tuning.append({"family": family, "config": label, "validation_pr_auc": val})
            if verbose:
                print(f"  {family} {label}: validation PR-AUC {val:.4f}")
            if best is None or val > best[0]:
                best = (val, label, model)
        fitted[family] = best[2]
        results[family] = {"config": best[1]}

    chosen = max((f for f in fitted if f != "baseline"),
                 key=lambda f: summarize(y["validation"], proba(fitted[f], "validation"), 0.5)["pr_auc"])

    predictions = parts["test"][["id_student", "code_module", "code_presentation", "id_assessment"]].copy()
    predictions[TARGET] = y["test"]
    for name, model in fitted.items():
        p_val, p_test = proba(model, "validation"), proba(model, "test")
        thr = best_f1_threshold(y["validation"], p_val)  # threshold from validation only
        results[name]["validation"] = summarize(y["validation"], p_val, thr)
        results[name]["test"] = summarize(y["test"], p_test, thr)
        predictions[f"p_{name}"] = p_test

    thr = results[chosen]["validation"]["threshold"]
    meta = {
        "model_version": "v1",
        "model_name": chosen,
        "config": results[chosen]["config"],
        "features": FEATURES,
        "high_threshold": thr,
        "medium_threshold": thr / 2,
        "trained_on": SPLIT["train"],
        "validation": SPLIT["validation"],
        "test": SPLIT["test"],
        "train_rows": int(len(parts["train"])),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__},
    }
    os.makedirs(out_dir, exist_ok=True)
    joblib.dump(fitted[chosen], os.path.join(out_dir, "model.joblib"), compress=3)
    with open(os.path.join(out_dir, "model_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(out_dir, "reference.json"), "w") as f:
        json.dump(reference_values(parts["train"]), f, indent=2)
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump({"chosen": chosen, "results": results, "tuning": tuning}, f, indent=2)
    predictions.to_csv(os.path.join(out_dir, "predictions_test.csv.gz"), index=False)
    if verbose:
        print("chosen on validation:", chosen)
    return {"fitted": fitted, "chosen": chosen, "results": results, "tuning": tuning, "meta": meta,
            "X": X, "y": y, "predictions": predictions}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", required=True)
    ap.add_argument("--out", default="models")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    run(args.features, args.out, quick=args.quick)


if __name__ == "__main__":
    main()

"""Which features carry the result? Retrain the chosen model type with feature groups removed.

    python -m src.ablation --features data/features.csv.gz --out models

Writes models/ablation.json and prints a table (test presentation, threshold chosen on validation).
"""
import argparse
import json
import os

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline

from .evaluate import best_f1_threshold, summarize
from .features import FEATURES, SPLIT, TARGET

CONTEXT = ["assessment_weight", "days_since_course_start"]      # describe the assessment, not the student
STUDENT = [f for f in FEATURES if f not in CONTEXT]
SETS = {
    "all 8 features": FEATURES,
    "without assessment context (weight, days since start)": STUDENT,
    "assessment context only": CONTEXT,
    "history only (no activity, no context)": [f for f in STUDENT if f != "active_days_last_14"],
    "activity only": ["active_days_last_14"],
}


def _forest(quick):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                         RandomForestClassifier(n_estimators=40 if quick else 200, min_samples_leaf=50,
                                                max_leaf_nodes=500, n_jobs=-1, random_state=42))


def run(df, quick=False):
    part = {k: df[df["code_presentation"].isin(v)] for k, v in SPLIT.items()}
    rows = []
    for name, cols in SETS.items():
        m = _forest(quick).fit(part["train"][cols], part["train"][TARGET])
        pv = m.predict_proba(part["validation"][cols])[:, 1]
        pt = m.predict_proba(part["test"][cols])[:, 1]
        thr = best_f1_threshold(part["validation"][TARGET], pv)
        s = summarize(part["test"][TARGET], pt, thr)
        rows.append({"features": name, "n_features": len(cols), "pr_auc": s["pr_auc"], "roc_auc": s["roc_auc"],
                     "brier": s["brier"], "f1": s["f1"], "prevalence": s["prevalence"]})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", required=True)
    ap.add_argument("--out", default="models")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    table = run(pd.read_csv(a.features), a.quick)
    os.makedirs(a.out, exist_ok=True)
    table.to_json(os.path.join(a.out, "ablation.json"), orient="records", indent=2)
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()

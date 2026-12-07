"""Loads the trained model and turns feature values into a risk, a level and reasons.

No web framework in this file, so it can be tested on its own.
"""
import json
import math
import os

import joblib
import pandas as pd

from src.features import FEATURES

MIN_EFFECT = 0.03   # a feature is named as a reason only if it raises the risk by at least 3 percentage points
MAX_REASONS = 3


def _reason(feature, x):
    """Sentence for a feature that raises the risk. None = not worth showing to a student."""
    if feature == "prior_missed_rate":
        return f"You did not hand in {x:.0%} of your earlier assignments"
    if feature == "prior_late_rate":
        return f"{x:.0%} of your earlier assignments were handed in late"
    if feature == "prior_mean_days_early":
        if x >= 0:
            return f"You usually hand in only {x:.1f} days before the deadline"
        return f"You usually hand in {abs(x):.1f} days after the deadline"
    if feature == "prior_mean_score":
        return f"Your average score on earlier work is {x:.0f}"
    if feature == "active_days_last_14":
        if x == 0:
            return "No study activity in the last 14 days"
        return f"Only {int(x)} active study day{'s' if x != 1 else ''} in the last 14 days"
    if feature == "assessment_weight":
        return f"This assignment has a high weight ({x:g}%)"
    return None   # prior_assessments and days_since_course_start: used by the model, too technical to show


class Predictor:
    def __init__(self, model, meta, reference):
        self.model = model
        self.meta = meta
        self.reference = reference
        self.version = meta["model_version"]
        self.high = float(meta["high_threshold"])
        self.medium = float(meta["medium_threshold"])
        if list(meta["features"]) != FEATURES:
            raise ValueError("model features do not match the service's feature list")

    @classmethod
    def load(cls, model_dir):
        model = joblib.load(os.path.join(model_dir, "model.joblib"))
        with open(os.path.join(model_dir, "model_meta.json")) as f:
            meta = json.load(f)
        ref_path = os.path.join(model_dir, "reference.json")
        reference = None
        if os.path.exists(ref_path):
            with open(ref_path) as f:
                reference = json.load(f)
        return cls(model, meta, reference)

    def level(self, risk):
        if risk >= self.high:
            return "high"
        if risk >= self.medium:
            return "medium"
        return "low"

    def predict(self, values):
        """values: dict with all eight features (None = missing). Returns risk, level, reasons, model_version."""
        row = {k: (float("nan") if values.get(k) is None else float(values[k])) for k in FEATURES}
        # Row 0 is the student as given; rows 1..8 replace one feature with the typical-student value.
        rows = [row]
        if self.reference:
            for k in FEATURES:
                changed = dict(row)
                changed[k] = self.reference[k]
                rows.append(changed)
        probs = self.model.predict_proba(pd.DataFrame(rows, columns=FEATURES))[:, 1]
        risk = float(probs[0])
        reasons = []
        if self.reference:
            effects = sorted(((risk - float(probs[i + 1]), k) for i, k in enumerate(FEATURES)), reverse=True)
            for effect, k in effects:
                x = row[k]
                if effect < MIN_EFFECT or math.isnan(x):
                    continue
                text = _reason(k, x)
                if text:
                    reasons.append(text)
                if len(reasons) == MAX_REASONS:
                    break
        level = self.level(risk)
        if not reasons:
            reasons = ["No clear risk factors found"] if level == "low" else ["Mixed signals, no single clear cause"]
        return {"risk": round(risk, 4), "level": level, "reasons": reasons, "model_version": self.version}

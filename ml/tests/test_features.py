import json
import math
import pathlib

import pytest

from src.features import FEATURES, compute_features

NAN = float("nan")


def test_no_history():
    f = compute_features([], [], T=23, weight=20)
    assert f["prior_assessments"] == 0
    assert math.isnan(f["prior_late_rate"]) and math.isnan(f["prior_mean_score"])
    assert f["active_days_last_14"] == 0
    assert f["days_since_course_start"] == 23


def test_hand_computed_example():
    prior = [(10, 8, 80.0), (20, 25, 60.0), (30, None, None)]   # on time, late, never submitted
    f = compute_features(prior, [1, 5, 40, 45, 52, 60, 70], T=53, weight=15)
    assert f["prior_assessments"] == 3
    assert f["prior_late_rate"] == pytest.approx(1 / 3)
    assert f["prior_missed_rate"] == pytest.approx(1 / 3)
    assert f["prior_mean_days_early"] == pytest.approx((2 + -5) / 2)
    assert f["prior_mean_score"] == pytest.approx(70.0)
    assert f["active_days_last_14"] == 3          # days 40, 45, 52 are in (39, 53]
    assert f["assessment_weight"] == 15.0


def test_submission_after_T_counts_as_missed():
    # Deadline 10 is before T=20, but the student only submitted on day 25 (after T): unknown at T.
    f = compute_features([(10, 25, 90.0)], [], T=20, weight=10)
    assert f["prior_missed_rate"] == 1.0 and f["prior_late_rate"] == 0.0


def test_future_perturbation_does_not_change_features():
    """Leakage guard: nothing after T may influence the features."""
    prior = [(10, 9, 70.0), (20, 22, 50.0)]
    act = [3, 8, 15, 28, 33]
    T = 35
    base = compute_features(prior + [(50, 49, 90.0)], act, T, 10)           # assessment due after T
    changed = compute_features(prior + [(50, None, None), (80, 79, 10.0)], act + [36, 40, 100], T, 10)
    assert base == changed


def test_golden_examples_match_file():
    path = pathlib.Path(__file__).resolve().parents[2] / "docs" / "feature-examples.json"
    if not path.exists():
        pytest.skip("docs/feature-examples.json not present")
    for case in json.loads(path.read_text())["examples"]:
        got = compute_features([tuple(p) for p in case["prior"]], case["activity_days"], case["T"],
                               case["weight"], case.get("course_start", 0))
        for name in FEATURES:
            want = case["expected"][name]
            if want is None:
                assert math.isnan(got[name]), (case["name"], name)
            else:
                assert got[name] == pytest.approx(want, abs=1e-5), (case["name"], name)

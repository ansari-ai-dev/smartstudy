import json

import pytest

from src.build_features import build_dataset
from src.train import run
from service.predictor import Predictor
from .synthetic import make_oulad

GOOD = dict(prior_assessments=4, prior_late_rate=0.0, prior_missed_rate=0.0, prior_mean_days_early=5.0,
            prior_mean_score=85.0, active_days_last_14=12, assessment_weight=20, days_since_course_start=90)
BAD = dict(prior_assessments=4, prior_late_rate=0.5, prior_missed_rate=0.5, prior_mean_days_early=-3.0,
           prior_mean_score=40.0, active_days_last_14=0, assessment_weight=20, days_since_course_start=90)
NEW = dict(prior_assessments=0, prior_late_rate=None, prior_missed_rate=None, prior_mean_days_early=None,
           prior_mean_score=None, active_days_last_14=2, assessment_weight=10, days_since_course_start=30)


@pytest.fixture(scope="module")
def model_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("model")
    run(build_dataset(make_oulad(300), verbose=False), d, quick=True, verbose=False)
    return d


@pytest.fixture(scope="module")
def predictor(model_dir):
    return Predictor.load(model_dir)


def test_reference_file_written(model_dir):
    ref = json.loads((model_dir / "reference.json").read_text())
    assert set(ref) == set(GOOD)


def test_output_shape(predictor):
    out = predictor.predict(BAD)
    assert set(out) == {"risk", "level", "reasons", "model_version"}
    assert 0 <= out["risk"] <= 1 and out["level"] in {"low", "medium", "high"}
    assert 1 <= len(out["reasons"]) <= 3 and all(isinstance(r, str) for r in out["reasons"])


def test_risky_student_scores_higher(predictor):
    assert predictor.predict(BAD)["risk"] > predictor.predict(GOOD)["risk"]


def test_level_follows_thresholds(predictor):
    assert predictor.level(predictor.high) == "high"
    assert predictor.level(predictor.medium) == "medium"
    assert predictor.level(predictor.medium - 0.01) == "low"


def test_student_without_history_works(predictor):
    out = predictor.predict(NEW)
    assert 0 <= out["risk"] <= 1 and out["reasons"]


def test_reasons_never_mention_technical_features(predictor):
    text = " ".join(predictor.predict(BAD)["reasons"]).lower()
    assert "days_since" not in text and "prior_" not in text


# ---- the web layer (runs where fastapi is installed: laptop, CI, Docker) ----
def test_endpoints(model_dir, tmp_path):
    pytest.importorskip("fastapi")
    from fastapi import HTTPException
    from pydantic import ValidationError
    from service import main

    main.load_model(str(model_dir))
    health = main.health()
    assert health["model_loaded"] is True and health["model_version"] == "v1"
    out = main.predict(main.PredictRequest(**BAD))
    assert out["level"] in {"low", "medium", "high"}

    with pytest.raises(ValidationError):
        main.PredictRequest(**{**BAD, "active_days_last_14": 20})
    with pytest.raises(ValidationError):
        main.PredictRequest(**{**BAD, "prior_late_rate": 1.5})
    main.PredictRequest(**NEW)  # nulls are allowed for history features

    main.load_model(str(tmp_path))          # empty folder: no model
    assert main.health()["model_loaded"] is False
    with pytest.raises(HTTPException) as err:
        main.predict(main.PredictRequest(**BAD))
    assert err.value.status_code == 503

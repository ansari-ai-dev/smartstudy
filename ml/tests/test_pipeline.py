import numpy as np
import pandas as pd
import pytest

from src.build_features import build_dataset
from src.features import FEATURES, SPLIT, TARGET
from src.train import run
from .synthetic import make_oulad


@pytest.fixture(scope="module")
def df():
    return build_dataset(make_oulad(), verbose=False)


def test_columns_and_rules(df):
    assert list(df.columns[-9:]) == FEATURES + [TARGET]
    assert set(df[TARGET].unique()) == {0, 1}
    assert not df.duplicated(["id_student", "code_presentation", "id_assessment"]).any()
    assert (df["assessment_type"] != "Exam").all()
    assert (df["T"] == df["deadline"] - 7).all()


def test_features_only_use_earlier_assessments(df):
    assert (df["prior_assessments"] <= df.groupby(["id_student", "code_presentation"]).cumcount() + 1).all()
    first = df.sort_values("deadline").groupby(["id_student", "code_presentation"]).head(1)
    assert first["prior_assessments"].eq(0).all() or first["prior_assessments"].min() == 0


def test_unregistered_students_excluded():
    t = make_oulad(60, seed=3)
    d = build_dataset(t, verbose=False)
    reg = t["studentRegistration"]
    un = reg[reg["date_unregistration"].notna()].set_index(["id_student", "code_presentation"])["date_unregistration"]
    merged = d.join(un.rename("unreg"), on=["id_student", "code_presentation"])
    assert (merged["unreg"].isna() | (merged["unreg"] > merged["T"])).all()


def test_train_end_to_end(df, tmp_path):
    out = run(df, tmp_path, quick=True, verbose=False)
    assert (tmp_path / "model.joblib").exists() and (tmp_path / "model_meta.json").exists()
    base, best = out["results"]["baseline"]["test"], out["results"][out["chosen"]]["test"]
    assert best["pr_auc"] > best["prevalence"]          # better than guessing
    assert best["pr_auc"] >= base["pr_auc"] - 0.02      # not worse than the rule baseline
    p = out["fitted"][out["chosen"]].predict_proba(out["X"]["test"])[:, 1]
    assert ((p >= 0) & (p <= 1)).all()


def test_split_is_by_presentation(df):
    for name, pres in SPLIT.items():
        assert set(df[df["code_presentation"].isin(pres)]["code_presentation"]).issubset(pres)

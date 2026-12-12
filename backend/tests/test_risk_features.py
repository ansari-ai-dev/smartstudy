"""Golden test: compute_features must reproduce docs/feature-examples.json (written by Ansari)."""
import json
from pathlib import Path

import pytest

from app.risk_features import compute_features

EXAMPLES_FILE = Path(__file__).resolve().parents[2] / "docs" / "feature-examples.json"


def _load():
    if not EXAMPLES_FILE.exists():
        return []
    return json.loads(EXAMPLES_FILE.read_text(encoding="utf-8"))["examples"]


@pytest.mark.skipif(not EXAMPLES_FILE.exists(), reason="docs/feature-examples.json not found")
@pytest.mark.parametrize("example", _load(), ids=lambda e: e["name"])
def test_matches_golden_example(example):
    got = compute_features(
        example["prior"], example["activity_days"], example["T"], example["weight"], example["course_start"]
    )
    assert set(got) == set(example["expected"])
    for name, want in example["expected"].items():
        if want is None:
            assert got[name] is None, name
        else:
            assert got[name] == pytest.approx(want, abs=1e-6), name

from src.ablation import run
from src.build_features import build_dataset
from .synthetic import make_oulad


def test_ablation_runs():
    table = run(build_dataset(make_oulad(150), verbose=False), quick=True)
    assert len(table) == 5 and table["pr_auc"].between(0, 1).all()

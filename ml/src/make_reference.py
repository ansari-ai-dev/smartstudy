"""Write models/reference.json (training medians) without retraining.

    python -m src.make_reference --features data/features.csv.gz --out models
"""
import argparse
import json
import os

import pandas as pd

from .features import SPLIT
from .train import reference_values


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", required=True)
    ap.add_argument("--out", default="models")
    a = ap.parse_args()
    df = pd.read_csv(a.features)
    ref = reference_values(df[df["code_presentation"].isin(SPLIT["train"])])
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "reference.json"), "w") as f:
        json.dump(ref, f, indent=2)
    print(json.dumps(ref, indent=2))


if __name__ == "__main__":
    main()

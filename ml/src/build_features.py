"""Build the training table from the raw OULAD CSV files.

One row = one (student, assessment) pair, with features known 7 days before the deadline.

    python -m src.build_features --oulad /path/to/oulad --out features.csv.gz
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

from .features import FEATURES, PREDICT_DAYS_BEFORE, TARGET, compute_features

M, P, S = "code_module", "code_presentation", "id_student"
NA = ["?", ""]


def _find(folder, name):
    hits = glob.glob(os.path.join(folder, "**", name), recursive=True)
    if not hits:
        raise FileNotFoundError(f"{name} not found under {folder}")
    return hits[0]


def load_oulad(folder):
    """Read the four tables we need. studentVle is large, so only four columns are loaded."""
    t = {
        "assessments": pd.read_csv(_find(folder, "assessments.csv"), na_values=NA),
        "studentAssessment": pd.read_csv(_find(folder, "studentAssessment.csv"), na_values=NA),
        "studentRegistration": pd.read_csv(_find(folder, "studentRegistration.csv"), na_values=NA),
        "studentVle": pd.read_csv(
            _find(folder, "studentVle.csv"),
            usecols=[M, P, S, "date"],
            dtype={M: "category", P: "category", S: "int32", "date": "int16"},
        ),
    }
    return t


def build_dataset(t, predict_days_before=PREDICT_DAYS_BEFORE, verbose=True):
    # Assessments: no exams, and only those with a known deadline.
    a = t["assessments"]
    a = a[(a["assessment_type"] != "Exam") & a["date"].notna()]
    a = a[[M, P, "id_assessment", "assessment_type", "date", "weight"]].rename(columns={"date": "deadline"})

    reg = t["studentRegistration"][[M, P, S, "date_registration", "date_unregistration"]]
    n_reg = len(reg)
    reg = reg.dropna(subset=["date_registration"])
    sa = t["studentAssessment"][[S, "id_assessment", "date_submitted", "is_banked", "score"]]
    sa = sa.drop_duplicates([S, "id_assessment"])

    pairs = reg.merge(a, on=[M, P], how="inner").merge(sa, on=[S, "id_assessment"], how="left")
    n_pairs = len(pairs)
    pairs["is_banked"] = pairs["is_banked"].fillna(0)
    pairs = pairs[pairs["is_banked"] != 1].copy()  # banked = result carried over from an earlier attempt
    n_banked = n_pairs - len(pairs)

    pairs["T"] = pairs["deadline"] - predict_days_before
    pairs[TARGET] = (pairs["date_submitted"].isna() | (pairs["date_submitted"] > pairs["deadline"])).astype(int)
    # Only what is known at T: registered by T, and not yet unregistered at T.
    pairs["eligible"] = (pairs["date_registration"] <= pairs["T"]) & (
        pairs["date_unregistration"].isna() | (pairs["date_unregistration"] > pairs["T"])
    )

    vle = t["studentVle"].drop_duplicates().sort_values([M, P, S, "date"])
    activity = {k: v.to_numpy() for k, v in vle.groupby([M, P, S], observed=True, sort=False)["date"]}
    empty = np.array([], dtype=int)

    out = []
    pairs = pairs.sort_values([M, P, S, "deadline"])
    for key, g in pairs.groupby([M, P, S], sort=False):
        history = list(zip(g["deadline"].tolist(), g["date_submitted"].tolist(), g["score"].tolist()))
        days = activity.get(key, empty)
        elig, T = g["eligible"].tolist(), g["T"].tolist()
        weight, ids = g["weight"].tolist(), g["id_assessment"].tolist()
        types, deadline, label = g["assessment_type"].tolist(), g["deadline"].tolist(), g[TARGET].tolist()
        for i in range(len(g)):
            if not elig[i]:
                continue
            row = compute_features(history, days, T[i], weight[i])
            row.update({M: key[0], P: key[1], S: key[2], "id_assessment": ids[i],
                        "assessment_type": types[i], "deadline": deadline[i], "T": T[i], TARGET: label[i]})
            out.append(row)

    df = pd.DataFrame(out)
    front = [S, M, P, "id_assessment", "assessment_type", "deadline", "T"]
    df = df[front + FEATURES + [TARGET]]
    if verbose:
        print(f"registrations: {n_reg}, without registration date (dropped): {n_reg - len(reg)}")
        print(f"student-assessment pairs: {n_pairs}, banked (dropped): {n_banked}")
        print(f"rows kept (registered and not unregistered at T): {len(df)}")
        print(f"late-or-missed share: {df[TARGET].mean():.3f}")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oulad", required=True, help="folder with the OULAD csv files")
    ap.add_argument("--out", required=True, help="output file, e.g. features.csv.gz")
    args = ap.parse_args()
    df = build_dataset(load_oulad(args.oulad))
    df.to_csv(args.out, index=False)
    print("saved", args.out, df.shape)


if __name__ == "__main__":
    main()

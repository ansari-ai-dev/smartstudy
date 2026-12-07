"""One definition of the model inputs, shared by training, the notebooks and the ML service.

The backend (Askary) must reproduce compute_features() exactly for the app.
docs/feature-examples.json holds worked examples that both sides test against.
"""
from bisect import bisect_right

FEATURES = [
    "prior_assessments",
    "prior_late_rate",
    "prior_missed_rate",
    "prior_mean_days_early",
    "prior_mean_score",
    "active_days_last_14",
    "assessment_weight",
    "days_since_course_start",
]
TARGET = "late_or_missed"
PREDICT_DAYS_BEFORE = 7   # training: prediction time T = deadline - 7 days
ACTIVITY_WINDOW_DAYS = 14

# Split by time (course presentations): earlier for training, later for validation and test.
SPLIT = {
    "train": ["2013B", "2013J"],
    "validation": ["2014B"],
    "test": ["2014J"],
}


def _missing(x):
    return x is None or x != x  # None or NaN


def compute_features(prior, activity_days, T, weight, course_start=0.0):
    """Features for one (student, assessment) pair at prediction time T.

    prior          : the student's earlier assessments, as (deadline, submitted, score) tuples.
                     submitted / score may be None or NaN. Entries with deadline >= T are ignored.
    activity_days  : SORTED sequence of DISTINCT days with study activity (any days, only <= T are used).
    T              : prediction time, in days.
    weight         : weight of the target assessment.
    course_start   : day on which the course started (OULAD: 0).

    A prior assessment counts as submitted only if it was submitted on or before T.
    Late = submitted after its deadline. Missed = not submitted by T.
    Days early = deadline - submission day (negative when late).
    """
    nan = float("nan")
    history = [(d, s, sc) for d, s, sc in prior if d < T]
    n = len(history)
    late = missed = 0
    days_early, scores = [], []
    for deadline, submitted, score in history:
        if _missing(submitted) or submitted > T:
            missed += 1
            continue
        days_early.append(deadline - submitted)
        if submitted > deadline:
            late += 1
        if not _missing(score):
            scores.append(score)
    active = bisect_right(activity_days, T) - bisect_right(activity_days, T - ACTIVITY_WINDOW_DAYS)
    return {
        "prior_assessments": n,
        "prior_late_rate": late / n if n else nan,
        "prior_missed_rate": missed / n if n else nan,
        "prior_mean_days_early": sum(days_early) / len(days_early) if days_early else nan,
        "prior_mean_score": sum(scores) / len(scores) if scores else nan,
        "active_days_last_14": active,
        "assessment_weight": float(weight),
        "days_since_course_start": T - course_start,
    }

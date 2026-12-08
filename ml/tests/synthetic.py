"""Tiny OULAD-shaped dataset for tests (same columns as the real CSV files)."""
import numpy as np
import pandas as pd

PRESENTATIONS = ["2013B", "2013J", "2014B", "2014J"]


def make_oulad(n_students=300, seed=0):
    rng = np.random.default_rng(seed)
    assess, reg, sa, vle = [], [], [], []
    aid = 0
    for pres in PRESENTATIONS:
        ids = []
        for k, deadline in enumerate([30, 60, 90, 120, 150]):
            aid += 1
            ids.append((aid, deadline))
            assess.append(("AAA", pres, aid, "TMA", deadline, 10.0 + 5 * k))
        aid += 1
        assess.append(("AAA", pres, aid, "Exam", np.nan, 100.0))      # must be excluded
        aid += 1
        assess.append(("AAA", pres, aid, "TMA", np.nan, 5.0))          # no deadline: excluded
        for s in range(n_students):
            sid = hash((pres, s)) % 10**7 + s
            reg_day = int(rng.integers(-60, 10))
            unreg = np.nan if rng.random() > 0.15 else float(rng.integers(20, 140))
            reg.append(("AAA", pres, sid, reg_day, unreg))
            diligence = rng.beta(4, 2)                                  # hidden trait
            days = np.sort(rng.choice(np.arange(0, 160), size=int(20 + 90 * diligence), replace=False))
            vle += [("AAA", pres, sid, int(d)) for d in days]
            for a_id, deadline in ids:
                if rng.random() > 0.15 + 0.75 * diligence:
                    continue                                            # never submitted
                late = rng.random() > 0.3 + 0.65 * diligence
                day = deadline + (int(rng.integers(1, 10)) if late else -int(rng.integers(0, 8)))
                sa.append((a_id, sid, day, 0, float(rng.integers(30, 100))))
    return {
        "assessments": pd.DataFrame(assess, columns=["code_module", "code_presentation", "id_assessment",
                                                      "assessment_type", "date", "weight"]),
        "studentAssessment": pd.DataFrame(sa, columns=["id_assessment", "id_student", "date_submitted",
                                                        "is_banked", "score"]),
        "studentRegistration": pd.DataFrame(reg, columns=["code_module", "code_presentation", "id_student",
                                                           "date_registration", "date_unregistration"]),
        "studentVle": pd.DataFrame(vle, columns=["code_module", "code_presentation", "id_student", "date"]),
    }

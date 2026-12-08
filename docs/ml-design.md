# ML design (owner: Ansari)

## Question
At prediction time T, will this student submit this assignment late or not at all?
- Training: T = deadline minus 7 days.
- App: T = the moment of the request. Requests much closer to the deadline differ from training; state this as a limitation.

## Label (OULAD)
1 if the submission date is after the deadline, or there is no submission. 0 otherwise.
Exclude: exams, assessments without a deadline, banked results (`is_banked = 1`), and students not registered at T. A student who had already unregistered before T (7 days before the deadline) is not predicted: at that time the app would not show the assignment either. A student who unregisters after T stays in, and counts as not submitted.

## Features (only what was known at T)
"Prior" means this student's assessments with a deadline before T.
OULAD: same module presentation. App: all of the user's courses.

| Feature | Definition | App source |
|---|---|---|
| prior_assessments | number of prior assessments | assignments |
| prior_late_rate | share of prior ones submitted after the deadline, by T | assignments |
| prior_missed_rate | share of prior ones not submitted by T | assignments |
| prior_mean_days_early | mean of deadline minus submission date in days (negative = late), submitted by T | assignments |
| prior_mean_score | mean score of prior ones submitted by T | assignments.score |
| active_days_last_14 | distinct days with activity in the 14 days before T | study_sessions (OULAD: studentVle) |
| assessment_weight | weight of the target assessment | assignments.weight |
| days_since_course_start | days from course start to T | courses.start_date (if empty: courses.created_at) |

No history: rates, days early and score are `null`; prior_assessments is 0.

## Evaluation
- Split by presentation (time): train 2013B + 2013J, validation 2014B, test 2014J (looked at once, at the end).
- Baseline: past late-or-missed rate (training base rate if there is no history).
- Models: logistic regression, random forest, histogram gradient boosting. Two settings each, chosen on validation PR-AUC; missing values are imputed (median) and missingness flags are added.
- Main metric PR-AUC (compare with prevalence); also ROC-AUC, precision, recall, F1, Brier score, calibration plot, permutation importance, per-module check.
- Risk levels: `high` if probability >= t, `medium` if >= t/2, else `low`, where t is the F1-best threshold on the validation presentation (saved in `model_meta.json`). The t/2 rule is a design choice, not a result.

## Code
| File | Role |
|---|---|
| `ml/src/features.py` | feature list, split, and `compute_features()` (the one definition, also reproduced in the backend) |
| `ml/src/build_features.py` | OULAD csv files -> `features.csv.gz` |
| `ml/src/train.py`, `evaluate.py` | training, comparison, metrics, saving `model.joblib`, `model_meta.json`, `metrics.json` |
| `docs/feature-examples.json` | worked examples; backend and ML tests both check against them |

## Limitations
- OULAD is UK distance learning from 2013 and 2014, not our users.
- A logged study session is only a rough match for platform activity.
- OULAD does not say when scores were released.
- Study activity in OULAD is clicks on the learning platform; in the app it is logged study days.
- Students who withdraw count as "missed", so the model partly learns withdrawal risk.
- No demographic features are used.

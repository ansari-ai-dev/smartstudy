# ML design (owner: Ansari)

## Question
At prediction time T, will this student submit this assignment late or not at all?
- Training: T = deadline minus 7 days.
- App: T = the moment of the request. Requests much closer to the deadline differ from training; state this as a limitation.

## Label (OULAD)
1 if the submission date is after the deadline, or there is no submission. 0 otherwise.
Exclude: exams, assessments without a deadline, banked results (`is_banked = 1`), and assessments due after the student unregistered.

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
| days_since_course_start | days from course start to T | courses.start_date |

No history: rates, days early and score are `null`; prior_assessments is 0.

## Evaluation
- Split by time: earlier presentations for training, a later one for validation, the latest once for testing.
- Baseline: predict from the past late-or-missed rate.
- Models: logistic regression, random forest, gradient boosting.
- Main metric PR-AUC; also ROC-AUC, recall, precision, F1, Brier score, calibration plot.

## Limitations
- OULAD is UK distance learning from 2013 and 2014, not our users.
- A logged study session is only a rough match for platform activity.
- OULAD does not say when scores were released.
- No demographic features are used.

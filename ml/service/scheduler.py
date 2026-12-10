"""Study-plan generator. Rule-based (no learning): turns pending assignments into daily study blocks.

Pure functions, no web framework. Rules (also written in docs/scheduler.md):
1. Work needed = student's estimate (or a default from the weight) plus a buffer that grows with the predicted risk (up to +50%).
2. Plan to finish one day before the deadline (on the deadline day itself if it is today or overdue).
3. Earliest deadline first: an assignment due sooner claims daily study time before one due later.
4. Low and medium risk work is spread evenly over the days; high risk work is front-loaded (more time early).
5. A day never exceeds the daily study limit. Work that does not fit is reported as a shortfall, never hidden.
"""
from datetime import date, timedelta
from math import ceil

STEP = 15                 # minutes; all blocks are multiples of this
HIGH_RISK = 0.45          # front-load from here on (same idea as the model's "high" level)
DEFAULT_RISK = 0.2        # used when no prediction is available
MAX_BUFFER = 0.5          # +50% time at risk 1.0


def default_hours(weight):
    """Hours assumed when the student gave no estimate: 2 h plus 0.1 h per percent of the grade, between 2 and 8 h."""
    return min(8.0, max(2.0, 2.0 + 0.1 * float(weight)))


def needed_minutes(estimated_hours, weight, risk):
    hours = estimated_hours if estimated_hours else default_hours(weight)
    r = DEFAULT_RISK if risk is None else min(max(float(risk), 0.0), 1.0)
    minutes = hours * 60 * (1 + MAX_BUFFER * r)
    return int(ceil(minutes / STEP) * STEP)


def _split(units, weights):
    """Split `units` whole units over days by weights (largest remainder), so the parts add up exactly."""
    total = sum(weights)
    exact = [units * w / total for w in weights]
    parts = [int(x) for x in exact]
    order = sorted(range(len(parts)), key=lambda i: exact[i] - parts[i], reverse=True)
    for i in order[: units - sum(parts)]:
        parts[i] += 1
    return parts


def generate(items, today, daily_minutes=180):
    """items: dicts with assignment_id, due_date (date), estimated_hours, weight, risk. Returns blocks, summary, warnings."""
    capacity = {}                       # date -> minutes still free
    blocks, summary, warnings = [], [], []

    def free(day):
        return capacity.setdefault(day, daily_minutes)

    def last_day_for(due):
        return max(today, due - timedelta(days=1))

    ordered = sorted(items, key=lambda it: (last_day_for(it["due_date"]), -(it.get("risk") or 0), it["assignment_id"]))
    for it in ordered:
        need = needed_minutes(it.get("estimated_hours"), it.get("weight", 10), it.get("risk"))
        last = last_day_for(it["due_date"])
        days = [today + timedelta(days=i) for i in range((last - today).days + 1)]
        risk = it.get("risk")
        front = risk is not None and risk >= HIGH_RISK
        weights = list(range(len(days), 0, -1)) if front else [1] * len(days)
        target = [u * STEP for u in _split(need // STEP, weights)]

        planned = {}
        for day, want in zip(days, target):                  # first pass: the ideal share of each day
            take = min(want, free(day))
            if take:
                planned[day] = planned.get(day, 0) + take
                capacity[day] -= take
        left = need - sum(planned.values())
        for day in days:                                     # second pass: fill free time, earliest day first
            if left <= 0:
                break
            take = min(left, free(day))
            if take:
                planned[day] = planned.get(day, 0) + take
                capacity[day] -= take
                left -= take

        for day in sorted(planned):
            blocks.append({"assignment_id": it["assignment_id"], "planned_date": day, "minutes": planned[day]})
        summary.append({
            "assignment_id": it["assignment_id"], "needed_minutes": need, "planned_minutes": need - left,
            "shortfall_minutes": left, "first_day": min(planned) if planned else None, "finish_by": last,
        })
        if left > 0:
            warnings.append(f"Assignment {it['assignment_id']}: {left} minutes do not fit before the deadline "
                            f"at {daily_minutes} minutes per day")
    blocks.sort(key=lambda b: (b["planned_date"], b["assignment_id"]))
    return {"blocks": blocks, "assignments": sorted(summary, key=lambda s: s["assignment_id"]), "warnings": warnings}

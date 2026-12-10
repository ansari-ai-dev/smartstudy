from datetime import date, timedelta

import pytest

from service import scheduler as sch

TODAY = date(2026, 12, 10)


def item(i, days_ahead, hours=4, risk=0.1, weight=10):
    return {"assignment_id": i, "due_date": TODAY + timedelta(days=days_ahead), "estimated_hours": hours,
            "weight": weight, "risk": risk}


def totals(plan):
    per_day, per_item = {}, {}
    for b in plan["blocks"]:
        per_day[b["planned_date"]] = per_day.get(b["planned_date"], 0) + b["minutes"]
        per_item[b["assignment_id"]] = per_item.get(b["assignment_id"], 0) + b["minutes"]
    return per_day, per_item


def test_empty():
    assert sch.generate([], TODAY) == {"blocks": [], "assignments": [], "warnings": []}


def test_needed_minutes_buffer_and_default():
    assert sch.needed_minutes(4, 10, 0.0) == 240
    assert sch.needed_minutes(4, 10, 1.0) == 360                 # +50% at risk 1
    assert sch.needed_minutes(None, 30, 0.0) == 300              # default 2 + 0.1*30 = 5 h
    assert sch.needed_minutes(None, 100, 0.0) == 480             # capped at 8 h


def test_days_never_exceed_limit_and_totals_add_up():
    items = [item(1, 3, 6), item(2, 5, 8, 0.6), item(3, 8, 5, 0.3), item(4, 2, 3, 0.9)]
    plan = sch.generate(items, TODAY, daily_minutes=150)
    per_day, per_item = totals(plan)
    assert all(m <= 150 for m in per_day.values())
    for s in plan["assignments"]:
        assert s["planned_minutes"] + s["shortfall_minutes"] == s["needed_minutes"]
        assert per_item.get(s["assignment_id"], 0) == s["planned_minutes"]


def test_blocks_stay_between_today_and_one_day_before_deadline():
    plan = sch.generate([item(1, 6, 5)], TODAY)
    assert all(TODAY <= b["planned_date"] <= TODAY + timedelta(days=5) for b in plan["blocks"])
    assert all(b["minutes"] % sch.STEP == 0 for b in plan["blocks"])


def test_overload_is_reported_not_hidden():
    plan = sch.generate([item(1, 1, 10, risk=0.0)], TODAY, daily_minutes=180)   # due tomorrow, 10 h needed
    s = plan["assignments"][0]
    assert s["planned_minutes"] == 180 and s["shortfall_minutes"] == 600 - 180
    assert plan["warnings"]


def test_due_today_or_overdue_is_planned_today():
    plan = sch.generate([item(1, 0, 2, 0.0), item(2, -3, 1, 0.0)], TODAY, daily_minutes=240)
    assert {b["planned_date"] for b in plan["blocks"]} == {TODAY}


def test_earliest_deadline_gets_capacity_first():
    # both need the whole of tomorrow-or-earlier; only 1 day x 120 min is available before the first deadline
    plan = sch.generate([item(2, 9, 2, 0.0), item(1, 1, 2, 0.0)], TODAY, daily_minutes=120)
    by_id = {s["assignment_id"]: s for s in plan["assignments"]}
    assert by_id[1]["shortfall_minutes"] == 0 and by_id[1]["first_day"] == TODAY


def test_high_risk_is_front_loaded():
    low = sch.generate([item(1, 8, 6, 0.1)], TODAY, daily_minutes=600)
    high = sch.generate([item(1, 8, 6, 0.9)], TODAY, daily_minutes=600)
    first = lambda plan: [b for b in plan["blocks"] if b["planned_date"] == TODAY][0]["minutes"]
    assert first(high) / sch.needed_minutes(6, 10, 0.9) > first(low) / sch.needed_minutes(6, 10, 0.1)


def test_is_deterministic():
    items = [item(1, 4, 3), item(2, 4, 3), item(3, 7, 5, 0.5)]
    assert sch.generate(items, TODAY) == sch.generate(list(reversed(items)), TODAY)


def test_endpoint_function():
    pytest.importorskip("fastapi")
    from pydantic import ValidationError
    from service import main

    req = main.ScheduleRequest(today=TODAY, items=[{"assignment_id": 1, "due_date": TODAY + timedelta(days=4)}])
    out = main.schedule(req)
    assert out["blocks"] and out["assignments"][0]["assignment_id"] == 1
    with pytest.raises(ValidationError):
        main.ScheduleRequest(today=TODAY, daily_minutes=10, items=[])
    with pytest.raises(ValidationError):
        main.ScheduleRequest(today=TODAY, items=[{"assignment_id": 1, "due_date": TODAY, "risk": 2}])

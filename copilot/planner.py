"""Study planner: turns the ranked list into day-by-day study blocks.

Uses earliest-deadline-first scheduling with per-day capacity. Work is handed out in
half-hour slices to the least-loaded day, so big assignments spread across several
days instead of piling up the night before.
Anything that does not fit before its deadline is reported as a conflict.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from .models import Assignment, StudyBlock

WEEKDAY_CAPACITY = 4.0   # focused study hours available Mon-Fri
WEEKEND_CAPACITY = 5.0   # Sat-Sun
MAX_PER_ITEM_PER_DAY = 2.5
MIN_BLOCK = 0.5


def _capacity(d: date, weekday: float = WEEKDAY_CAPACITY, weekend: float = WEEKEND_CAPACITY) -> float:
    return weekend if d.weekday() >= 5 else weekday


def build_plan(items: list[Assignment], now: datetime, horizon_days: int = 14,
               weekday_hours: float = WEEKDAY_CAPACITY, weekend_hours: float = WEEKEND_CAPACITY) -> dict:
    today = now.date()
    days = [today + timedelta(days=i) for i in range(horizon_days)]
    remaining_cap = {d: _capacity(d, weekday_hours, weekend_hours) for d in days}
    # Today: only count the hours left before ~11pm
    remaining_cap[today] = min(remaining_cap[today], max(0.0, 23 - now.hour - now.minute / 60))

    blocks: list[StudyBlock] = []
    conflicts: list[dict] = []

    # Earliest deadline first; priority breaks ties
    queue = sorted((a for a in items if a.hours_left > 0), key=lambda a: (a.due_at, -a.priority))
    for a in queue:
        need = a.est_hours or 0
        last_day = a.due_at.astimezone(now.tzinfo).date()
        # Work happens on days strictly before the due date, plus the due day if it's due late
        usable = [d for d in days if d < last_day or (d == last_day and a.due_at.hour >= 18)]
        # Balance: hand out half-hour slices to whichever usable day has the most free
        # time left (earliest day wins ties), so load spreads out instead of piling up.
        per_day: dict[date, float] = defaultdict(float)
        while need > 0.01:
            open_days = [d for d in usable
                         if remaining_cap[d] >= MIN_BLOCK and per_day[d] + MIN_BLOCK <= MAX_PER_ITEM_PER_DAY]
            if not open_days:
                break
            d = max(open_days, key=lambda x: (remaining_cap[x], -x.toordinal()))
            remaining_cap[d] -= MIN_BLOCK
            per_day[d] += MIN_BLOCK
            need -= MIN_BLOCK
        for d in sorted(per_day):
            blocks.append(StudyBlock(d.isoformat(), a.id, a.course_code, a.name, per_day[d]))
        if need > 0.01:
            conflicts.append({
                "assignment_id": a.id,
                "assignment_name": a.name,
                "course_code": a.course_code,
                "unscheduled_hours": round(need, 1),
                "due_at": a.due_at.isoformat(),
            })

    load = defaultdict(float)
    for b in blocks:
        load[b.date] += b.hours
    workload = [{"date": d.isoformat(), "weekday": d.strftime("%a"),
                 "planned_hours": round(load[d.isoformat()], 1),
                 "capacity": _capacity(d, weekday_hours, weekend_hours)} for d in days]

    return {
        "blocks": [b.to_dict() for b in blocks],
        "workload": workload,
        "conflicts": conflicts,
        "total_planned_hours": round(sum(b.hours for b in blocks), 1),
    }

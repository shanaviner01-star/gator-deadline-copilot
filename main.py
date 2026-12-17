"""Gator Deadline Copilot CLI.

    python main.py --demo                      # run on the built-in demo semester
    CANVAS_TOKEN=... python main.py            # run on your real UF Canvas
    python main.py --demo --html digest.html --json plan.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from copilot.coach import coach_note
from copilot.demo import demo_assignments
from copilot.digest import render_html
from copilot.planner import build_plan
from copilot.priority import score_assignments


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Prioritize Canvas assignments and plan study time.")
    p.add_argument("--demo", action="store_true", help="use the built-in demo semester")
    p.add_argument("--days", type=int, default=14, help="planning horizon in days (default 14)")
    p.add_argument("--html", help="write the HTML digest to this file")
    p.add_argument("--json", help="write the full result as JSON to this file")
    args = p.parse_args(argv)

    now = datetime.now().astimezone()
    if args.demo:
        items = demo_assignments(now)
    else:
        from copilot.canvas import CanvasClient
        items = CanvasClient().upcoming_assignments()

    ranked = score_assignments(items, now)
    plan = build_plan(ranked, now, args.days)
    note, source = coach_note(ranked, plan)

    print(f"\nGator Deadline Copilot · {now:%a %b %d %I:%M %p}\n")
    print(f"{'Score':>5}  {'Tier':<10} {'Risk':<7} {'Course':<9} Assignment")
    for a in ranked:
        print(f"{a.priority:>5.0f}  {a.tier:<10} {a.risk:<7} {a.course_code:<9} {a.name}")
    print(f"\nCoach ({source}): {note}")
    if plan["conflicts"]:
        print("\nConflicts:")
        for c in plan["conflicts"]:
            print(f"  - {c['assignment_name']}: {c['unscheduled_hours']}h won't fit")

    if args.html:
        with open(args.html, "w", encoding="utf-8") as f:
            f.write(render_html(ranked, plan, note, now))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"generated_at": now.isoformat(), "coach_note": note, "coach_source": source,
                       "assignments": [a.to_dict() for a in ranked], "plan": plan}, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())

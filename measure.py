#!/usr/bin/env python3
"""How late are GitHub's scheduled runs, and how many slots were skipped?
Usage: python3 measure.py   (needs the gh CLI). Slots = minutes 7,22,37,52 of hours 5-6 and 13-21 UTC."""
import json, subprocess
from datetime import datetime, timedelta, timezone

MINS, HOURS = (7, 22, 37, 52), set(range(5, 7)) | set(range(13, 22))


def slot_before(t):   # the latest planned slot at or before t
    t = t.replace(second=0, microsecond=0)
    while not (t.hour in HOURS and t.minute in MINS):
        t -= timedelta(minutes=1)
    return t


def slots(a, b):
    t, out = a, []
    while t <= b:
        if t.hour in HOURS and t.minute in MINS:
            out.append(t)
        t += timedelta(minutes=1)
    return out


runs = json.loads(subprocess.check_output(["gh", "run", "list", "-R", "amitrok06-jpg/pulse-cron", "-e", "schedule",
                                           "-L", "1000", "--json", "createdAt,conclusion"]))
times = sorted(datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")) for r in runs)
if not times:
    raise SystemExit("no scheduled runs yet")
got = {}
for t in times:
    got.setdefault(slot_before(t), (t - slot_before(t)).total_seconds() / 60)   # first run per slot
planned = slots(slot_before(times[0]), slot_before(datetime.now(timezone.utc)))
d = sorted(got.values())
late = lambda m: sum(x > m for x in d)
print(f"{times[0]:%d.%m %H:%M} → now UTC · planned {len(planned)} · ran {len(got)} · skipped {len(planned) - len(set(planned) & set(got))}")
print(f"delay min: median {d[len(d)//2]:.0f} · worst {d[-1]:.0f} · over 10 min: {late(10)} · over 20 min: {late(20)}")
print("failed runs:", sum(r["conclusion"] not in ("success", None, "") for r in runs))

#!/usr/bin/env python3
"""Railway cron service entry point. Runs every 15 minutes (schedule `*/15 5-6,13-21 * * *` UTC) from GitHub Actions (repo pulse-cron) or Railway cron
and decides what to ask the web service for, so the web only wakes up when there's work:
  • 08:00–08:59 Israel time, Sun + Tue–Sat → morning message (Sunday = weekly summary)
  • US market open (Mon–Fri 09:30–16:00 New York) → price/stop alerts
  • otherwise → nothing
Manual run: `python main.py <kind>` forces that kind."""
import os
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


def pick_kind():
    il = datetime.now(ZoneInfo("Asia/Jerusalem"))
    if il.hour == 8 and il.weekday() != 0:   # whole hour: GitHub schedules run late; the web sends once per day. No Monday morning
        return "auto"
    ny = datetime.now(ZoneInfo("America/New_York"))
    if ny.weekday() < 5 and (9, 30) <= (ny.hour, ny.minute) < (16, 5):
        return "alerts"
    return "discord"   # the rest of the scheduled hours: only read the Discord channel


kind = sys.argv[1] if len(sys.argv) > 1 else pick_kind()
if not kind:
    print("nothing to do now")
    sys.exit(0)
url = os.environ["WEB_URL"].rstrip("/") + "/cron/run?kind=" + kind
req = urllib.request.Request(url, data=b"", method="POST", headers={"X-Cron-Secret": os.environ["CRON_SECRET"]})
for attempt in range(3):  # the web service may need a moment to wake up
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            print(kind, r.status, r.read().decode()[:300])
            sys.exit(0)
    except Exception as e:
        print("attempt", attempt + 1, "failed:", e)
sys.exit(1)

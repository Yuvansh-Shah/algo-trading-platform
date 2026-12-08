"""Spare-PC watchdog: alerts when the GitHub engine stops committing, or the analyst did not run.

Run it from Windows Task Scheduler every 2 minutes, Mon-Fri 08:55-16:20 IST:

    schtasks /Create /TN "AlgoWatchdog" /SC MINUTE /MO 2 /ST 08:55 /ET 16:20 /K ^
      /TR "\"C:\\path\\to\\python.exe\" \"C:\\path\\to\\repo\\tools\\watchdog_pc.py\""

(/SC MINUTE runs daily; the script itself skips weekends.) Settings come from environment variables:
  NTFY_TOPIC         same topic the engine uses (free ntfy.sh app, no account)
  WATCH_REPO         git URL, default the public repo (read-only fetch, no token needed)
  WATCH_STALE_MIN    minutes without a bot commit before alerting (default 17)
  WATCH_ANALYST_DIR  local analyst/decisions folder (default: ../analyst/decisions next to this file)
  WATCH_ANALYST_SINCE first date (YYYY-MM-DD) the analyst is expected to run; blank = analyst check off

The heartbeat is the newest commit by `trading-bot` on main, read with a shallow `git fetch`
(git protocol, so the GitHub API's 60-requests-per-hour anonymous limit does not apply).
cron-job.org fires on every weekday including NSE holidays and the engine commits on each run,
so the commit check runs on all weekdays; only the analyst check uses the NSE holiday list.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, time as dtime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
# engine/watch.py loaded on its own (no pandas, no engine package import): holiday calendar + analyst check
_spec = importlib.util.spec_from_file_location("algo_watch", ROOT / "engine" / "watch.py")
watch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(watch)

IST = ZoneInfo("Asia/Kolkata")
FIRST_RUN, LAST_RUN = dtime(9, 0), dtime(15, 56)     # cron-job.org window (09:00-15:55 every 5 min)
REPEAT = timedelta(minutes=60)                        # re-alert while still broken
STATE = Path(os.environ.get("WATCH_STATE", Path.home() / ".algo_watchdog.json"))


def staleness(now: datetime, last_commit: datetime | None) -> float | None:
    """Minutes since the engine should have last committed, or None outside the window / weekends."""
    t = now.astimezone(IST)
    if t.weekday() >= 5 or t.time() < FIRST_RUN:
        return None
    start = t.replace(hour=9, minute=0, second=0, microsecond=0)
    ref = min(t, t.replace(hour=LAST_RUN.hour, minute=LAST_RUN.minute, second=0, microsecond=0))
    last = max(last_commit.astimezone(IST), start) if last_commit else start
    return max((ref - last).total_seconds() / 60, 0.0)


def decide(now: datetime, last_commit: datetime | None, analyst: str | None, state: dict,
           stale_min: float = 17) -> list[tuple[str, str]]:
    """Pure decision step. Returns [(title, message)] to send and updates `state` in place."""
    out = []
    t = now.astimezone(IST)
    if state.get("date") != t.date().isoformat():
        state.pop("engine", None)
        state.pop("analyst", None)
        state["date"] = t.date().isoformat()
    st = staleness(now, last_commit)
    checks = {"engine": None if st is None else ("stale" if st > stale_min else "ok"),
              "analyst": analyst}
    for kind, status in checks.items():
        if status is None:
            continue
        prev = state.get(kind, {})
        if status == "ok":
            if prev.get("status") not in (None, "ok"):
                out.append((f"Recovered: {kind}", f"{kind} healthy again at {t:%H:%M} IST"))
            state[kind] = {"status": "ok"}
            continue
        last_sent = datetime.fromisoformat(prev["sent"]) if prev.get("sent") else None
        if prev.get("status") != status or (last_sent and now - last_sent >= REPEAT):
            if kind == "engine":
                lc = last_commit.astimezone(IST).strftime("%H:%M") if last_commit else "none today"
                out.append(("Engine stopped", f"No bot commit for {st:.0f} min (last {lc} IST). "
                                              "Check cron-job.org job and the GitHub Actions page."))
            else:
                out.append(("Analyst missing", f"No analyst decision file for today by {t:%H:%M} IST "
                                               "on the spare PC. Check the scheduled analyst task."))
            state[kind] = {"status": status, "sent": now.isoformat()}
    return out


def last_bot_commit(repo: str, mirror: Path, state: dict) -> datetime:
    """Committer time of the newest `trading-bot` commit on main. Cheap `git ls-remote` every poll;
    a shallow fetch only when main moved. No token and no GitHub API rate limit involved."""
    head = subprocess.run(["git", "ls-remote", repo, "refs/heads/main"], check=True, timeout=30,
                          capture_output=True, text=True).stdout.split()[:1]
    if not head:
        raise RuntimeError(f"{repo} has no main branch")
    head = head[0]
    if state.get("head") == head and state.get("bot_commit"):
        return datetime.fromisoformat(state["bot_commit"])
    if not (mirror / "HEAD").exists():
        subprocess.run(["git", "init", "-q", "--bare", str(mirror)], check=True)
    git = ["git", f"--git-dir={mirror}"]
    subprocess.run(git + ["fetch", "-q", "--depth=40", repo, "main"], check=True, timeout=120)
    out = subprocess.run(git + ["log", "FETCH_HEAD", "--author=trading-bot", "-1", "--format=%cI"],
                         check=True, capture_output=True, text=True).stdout.strip()
    if not out:
        raise RuntimeError("no trading-bot commit in the last 40 commits")
    state["head"], state["bot_commit"] = head, out
    return datetime.fromisoformat(out)


def send(title: str, msg: str):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    print(f"ALERT {title}: {msg}", flush=True)
    if topic:
        import requests
        requests.post(f"https://ntfy.sh/{topic}", data=msg.encode(), timeout=15,
                      headers={"Title": title, "Priority": "high", "Tags": "warning"})


def main(now: datetime | None = None) -> int:
    now = now or datetime.now(IST)
    repo = os.environ.get("WATCH_REPO", "https://github.com/Yuvansh-Shah/algo-trading-platform.git")
    mirror = Path(os.environ.get("WATCH_MIRROR", Path.home() / ".algo_watchdog_mirror.git"))
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    try:
        lc = last_bot_commit(repo, mirror, state)
        state.pop("fetch_fail", None)
    except Exception as e:   # PC offline or GitHub down: say so after 3 failures in a row, not every time
        n = state.get("fetch_fail", 0) + 1
        state["fetch_fail"] = n
        print("fetch failed:", e)
        if n == 3 and staleness(now, None) is not None:
            send("Watchdog blind", f"Could not read the repo 3 times in a row: {str(e)[:150]}")
        STATE.write_text(json.dumps(state))
        return 1
    since = os.environ.get("WATCH_ANALYST_SINCE") or None
    adir = Path(os.environ.get("WATCH_ANALYST_DIR", ROOT / "analyst" / "decisions"))
    analyst = watch.analyst_status(now, adir, since=since) if since else None
    for title, msg in decide(now, lc, analyst, state, float(os.environ.get("WATCH_STALE_MIN", 17))):
        send(title, msg)
    STATE.write_text(json.dumps(state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

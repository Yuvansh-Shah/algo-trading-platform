"""Live Telegram desk: pick up new calls from followed public channels on every engine run.

new_calls(handle) fetches the channel's public preview once (one HTTP request), returns calls posted since
the last run and remembers the newest message id in state/telegram/cursor.json. Channels to follow and their
verdicts come from state/telegram/leaderboard.json (built by tgdesk.board) plus config.yaml overrides.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import collect, parse as P

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "telegram" / "live"  # private (public repo): cursor + call log
_CACHE: dict = {}


def followed(verdicts=("follow",)) -> list[str]:
    priv = ROOT / "config.private.yaml"  # spare PC: channel lists set privately, no scores file needed
    if priv.exists():
        import yaml
        c = yaml.safe_load(priv.read_text(encoding="utf-8")) or {}
        lists = {"follow": c.get("telegram_follow") or [], "watch": c.get("telegram_watch") or []}
        if any(lists.values()):
            return [ch for v in verdicts for ch in lists.get(v, [])]
    p = ROOT / "data" / "telegram" / "leaderboard.json"  # private scores, present only on private machines
    if not p.exists():
        return []
    return [r["channel"] for r in json.loads(p.read_text(encoding="utf-8"))["channels"] if r["verdict"] in verdicts]


def _cursor() -> dict:
    p = STATE / "cursor.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def new_calls(handle: str, max_age_min: int = 120) -> list[dict]:
    """Calls posted since the last check (and not older than max_age_min). Cached per process."""
    if handle in _CACHE:
        return _CACHE[handle]
    cur = _cursor()
    posts = collect.fetch(handle)
    last = cur.get(handle)
    out = []
    now = datetime.now(timezone.utc)
    for p in sorted(posts, key=lambda x: x["id"]):
        if last is not None and p["id"] <= last:
            continue
        if now - datetime.fromisoformat(p["time"]) > timedelta(minutes=max_age_min):
            continue
        c = P.parse(p["text"])
        if c:
            out.append({"id": p["id"], "time": p["time"], "text": p["text"][:300], "call": c, "channel": handle})
    if posts:
        cur[handle] = max(p["id"] for p in posts)
        STATE.mkdir(parents=True, exist_ok=True)
        (STATE / "cursor.json").write_text(json.dumps(cur, indent=1), encoding="utf-8")
        log = STATE / "calls.jsonl"
        with log.open("a", encoding="utf-8") as fh:
            for c in out:
                fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    _CACHE[handle] = out
    return out

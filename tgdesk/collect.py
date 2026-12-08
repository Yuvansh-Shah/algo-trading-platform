"""Collect Telegram channel posts without logging in, from the public web preview t.me/s/<handle>.

    python -m tgdesk.collect history <handle> [<handle> ...] --since 2026-09-01
    python -m tgdesk.collect new <handle> ...          # only posts newer than what is stored

Stores one JSON line per post in data/telegram/raw/<handle>.jsonl:
  {"id", "time" (UTC ISO), "text", "views", "edited", "has_media"}
Message ids are sequential per channel, so gaps between stored ids reveal deleted posts.
Works only for public channels; private ones are collected from a logged-in Telegram Web session.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "telegram" / "raw"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
POST_RE = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)


def _text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(fragment).strip()


def parse_page(page: str) -> list[dict]:
    posts = []
    for block in POST_RE.findall(page):
        m = re.search(r'data-post="[^"/]+/(\d+)"', block)
        t = re.search(r'<time datetime="([^"]+)"', block)
        if not m or not t:
            continue
        body = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>\s*(?:<div class="tgme_widget_message_|$)',
                         block, re.S)
        views = re.search(r'<span class="tgme_widget_message_views">([^<]+)</span>', block)
        posts.append({
            "id": int(m.group(1)),
            "time": datetime.fromisoformat(t.group(1)).astimezone(timezone.utc).isoformat(),
            "text": _text(body.group(1)) if body else "",
            "views": views.group(1) if views else None,
            "edited": "tgme_widget_message_meta" in block and ">edited<" in block.replace(" ", "").lower(),
            "has_media": "tgme_widget_message_photo" in block or "tgme_widget_message_video" in block
                         or "tgme_widget_message_document" in block,
        })
    return posts


def fetch(handle: str, before: int | None = None, tries: int = 4) -> list[dict]:
    url = f"https://t.me/s/{handle}" + (f"?before={before}" if before else "")
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=25)
            if r.status_code == 200:
                return parse_page(r.text)
            if r.status_code == 429:
                time.sleep(30 * (i + 1))
                continue
        except requests.RequestException:
            pass
        time.sleep(3 * (i + 1))
    return []


def load(handle: str) -> dict[int, dict]:
    p = RAW / f"{handle}.jsonl"
    if not p.exists():
        return {}
    return {d["id"]: d for d in (json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip())}


def save(handle: str, posts: dict[int, dict]):
    RAW.mkdir(parents=True, exist_ok=True)
    with (RAW / f"{handle}.jsonl").open("w", encoding="utf-8") as fh:
        for k in sorted(posts):
            fh.write(json.dumps(posts[k], ensure_ascii=False) + "\n")


def history(handle: str, since: str, max_pages: int = 400, pause: float = 1.2) -> int:
    stored = load(handle)
    cutoff = datetime.fromisoformat(since).replace(tzinfo=timezone.utc)
    page = fetch(handle)
    pages = 1
    while page:
        for p in page:
            stored[p["id"]] = p
        oldest = min(page, key=lambda p: p["id"])
        if datetime.fromisoformat(oldest["time"]) < cutoff or pages >= max_pages or oldest["id"] <= 1:
            break
        time.sleep(pause)
        page = fetch(handle, before=oldest["id"])
        pages += 1
    save(handle, stored)
    return len(stored)


def new(handle: str) -> list[dict]:
    """Posts newer than the newest stored one (used by the live collector)."""
    stored = load(handle)
    newest = max(stored) if stored else 0
    page = fetch(handle)
    fresh = [p for p in page if p["id"] > newest]
    for p in page:  # also refresh recent posts so edits are captured
        stored[p["id"]] = p
    save(handle, stored)
    return sorted(fresh, key=lambda p: p["id"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["history", "new"])
    ap.add_argument("handles", nargs="+")
    ap.add_argument("--since", default="2026-09-01")
    a = ap.parse_args()
    for h in a.handles:
        if a.mode == "history":
            n = history(h, a.since)
            posts = load(h)
            ids = sorted(posts)
            span = f"{posts[ids[0]]['time'][:10]}..{posts[ids[-1]]['time'][:10]}" if ids else "-"
            gaps = (ids[-1] - ids[0] + 1 - len(ids)) if ids else 0
            print(f"{h:30} {n:5} posts {span} missing ids in range: {gaps}", flush=True)
        else:
            print(h, len(new(h)), "new")


if __name__ == "__main__":
    main()

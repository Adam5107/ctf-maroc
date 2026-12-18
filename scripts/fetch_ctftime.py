"""Fetches upcoming CTFs from the CTFtime API and writes them to data/ctftime.json.

Usage: python scripts/fetch_ctftime.py [--days 180]
On a network error, the existing file is kept as is.
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API = "https://ctftime.org/api/v1/events/"
OUT = Path(__file__).resolve().parent.parent / "data" / "ctftime.json"
KEEP = ("id", "title", "start", "finish", "onsite", "location", "format", "url", "ctftime_url", "restrictions")


def fetch(days: int) -> list[dict]:
    now = int(time.time())
    params = {"limit": 300, "start": now - 86400, "finish": now + days * 86400}
    r = requests.get(API, params=params, timeout=30, headers={"User-Agent": "ctf-calendar-maroc"})
    r.raise_for_status()
    return [{k: e.get(k) for k in KEEP} for e in r.json()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=180)
    args = ap.parse_args()
    try:
        events = fetch(args.days)
    except Exception as exc:  # keep the old file
        print(f"CTFtime unavailable, file kept: {exc}", file=sys.stderr)
        return 0
    payload = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "events": events}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(events)} CTFtime events written to {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

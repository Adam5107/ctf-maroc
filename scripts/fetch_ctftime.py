"""Récupère les CTF à venir sur l'API CTFtime et les écrit dans data/ctftime.json.

Usage : python scripts/fetch_ctftime.py [--days 180]
En cas d'erreur réseau, le fichier existant est gardé tel quel.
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
    except Exception as exc:  # garde l'ancien fichier
        print(f"CTFtime indisponible, fichier gardé : {exc}", file=sys.stderr)
        return 0
    payload = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "events": events}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(events)} events CTFtime écrits dans {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

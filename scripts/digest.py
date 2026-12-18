"""Writes the weekly digest (site/digest.txt) from site/events.json.

With --send, also sends it to Telegram if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
are set. Without them, nothing is sent.

Usage: python scripts/digest.py [--send] [--today YYYY-MM-DD]
"""
import argparse
import json
import os
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SITE_URL = os.environ.get("SITE_URL", "https://adam5107.github.io/ctf-maroc/")
TBA = ("tba", "")


def d(s):
    return date.fromisoformat(s) if s else None


def day(x: date) -> str:
    return f"{x:%b} {x.day}"


def place(e) -> str:
    if e["format"] == "online":
        return "online"
    parts = [x for x in (e.get("city"), e.get("country")) if x and x.lower() not in TBA]
    return ", ".join(dict.fromkeys(parts)) or "place TBA"


def est(e) -> str:
    return "" if e.get("confirmed") else " (estimated date)"


def travel(e) -> str:
    return {"yes": " · travel paid", "partial": " · travel help"}.get(e.get("travel_covered"), "")


def unchecked(e) -> str:
    """On-site CTF abroad that only came from CTFtime: often a local meetup, not checked by hand."""
    return " · seen on CTFtime, check it" if e.get("origin") == "ctftime" and (e.get("country") or "").lower() != "morocco" else ""


def digest(events: list[dict], today: date) -> str:
    """Plain text digest: deadlines (21 days), visas (75 days), on-site CTFs (60 days), online (14 days, 5 max)."""
    lines = [f"CTFs this week, {day(today)}, {today.year}", ""]

    deadlines = sorted([(d(e["reg_deadline"]), e) for e in events
                       if e.get("reg_deadline") and today <= d(e["reg_deadline"]) <= today + timedelta(days=21)], key=lambda t: t[0])
    if deadlines:
        lines.append("Registration closing:")
        lines += [f"- {e['name']}: by {day(x)}{est(e)}" for x, e in deadlines]
        lines.append("")

    visa = sorted([(d(e["start"]), e) for e in events
                   if e.get("visa") == "required" and e["format"] != "online" and not e.get("final_tbd") and e.get("origin") != "ctftime"
                   and today + timedelta(days=15) <= d(e["start"]) <= today + timedelta(days=75)], key=lambda t: t[0])
    if visa:
        lines.append("Apply for your visa now:")
        lines += [f"- {e['name']} · {place(e)} · {day(x)}{', if your team qualifies' if e.get('quals_start') or e.get('eligibility') == 'qualified' else ''}{est(e)}" for x, e in visa]
        lines.append("")

    onsite = []
    for e in events:
        if e["format"] == "online":
            continue
        main = "Online quals (final date not announced)" if e.get("final_tbd") else ("Final" if e.get("quals_start") else "On-site")
        steps = [("Online quals", d(e.get("quals_start"))), (main, d(e["start"]))]
        for what, x in steps:
            if x and today <= x <= today + timedelta(days=60):
                where = place(e) if what != "Online quals" else ("final: place TBA" if place(e) == "place TBA" else f"final in {place(e)}")
                onsite.append((x, f"- {day(x)} · {e['name']} · {what} · {where}{travel(e)}{est(e)}{unchecked(e)}"))
        start, end = d(e["start"]), d(e.get("end")) or d(e["start"])
        if start < today <= end:
            onsite.append((today, f"- On now until {day(end)} · {e['name']} · {place(e)}{est(e)}"))
    if onsite:
        lines.append("On-site, next 2 months:")
        lines += [t for _, t in sorted(onsite, key=lambda t: t[0])]
        lines.append("")

    online = sorted([(d(e["start"]), e) for e in events
                    if e["format"] == "online" and today <= d(e["start"]) <= today + timedelta(days=14)], key=lambda t: t[0])[:5]
    if online:
        lines.append("Online, next 2 weeks:")
        lines += [f"- {day(x)} · {e['name']}" for x, e in online]
        lines.append("")

    if len(lines) == 2:
        lines.append("Nothing planned in the next few weeks.")
        lines.append("")
    lines.append(f"Full calendar: {SITE_URL}")
    return "\n".join(lines) + "\n"


def send(text: str) -> None:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("No TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID: nothing sent.")
        return
    import requests
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      json={"chat_id": chat, "text": text, "disable_web_page_preview": True}, timeout=30)
    r.raise_for_status()
    print("Digest sent to Telegram.")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--send", action="store_true")
    p.add_argument("--today")
    a = p.parse_args()
    today = date.fromisoformat(a.today) if a.today else date.today()
    events = json.loads((SITE / "events.json").read_text(encoding="utf-8"))["events"]
    text = digest(events, today)
    (SITE / "digest.txt").write_text(text, encoding="utf-8")
    print(text)
    if a.send:
        send(text)


if __name__ == "__main__":
    main()

"""Écrit le résumé de la semaine (site/digest.txt) à partir de site/events.json.

Avec --send, l'envoie aussi sur Telegram si TELEGRAM_BOT_TOKEN et TELEGRAM_CHAT_ID
sont définis. Sans ces variables, rien n'est envoyé.

Usage : python scripts/digest.py [--send] [--today AAAA-MM-JJ]
"""
import argparse
import json
import os
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SITE_URL = os.environ.get("SITE_URL", "https://adam5107.github.io/ctf-maroc/")
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def d(s):
    return date.fromisoformat(s) if s else None


def jour(x: date) -> str:
    return f"{x.day} {MOIS[x.month - 1]}"


def lieu(e) -> str:
    if e["format"] == "online":
        return "online"
    parts = [x for x in (e.get("city"), e.get("country")) if x]
    return ", ".join(dict.fromkeys(parts)) or "lieu à confirmer"


def est(e) -> str:
    return "" if e.get("confirmed") else " (date estimée)"


def aide(e) -> str:
    return {"yes": " · voyage payé", "partial": " · aide au voyage"}.get(e.get("travel_covered"), "")


def non_verifie(e) -> str:
    """CTF sur place à l'étranger venu seulement de CTFtime : souvent une rencontre locale, pas vérifié à la main."""
    return " · vu sur CTFtime, à vérifier" if e.get("origin") == "ctftime" and (e.get("country") or "").lower() != "maroc" else ""


def digest(events: list[dict], today: date) -> str:
    """Résumé en texte : dates limites (21 j), visas (75 j), CTF sur place (60 j), online (14 j, 5 max)."""
    lines = [f"CTF de la semaine — {jour(today)} {today.year}", ""]

    deadlines = sorted([(d(e["reg_deadline"]), e) for e in events
                       if e.get("reg_deadline") and today <= d(e["reg_deadline"]) <= today + timedelta(days=21)], key=lambda t: t[0])
    if deadlines:
        lines.append("Inscriptions qui ferment :")
        lines += [f"- {e['name']} : avant le {jour(x)}{est(e)}" for x, e in deadlines]
        lines.append("")

    visa = sorted([(d(e["start"]), e) for e in events
                   if e.get("visa") == "required" and e["format"] != "online" and not e.get("final_tbd") and e.get("origin") != "ctftime"
                   and today + timedelta(days=15) <= d(e["start"]) <= today + timedelta(days=75)], key=lambda t: t[0])
    if visa:
        lines.append("Visa à demander maintenant :")
        lines += [f"- {e['name']} · {lieu(e)} · {jour(x)}{', si ton équipe se qualifie' if e.get('quals_start') or e.get('eligibility') == 'qualified' else ''}{est(e)}" for x, e in visa]
        lines.append("")

    onsite = []
    for e in events:
        if e["format"] == "online":
            continue
        main = "Quals online (date de la finale pas annoncée)" if e.get("final_tbd") else ("Finale" if e.get("quals_start") else "Sur place")
        steps = [("Quals online", d(e.get("quals_start"))), (main, d(e["start"]))]
        for what, x in steps:
            if x and today <= x <= today + timedelta(days=60):
                ou = lieu(e) if what != "Quals online" else ("finale : lieu à confirmer" if lieu(e) in ("À confirmer", "lieu à confirmer") else f"finale à {lieu(e)}")
                onsite.append((x, f"- {jour(x)} · {e['name']} · {what} · {ou}{aide(e)}{est(e)}{non_verifie(e)}"))
        start, end = d(e["start"]), d(e.get("end")) or d(e["start"])
        if start < today <= end:
            onsite.append((today, f"- En cours jusqu'au {jour(end)} · {e['name']} · {lieu(e)}{est(e)}"))
    if onsite:
        lines.append("Sur place, dans les 2 mois :")
        lines += [t for _, t in sorted(onsite, key=lambda t: t[0])]
        lines.append("")

    online = sorted([(d(e["start"]), e) for e in events
                    if e["format"] == "online" and today <= d(e["start"]) <= today + timedelta(days=14)], key=lambda t: t[0])[:5]
    if online:
        lines.append("Online, dans les 2 semaines :")
        lines += [f"- {jour(x)} · {e['name']}" for x, e in online]
        lines.append("")

    if len(lines) == 2:
        lines.append("Rien de prévu dans les prochaines semaines.")
        lines.append("")
    lines.append(f"Tout le calendrier : {SITE_URL}")
    return "\n".join(lines) + "\n"


def send(text: str) -> None:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Pas de TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID : rien envoyé.")
        return
    import requests
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      json={"chat_id": chat, "text": text, "disable_web_page_preview": True}, timeout=30)
    r.raise_for_status()
    print("Résumé envoyé sur Telegram.")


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

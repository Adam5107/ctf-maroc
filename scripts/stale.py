"""Liste les fiches de data/events.yaml à revoir à la main :
- CTF terminés : ajouter l'édition suivante (dates estimées) ;
- dates estimées à moins de 45 jours : chercher l'annonce officielle ;
- fiches pas vérifiées depuis 120 jours.
Usage : python3 scripts/stale.py   (ne bloque jamais la CI : code de sortie 0)"""
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def d(v):
    return v if isinstance(v, date) else date.fromisoformat(str(v)) if v else None


def review(events: list[dict], today: date) -> list[tuple[str, str, str]]:
    rows = []
    for e in events:
        start, end, checked = d(e.get("start")), d(e.get("end") or e.get("start")), d(e.get("checked"))
        if end and end < today:
            rows.append(("terminé", e["id"], f"fini le {end} : ajoute l'édition suivante"))
            continue
        if start and not e.get("confirmed") and start <= today + timedelta(days=45):
            rows.append(("date estimée", e["id"], f"commence le {start} : cherche l'annonce officielle"))
        if checked and checked < today - timedelta(days=120):
            rows.append(("ancienne", e["id"], f"vérifiée le {checked}"))
    return rows


def main(today: date | None = None) -> int:
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8")) or []
    rows = review(events, today or date.today())
    text = "\n".join(["## Fiches à revoir", "", "| Pourquoi | CTF | Détail |", "|---|---|---|",
                      *(f"| {a} | {b} | {c} |" for a, b, c in rows)]) if rows else "Aucune fiche à revoir."
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

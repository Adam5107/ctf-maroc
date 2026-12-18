"""Vérifie data/events.yaml : champs obligatoires, valeurs permises, dates cohérentes, liens https.

Usage : python scripts/validate.py   (code de sortie 1 s'il y a une erreur)
"""
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("id", "name", "url", "format", "city", "country", "start", "end", "confirmed", "years", "eligibility")
ENUMS = {
    "format": {"onsite", "hybrid", "online"},
    "eligibility": {"open", "students_morocco", "students_any", "academic_email", "uni_registered", "qualified"},
    "level": {"beginner", "intermediate", "advanced", None},
    "travel_covered": {"yes", "partial", "no", "unknown", None},
    "visa": {"none", "required", "unknown", None},
}


def as_date(v):
    if v is None:
        return None
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


def check(events: list[dict]) -> list[str]:
    errors, seen = [], set()
    for i, e in enumerate(events):
        tag = e.get("id") or f"#{i}"
        for k in REQUIRED:
            if e.get(k) in (None, ""):
                errors.append(f"{tag}: champ '{k}' manquant")
        if e.get("id") in seen:
            errors.append(f"{tag}: id en double")
        seen.add(e.get("id"))
        for k, ok in ENUMS.items():
            if k in e and e[k] not in ok:
                hint = ' (mets "yes"/"no" entre guillemets, YAML lit yes/no comme booléen)' if isinstance(e[k], bool) else ""
                errors.append(f"{tag}: '{k}' = {e[k]!r} n'est pas permis{hint}")
        kw = e.get("ctftime_keyword")
        if kw is not None and (not isinstance(kw, str) or len(kw) < 3):
            errors.append(f"{tag}: 'ctftime_keyword' doit être un mot d'au moins 3 lettres")
        try:
            s, f = as_date(e.get("start")), as_date(e.get("end"))
            qs, qe, dl = as_date(e.get("quals_start")), as_date(e.get("quals_end")), as_date(e.get("reg_deadline"))
        except ValueError as exc:
            errors.append(f"{tag}: date invalide ({exc})")
            continue
        try:
            if as_date(e.get("checked")) and as_date(e.get("checked")) > date.today():
                errors.append(f"{tag}: 'checked' est dans le futur")
        except ValueError:
            errors.append(f"{tag}: 'checked' n'est pas une date")
        if e.get("final_tbd") not in (None, True, False):
            errors.append(f"{tag}: 'final_tbd' doit être true ou false")
        if e.get("final_tbd") and e.get("quals_start"):
            errors.append(f"{tag}: 'final_tbd' veut dire que start/end sont déjà les quals, pas de quals_start")
        if s and f and f < s:
            errors.append(f"{tag}: la fin est avant le début")
        if qs and s and qs > s:
            errors.append(f"{tag}: les quals sont après la finale")
        if qe and qs and qe < qs:
            errors.append(f"{tag}: fin des quals avant leur début")
        if dl and s and dl > s:
            errors.append(f"{tag}: date limite d'inscription après le début")
        if e.get("format") == "online" and (qs or qe):
            errors.append(f"{tag}: un CTF online n'a pas de quals séparées")
        years = e.get("years") or []
        if not all(isinstance(y, int) and 1 <= y <= 5 for y in years):
            errors.append(f"{tag}: 'years' doit contenir des nombres de 1 à 5")
        for k in ("url", "source", "reg_url"):
            v = e.get(k)
            if v and not str(v).startswith("https://"):
                errors.append(f"{tag}: '{k}' doit commencer par https://")
    return errors


def to_check(events: list[dict], today, days: int = 60) -> list[str]:
    """CTF à date estimée dont une étape (quals, date limite, finale) arrive dans `days` jours :
    à confirmer auprès de l'organisateur. Simple avertissement, ne bloque pas."""
    from datetime import timedelta
    out = []
    for e in events:
        if e.get("confirmed"):
            continue
        steps = [as_date(e.get(k)) for k in ("quals_start", "reg_deadline", "start")]
        soon = [x for x in steps if x and today <= x <= today + timedelta(days=days)]
        if soon:
            out.append(f"{e.get('id')} : date estimée, prochaine étape le {min(soon)}")
    for e in events:
        c = as_date(e.get("checked"))
        end = as_date(e.get("end")) or as_date(e.get("start"))
        if c and end and end >= today and (today - c).days > 90:
            out.append(f"{e.get('id')} : infos vérifiées il y a plus de 90 jours ({c})")
    return out


def main() -> int:
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8")) or []
    errors = check(events)
    for err in errors:
        print("ERREUR", err)
    for w in to_check(events, date.today()):
        print("À VÉRIFIER", w)
    print(f"{len(events)} events vérifiés, {len(errors)} erreur(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

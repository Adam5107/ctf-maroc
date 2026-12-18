"""Checks data/events.yaml: required fields, allowed values, consistent dates, https links.

Usage: python scripts/validate.py   (exit code 1 if there is an error)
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
                errors.append(f"{tag}: missing field '{k}'")
        if e.get("id") in seen:
            errors.append(f"{tag}: duplicate id")
        seen.add(e.get("id"))
        for k, ok in ENUMS.items():
            if k in e and e[k] not in ok:
                hint = ' (put "yes"/"no" in quotes: YAML reads yes/no as a boolean)' if isinstance(e[k], bool) else ""
                errors.append(f"{tag}: '{k}' = {e[k]!r} is not allowed{hint}")
        kw = e.get("ctftime_keyword")
        if kw is not None and (not isinstance(kw, str) or len(kw) < 3):
            errors.append(f"{tag}: 'ctftime_keyword' must be a word of at least 3 letters")
        try:
            s, f = as_date(e.get("start")), as_date(e.get("end"))
            qs, qe, dl = as_date(e.get("quals_start")), as_date(e.get("quals_end")), as_date(e.get("reg_deadline"))
        except ValueError as exc:
            errors.append(f"{tag}: invalid date ({exc})")
            continue
        try:
            if as_date(e.get("checked")) and as_date(e.get("checked")) > date.today():
                errors.append(f"{tag}: 'checked' is in the future")
        except ValueError:
            errors.append(f"{tag}: 'checked' is not a date")
        if e.get("final_tbd") not in (None, True, False):
            errors.append(f"{tag}: 'final_tbd' must be true or false")
        if e.get("final_tbd") and e.get("quals_start"):
            errors.append(f"{tag}: 'final_tbd' means start/end already are the quals, so no quals_start")
        if s and f and f < s:
            errors.append(f"{tag}: end is before start")
        if qs and s and qs > s:
            errors.append(f"{tag}: quals are after the final")
        if qe and qs and qe < qs:
            errors.append(f"{tag}: quals end before they start")
        if dl and s and dl > s:
            errors.append(f"{tag}: registration deadline is after the start")
        if e.get("format") == "online" and (qs or qe):
            errors.append(f"{tag}: an online CTF has no separate quals")
        years = e.get("years") or []
        if not all(isinstance(y, int) and 1 <= y <= 5 for y in years):
            errors.append(f"{tag}: 'years' must hold numbers from 1 to 5")
        for k in ("url", "source", "reg_url"):
            v = e.get(k)
            if v and not str(v).startswith("https://"):
                errors.append(f"{tag}: '{k}' must start with https://")
    return errors


def to_check(events: list[dict], today, days: int = 60) -> list[str]:
    """CTFs with an estimated date whose next step (quals, deadline, final) is within `days` days:
    confirm with the organizers. Just a warning, it doesn't block."""
    from datetime import timedelta
    out = []
    for e in events:
        if e.get("confirmed"):
            continue
        steps = [as_date(e.get(k)) for k in ("quals_start", "reg_deadline", "start")]
        soon = [x for x in steps if x and today <= x <= today + timedelta(days=days)]
        if soon:
            out.append(f"{e.get('id')} : estimated date, next step on {min(soon)}")
    for e in events:
        c = as_date(e.get("checked"))
        end = as_date(e.get("end")) or as_date(e.get("start"))
        if c and end and end >= today and (today - c).days > 90:
            out.append(f"{e.get('id')} : last checked more than 90 days ago ({c})")
    return out


def main() -> int:
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8")) or []
    errors = check(events)
    for err in errors:
        print("ERROR", err)
    for w in to_check(events, date.today()):
        print("CHECK", w)
    print(f"{len(events)} events checked, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

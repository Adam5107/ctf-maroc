"""Fusionne data/events.yaml et data/ctftime.json, puis écrit site/events.json et site/calendar.ics.

Usage : python scripts/build.py
"""
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml
from email.utils import format_datetime
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA, SITE = ROOT / "data", ROOT / "site"

# Pays où un Marocain entre sans visa (liste courte, à compléter par PR).
NO_VISA = {"maroc", "morocco", "tunisie", "tunisia", "kenya", "sénégal", "senegal", "côte d'ivoire", "ivory coast",
           "turquie", "turkey", "türkiye"}
# Pays où un Marocain a besoin d'un visa ou d'un e-visa (passportindex.org, décembre 2026).
VISA_NEEDED = {"france", "suisse", "switzerland", "roumanie", "romania", "allemagne", "germany", "italie", "italy",
               "espagne", "spain", "pays-bas", "netherlands", "belgique", "belgium", "pologne", "poland",
               "japon", "japan", "égypte", "egypt", "états-unis", "usa", "united states", "royaume-uni", "uk",
               "united kingdom", "canada", "arabie saoudite", "saudi arabia", "émirats arabes unis", "uae",
               "united arab emirates", "qatar", "jordanie", "jordan", "indonésie", "indonesia", "singapour", "singapore", "inde", "india", "chine", "china", "australie", "australia",
               # Le reste de l'espace Schengen.
               "portugal", "autriche", "république tchèque", "grèce", "suède", "norvège", "danemark",
               "finlande", "hongrie", "bulgarie", "croatie", "luxembourg"}
COUNTRY_FR = {"morocco": "Maroc", "tunisia": "Tunisie", "algeria": "Algérie", "egypt": "Égypte",
              "uae": "Émirats arabes unis", "united arab emirates": "Émirats arabes unis",
              "saudi arabia": "Arabie saoudite", "qatar": "Qatar", "jordan": "Jordanie",
              "france": "France", "spain": "Espagne", "germany": "Allemagne", "italy": "Italie",
              "romania": "Roumanie", "netherlands": "Pays-Bas", "belgium": "Belgique",
              "switzerland": "Suisse", "united kingdom": "Royaume-Uni", "uk": "Royaume-Uni",
              "usa": "États-Unis", "united states": "États-Unis", "india": "Inde",
              "south korea": "Corée du Sud", "korea": "Corée du Sud", "japan": "Japon",
              "singapore": "Singapour", "indonesia": "Indonésie", "turkey": "Turquie",
              "senegal": "Sénégal", "ivory coast": "Côte d'Ivoire", "kenya": "Kenya", "kazakhstan": "Kazakhstan", "uzbekistan": "Ouzbékistan",
              "canada": "Canada", "poland": "Pologne", "portugal": "Portugal", "austria": "Autriche",
              "czech republic": "République tchèque", "czechia": "République tchèque", "greece": "Grèce",
              "sweden": "Suède", "norway": "Norvège", "denmark": "Danemark", "finland": "Finlande",
              "hungary": "Hongrie", "bulgaria": "Bulgarie", "croatia": "Croatie", "luxembourg": "Luxembourg",
              "brazil": "Brésil", "mexico": "Mexique", "china": "Chine", "taiwan": "Taïwan",
              "malaysia": "Malaisie", "vietnam": "Viêt Nam", "australia": "Australie",
              "nigeria": "Nigeria", "rwanda": "Rwanda", "ghana": "Ghana", "south africa": "Afrique du Sud"}


def as_date(v) -> str | None:
    if v in (None, ""):
        return None
    if isinstance(v, (date, datetime)):
        return v.isoformat()[:10]
    return str(v)[:10]


def curated() -> list[dict]:
    out = []
    for e in yaml.safe_load((DATA / "events.yaml").read_text(encoding="utf-8")) or []:
        e = dict(e)
        for k in ("start", "end", "reg_deadline", "quals_start", "quals_end", "checked"):
            e[k] = as_date(e.get(k))
        e["origin"] = "liste"
        out.append(e)
    return out


def norm(s: str) -> str:
    """Minuscules, sans accents ni espaces ni ponctuation : « Insomni'hack 2027 » -> « insomnihack2027 »."""
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def has_keyword(title: str, kw: str) -> bool:
    """Vrai si le mot-clé (déjà passé par norm) correspond à des mots entiers qui se suivent dans le titre :
    « ectf » trouve « MITRE eCTF 2027 » mais pas « pothloe CTF 2026 », « blackhatmea » trouve « BlackHat MEA CTF »."""
    import unicodedata
    t = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    words = re.findall(r"[a-z0-9]+", t)
    return any("".join(words[i:j]) == kw for i in range(len(words)) for j in range(i + 1, len(words) + 1))


def watchlist(text: str | None = None) -> list[dict]:
    """Lit le tableau « À surveiller » de data/exclus.md (CTF sans date ou aux règles floues)."""
    if text is None:
        f = DATA / "exclus.md"
        text = f.read_text(encoding="utf-8") if f.exists() else ""
    part = text.split("## À surveiller", 1)
    if len(part) < 2:
        return []
    rows = []
    for line in part[1].splitlines():
        if line.startswith("## "):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 3 or cells[0] in ("CTF", "") or set(cells[0]) <= set("-: "):
            continue
        rows.append({"name": cells[0], "what": cells[1], "checked": cells[2]})
    return rows


def ctftime_events() -> list[dict]:
    path = DATA / "ctftime.json"
    return json.loads(path.read_text(encoding="utf-8")).get("events", []) if path.exists() else []


def ctftime_matches(cur: list[dict], ctf: list[dict], window: int = 120) -> dict[str, dict]:
    """Pour chaque fiche avec un champ ctftime_keyword : l'événement CTFtime dont le titre contient ce mot
    et dont la date tombe à moins de `window` jours des quals ou de la finale de la fiche.
    Sert à ne pas afficher deux fois le même CTF et à signaler une date annoncée sur CTFtime."""
    out = {}
    for e in cur:
        kw = norm(e.get("ctftime_keyword") or "")
        if not kw:
            continue
        refs = [date.fromisoformat(x) for x in (e.get("quals_start"), e.get("start")) if x]
        best = None
        for c in ctf:
            start = as_date(c.get("start"))
            if not start or not has_keyword(c.get("title", ""), kw):
                continue
            gap = min(abs((date.fromisoformat(start) - r).days) for r in refs) if refs else 0
            if gap <= window and (best is None or gap < best[0]):
                best = (gap, c)
        if best:
            out[e["id"]] = best[1]
    return out


# Restrictions CTFtime -> éligibilité du site. None = on ignore l'événement.
RESTRICTIONS = {
    "open": "open",
    "academic": "students_any",
    "prequalified": "qualified",
    "high-school": None,
}


def from_ctftime(skip_ids: set[int]) -> list[dict]:
    path = DATA / "ctftime.json"
    if not path.exists():
        return []
    out = []
    for c in json.loads(path.read_text(encoding="utf-8")).get("events", []):
        if c.get("id") in skip_ids:
            continue
        elig = RESTRICTIONS.get((c.get("restrictions") or "Open").strip().lower(), "open")
        if elig is None:  # réservé aux lycéens : hors cible
            continue
        onsite = bool(c.get("onsite"))
        loc = (c.get("location") or "").strip()
        parts = [p.strip() for p in loc.split(",") if p.strip()]
        country_raw = parts[0] if parts and parts[0].lower() in COUNTRY_FR else (parts[-1] if parts else "")
        country = COUNTRY_FR.get(country_raw.lower(), country_raw) if onsite else "Online"
        city = (parts[1] if parts and parts[0].lower() in COUNTRY_FR and len(parts) > 1 else (parts[-2] if len(parts) > 1 else loc)) if onsite else "Online"
        out.append({
            "id": f"ctftime-{c['id']}",
            "name": c.get("title", "").strip(),
            "organizer": "via CTFtime",
            "url": c.get("ctftime_url"),
            "source": c.get("ctftime_url"),
            "format": "onsite" if onsite else "online",
            "city": city, "country": country, "venue": loc if onsite else "",
            "start": as_date(c.get("start")), "end": as_date(c.get("finish")),
            "confirmed": True, "reg_deadline": None, "reg_url": c.get("url"),
            "years": [1, 2, 3, 4, 5],
            "eligibility": elig,
            "level": None, "team": None, "fees": None, "travel_covered": "unknown",
            "visa": ("none" if country.lower() in NO_VISA else "required" if country.lower() in VISA_NEEDED else "unknown") if onsite else "none",
            "notes": c.get("format") or "", "origin": "ctftime",
        })
    return out


def ics_escape(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics(events: list[dict], name: str | None = "CTF Maroc — étudiants") -> str:
    """Flux .ics. Avec name=None : fichier à importer une fois (un seul CTF), sans nom d'agenda."""
    # DTSTAMP stable : la date de vérification de la fiche (sinon aujourd'hui), pour que les .ics
    # ne changent pas à chaque build sans raison.
    today_stamp = f"{date.today():%Y%m%d}T000000Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ctf-calendar-maroc//FR", "CALSCALE:GREGORIAN"]
    if name:
        lines.append(f"X-WR-CALNAME:{name}")
        # Demande aux agendas abonnés de relire le flux deux fois par jour.
        lines.extend(["REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"])

    def add(uid, summary, start, end, desc, where, alarms=(), stamp=today_stamp):
        d1 = date.fromisoformat(start)
        d2 = date.fromisoformat(end) + timedelta(days=1)
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@ctf-calendar-maroc", f"DTSTAMP:{stamp}",
                      f"DTSTART;VALUE=DATE:{d1:%Y%m%d}", f"DTEND;VALUE=DATE:{d2:%Y%m%d}",
                      f"SUMMARY:{ics_escape(summary)}", f"LOCATION:{ics_escape(where)}",
                      f"DESCRIPTION:{ics_escape(desc)}"])
        # Rappels (Apple Agenda, Thunderbird… ; Google Agenda les ignore pour un agenda abonné).
        for days in alarms:
            lines.extend(["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-P{days}D",
                          f"DESCRIPTION:{ics_escape(summary)} dans {days} jour{'s' if days > 1 else ''}", "END:VALARM"])
        lines.append("END:VEVENT")

    for e in events:
        stamp = f"{as_date(e.get('checked')).replace('-', '')}T000000Z" if as_date(e.get("checked")) else today_stamp
        where = "Online" if e["format"] == "online" else ", ".join(dict.fromkeys(x for x in (e.get("city"), e.get("country")) if x))
        tag = "" if e.get("confirmed") else " (date estimée)"
        label = "Finale" if e.get("quals_start") else "Quals online" if e.get("final_tbd") else ""
        if e.get("final_tbd"):
            where = f"Online (finale à {e.get('city')}, date pas annoncée)"
        add(e["id"], f"{label + ' : ' if label else ''}{e['name']}{tag}", e["start"], e["end"] or e["start"], f"{e.get('notes') or ''}\n{e.get('url') or ''}", where,
            (7,) if e["format"] == "online" else (7, 1) if e.get("final_tbd") else (14, 3), stamp)
        if e.get("quals_start"):
            add(e["id"] + "-quals", f"Quals online : {e['name']}{tag}", e["quals_start"], e.get("quals_end") or e["quals_start"], e.get("url") or "", "Online", (7, 1), stamp)
        if e.get("reg_deadline"):
            add(e["id"] + "-deadline", f"Date limite d'inscription : {e['name']}", e["reg_deadline"], e["reg_deadline"], e.get("reg_url") or "", where, (7, 1), stamp)
    lines.append("END:VCALENDAR")
    return "".join(fold(l) + "\r\n" for l in lines)


def fold(line: str) -> str:
    """Coupe les lignes à 75 octets comme le demande la RFC 5545."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > 75:
            out.append(cur)
            cur = " " + ch
        else:
            cur += ch
    out.append(cur)
    return "\r\n".join(out)


def main() -> None:
    cur = curated()
    skip = {e["ctftime_id"] for e in cur if e.get("ctftime_id")}
    matched = ctftime_matches(cur, ctftime_events())
    if matched:
        print("Annonces CTFtime fusionnées : " + ", ".join(f"{k} <- {v.get('title', '').strip()}" for k, v in matched.items()))
    for eid, c in matched.items():
        skip.add(c.get("id"))
        e = next(x for x in cur if x["id"] == eid)
        if not e.get("confirmed"):
            # Date estimée dans la liste, mais CTFtime a une annonce : le site la montre à côté.
            e["ctftime_hint"] = {"title": c.get("title", "").strip(), "start": as_date(c.get("start")),
                                 "end": as_date(c.get("finish")), "url": c.get("ctftime_url")}
    events = sorted(cur + from_ctftime(skip), key=lambda e: (e["start"] or "9999", e["name"]))
    SITE.mkdir(exist_ok=True)
    (SITE / "events.json").write_text(json.dumps({"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "events": events, "watch": watchlist()}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (SITE / "calendar.ics").write_text(ics(events), encoding="utf-8")
    # Flux réduit aux CTF avec une épreuve sur place (finales des hybrides comprises).
    place = [e for e in events if e["format"] != "online"]
    (SITE / "calendar-sur-place.ics").write_text(ics(place, "CTF Maroc — sur place"), encoding="utf-8")
    n = write_single_ics(events, date.today())
    (SITE / "feed.xml").write_text(rss(events, date.today()), encoding="utf-8")
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{SITE_URL}</loc><lastmod>{date.today().isoformat()}</lastmod><changefreq>daily</changefreq></url></urlset>\n",
        encoding="utf-8")
    print(f"{len(events)} events ({len(place)} sur place ou hybrides) -> site/events.json, site/calendar.ics, site/calendar-sur-place.ics, {n} fichiers site/ics/")


def write_single_ics(events: list[dict], today: date) -> int:
    """Un .ics par CTF pas encore terminé, pour Apple Agenda et Outlook (bouton sur chaque fiche)."""
    out = SITE / "ics"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.ics"):
        old.unlink()
    n = 0
    for e in events:
        if not e.get("start") or date.fromisoformat(e.get("end") or e["start"]) < today:
            continue
        if not re.fullmatch(r"[a-z0-9-]+", e["id"]):
            continue
        (out / f"{e['id']}.ics").write_text(ics([e], None), encoding="utf-8")
        n += 1
    return n


SITE_URL = "https://adam5107.github.io/ctf-maroc/"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def jour_fr(s: str) -> str:
    x = date.fromisoformat(s)
    return f"{x.day} {MOIS[x.month - 1]} {x.year}"


FMT_FR = {"onsite": "sur place", "hybrid": "quals en ligne, finale sur place", "online": "en ligne"}


def rss(events: list[dict], today: date) -> str:
    """Flux RSS des CTF à venir : un lecteur RSS signale chaque nouveau CTF ajouté (sur place d'abord)."""
    items = []
    up = [e for e in events if e.get("start") and date.fromisoformat(e.get("end") or e["start"]) >= today]
    up.sort(key=lambda e: (e["format"] == "online", e["start"]))
    for e in up:
        where = ", ".join(dict.fromkeys(x for x in (e.get("city"), e.get("country")) if x and x != "Online")) or "en ligne"
        end = e.get("end") or e["start"]
        bits = [f"{FMT_FR.get(e['format'], e['format'])} · {where}",
                f"le {jour_fr(e['start'])}" if end == e["start"] else f"du {jour_fr(e['start'])} au {jour_fr(end)}"]
        if e.get("quals_start"):
            bits.append(f"quals le {jour_fr(e['quals_start'])}")
        if e.get("reg_deadline"):
            bits.append(f"inscription avant le {jour_fr(e['reg_deadline'])}")
        if e.get("visa") == "required":
            bits.append("visa à demander")
        if e["format"] != "online" and e.get("travel_covered") in ("yes", "partial"):
            bits.append("voyage payé" if e["travel_covered"] == "yes" else "aide au voyage")
        pub = datetime.combine(date.fromisoformat(str(e.get("checked") or today)[:10]), datetime.min.time(), timezone.utc)
        items.append(
            "<item>"
            f"<title>{escape(e['name'])}</title>"
            f"<link>{escape(SITE_URL + '#' + e['id'])}</link>"
            f"<guid isPermaLink=\"false\">{escape(e['id'])}</guid>"
            f"<pubDate>{format_datetime(pub)}</pubDate>"
            f"<description>{escape(' · '.join(bits))}</description>"
            "</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            "<title>CTF Maroc — étudiants</title>"
            f"<link>{SITE_URL}</link>"
            "<description>CTF sur place et en ligne ouverts aux étudiants marocains</description>"
            "<language>fr</language>" + "".join(items) + "</channel></rss>\n")


if __name__ == "__main__":
    main()

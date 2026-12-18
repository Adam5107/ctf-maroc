"""Merges data/events.yaml and data/ctftime.json, then writes site/events.json, the .ics feeds and the RSS feed.

Usage: python scripts/build.py
"""
import hashlib
import json
import re
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml
from email.utils import format_datetime
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA, SITE = ROOT / "data", ROOT / "site"

# Countries a Moroccan enters with no visa (short list, add more by PR).
NO_VISA = {"morocco", "tunisia", "kenya", "senegal", "côte d'ivoire", "ivory coast", "turkey", "türkiye"}
# Countries where a Moroccan needs a visa or an e-visa (passportindex.org, December 2026).
VISA_NEEDED = {"france", "switzerland", "romania", "germany", "italy", "spain", "netherlands", "belgium", "poland",
               "japan", "egypt", "usa", "united states", "uk", "united kingdom", "canada", "saudi arabia", "uae",
               "united arab emirates", "qatar", "jordan", "indonesia", "singapore", "india", "china", "australia",
               # The rest of the Schengen area.
               "portugal", "austria", "czech republic", "czechia", "greece", "sweden", "norway", "denmark",
               "finland", "hungary", "bulgaria", "croatia", "luxembourg", "malta", "ireland", "estonia",
               "latvia", "lithuania", "slovenia", "slovakia"}
# CTFtime location names -> the country names the site uses.
COUNTRY = {"morocco": "Morocco", "tunisia": "Tunisia", "algeria": "Algeria", "egypt": "Egypt",
           "uae": "United Arab Emirates", "united arab emirates": "United Arab Emirates",
           "saudi arabia": "Saudi Arabia", "qatar": "Qatar", "jordan": "Jordan",
           "france": "France", "spain": "Spain", "germany": "Germany", "italy": "Italy",
           "romania": "Romania", "netherlands": "Netherlands", "belgium": "Belgium",
           "switzerland": "Switzerland", "united kingdom": "United Kingdom", "uk": "United Kingdom",
           "usa": "United States", "united states": "United States", "india": "India",
           "south korea": "South Korea", "korea": "South Korea", "republic of korea": "South Korea", "japan": "Japan",
           "singapore": "Singapore", "indonesia": "Indonesia", "turkey": "Turkey", "türkiye": "Turkey",
           "senegal": "Senegal", "ivory coast": "Côte d'Ivoire", "côte d'ivoire": "Côte d'Ivoire", "kenya": "Kenya",
           "kazakhstan": "Kazakhstan", "uzbekistan": "Uzbekistan",
           "canada": "Canada", "poland": "Poland", "portugal": "Portugal", "austria": "Austria",
           "czech republic": "Czech Republic", "czechia": "Czech Republic", "greece": "Greece",
           "sweden": "Sweden", "norway": "Norway", "denmark": "Denmark", "finland": "Finland",
           "hungary": "Hungary", "bulgaria": "Bulgaria", "croatia": "Croatia", "luxembourg": "Luxembourg",
           "malta": "Malta", "ireland": "Ireland", "estonia": "Estonia", "latvia": "Latvia", "lithuania": "Lithuania",
           "slovenia": "Slovenia", "slovakia": "Slovakia", "serbia": "Serbia",
           "brazil": "Brazil", "mexico": "Mexico", "china": "China", "taiwan": "Taiwan", "hong kong": "Hong Kong",
           "malaysia": "Malaysia", "vietnam": "Vietnam", "australia": "Australia", "thailand": "Thailand",
           "nigeria": "Nigeria", "rwanda": "Rwanda", "ghana": "Ghana", "south africa": "South Africa"}

SITE_URL = "https://adam5107.github.io/ctf-maroc/"
NAME = "CTF Morocco"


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
        e["origin"] = "list"
        out.append(e)
    return out


def norm(s: str) -> str:
    """Lowercase, no accents, spaces or punctuation: "Insomni'hack 2027" -> "insomnihack2027"."""
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def has_keyword(title: str, kw: str) -> bool:
    """True if the keyword (already through norm) matches consecutive whole words of the title:
    "ectf" finds "MITRE eCTF 2027" but not "pothloe CTF 2026", "blackhatmea" finds "BlackHat MEA CTF"."""
    import unicodedata
    t = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    words = re.findall(r"[a-z0-9]+", t)
    return any("".join(words[i:j]) == kw for i in range(len(words)) for j in range(i + 1, len(words) + 1))


def watchlist(text: str | None = None) -> list[dict]:
    """Reads the "Watchlist" table of data/excluded.md (CTFs with no date yet or unclear rules)."""
    if text is None:
        f = DATA / "excluded.md"
        text = f.read_text(encoding="utf-8") if f.exists() else ""
    part = text.split("## Watchlist", 1)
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
    """For each entry with a ctftime_keyword: the CTFtime event whose title has that keyword
    and whose date is within `window` days of the entry's quals or final.
    Used so the same CTF isn't shown twice, and to flag a date already announced on CTFtime."""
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


# CTFtime formats -> site styles.
CTF_STYLE = {"jeopardy": "jeopardy", "attack-defense": "attack-defense"}

# CTFtime restrictions -> site eligibility. None = skip the event.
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
        if elig is None:  # high school only: not for university students
            continue
        onsite = bool(c.get("onsite"))
        loc = (c.get("location") or "").strip()
        parts = [p.strip() for p in loc.split(",") if p.strip()]
        country_raw = parts[0] if parts and parts[0].lower() in COUNTRY else (parts[-1] if parts else "")
        country = COUNTRY.get(country_raw.lower(), country_raw) if onsite else "Online"
        city = (parts[1] if parts and parts[0].lower() in COUNTRY and len(parts) > 1 else (parts[-2] if len(parts) > 1 else loc)) if onsite else "Online"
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
            "style": [CTF_STYLE[c["format"].strip().lower()]] if (c.get("format") or "").strip().lower() in CTF_STYLE else None,
        })
    return out


def ics_escape(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics(events: list[dict], name: str | None = f"{NAME}: student CTFs") -> str:
    """.ics feed. With name=None: a file to import once (one CTF), with no calendar name."""
    # Stable DTSTAMP: the entry's check date (else today), so the .ics files don't change on every build for nothing.
    today_stamp = f"{date.today():%Y%m%d}T000000Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ctf-calendar-maroc//EN", "CALSCALE:GREGORIAN"]
    if name:
        lines.append(f"X-WR-CALNAME:{name}")
        # Asks subscribed calendars to read the feed twice a day.
        lines.extend(["REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"])

    def add(uid, summary, start, end, desc, where, alarms=(), stamp=today_stamp):
        d1 = date.fromisoformat(start)
        d2 = date.fromisoformat(end) + timedelta(days=1)
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@ctf-calendar-maroc", f"DTSTAMP:{stamp}",
                      f"DTSTART;VALUE=DATE:{d1:%Y%m%d}", f"DTEND;VALUE=DATE:{d2:%Y%m%d}",
                      f"SUMMARY:{ics_escape(summary)}", f"LOCATION:{ics_escape(where)}",
                      f"DESCRIPTION:{ics_escape(desc)}"])
        # Reminders (Apple Calendar, Thunderbird...; Google Calendar ignores them for a subscribed calendar).
        for days in alarms:
            lines.extend(["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-P{days}D",
                          f"DESCRIPTION:{ics_escape(summary)} in {days} day{'s' if days > 1 else ''}", "END:VALARM"])
        lines.append("END:VEVENT")

    for e in events:
        stamp = f"{as_date(e.get('checked')).replace('-', '')}T000000Z" if as_date(e.get("checked")) else today_stamp
        where = "Online" if e["format"] == "online" else ", ".join(dict.fromkeys(x for x in (e.get("city"), e.get("country")) if x))
        tag = "" if e.get("confirmed") else " (estimated date)"
        label = "Final" if e.get("quals_start") else "Online quals" if e.get("final_tbd") else ""
        if e.get("final_tbd"):
            where = f"Online (final in {e.get('city')}, date not announced)"
        add(e["id"], f"{label + ': ' if label else ''}{e['name']}{tag}", e["start"], e["end"] or e["start"], f"{e.get('notes') or ''}\n{e.get('url') or ''}", where,
            (7,) if e["format"] == "online" else (7, 1) if e.get("final_tbd") else (14, 3), stamp)
        if e.get("quals_start"):
            add(e["id"] + "-quals", f"Online quals: {e['name']}{tag}", e["quals_start"], e.get("quals_end") or e["quals_start"], e.get("url") or "", "Online", (7, 1), stamp)
        if e.get("reg_deadline"):
            add(e["id"] + "-deadline", f"Registration deadline: {e['name']}", e["reg_deadline"], e["reg_deadline"], e.get("reg_url") or "", where, (7, 1), stamp)
    lines.append("END:VCALENDAR")
    return "".join(fold(l) + "\r\n" for l in lines)


def fold(line: str) -> str:
    """Folds lines at 75 bytes, as RFC 5545 asks."""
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
        print("CTFtime listings merged: " + ", ".join(f"{k} <- {v.get('title', '').strip()}" for k, v in matched.items()))
    for eid, c in matched.items():
        skip.add(c.get("id"))
        e = next(x for x in cur if x["id"] == eid)
        if not e.get("confirmed"):
            # Estimated date in the list, but CTFtime has a listing: the site shows it next to it.
            e["ctftime_hint"] = {"title": c.get("title", "").strip(), "start": as_date(c.get("start")),
                                 "end": as_date(c.get("finish")), "url": c.get("ctftime_url")}
    events = sorted(cur + from_ctftime(skip), key=lambda e: (e["start"] or "9999", e["name"]))
    SITE.mkdir(exist_ok=True)
    (SITE / "events.json").write_text(json.dumps({"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "events": events, "watch": watchlist()}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (SITE / "calendar.ics").write_text(ics(events), encoding="utf-8")
    # Feed of CTFs with an on-site round only (finals of hybrid CTFs included).
    place = [e for e in events if e["format"] != "online"]
    (SITE / "calendar-onsite.ics").write_text(ics(place, f"{NAME}: on-site CTFs"), encoding="utf-8")
    # Old name of the same feed, kept so calendars already subscribed keep updating.
    shutil.copyfile(SITE / "calendar-onsite.ics", SITE / "calendar-sur-place.ics")
    n = write_single_ics(events, date.today())
    (SITE / "feed.xml").write_text(rss(events, date.today()), encoding="utf-8")
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{SITE_URL}</loc><lastmod>{date.today().isoformat()}</lastmod><changefreq>daily</changefreq></url></urlset>\n",
        encoding="utf-8")
    stamp_assets()
    print(f"{len(events)} events ({len(place)} on-site or hybrid) -> site/events.json, site/calendar.ics, site/calendar-onsite.ics, {n} files in site/ics/")


def stamp_assets() -> None:
    """Adds ?v=<hash> to style.css and app.js in index.html, so a new version is never mixed with a cached old one."""
    page = SITE / "index.html"
    html = page.read_text(encoding="utf-8")
    for name in ("style.css", "app.js"):
        h = hashlib.sha256((SITE / name).read_bytes()).hexdigest()[:8]
        html = re.sub(rf'"{re.escape(name)}(\?v=[0-9a-f]+)?"', f'"{name}?v={h}"', html)
    page.write_text(html, encoding="utf-8")


def write_single_ics(events: list[dict], today: date) -> int:
    """One .ics per CTF not over yet, for Apple Calendar and Outlook (button on each card)."""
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


def day_en(s: str) -> str:
    x = date.fromisoformat(s)
    return f"{x:%b} {x.day}, {x.year}"


FORMAT_EN = {"onsite": "on-site", "hybrid": "online quals, on-site final", "online": "online"}


def rss(events: list[dict], today: date) -> str:
    """RSS feed of upcoming CTFs: an RSS reader flags each new CTF added (on-site first)."""
    items = []
    up = [e for e in events if e.get("start") and date.fromisoformat(e.get("end") or e["start"]) >= today]
    up.sort(key=lambda e: (e["format"] == "online", e["start"]))
    for e in up:
        where = ", ".join(dict.fromkeys(x for x in (e.get("city"), e.get("country")) if x and x != "Online")) or "online"
        end = e.get("end") or e["start"]
        bits = [f"{FORMAT_EN.get(e['format'], e['format'])} · {where}",
                f"on {day_en(e['start'])}" if end == e["start"] else f"{day_en(e['start'])} to {day_en(end)}"]
        if e.get("quals_start"):
            bits.append(f"quals on {day_en(e['quals_start'])}")
        if e.get("reg_deadline"):
            bits.append(f"register by {day_en(e['reg_deadline'])}")
        if e.get("visa") == "required":
            bits.append("visa needed")
        if e["format"] != "online" and e.get("travel_covered") in ("yes", "partial"):
            bits.append("travel paid" if e["travel_covered"] == "yes" else "travel help")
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
            f"<title>{NAME}: student CTFs</title>"
            f"<link>{SITE_URL}</link>"
            "<description>On-site and online CTFs open to university students in Morocco</description>"
            "<language>en</language>" + "".join(items) + "</channel></rss>\n")


if __name__ == "__main__":
    main()

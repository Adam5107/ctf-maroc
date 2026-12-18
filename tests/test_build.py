import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import validate  # noqa: E402


def test_events_yaml_is_valid():
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8"))
    assert validate.check(events) == []


def test_validate_catches_errors():
    bad = [{"id": "x", "name": "X", "url": "http://x", "format": "onsite", "city": "Rabat", "country": "Morocco",
            "start": "2027-05-10", "end": "2027-05-09", "confirmed": True, "years": [6], "eligibility": "nope"}]
    msgs = " ".join(validate.check(bad))
    assert "end is before start" in msgs and "years" in msgs and "eligibility" in msgs and "https" in msgs


def test_fold_keeps_lines_short():
    line = "DESCRIPTION:" + "é" * 120
    folded = build.fold(line)
    assert all(len(part.encode()) <= 75 for part in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == line


def test_ctftime_location_parsing(tmp_path, monkeypatch):
    data = {"events": [
        {"id": 1, "title": "A", "start": "2026-12-18T14:00:00+00:00", "finish": "2026-12-18T16:00:00+00:00",
         "onsite": True, "location": "UAE, Dubai", "format": "Jeopardy", "ctftime_url": "https://ctftime.org/event/1/"},
        {"id": 2, "title": "B", "start": "2026-12-19T08:00:00+00:00", "finish": "2026-12-20T19:00:00+00:00",
         "onsite": True, "location": "INSAT University, Tunis, Tunisia", "format": "Jeopardy", "ctftime_url": "https://ctftime.org/event/2/"},
        {"id": 3, "title": "C", "start": "2026-12-19T08:00:00+00:00", "finish": "2026-12-20T08:00:00+00:00",
         "onsite": False, "location": "", "format": "Jeopardy", "ctftime_url": "https://ctftime.org/event/3/"},
    ]}
    (tmp_path / "ctftime.json").write_text(json.dumps(data))
    monkeypatch.setattr(build, "DATA", tmp_path)
    out = {e["name"]: e for e in build.from_ctftime(skip_ids={3})}
    assert out["A"]["city"] == "Dubai" and out["A"]["country"] == "United Arab Emirates"
    assert out["B"]["city"] == "Tunis" and out["B"]["visa"] == "none"
    assert out["A"]["visa"] == "required"
    assert "C" not in out


def test_ics_has_quals_and_final():
    ev = [{"id": "x", "name": "X", "format": "hybrid", "city": "Rabat", "country": "Morocco", "confirmed": True,
           "start": "2027-05-10", "end": "2027-05-11", "quals_start": "2027-04-01", "quals_end": "2027-04-02",
           "reg_deadline": "2027-03-20", "url": "https://x.ma"}]
    text = build.ics(ev)
    assert text.count("BEGIN:VEVENT") == 3
    assert "SUMMARY:Final: X" in text and "Online quals: X" in text
    assert "DTEND;VALUE=DATE:20270512" in text


def test_ctftime_restrictions(tmp_path, monkeypatch):
    base = {"start": "2027-01-10T08:00:00+00:00", "finish": "2027-01-11T08:00:00+00:00",
            "onsite": False, "location": "", "format": "Jeopardy"}
    rows = [("Open", "open"), ("Academic", "students_any"), ("Prequalified", "qualified"), ("High-school", None)]
    data = {"events": [{**base, "id": i, "title": r, "restrictions": r, "ctftime_url": f"https://ctftime.org/event/{i}/"}
                       for i, (r, _) in enumerate(rows, 1)]}
    (tmp_path / "ctftime.json").write_text(json.dumps(data))
    monkeypatch.setattr(build, "DATA", tmp_path)
    out = {e["name"]: e["eligibility"] for e in build.from_ctftime(skip_ids=set())}
    for r, want in rows:
        assert out.get(r) == want


def test_digest_sections():
    import digest
    from datetime import date
    ev = [
        {"name": "Finale X", "format": "hybrid", "city": "Tunis", "country": "Tunisia", "confirmed": True,
         "quals_start": "2027-01-05", "start": "2027-02-10", "end": "2027-02-11", "reg_deadline": "2027-01-02"},
        {"name": "Far", "format": "onsite", "city": "Rabat", "country": "Morocco", "confirmed": False,
         "start": "2027-06-01", "end": "2027-06-01"},
        {"name": "Online one", "format": "online", "confirmed": True, "start": "2027-01-03", "end": "2027-01-04"},
        {"name": "Camp", "format": "onsite", "city": "Rabat", "country": "Morocco", "confirmed": True,
         "start": "2026-12-30", "end": "2027-01-02"},
    ]
    text = digest.digest(ev, date(2027, 1, 1))
    assert "Finale X: by Jan 2" in text
    assert "Jan 5 · Finale X · Online quals" in text and "Feb 10 · Finale X · Final" in text
    assert "Far" not in text
    assert "Jan 3 · Online one" in text
    assert "On now until Jan 2 · Camp" in text
    assert "Nothing planned" in digest.digest([], date(2027, 1, 1))


def test_to_check_lists_estimated_dates_soon():
    from datetime import date
    ev = [{"id": "a", "confirmed": False, "start": date(2027, 1, 20)},
          {"id": "b", "confirmed": True, "start": date(2027, 1, 20)},
          {"id": "c", "confirmed": False, "start": date(2027, 9, 1)},
          {"id": "d", "confirmed": False, "start": date(2027, 9, 1), "quals_start": date(2027, 1, 10)}]
    out = validate.to_check(ev, date(2027, 1, 1))
    assert [w.split(" ")[0] for w in out] == ["a", "d"]
    assert "2027-01-10" in out[1]


def test_to_check_flags_old_checks():
    from datetime import date
    ev = [{"id": "vieux", "confirmed": True, "start": date(2027, 9, 1), "checked": date(2026, 12, 1)},
          {"id": "frais", "confirmed": True, "start": date(2027, 9, 1), "checked": date(2027, 3, 1)}]
    out = validate.to_check(ev, date(2027, 4, 1))
    assert len(out) == 1 and out[0].startswith("vieux")


def test_check_links_helpers():
    import check_links
    ev = [{"id": "a", "url": "https://x.ma", "source": "https://x.ma"}, {"id": "b", "url": "https://y.ma", "reg_url": None}]
    assert check_links.links(ev) == {"https://x.ma": ["a"], "https://y.ma": ["b"]}
    assert check_links.classify(200) == "ok" and check_links.classify(403) == "blocked"
    assert check_links.classify(404) == "dead" and check_links.classify(None) == "unreachable"


def test_ics_reminders():
    ev = [{"id": "x", "name": "X", "format": "hybrid", "city": "Rabat", "country": "Morocco", "confirmed": True,
           "start": "2027-05-01", "end": "2027-05-02", "quals_start": "2027-03-01", "reg_deadline": "2027-02-20"}]
    out = build.ics(ev)
    assert "REFRESH-INTERVAL;VALUE=DURATION:PT12H" in out
    assert out.count("BEGIN:VALARM") == 6  # final 14 and 3 days, quals 7 and 1, deadline 7 and 1
    assert out.count("BEGIN:VEVENT") == out.count("END:VEVENT") == 3
    assert "TRIGGER:-P14D" in out and "TRIGGER:-P1D" in out


def test_final_tbd():
    from datetime import date
    import digest
    base = {"id": "q", "name": "Q", "url": "https://q.ma", "format": "hybrid", "city": "Tangier", "country": "Morocco",
            "start": date(2027, 4, 2), "end": date(2027, 4, 3), "confirmed": False, "years": [1], "eligibility": "open"}
    assert validate.check([{**base, "final_tbd": True}]) == []
    assert validate.check([{**base, "final_tbd": True, "quals_start": date(2027, 3, 1)}])
    out = digest.digest([{**base, "final_tbd": True, "start": "2027-04-02", "end": "2027-04-03"}], date(2027, 3, 20))
    assert "Online quals (final date not announced)" in out
    ics = build.ics([{**base, "final_tbd": True, "start": "2027-04-02", "end": "2027-04-03"}])
    assert "SUMMARY:Online quals: Q" in ics and "TRIGGER:-P14D" not in ics


def test_bool_enum_hint():
    errs = validate.check([{"id": "x", "name": "X", "travel_covered": False}])
    assert any("in quotes" in e for e in errs)


def test_single_ics(tmp_path, monkeypatch):
    from datetime import date
    monkeypatch.setattr(build, "SITE", tmp_path)
    ev = [
        {"id": "futur-ctf", "name": "Futur", "format": "onsite", "city": "Rabat", "country": "Morocco",
         "start": "2030-01-10", "end": "2030-01-11", "confirmed": True, "notes": "", "url": "https://a.b"},
        {"id": "vieux-ctf", "name": "Vieux", "format": "online", "city": "Online", "country": "Online",
         "start": "2020-01-10", "end": "2020-01-11", "confirmed": True},
    ]
    assert build.write_single_ics(ev, date(2026, 12, 17)) == 1
    txt = (tmp_path / "ics" / "futur-ctf.ics").read_text(encoding="utf-8")
    assert "X-WR-CALNAME" not in txt and "REFRESH-INTERVAL" not in txt
    assert "SUMMARY:Futur" in txt and "BEGIN:VALARM" in txt
    assert not (tmp_path / "ics" / "vieux-ctf.ics").exists()


def test_digest_visa_and_place():
    import digest
    from datetime import date
    ev = [
        {"name": "Lausanne CTF", "format": "onsite", "city": "Lausanne", "country": "Switzerland", "confirmed": False,
         "visa": "required", "start": "2027-02-05", "end": "2027-02-06"},
        {"name": "Tunis CTF", "format": "onsite", "city": "Tunis", "country": "Tunisia", "confirmed": True,
         "visa": "none", "start": "2027-01-20", "end": "2027-01-20", "travel_covered": "partial"},
        {"name": "Unclear", "format": "hybrid", "city": "TBA", "country": "TBA", "confirmed": False,
         "visa": "unknown", "quals_start": "2027-01-10", "start": "2027-08-10", "end": "2027-08-12"},
    ]
    text = digest.digest(ev, date(2027, 1, 1))
    assert "Apply for your visa now:\n- Lausanne CTF · Lausanne, Switzerland · Feb 5 (estimated date)" in text
    assert "Tunis CTF ·" not in text.split("Apply for your visa")[1].split("On-site")[0]
    assert "TBA, TBA" not in text and "Online quals · final: place TBA (estimated date)" in text
    assert "- Jan 20 · Tunis CTF · On-site · Tunis, Tunisia · travel help" in text


def test_rss_feed():
    import xml.dom.minidom
    from datetime import date
    evs = [
        {"id": "a", "name": "A & B", "format": "online", "city": "Online", "country": "Online", "start": "2027-01-10", "end": "2027-01-11"},
        {"id": "b", "name": "B", "format": "onsite", "city": "Rabat", "country": "Morocco", "start": "2027-02-01", "end": "2027-02-01", "visa": "none", "checked": "2026-12-17"},
        {"id": "old", "name": "Old", "format": "onsite", "city": "Rabat", "country": "Morocco", "start": "2026-01-01", "end": "2026-01-02"},
    ]
    doc = xml.dom.minidom.parseString(build.rss(evs, date(2026, 12, 17)))
    items = doc.getElementsByTagName("item")
    assert [i.getElementsByTagName("guid")[0].firstChild.data for i in items] == ["b", "a"]
    desc = items[0].getElementsByTagName("description")[0].firstChild.data
    assert "on-site · Rabat, Morocco" in desc and "on Feb 1, 2027" in desc


def test_stale_review():
    from datetime import date
    import stale
    evs = [
        {"id": "fini", "start": "2026-12-01", "end": "2026-12-02", "confirmed": True, "checked": "2026-12-01"},
        {"id": "bientot", "start": "2027-01-10", "confirmed": False, "checked": "2026-12-17"},
        {"id": "vieux", "start": "2027-09-01", "confirmed": True, "checked": "2026-06-01"},
        {"id": "ok", "start": "2027-09-01", "confirmed": False, "checked": "2026-12-17"},
    ]
    rows = stale.review(evs, date(2026, 12, 17))
    assert [(a, b) for a, b, _ in rows] == [("finished", "fini"), ("estimated date", "bientot"), ("old check", "vieux")]


def test_digest_marks_ctftime_onsite_abroad():
    import digest
    from datetime import date
    ev = [
        {"name": "Meetup", "format": "onsite", "city": "Dubai", "country": "United Arab Emirates", "confirmed": True,
         "origin": "ctftime", "start": "2027-01-10", "end": "2027-01-10"},
        {"name": "Rabat CTF", "format": "onsite", "city": "Rabat", "country": "Morocco", "confirmed": True,
         "origin": "ctftime", "start": "2027-01-12", "end": "2027-01-12"},
    ]
    text = digest.digest(ev, date(2027, 1, 1))
    assert "Meetup · On-site · Dubai, United Arab Emirates · seen on CTFtime, check it" in text
    assert "Rabat CTF · On-site · Rabat, Morocco\n" in text


def test_every_ctftime_country_has_a_region_on_the_site():
    """Every country name mapped from CTFtime falls in a region of the site's "Where" filter."""
    import build
    app = (Path(__file__).resolve().parent.parent / "site" / "app.js").read_text(encoding="utf-8")
    region = app[app.index("const REGION"):app.index("const region")].lower()
    for c in set(build.COUNTRY.values()) - {"Morocco"}:
        assert f"'{c.lower()}'" in region or f'"{c.lower()}"' in region, c


def test_events_yaml_matches_editor_schema():
    """data/events.schema.json (editor autocomplete) follows validate.py and accepts the list."""
    import jsonschema
    schema = json.loads((ROOT / "data" / "events.schema.json").read_text(encoding="utf-8"))
    item = schema["items"]
    assert set(item["required"]) == set(validate.REQUIRED)
    for k, ok in validate.ENUMS.items():
        assert set(item["properties"][k]["enum"]) == ok, k
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8"))
    jsonschema.validate(json.loads(json.dumps(events, default=str)), schema)


def test_ctftime_keyword_merges_and_hints(tmp_path, monkeypatch):
    """A CTFtime listing that looks like an estimated entry isn't shown twice, and its date is shown."""
    cur = [
        {"id": "hackday", "name": "HackDay", "ctftime_keyword": "HackDay", "quals_start": "2027-01-22", "start": "2027-03-26", "confirmed": False},
        {"id": "sec", "name": "Securinets", "ctftime_keyword": "securinets", "quals_start": "2027-10-16", "start": "2027-12-18", "confirmed": False},
        {"id": "plain", "name": "Autre", "start": "2027-02-01", "confirmed": False},
    ]
    ctf = [
        {"id": 1, "title": "HackDay 2027 - Qualifications", "start": "2027-01-23T19:00:00+00:00", "finish": "2027-01-25T19:00:00+00:00"},
        {"id": 2, "title": "Securinets CTF Finals 2026", "start": "2026-12-19T08:00:00+00:00", "finish": "2026-12-20T08:00:00+00:00"},
        {"id": 3, "title": "Autre CTF", "start": "2027-02-01T00:00:00+00:00", "finish": "2027-02-02T00:00:00+00:00"},
    ]
    m = build.ctftime_matches(cur, ctf)
    assert set(m) == {"hackday"} and m["hackday"]["id"] == 1  # Securinets 2026 is too far from the 2027 entry
    assert build.norm("Insomni'hack 2027") == "insomnihack2027"
    assert build.has_keyword("MITRE eCTF 2027", "ectf") and not build.has_keyword("pothloe CTF 2026", "ectf")
    assert build.has_keyword("BlackHat MEA CTF Final", "blackhatmea") and build.has_keyword("404CTF 2027", "404ctf")
    assert validate.check([{"id": "x", "ctftime_keyword": "ab"}]) and any("ctftime_keyword" in x for x in validate.check([{"id": "x", "ctftime_keyword": "ab"}]))
    import stale
    rows = stale.announced(cur, ctf)
    assert rows == [("CTFtime listing", "hackday", "\"HackDay 2027 - Qualifications\" on 2027-01-23: update the dates (None)")]


def test_watchlist_reads_the_table():
    md = "# Excluded\n\n| CTF | Why |\n|---|---|\n| X | high school |\n\n## Watchlist\n\nText.\n\n| CTF | What to check | Checked on |\n|---|---|---|\n| Hackfest | No date. | 2026-12-17 |\n| B | C | 2026-12-18 |\n"
    rows = build.watchlist(md)
    assert [r["name"] for r in rows] == ["Hackfest", "B"]
    assert rows[0]["checked"] == "2026-12-17"
    assert build.watchlist("nothing") == []
    assert len(build.watchlist()) >= 5


def test_ics_dtstamp_stable():
    e = {"id": "x", "name": "X", "format": "onsite", "city": "Rabat", "country": "Morocco", "start": "2027-03-01",
         "end": "2027-03-02", "confirmed": True, "checked": "2026-12-18"}
    a = build.ics([e])
    assert "DTSTAMP:20261218T000000Z" in a
    assert a == build.ics([e])

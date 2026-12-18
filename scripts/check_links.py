"""Checks that the links of data/events.yaml (url, source, reg_url) still answer.
A dead link often means the CTF moved to a new site: review it by hand.
Usage: python3 scripts/check_links.py   (never fails CI: exit code 0)"""
import os
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "ctf-maroc-link-check/1.0"}
# Many sites refuse bots (403, 429): listed apart, not counted as dead.
BLOCKED = {401, 403, 405, 429, 503}


def links(events):
    seen = {}
    for e in events:
        for key in ("url", "source", "reg_url"):
            u = e.get(key)
            if isinstance(u, str) and u.startswith("http"):
                ids = seen.setdefault(u, [])
                if e.get("id", "?") not in ids:
                    ids.append(e.get("id", "?"))
    return seen


def classify(code):
    # No answer: site down, or refusing GitHub's servers. Open it by hand before changing the link.
    if code is None:
        return "unreachable"
    if code < 400:
        return "ok"
    return "blocked" if code in BLOCKED else "dead"


def check(url):
    try:
        r = requests.head(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if r.status_code in (405, 403):  # some sites refuse HEAD but accept GET
            r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True, stream=True)
        return r.status_code
    except requests.RequestException:
        return None


def main():
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8")) or []
    rows = []
    for url, ids in sorted(links(events).items()):
        code = check(url)
        if code is None:  # a second chance: many slow sites answer on the second try
            code = check(url)
        state = classify(code)
        if state != "ok":
            rows.append(f"| {state} | {code or 'no answer'} | {', '.join(ids)} | {url} |")
    order = {"dead": 0, "unreachable": 1, "blocked": 2}
    rows.sort(key=lambda r: order.get(r.split(" | ")[0].strip("| "), 3))
    report = ["## Links to review", "", "| State | Code | CTF | Link |", "|---|---|---|---|", *rows] if rows else ["All links answer."]
    text = "\n".join(report)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()

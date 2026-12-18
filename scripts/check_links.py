"""Vérifie que les liens de data/events.yaml (url, source, reg_url) répondent encore.
Un lien mort veut souvent dire que le CTF a changé de site : à revoir à la main.
Usage : python3 scripts/check_links.py   (ne bloque jamais la CI : code de sortie 0)"""
import os
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "ctf-maroc-link-check/1.0"}
# Beaucoup de sites refusent les robots (403, 429) : on les signale à part, sans les compter comme morts.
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
    # Pas de réponse : site en panne, ou qui refuse les serveurs de GitHub. À ouvrir à la main avant de changer le lien.
    if code is None:
        return "injoignable"
    if code < 400:
        return "ok"
    return "bloqué" if code in BLOCKED else "mort"


def check(url):
    try:
        r = requests.head(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if r.status_code in (405, 403):  # certains sites refusent HEAD mais acceptent GET
            r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True, stream=True)
        return r.status_code
    except requests.RequestException:
        return None


def main():
    events = yaml.safe_load((ROOT / "data" / "events.yaml").read_text(encoding="utf-8")) or []
    rows = []
    for url, ids in sorted(links(events).items()):
        code = check(url)
        if code is None:  # une deuxième chance : beaucoup de sites lents répondent au second essai
            code = check(url)
        state = classify(code)
        if state != "ok":
            rows.append(f"| {state} | {code or 'pas de réponse'} | {', '.join(ids)} | {url} |")
    order = {"mort": 0, "injoignable": 1, "bloqué": 2}
    rows.sort(key=lambda r: order.get(r.split(" | ")[0].strip("| "), 3))
    report = ["## Liens à revoir", "", "| État | Code | CTF | Lien |", "|---|---|---|---|", *rows] if rows else ["Tous les liens répondent."]
    text = "\n".join(report)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()

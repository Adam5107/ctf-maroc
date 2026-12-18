# Development

## Where the data comes from

- `data/events.yaml`: hand-checked list (Moroccan CTFs and student CTFs abroad). Dates not announced yet are `confirmed: false`.
- CTFtime API: `scripts/fetch_ctftime.py` fetches the next 180 days, every day.
- `data/excluded.md`: CTFs checked and left out, with the reason.

`scripts/build.py` merges both sources and writes `site/events.json`, `site/calendar.ics`, `site/calendar-onsite.ics`, one `.ics` per CTF in `site/ics/`, `site/feed.xml` and `site/sitemap.xml`.

## Run it locally

```bash
pip install -r requirements.txt
python scripts/fetch_ctftime.py
python scripts/build.py
python -m http.server -d site 8000
```

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
bash scripts/check_all.sh
```

## Deploy

`.github/workflows/update.yml` runs the tests, rebuilds the data every day and publishes `site/` to GitHub Pages. `scripts/stale.py` and `scripts/check_links.py` list entries to update and dead links in the run summary.

## Weekly digest (optional)

`scripts/digest.py` writes `site/digest.txt`. To get it on Telegram every Monday, add the repo secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` (Settings > Secrets and variables > Actions). Without them, nothing is sent.

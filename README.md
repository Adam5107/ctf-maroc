# CTF Morocco

[![Update and deploy](https://github.com/Adam5107/ctf-maroc/actions/workflows/update.yml/badge.svg)](https://github.com/Adam5107/ctf-maroc/actions/workflows/update.yml)

![CTF Morocco: find CTFs you can actually attend](site/og.png)

A calendar of cybersecurity CTFs that university students in Morocco (year 1 to 5) can actually join.
**On-site** competitions come first, in Morocco and abroad. Online CTFs have their own tab.

Live site: https://adam5107.github.io/ctf-maroc/

## What the site does

- The next on-site CTF, with a countdown, and the next one in Morocco.
- A list grouped by month, with search (name, city, club) and filters: on-site (with or without an online qualifier) or online, Morocco, abroad or a region (Africa & Middle East, Europe, Asia, Americas), city, study year, level, no visa, travel help, free.
- On each CTF card: status, format, visa and travel badges, the key facts (quals, deadline, who can play, team size), notes, and buttons to follow it, add it to Google Calendar (quals, final, deadline) or Apple/Outlook (.ics), and share it on WhatsApp.
- “☆ Follow” keeps a CTF in “My CTFs” (saved in your browser, no account), and one button exports all followed CTFs as a single `.ics` file.
- Filters live in the page address: copy it to send “on-site CTFs in Morocco” to your club.
- For CTFs with online quals and an on-site final: both dates, and the status follows the next step.
- A status worked out each time the page opens: on now, quals on now, registration (flagged 14 days before the deadline), soon (30 days), upcoming, finished.
- A “Don't miss” section: registration deadlines closing, online quals starting within 14 days, and visa reminders when an on-site CTF in a visa country starts in 15 to 75 days.
- On each CTF in the Schengen area, the dates between which to apply for the visa (6 months to 15 days before).
- A watchlist at the bottom: CTFs with no date yet or unclear rules for a student from Morocco (table from `data/excluded.md`).
- Two feeds for Google Calendar, with quals, finals and registration deadlines: `calendar.ics` (everything) and `calendar-onsite.ics` (only CTFs with an on-site round). Events carry reminders (Apple Calendar, Thunderbird; Google Calendar ignores reminders on subscribed calendars).
- An RSS feed (`feed.xml`) of upcoming CTFs, on-site first.
- Light and dark themes (follows your system, with a toggle), mobile first.
- Installs on a phone home screen and opens offline with the last version seen.
- schema.org Event data in the page, so search engines can show upcoming CTFs.

## Where the data comes from

| Source | How |
|---|---|
| `data/events.yaml` | Hand-checked list: Moroccan CTFs that come back every year and student CTFs abroad. Dates not announced yet are marked `confirmed: false`. |
| CTFtime API | `scripts/fetch_ctftime.py` fetches the next 180 days, every day. High-school-only CTFs are skipped; “Academic” becomes “Students, any country”, “Prequalified” becomes “By qualification”. A listing that matches an estimated entry (`ctftime_keyword` field) isn't shown twice: its date shows on the entry. |
| Issues and pull requests | Clubs add their events with the “Add a CTF” form. |

`scripts/build.py` merges both sources, removes duplicates and writes `site/events.json`, `site/calendar.ics`, `site/calendar-onsite.ics`, one `.ics` per CTF in `site/ics/`, the RSS feed `site/feed.xml` and `site/sitemap.xml`.

CTFs we checked and left out (high school only, professionals only, or invite only) are in [`data/excluded.md`](data/excluded.md), with the reason.

```mermaid
flowchart LR
  A[data/events.yaml] --> C[scripts/build.py]
  B[CTFtime API] --> F[scripts/fetch_ctftime.py] --> C
  C --> D[site/events.json]
  C --> E[calendar.ics, calendar-onsite.ics, ics/]
  C --> R[feed.xml]
  D --> G[GitHub Pages site]
  D --> H[scripts/digest.py] --> I[Telegram]
```

To keep the list fresh: `scripts/stale.py` lists every day the finished CTFs (move to the next edition), estimated dates coming up and old entries, and `scripts/check_links.py` lists dead links every Monday. Both write to the Action's run summary.

## Weekly digest (Telegram)

`scripts/digest.py` writes `site/digest.txt`: registrations closing within 3 weeks, visas to apply for, on-site CTFs in the next 2 months and online CTFs in the next 2 weeks. The site serves it at `/digest.txt`.

To get it every Monday on Telegram:

1. Create a bot with @BotFather and keep its token.
2. Add the bot to your group or channel, and get the chat id.
3. In the repo: Settings > Secrets and variables > Actions, add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

Without these secrets, the Action sends nothing.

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
bash scripts/check_all.sh           # everything, stops at the first error
```

Or one at a time: `python scripts/validate.py` (data), `python -m pytest -q tests` (build, .ics, CTFtime, links), `node --test tests/status.test.js` (site statuses, filters and follows).

## Deploy

The GitHub Action `.github/workflows/update.yml` runs the tests, then rebuilds the data every day and publishes `site/` to GitHub Pages.

## Contribute

Add or fix a CTF in `data/events.yaml` (fields are described at the top of the file), or open an “Add a CTF” issue. Details in [CONTRIBUTING.md](CONTRIBUTING.md).

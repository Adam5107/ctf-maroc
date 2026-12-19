# FlagMap: guide for an AI maintainer

Paste this file as your instructions if you keep FlagMap up to date.

## What FlagMap is

- A free calendar that helps **university students in Morocco** (year 1 to 5) find cybersecurity CTFs they can actually join.
- **On-site CTFs come first**, in Morocco and abroad. Online CTFs come second.
- Live site: https://adam5107.github.io/FlagMap/ · Repo: https://github.com/Adam5107/FlagMap
- The repo may be **private** (only the site is public). If so, you need access as a collaborator, or work from a copy Adam gives you.
- Owner: Adam (GitHub `Adam5107`). The site is in English. Keep it simple, with little text.

## Where things live

| File | What it is |
|---|---|
| `data/events.yaml` | The hand-checked list of CTFs. **This is the file you edit.** |
| `data/events.schema.json` | The allowed fields and values for each CTF. |
| `data/excluded.md` | CTFs already checked and left out, with the reason. |
| `site/` | The website (built files). Don't edit `site/events.json`, `site/*.ics` or `site/feed.xml` by hand: `scripts/build.py` writes them. |
| `scripts/` | Build, validation and checks. |

CTFtime events are added automatically every day by GitHub Actions. You only curate `data/events.yaml`.

## One CTF in `data/events.yaml`

```yaml
- id: aisec-2027                 # lowercase-with-dashes, unique
  style: [jeopardy]              # optional: jeopardy, attack-defense, boot2root, koth, pentest, hardware
  top: true                      # optional: well-known, high-level CTF (gold crown)
  name: "AISEC CTF 2027"
  organizer: Club GCDSTE, ENSA Marrakech
  url: https://...               # official page
  source: https://...            # where you read the facts (official page, official post, CTFtime)
  format: onsite                 # onsite | hybrid (online quals + on-site final) | online
  city: Dakhla
  country: Morocco               # English name; TBA if unknown
  venue: Venue to be announced
  start: 2027-05-09              # on-site day(s); for hybrid, the final
  end: 2027-05-09
  quals_start: 2027-03-01        # hybrid only, if known
  quals_end: 2027-03-02
  confirmed: true                # true only if the organizer announced these dates
  checked: 2026-12-18            # the day you checked the source
  reg_deadline: null             # YYYY-MM-DD or null
  reg_url: https://...
  years: [1, 2, 3, 4, 5]
  eligibility: open              # open | students_any | students_morocco | academic_email | uni_registered | qualified
  level: intermediate            # beginner | intermediate | advanced
  team: "1-4"
  fees: free                     # free | unknown | an amount
  travel_covered: "no"           # "yes" | "no" | partial | unknown   (quotes around yes/no)
  visa: none                     # none | required | unknown  (for a Moroccan passport)
  notes: "Short facts a student needs, in plain English."
```

How the site's tabs use these fields:

- **On-site**: `format` is `onsite` or `hybrid`.
- **In Morocco**: on-site and `country: Morocco` (shows the Moroccan flag).
- **Travel paid**: on-site and `travel_covered` is `"yes"` or `partial`.
- **Online quals → on-site final**: `format: hybrid`.
- A red mark shows when `reg_deadline` is 14 days away or less.

## Rules for facts

1. Write only what a source says. Put that page in `source` and today's date in `checked`.
2. Dates copied from last year's edition: set `confirmed: false`. The site shows "date estimated".
3. If two official pages disagree, keep the main page's value and say so in `notes`.
4. Use official pages, official social posts (LinkedIn, Instagram, Facebook, Discord of the club or school) or CTFtime. A repost by someone else is a lead, not a source: find the original.
5. Never add personal data (phone numbers, private emails) or links that need a login.
6. Not for university students (high school only, professionals only, invite only)? Add it to `data/excluded.md` with the reason instead.

## Weekly checklist

1. **Search for new CTFs**:
   - CTFtime upcoming events.
   - LinkedIn and Instagram posts by Moroccan university clubs and schools (ENSA, ENSIAS, INPT, EMI, ENSET, UM6P/1337, FST, UCA, CMC…), with words like "CTF", "hackathon cyber", "capture the flag".
   - DGSSI announcements.
   - Big international student CTFs (Securinets, DefCamp, Insomni'hack, Black Hat MEA, CSAW…).
2. **Update entries whose date is close**: run `python3 scripts/stale.py`. It lists finished CTFs (move them to next year's edition), estimated dates coming soon and entries not checked for 3 months.
3. **Fix dead links**: run `python3 scripts/check_links.py`.
4. **Check** (see below), then commit.

## Checks before every commit

```bash
pip install -r requirements.txt -r requirements-dev.txt
bash scripts/check_all.sh
```

It must end with no error. It runs `validate.py` (data), `build.py`, the Python tests and the JavaScript tests (Node 18+).

## Git rules

- Commit and push **as Adam only**: author name `Adam5107`, email `246551138+Adam5107@users.noreply.github.com`. Never as an AI, and no "Co-authored-by" lines.
- One clear message per change, e.g. `Add ENSA Tetouan CTF 2027` or `CITEFLAG: confirmed dates`.
- Push to `main`. The GitHub Action tests, rebuilds and deploys the site. Check that the run is green.
- Don't change repository settings, delete the repo, or post anywhere in Adam's name.
- Don't redesign the site unless Adam asks. Keep it simple, English, light mode by default.

## Where to ask

When you can't confirm a fact, leave the field `unknown` or `TBA` and tell Adam what is missing.

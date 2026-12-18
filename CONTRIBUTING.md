# Add or fix a CTF

Thanks! The calendar lives on clubs and students who report their CTFs.

## The easy way

Open an “Add a CTF” issue on GitHub and fill in the form. Someone will add it.

## With a pull request

First, check `data/excluded.md`: CTFs already checked and left out are there, with the reason.

To see what needs updating: `python3 scripts/stale.py` lists finished CTFs (move to the next edition), estimated dates less than 45 days away and entries not checked for 3 months. CI also writes it to the run summary every day.

1. Add a block to `data/events.yaml`. Fields are described at the top of the file. With VS Code and Red Hat's YAML extension, `data/events.schema.json` suggests fields and allowed values as you type.
2. Always add a `source`: the organizer's page, an official post or the CTFtime page.
3. If the dates come from the previous edition, set `confirmed: false`. The site then shows “Estimated date”.
4. For a CTF with online quals and an on-site final, set `format: hybrid`, the quals dates in `quals_start` / `quals_end`, and the final in `start` / `end`. If the final date isn't announced yet, put the quals in `start` / `end` and add `final_tbd: true`.
5. If the CTF is also on CTFtime, add `ctftime_id` to avoid duplicates. For an edition not announced yet, use `ctftime_keyword` instead (a word of the CTFtime title, e.g. `hackday`): when the listing comes out, it's merged with the entry, the site shows its date next to the estimated one, and `scripts/stale.py` tells you to update the entry.
6. When you check the info at the source, put today's date in `checked`. The site shows it with the source link.
7. Write `country` in English (Morocco, France, Tunisia...), and `TBA` for a city or country not announced yet.
8. Check before you send:

```
bash scripts/check_all.sh
```

The script runs `validate.py`, `build.py`, `digest.py`, the Python tests and the JavaScript tests (Node 18 or later), and stops at the first error.

`validate.py` rejects errors (dates backwards, missing field, link without https) and lists estimated dates to confirm within 60 days.

## What we keep

- CTFs a university student in Morocco, year 1 to 5, can join.
- On-site CTFs first, in Morocco and abroad. Online CTFs are welcome too.
- Not competitions only for professionals or high school students.

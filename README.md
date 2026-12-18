# CTF Maroc

[![Mise à jour et déploiement](https://github.com/Adam5107/ctf-maroc/actions/workflows/update.yml/badge.svg)](https://github.com/Adam5107/ctf-maroc/actions/workflows/update.yml)

![CTF Maroc : les CTF où tu peux aller, au Maroc et ailleurs](site/og.png)

Calendrier des CTF ouverts aux étudiants marocains, de la 1re à la 5e année.
Priorité aux compétitions **sur place**, au Maroc et à l'étranger. Les CTF online sont dans un filtre à part.

## Ce que fait le site

- Le prochain CTF sur place, avec le compte à rebours.
- Une liste par mois, avec une recherche (nom, ville, club) et des filtres : sur place (avec ou sans quals) ou online, Maroc, étranger ou région (Afrique et Moyen-Orient, Europe, Asie, Amériques), ville, année d'études, niveau, sans visa, aide au voyage (logement ou voyage payé pour les finalistes), gratuit.
- Par CTF : des liens « + Google Agenda » (quals, finale, date limite), un fichier .ics pour Apple Agenda ou Outlook, et un message prêt à partager sur WhatsApp.
- « ☆ Suivre » sur un CTF pour le garder dans « Mes CTF » (enregistré dans ton navigateur, sans compte), puis un bouton pour mettre tous tes CTF suivis dans ton agenda en un seul fichier `.ics`.
- Les filtres restent dans l'adresse de la page : copie-la pour envoyer « CTF sur place au Maroc » à ton club.
- Pour les CTF avec quals online puis finale sur place : les deux dates, et le statut suit la prochaine étape.
- Un statut calculé à chaque ouverture de la page : en cours, quals en cours, inscription (alerte à 14 jours de la date limite), bientôt (30 jours), à venir, terminé.
- Un rappel visa en haut de la page quand un CTF sur place dans un pays à visa (France, Suisse…) commence dans 15 à 75 jours.
- Sur chaque CTF dans l'espace Schengen, les dates entre lesquelles déposer la demande de visa (de 6 mois à 15 jours avant).
- En haut de la page, la liste de toutes les dates limites d'inscription à venir, la plus proche d'abord, avec le lien pour s'inscrire.
- En bas de la page, les CTF « à surveiller » : sans date annoncée ou aux règles floues pour un étudiant marocain (tableau tiré de `data/exclus.md`).
- Un rappel quand les quals online d'un CTF à finale sur place commencent dans 14 jours ou moins : c'est l'étape qui donne accès à la finale.
- Deux flux à ajouter dans Google Agenda, avec les quals, les finales et les dates limites d'inscription : `calendar.ics` (tout) et `calendar-sur-place.ics` (seulement les CTF avec une épreuve sur place). Les événements ont des rappels (Apple Agenda, Thunderbird ; Google Agenda ignore les rappels d'un agenda abonné).
- Un flux RSS (`feed.xml`) des CTF à venir, sur place d'abord : un lecteur RSS signale chaque nouveau CTF ajouté.
- S'installe sur l'écran d'accueil du téléphone et s'ouvre sans réseau, avec la dernière version vue.
- Des données schema.org (Event) dans la page, pour que Google puisse afficher les CTF à venir dans ses résultats.

## D'où viennent les données

| Source | Comment |
|---|---|
| `data/events.yaml` | Liste tenue à la main : CTF marocains qui reviennent chaque année et CTF étudiants à l'étranger. Les dates non annoncées sont marquées `confirmed: false`. |
| API CTFtime | `scripts/fetch_ctftime.py` récupère les 180 prochains jours, chaque jour. Les CTF réservés aux lycéens sont ignorés ; « Academic » devient « Étudiants », « Prequalified » devient « Sur qualification ». Une annonce qui correspond à une fiche estimée (champ `ctftime_keyword`) n'est pas affichée deux fois : sa date apparaît sur la fiche. |
| Issues et pull requests | Les clubs ajoutent leurs events avec le formulaire « Ajouter un CTF ». |

`scripts/build.py` fusionne les deux sources, enlève les doublons et écrit `site/events.json`, `site/calendar.ics`, `site/calendar-sur-place.ics`, un `.ics` par CTF dans `site/ics/`, le flux RSS `site/feed.xml` et `site/sitemap.xml`.

Les CTF vérifiés et laissés de côté (réservés aux lycéens, aux pros ou à des équipes choisies) sont dans [`data/exclus.md`](data/exclus.md), avec la raison.

```mermaid
flowchart LR
  A[data/events.yaml] --> C[scripts/build.py]
  B[API CTFtime] --> F[scripts/fetch_ctftime.py] --> C
  C --> D[site/events.json]
  C --> E[calendar.ics, calendar-sur-place.ics, ics/]
  C --> R[feed.xml]
  D --> G[Site GitHub Pages]
  D --> H[scripts/digest.py] --> I[Telegram]
```

Pour garder la liste à jour : `scripts/stale.py` liste chaque jour les CTF terminés (à passer à l'édition suivante), les dates estimées qui arrivent et les fiches anciennes, et `scripts/check_links.py` liste chaque lundi les liens morts (404 d'abord, puis les sites qui ne répondent pas aux serveurs de GitHub : à ouvrir à la main avant de changer le lien). Les deux écrivent dans le résumé de l'Action.

## Résumé de la semaine (Telegram)

`scripts/digest.py` écrit `site/digest.txt` : les inscriptions qui ferment dans 3 semaines, les visas à demander, les CTF sur place des 2 prochains mois (avec l'aide au voyage quand il y en a, et « à vérifier » pour ceux vus seulement sur CTFtime) et les CTF online des 2 prochaines semaines. Le site le publie à `/digest.txt`.

Pour le recevoir chaque lundi sur Telegram :

1. Crée un bot avec @BotFather et garde son token.
2. Ajoute le bot à ton groupe ou ta chaîne, et récupère l'id du chat.
3. Dans le dépôt : Settings > Secrets and variables > Actions, ajoute `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID`.

Sans ces secrets, l'Action n'envoie rien.

## Lancer en local

```bash
pip install -r requirements.txt
python scripts/fetch_ctftime.py
python scripts/build.py
python -m http.server -d site 8000
```

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
bash scripts/check_all.sh           # tout, et s'arrête à la première erreur
```

Ou une par une : `python scripts/validate.py` (données), `python -m pytest -q tests` (build, .ics, CTFtime, liens), `node --test tests/status.test.js` (statuts, filtres et favoris du site).

## Déploiement

La GitHub Action `.github/workflows/update.yml` lance les tests, puis chaque jour refait les données et publie `site/` sur GitHub Pages (seulement quand le repo est public).

## Contribuer

Ajoute ou corrige un CTF dans `data/events.yaml` (les champs sont décrits en haut du fichier), ou ouvre une issue « Ajouter un CTF ». Le détail est dans [CONTRIBUTING.md](CONTRIBUTING.md).

## In English

CTF Maroc is a calendar of Capture The Flag competitions that Moroccan university students (1st to 5th year) can actually join, with on-site events first: national CTFs in Morocco and international ones abroad. For each CTF it shows who can play, the qualifier and final dates, whether a Moroccan needs a visa and when to apply, and whether travel is covered.

How it works: a hand-checked YAML list (`data/events.yaml`, validated by `scripts/validate.py`) is merged every day by a GitHub Action with upcoming events from the CTFtime API. `scripts/build.py` writes a static site (vanilla JS, no framework), two iCalendar feeds with reminders, one `.ics` per event, an RSS feed and a weekly digest that can be posted to Telegram. The site works offline as an installable web app. Python and Node tests run in CI before every deploy to GitHub Pages.

# CTF Maroc

Calendrier des CTF ouverts aux étudiants marocains, de la 1re à la 5e année.
Priorité aux compétitions **sur place**, au Maroc et à l'étranger. Les CTF online sont dans un filtre à part.

## Ce que fait le site

- Le prochain CTF sur place, avec le compte à rebours.
- Une liste par mois, avec filtres : sur place ou online, Maroc ou étranger, ville, année d'études, niveau, sans visa.
- Un statut calculé chaque jour : en cours, inscription (et alerte à 14 jours de la date limite), bientôt (30 jours), à venir, terminé.
- Un flux `calendar.ics` à ajouter dans Google Calendar, avec les dates limites d'inscription.

## D'où viennent les données

| Source | Comment |
|---|---|
| `data/events.yaml` | Liste tenue à la main : CTF marocains qui reviennent chaque année et CTF étudiants à l'étranger. Les dates non annoncées sont marquées `confirmed: false`. |
| API CTFtime | `scripts/fetch_ctftime.py` récupère les 180 prochains jours, chaque jour. |
| Issues et pull requests | Les clubs ajoutent leurs events avec le formulaire « Ajouter un CTF ». |

`scripts/build.py` fusionne les deux sources, enlève les doublons et écrit `site/events.json` et `site/calendar.ics`.

## Lancer en local

```bash
pip install -r requirements.txt
python scripts/fetch_ctftime.py
python scripts/build.py
python -m http.server -d site 8000
```

## Déploiement

La GitHub Action `.github/workflows/update.yml` tourne chaque jour, refait les données et publie `site/` sur GitHub Pages.

## Contribuer

Ajoute ou corrige un CTF dans `data/events.yaml` (les champs sont décrits en haut du fichier), ou ouvre une issue « Ajouter un CTF ».

# Ajouter ou corriger un CTF

Merci ! Le calendrier vit grâce aux clubs et aux étudiants qui signalent leurs CTF.

## Le plus simple

Ouvre une issue « Ajouter un CTF » sur GitHub et remplis le formulaire. Quelqu'un l'ajoutera.

## Par pull request

Avant tout, regarde `data/exclus.md` : les CTF déjà vérifiés et laissés de côté y sont, avec la raison.

Pour savoir quoi mettre à jour : `python3 scripts/stale.py` liste les CTF terminés (à passer à l'édition suivante), les dates estimées qui arrivent dans moins de 45 jours et les fiches pas vérifiées depuis 3 mois. La CI l'écrit aussi chaque jour dans le résumé du run.

1. Ajoute un bloc dans `data/events.yaml`. Les champs sont décrits en haut du fichier. Avec VS Code et l'extension YAML de Red Hat, `data/events.schema.json` propose les champs et les valeurs permises pendant que tu écris.
2. Mets toujours une `source` : la page de l'organisateur, un post officiel ou la fiche CTFtime.
3. Si les dates viennent de l'édition précédente, mets `confirmed: false`. Le site affiche alors « Date estimée ».
4. Pour un CTF avec des quals online puis une finale sur place, mets `format: hybrid`, les dates des quals dans `quals_start` / `quals_end`, et celles de la finale dans `start` / `end`. Si la date de la finale n'est pas encore annoncée, mets les quals dans `start` / `end` et ajoute `final_tbd: true`.
5. Si le CTF est aussi sur CTFtime, ajoute `ctftime_id` : on évite ainsi les doublons. Pour une édition pas encore annoncée, mets plutôt `ctftime_keyword` (un mot du titre CTFtime, ex. `hackday`) : quand l'annonce sort, elle est fusionnée avec la fiche, le site montre sa date à côté de la date estimée, et `scripts/stale.py` te dit de mettre la fiche à jour.
6. Quand tu vérifies les infos à la source, mets la date du jour dans `checked`. Le site l'affiche avec le lien vers la source.
7. Vérifie avant d'envoyer :

```
bash scripts/check_all.sh
```

Le script lance `validate.py`, `build.py`, `digest.py`, les tests Python et les tests JavaScript (Node 18 ou plus), et s'arrête à la première erreur.

`validate.py` refuse les erreurs (dates à l'envers, champ manquant, lien sans https) et liste les dates estimées à confirmer dans les 60 jours.

## Ce qu'on garde

- Les CTF où un étudiant marocain, de la 1re à la 5e année, peut participer.
- Surtout les CTF sur place, au Maroc et à l'étranger. Les CTF online sont aussi les bienvenus.
- Pas les compétitions réservées aux professionnels ou aux lycéens.

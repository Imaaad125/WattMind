# Données WattMind

| Fichiers | Origine et utilisation |
|---|---|
| EXP002/train.csv, validation.csv, test.csv | Simulation des scénarios électriques. Respectivement 14 000, 3 000 et 3 000 fenêtres. Foyers disjoints 100–113, 114–116 et 117–119. edge.csv regroupe les trois partitions. Conserver l’ordre temporel par foyer et session. |
| EXP005/fresh_synthetic.csv | 10 000 fenêtres de dix nouveaux foyers synthétiques, graine 20261229, après gel d’EXP005. Même générateur, aucune acquisition physique. |
| EXP001/ | Données et comparaisons du modèle baseline historique. Les profils horaires synthétiques sont distincts du foyer UCI. |
| EXP002/uci_hourly.csv | Données électriques réelles d’un seul foyer. 32 783 observations horaires complètes après création des retards. 7 058 observations de test. |
| EXP002/test_predictions.csv, uci_predictions.csv, *_metrics.csv | Sorties conservées, séparées des variables d’entraînement. Les prédictions supplémentaires et les contrôles d’export sont dans 03_Simulation/evidence. |

## Variables

Une ligne de détection représente une fenêtre d’une seconde. split est la partition, home le foyer synthétique, session la séquence et ts_utc l’horodatage. vrms_v (V), irms_a (A), power_w (W) et temp_c (°C) sont les quatre mesures. power_w utilise un facteur de puissance de 0,9. event donne la cause injectée (normal, overload, spike, heat, sag) et anomaly vaut 1 pour tout événement anormal. Les caractéristiques temporelles utilisent les fenêtres précédentes et redémarrent à chaque session. Les étiquettes ne sont pas des entrées du modèle.

Dans le fichier UCI, la première colonne est l’horodatage original, Wh l’énergie active horaire, hour/weekday/month les variables calendaires et lag1/2/3/24/48/168 l’énergie Wh des heures antérieures. Une heure complète contient 60 puissances moyennes minutées en kW. La somme multipliée par 1000/60 donne les Wh. Les années avant 2009 servent à l’entraînement, 2009 à la validation et la période ultérieure au test.

## Génération et droits

Depuis ce dossier, utiliser un nouveau répertoire cible pour chaque commande. Les CSV validés sont déjà fournis.

    python generate_exp002.py /chemin/nouveau-exp002
    python preprocess_uci.py /chemin/nouveau-uci /chemin/uci.zip

Le second script vérifie le SHA-256 d’origine avant lecture. La commande python generate_exp002.py --fresh /chemin/nouveau-exp005 reproduit uniquement les dix foyers réservés à partir de la même recette que experiments/EXP005/run.py. Ne pas relancer un entraînement pour consulter les résultats.

**Source UCI et attribution.** G. Hébrail et A. Bérard, *Individual Household Electric Power Consumption*, UCI Machine Learning Repository, DOI 10.24432/C58K54. Licence CC BY 4.0. La conversion en Wh, les retards et les partitions sont des transformations du projet. [Fiche et téléchargement](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption) · [Licence](https://creativecommons.org/licenses/by/4.0/).

Les données synthétiques, scripts et modèles WattMind proviennent du projet de l’équipe. Aucune licence de redistribution publique propre au projet n’a été identifiée dans la copie source. L’équipe doit confirmer les droits avant toute publication sous une licence ouverte. Les dépendances tierces conservent leurs licences.

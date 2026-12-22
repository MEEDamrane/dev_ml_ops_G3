# Suivi des sprints Data Engineering

## Sprint 1 - termine

- Audit du code, des tests et du rapport: termine.
- Tests initiaux: 8/8 passes le 17 decembre 2026.
- Dataset, cible, unite et risques de fuite: documentes.
- Configuration et architecture: implementees.

## Sprint 2 - termine

- Acquisition BDG2 reproductible: implementee.
- Ingestion CSV/Parquet et lots: implementee.
- Nettoyage, jointures, Pandera, Parquet et rapport JSON: implementes.
- Tests data quality: implementes. Validation finale: 16/16 tests passes le 17 decembre 2026.
- Execution BDG2 reelle: 175 440 mesures candidates, 140 754 observations finales, 10 batiments, periode du 2 janvier 2016 13:00 au 31 decembre 2017 23:00.
- Validation Pandera passee; 0 ligne sans metadonnees, 0 ligne sans meteo, 281 valeurs atypiques IQR signalees et conservees.
- Les statistiques detaillees restent dans `data/processed/quality_report.json` et sont regenerees a chaque execution.

## Sprint 3 - valide le 17 decembre 2026

Parquet et rapport Pandera regeneres par les scripts existants. Notebook execute sur le train, dix figures EDA, dictionnaire de variables, decoupage par jour et tests anti-fuite disponibles.

## Sprint 4 — validé le 17 décembre 2026

Les sept régressions ont été comparées, dont XGBoost 3.4.1. Recherche temporelle pour Random Forest, XGBoost et LightGBM. Random Forest retenue en validation. Gain de 15,07 % en MAE et couverture de 80,28 % sur le test. Les 1 050 journées bâtiment ont 24 sorties chacune. Les 27 tests passent sous Python 3.12.10 avec 203 avertissements concernant le retard hebdomadaire absent dans certains plis synthétiques et les noms des variables LightGBM. La simulation de planning relève d’un autre lot.

Voir [le rapport](choix-modele.md) et [la fiche du modèle](model_card.md).

## Sprint 5 - code livre le 22 decembre 2026, validation sur donnees reelles a faire

Suivi, registre, promotion et rollback implementes. Verifies avec des donnees synthetiques
(tests automatises et serveur HTTP local, Linux). Aucun resultat BDG2 ni champion reel.

## Sprint 6 - code livre le 22 decembre 2026, execution reelle a faire

DVC initialise, pipeline `dvc.yaml` verifie de bout en bout sur donnees synthetiques.
Restent sur un poste de l'equipe : `dvc repro` avec BDG2, `dvc.lock`, `dvc push`, scripts PowerShell.

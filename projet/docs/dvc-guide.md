# Guide DVC (Sprint 6)

## Mise en place (une fois par poste, depuis `projet/`)

```powershell
.\scripts\setup_dvc.ps1                              # C:\dvc-stockage\energyflow
.\scripts\setup_dvc.ps1 -Remote "D:\mon\stockage"    # autre chemin
```

Le chemin est ecrit dans `.dvc/config.local`, jamais dans Git. Un remote sur un disque local
n'est pas partage : pour l'equipe, pointer vers un dossier reseau commun.

## Pipeline

`ingest -> validate -> prepare -> features -> train -> evaluate -> register`

```powershell
.\scripts\start_mlflow.ps1       # autre terminal
dvc repro
dvc status
dvc dag
dvc metrics show
dvc metrics diff
dvc params diff
dvc exp show
dvc push
dvc pull
python scripts/validate_pipeline.py
```

## Premiere execution

`dvc.lock` n'est pas encore versionne : il n'a pas pu etre produit avec les donnees reelles.
Apres le premier `dvc repro` reussi :

```powershell
git add dvc.lock reports/evaluation.json reports/decision.json
git commit -m "feat(dvc): lock first reproducible run"
dvc push
```

`ingest` utilise `persist: true` : des CSV deja presents (acquisition manuelle) sont conserves.
`dvc repro` ne verifie pas si la source distante BDG2 a change.

Revenir a une version : `git checkout <commit>` puis `dvc checkout` (ou `dvc pull`).

## Parametres

`params.yaml` est lu par `config.py`. Les retards (1, 24, 48, 168) et fenetres (24, 168) restent
dans `features.py` : les noms de colonnes en dependent aussi dans `data.py` et `baselines.py`.
Modifier ce code relance les stages concernes. Les variables `BDG2_*` priment sur `params.yaml`
mais DVC ne les voit pas : ne pas les definir lors d'un `dvc repro`.

## Limites de reproductibilite

- XGBoost et LightGBM utilisent 2 threads : ecarts numeriques possibles entre machines.
- Durees, identifiants de run et `quality_report.json` changent a chaque execution ;
  un `dvc repro --force` change donc les empreintes meme si les scores sont identiques.
- `train.py` recalcule les variables en memoire ; `features.parquet` est un artefact d'audit.
- `evaluate` reecrit aussi les figures et CSV de `artifacts/`, suivis par Git.
- `register` ecrit dans le registre MLflow local. S'il est efface, relancer
  `dvc repro --force train`.

## Licence des donnees

BDG2 v1.0, DOI 10.5281/zenodo.3887306. Verifier la licence avant toute redistribution,
y compris sur un remote DVC partage.

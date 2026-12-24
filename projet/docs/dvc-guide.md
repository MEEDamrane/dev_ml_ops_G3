# Guide DVC (Sprint 6)

## Telecharger depuis Google Drive (depuis `projet/`)

```powershell
pip install -r requirements.txt      # installe aussi dvc-gdrive
dvc pull                             # demande cle-drive.json dans projet/
```

Le remote par defaut, `drive`, est decrit dans `.dvc/config` et pointe vers le
[dossier Drive du projet](https://drive.google.com/drive/folders/1LPvMJiizJBXtKkmrscFd0uGjjQGl4O0H).

| Contenu | Suivi par |
|---|---|
| `data/`, `models/`, `reports/raw_validation.json` | `dvc.yaml` et `dvc.lock` |
| `mlflow_data/` (base SQLite et artefacts) | `mlflow_data.dvc` |

Il n'y a pas de `data.dvc` : ces fichiers sont deja des sorties du pipeline, et DVC refuse de suivre
deux fois le meme fichier.

`cle-drive.json` est la cle d'un compte de service Google qui a un acces en lecture seule au dossier. Le lien du
dossier permet de le consulter dans un navigateur, mais DVC a besoin de cette cle. Elle ne va jamais dans Git.

Si `mlflow_data/` a change sur le poste (serveur lance, promotion), `dvc pull` demande avant de le remplacer :
arreter le serveur MLflow, copier le dossier ailleurs, puis `dvc pull --force`.

Un remote local deja configure (`setup_dvc.ps1`) reste prioritaire : utiliser alors `dvc pull -r drive`.

### Creer la cle (proprietaire du dossier, une seule fois)

1. Sur https://console.cloud.google.com, creer un projet et activer « Google Drive API ».
2. « IAM et administration », « Comptes de service » : creer un compte, sans role.
3. Onglet « Cles » de ce compte : ajouter une cle JSON et la renommer `cle-drive.json`.
4. Dans Drive, partager le dossier en lecture avec l'adresse du compte de service.

### Publier une nouvelle version

Un compte de service ne peut pas ecrire dans un Drive personnel. Apres `dvc add mlflow_data` ou `dvc repro` :

```powershell
dvc remote add --local copie C:\dvc-stockage\drive
dvc push -r copie
```

Dans Drive, ajouter les nouveaux fichiers de `C:\dvc-stockage\drive\files\md5` aux memes emplacements,
puis valider `dvc.lock` et `mlflow_data.dvc` dans Git.

## Stockage local (facultatif, une fois par poste, depuis `projet/`)

```powershell
.\scripts\setup_dvc.ps1                              # C:\dvc-stockage\energyflow
.\scripts\setup_dvc.ps1 -Remote "D:\mon\stockage"    # autre chemin
```

Le chemin est ecrit dans `.dvc/config.local`, jamais dans Git. Un remote sur un disque local
n'est pas partage : l'equipe utilise le remote `drive`.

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

## Etat verrouille

`dvc.lock` a ete produit avec BDG2 le 22 decembre 2026 (10 batiments, 140 754 observations).
`reports/evaluation.json` et `reports/decision.json` sont suivis par Git.

## Acquisition des donnees et panne DNS

L'echec precedent venait du reseau de l'environnement d'execution : l'hote
`media.githubusercontent.com` n'y etait pas resolu. L'adresse est correcte et repond (HTTP 200).
Diagnostic sur un poste : `Resolve-DnsName media.githubusercontent.com`.

Acquisition manuelle : ouvrir chaque adresse dans un navigateur (prefixe
`https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/`),
enregistrer le fichier dans `data/raw/`, puis relancer `dvc repro`.

| Fichier | Adresse | Octets | SHA-256 |
|---|---|---:|---|
| `electricity_cleaned.csv` | `data/meters/cleaned/electricity_cleaned.csv` | 174 977 911 | `b6ffc9b4dfcefe5c753594730a08ae822b0d50fec6815abb8f185591e6c630a3` |
| `metadata.csv` | `data/metadata/metadata.csv` | 272 024 | `992d0b29f24f96ad4332bc4dbb534b7bdd7dd2689aad093f94e93068ecddca02` |
| `weather.csv` | `data/weather/weather.csv` | 19 457 782 | `a8189f1c6acdf3b9933a9e6354b8e7c1278cd56a7075929623a17565d44f04bd` |

Controle : `Get-FileHash data\raw\*.csv`. Les empreintes sont celles des pointeurs Git LFS officiels.
Un telechargement non conforme est refuse. Des fichiers deja presents mais differents sont acceptes
(tests, sous-ensembles) et marques `non-BDG2` dans `reports/raw_validation.json` et dans MLflow.

Schema constate : 17 544 heures consecutives (2016-2017), 1 578 compteurs electriques, tous decrits
dans les metadonnees, aucune valeur negative. Unite : kWh, conversion depuis les kBTU deja faite
par BDG2 pour le site Panther.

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
- `train.py` recalcule les variables en memoire (0,4 s) car le decoupage est fige avant leur creation.
  `features.parquet` leur est strictement identique : le stage `train` le verifie et echoue sinon.
- `evaluate` reecrit aussi les figures et CSV de `artifacts/`, suivis par Git.
- Le registre MLflow est hors de DVC : `dvc status` reste « a jour » s'il est vide ou efface.
  Controler avec `python scripts/validate_pipeline.py --registry` ; sinon `dvc repro --force train`
  puis `dvc repro`.
- Modifier un module de `monprojet/` non liste dans `dvc.yaml` (exemple : `promotion.py`) ne relance pas
  `train`, mais la promotion exige le code de l'entrainement : relancer `dvc repro --force train`.
- Apres un `dvc repro`, `git checkout artifacts` annule les ecarts d'arrondi (1e-16) des figures.

## Licence des donnees

BDG2 v1.0, DOI 10.5281/zenodo.3887306. La fiche Zenodo indique CC BY 4.0, le fichier LICENSE du depot
GitHub CC BY-SA 4.0. Citer la source dans tous les cas et, par prudence, appliquer CC BY-SA 4.0 a toute
redistribution, y compris par un remote DVC partage.

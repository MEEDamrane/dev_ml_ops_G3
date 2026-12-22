"""Model Registry : enregistrement, consultation, telechargement et chargement."""
from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import mlflow
import pandas as pd
from mlflow.exceptions import MlflowException

from monprojet import config
from monprojet.mlops import tracking

CANDIDATE, CHAMPION = "candidate", "champion"
CACHE_DIR = config.ROOT / "models" / "registry_cache"


def register(run_id: str):
    """Enregistre le modele d'un run (une seule version par run) et pose l'alias candidate."""
    api, name = tracking.client(), tracking.model_name()
    version = next((v for v in list_versions() if v.run_id == run_id), None)
    if version is None:
        run = api.get_run(run_id)
        version = mlflow.register_model(run.data.tags["model_uri"], name)
        for key in ("data_sha256", "git_commit", "git_dirty", "code_sha256", "algorithm"):
            api.set_model_version_tag(name, version.version, key, run.data.tags[key])
        api.set_model_version_tag(name, version.version, "source_run_id", run_id)
    api.set_registered_model_alias(name, CANDIDATE, version.version)
    return api.get_model_version(name, version.version)


def list_versions() -> list:
    api = tracking.client()
    found = api.search_model_versions(f"name='{tracking.model_name()}'")
    return sorted((api.get_model_version(v.name, v.version) for v in found), key=lambda v: int(v.version))


def get_version(version: str | int):
    try:
        return tracking.client().get_model_version(tracking.model_name(), str(version))
    except MlflowException as error:
        raise ValueError(f"Version {version} introuvable dans {tracking.model_name()}") from error


def alias_version(alias: str):
    """Version portant l'alias, ou None. Les pannes du serveur remontent."""
    for item in list_versions():
        if alias in item.aliases:
            return item
    return None


def run_metrics(version) -> dict:
    return tracking.client().get_run(version.run_id).data.metrics


def compare(versions: list | None = None) -> pd.DataFrame:
    rows = []
    for item in versions or list_versions():
        metrics = run_metrics(item)
        rows.append({"version": item.version, "aliases": ",".join(item.aliases),
                     "algorithm": item.tags.get("algorithm"),
                     "data": item.tags.get("data_sha256", "")[:12],
                     **{k: metrics.get(k) for k in ("val_mae", "test_mae", "test_coverage")}})
    return pd.DataFrame(rows)


def download(version: str | int, destination: Path) -> Path:
    """Telecharge les artefacts complets d'une version precise et retourne le dossier bundle."""
    item = get_version(version)
    Path(destination).mkdir(parents=True, exist_ok=True)
    return Path(mlflow.artifacts.download_artifacts(
        run_id=item.run_id, artifact_path="bundle", dst_path=str(destination)))


@dataclass(frozen=True)
class ApprovedModel:
    """Contrat fourni a l'API (personne 4)."""
    version: int
    model: object
    directory: Path
    input_schema: dict
    output_schema: list
    metrics: dict

    def forecast_day(self, history: pd.DataFrame, day) -> pd.DataFrame:
        from monprojet.predict import forecast_day
        return forecast_day(history, day, models_dir=self.directory)


def load_model(version: str | int | None = None, cache_dir: Path | None = None) -> ApprovedModel:
    """Sans argument : charge le champion. Ne se replie jamais sur un fichier local."""
    item = alias_version(CHAMPION) if version is None else get_version(version)
    if item is None:
        raise LookupError("Aucun modele champion : promouvoir une version d'abord.")
    # Un dossier propre par run evite de melanger deux registres.
    target = Path(cache_dir or CACHE_DIR) / item.run_id
    directory = target / "bundle"
    if not (directory / "download_complete").exists():
        directory = download(item.version, target)
        (directory / "download_complete").write_text("ok", encoding="utf-8")
    model = mlflow.sklearn.load_model(f"models:/{tracking.model_name()}/{item.version}")
    schema = tracking.read_json(directory / "feature_schema.json")
    return ApprovedModel(item.version, model, directory, schema, schema["output"], run_metrics(item))


def journal(event: dict) -> None:
    """Trace une decision dans le registre (partage) et dans un fichier local."""
    event = {"at": datetime.now(timezone.utc).isoformat(), **event}
    api, name = tracking.client(), tracking.model_name()
    key = "decision." + event["at"].replace(":", "-").replace("+", "_")
    api.set_registered_model_tag(name, key, json.dumps(event, ensure_ascii=False)[:4500])
    path = Path(tempfile.gettempdir()) if config.MODELS_DIR != config.ROOT / "models" else config.ROOT / "reports"
    path.mkdir(parents=True, exist_ok=True)
    with (path / "decisions.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")

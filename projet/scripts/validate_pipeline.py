"""Verifie params.yaml, les sources et les artefacts ; code retour 1 si incomplet."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monprojet import config


def validate_params(params: dict) -> list:
    errors = []
    try:
        if not 0 < params["split"]["validation_size"] < 0.5:
            errors.append("split.validation_size doit etre entre 0 et 0.5")
        if params["training"]["metric"] != "mae":
            errors.append("training.metric : seule mae pilote la selection dans train.py")
        if params["training"]["tuning_iterations"] < 1:
            errors.append("training.tuning_iterations doit etre >= 1")
        if params["data"]["building_limit"] < 1:
            errors.append("data.building_limit doit etre >= 1")
        limits = params["acceptance"]
        if not 0 <= limits["coverage_min"] < limits["coverage_max"] <= 1:
            errors.append("acceptance : intervalle de couverture invalide")
    except (KeyError, TypeError) as error:
        errors.append(f"parametre manquant ou invalide : {error}")
    return errors


def missing_outputs(root: Path) -> list:
    stages = yaml.safe_load((root / "dvc.yaml").read_text(encoding="utf-8"))["stages"]
    paths = []
    for stage in stages.values():
        for item in stage.get("outs", []) + stage.get("metrics", []):
            paths.append(item if isinstance(item, str) else next(iter(item)))
    return [path for path in paths if not (root / path).exists()]


def main() -> int:
    errors = validate_params(config.PARAMS)
    errors += [f"absent : {path}" for path in missing_outputs(config.ROOT)]
    print("\n".join(errors) if errors else "Pipeline complet.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())

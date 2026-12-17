"""Prévision quotidienne à partir des seules mesures déjà disponibles."""
import json
import joblib
import numpy as np
import pandas as pd
from monprojet import config
from monprojet.features import build_features


def inputs(frame):
    schema = json.loads((config.MODELS_DIR / "feature_schema.json").read_text())
    missing = set(schema["features"]) - set(frame)
    if missing or frame.empty or frame.building_id.isna().any():
        raise ValueError(f"Entrées manquantes ou vides: {missing}")
    return frame[schema["features"]]


def predict(frame):
    X = inputs(frame)
    model = joblib.load(config.MODELS_DIR / "model.joblib")
    return pd.Series(model.predict(X), index=X.index, name="prediction")


def forecast_day(history, day):
    """Un bâtiment, dates locales, historique strictement antérieur à minuit."""
    day = pd.Timestamp(day)
    history = history.copy()
    history["timestamp"] = pd.to_datetime(history.timestamp)
    if (day != day.normalize() or history.building_id.nunique() != 1
            or history.timestamp.isna().any() or history.timestamp.duplicated().any()
            or history.timestamp.max() >= day or history.meter_reading.dropna().empty):
        raise ValueError("Historique invalide ou postérieur à la date de décision")
    history = history.sort_values("timestamp")
    future = history.iloc[[-1] * 24].copy()
    future["timestamp"] = pd.date_range(day, periods=24, freq="h")
    future[config.TARGET] = np.nan
    frame = build_features(pd.concat([history, future]), daily=True).tail(24)
    output = frame[["timestamp", "building_id"]].copy()
    output["prediction"] = predict(frame)
    models = joblib.load(config.MODELS_DIR / "quantiles.joblib")
    X = inputs(frame)
    output[["q10", "q50", "q90"]] = np.sort(
        np.column_stack([m.predict(X) for m in models.values()]), axis=1)
    return output.reset_index(drop=True)

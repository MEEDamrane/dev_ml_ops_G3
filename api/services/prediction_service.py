from datetime import datetime, time
import pandas as pd
from fastapi import HTTPException
from api.config import settings
from api.schemas import HourlyPrediction, PredictRequest, PredictResponse
from api.services.model_service import ModelUnavailableError, model_service


def _validate_no_future_leakage(request: PredictRequest) -> None:
    cutoff = datetime.combine(request.forecast_date, time.min)
    for point in request.history:
        ts = point.timestamp.replace(tzinfo=None)
        if ts >= cutoff:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Fuite temporelle détectée: observation {ts.isoformat()} "
                    f">= date de prévision {request.forecast_date.isoformat()}."
                ),
            )


def predict_single_day(request: PredictRequest) -> PredictResponse:
    if request.unit != settings.energy_unit:
        raise HTTPException(
            status_code=422,
            detail=f"Unité non supportée '{request.unit}'. Attendue: '{settings.energy_unit}'.",
        )

    _validate_no_future_leakage(request)

    try:
        champion = model_service.get_model()
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    history_df = pd.DataFrame([p.model_dump() for p in request.history])
    history_df = history_df.sort_values("timestamp").reset_index(drop=True)

    raw_forecast = champion.forecast_day(history_df, str(request.forecast_date))
    version = str(getattr(champion, "version", "unknown"))

    rows = (
        raw_forecast.to_dict(orient="records")
        if isinstance(raw_forecast, pd.DataFrame)
        else list(raw_forecast)
    )

    predictions: list[HourlyPrediction] = []
    for row in rows:
        q10 = float(row.get("q10", row.get("prediction", 0.0)))
        q50 = float(row.get("q50", row.get("prediction", 0.0)))
        q90 = float(row.get("q90", row.get("prediction", 0.0)))
        if not (q10 <= q50 <= q90):
            raise HTTPException(
                status_code=500,
                detail="Incohérence de quantiles retournée par le modèle.",
            )
        predictions.append(
            HourlyPrediction(
                timestamp=pd.to_datetime(row["timestamp"]).to_pydatetime(),
                prediction=float(row.get("prediction", q50)),
                q10=q10,
                q50=q50,
                q90=q90,
                building_id=request.building_id,
                model_version=version,
                unit=settings.energy_unit,
            )
        )

    return PredictResponse(
        building_id=request.building_id,
        forecast_date=request.forecast_date,
        model_version=version,
        unit=settings.energy_unit,
        predictions=predictions,
    )

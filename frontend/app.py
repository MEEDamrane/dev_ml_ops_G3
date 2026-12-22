import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from api_client import EnergyFlowClient

st.set_page_config(page_title="EnergyFlow AI", layout="wide")
client = EnergyFlowClient()

MLFLOW_UI_URL = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Energy Analytics",
        "Forecasting",
        "Model Performance",
        "Batch Prediction",
        "Model Registry",
    ],
)

if page == "Overview":
    st.title("EnergyFlow AI — Overview")
    try:
        h_code, _ = client.health()
        r_code, r_data = client.ready()
        api_status = "Online" if h_code == 200 else f"HTTP {h_code}"
        version = r_data.get("model_version", "N/A") if r_code == 200 else "Indisponible"
    except Exception:
        api_status = "Hors ligne"
        version = "N/A"

    c1, c2, c3 = st.columns(3)
    c1.metric("Statut API", api_status)
    c2.metric("Modèle Champion", version)
    c3.metric("Horizon", "24h")
    st.info("Connectez la source BDG2 via `/buildings` et `/data/history` pour afficher la consommation totale et moyenne.")

elif page == "Energy Analytics":
    st.title("Energy Analytics")
    building_id = st.text_input("Identifiant du bâtiment", value="")
    if st.button("Charger l'historique") and building_id:
        code, data = client.history(building_id)
        if code == 200 and data.get("data"):
            df = pd.DataFrame(data["data"])
            st.line_chart(df.set_index("timestamp")["consumption"])
        else:
            st.warning("Aucune donnée disponible ou erreur API.")

elif page == "Forecasting":
    st.title("Forecasting — Prévision 24h")
    building_id = st.text_input("Bâtiment")
    forecast_date = st.date_input("Date de prévision")
    uploaded = st.file_uploader("Historique CSV (timestamp, consumption)", type=["csv"])

    if st.button("Lancer la prévision") and building_id and uploaded is not None:
        df_hist = pd.read_csv(uploaded)
        payload = {
            "building_id": building_id,
            "forecast_date": str(forecast_date),
            "unit": "kWh",
            "history": df_hist.to_dict(orient="records"),
        }
        code, resp = client.predict(payload)
        if code == 200:
            df_pred = pd.DataFrame(resp["predictions"])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df_pred["timestamp"], y=df_pred["q90"], mode="lines", name="Q90", line=dict(width=0)))
            fig.add_trace(go.Scatter(x=df_pred["timestamp"], y=df_pred["q10"], mode="lines", name="Q10–Q90", fill="tonexty", line=dict(width=0)))
            fig.add_trace(go.Scatter(x=df_pred["timestamp"], y=df_pred["prediction"], mode="lines+markers", name="Prédiction centrale"))
            fig.update_layout(title=f"Prévision 24h — {building_id}", yaxis_title="kWh")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df_pred)
            st.download_button(
                "Exporter CSV",
                df_pred.to_csv(index=False).encode("utf-8"),
                file_name=f"forecast_{building_id}_{forecast_date}.csv",
            )
        else:
            st.error(f"Erreur HTTP {code}: {resp.get('detail')}")

elif page == "Model Performance":
    st.title("Model Performance")
    try:
        code, metrics = client.model_metrics()
        if code == 200:
            st.subheader("Validation")
            st.json(metrics.get("validation", {}))
            st.subheader("Test")
            st.json(metrics.get("test", {}))
            st.subheader("Amélioration vs Baseline")
            st.json(metrics.get("baseline_improvement", {}))
        else:
            st.warning(f"Modèle indisponible (HTTP {code}).")
    except Exception:
        st.error("Impossible de joindre l'API FastAPI.")

elif page == "Batch Prediction":
    st.title("Batch Prediction")
    st.write("Importez un fichier JSON conforme à `BatchPredictRequest` (max 50 demandes).")
    st.caption("Utilisez `/predict/batch` via FastAPI pour préserver l'ordre et les erreurs par ligne.")

elif page == "Model Registry":
    st.title("Model Registry")
    st.markdown(f"[Ouvrir l'interface MLflow]({MLFLOW_UI_URL})")
    try:
        code, info = client.model_info()
        if code == 200:
            st.json(info)
        else:
            st.warning(f"Modèle champion indisponible (HTTP {code}).")
    except Exception:
        st.error("Impossible de joindre l'API FastAPI.")

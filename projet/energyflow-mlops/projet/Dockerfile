FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg \
    OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 git \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
# Use the matching CPU wheel on Linux x86-64 to avoid pulling CUDA libraries.
RUN if [ "$(uname -m)" = x86_64 ]; then sed -i 's/^xgboost==/xgboost-cpu==/' requirements.txt; fi \
    && pip install --no-cache-dir -r requirements.txt && pip check

COPY monprojet/ monprojet/
COPY tests/ tests/
COPY scripts/ scripts/
COPY notebooks/01_energy_eda.ipynb notebooks/
COPY pytest.ini params.yaml dvc.yaml ./
COPY docs/model_card.md docs/
CMD ["python", "-m", "pytest", "-q"]

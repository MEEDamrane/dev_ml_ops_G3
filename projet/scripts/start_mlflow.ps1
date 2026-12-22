# Serveur MLflow local : SQLite + artefacts persistants dans projet/mlflow_data (ignore par Git).
param([int]$Port = 5000, [string]$DataDir = (Join-Path $PSScriptRoot "..\mlflow_data"))
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path (Join-Path $DataDir "artifacts") | Out-Null
$root = (Resolve-Path $DataDir).Path -replace '\\', '/'
mlflow server --host 127.0.0.1 --port $Port `
    --backend-store-uri "sqlite:///$root/mlflow.db" `
    --artifacts-destination "file:///$root/artifacts"

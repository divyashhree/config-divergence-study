# Deploying ConfigDrift to Microsoft Azure

This repository is ready to deploy as a Streamlit web application on either **Azure App Service (Linux)** or **Azure Container Apps**.

---

## Option 1: Azure App Service (Linux Python Code Deploy)

1. **Create the Web App** (via Azure Portal or Azure CLI):
   ```bash
   az group create --name configdrift-rg --location eastus
   az appservice plan create --name configdrift-plan --resource-group configdrift-rg --sku B1 --is-linux
   az webapp create --resource-group configdrift-rg --plan configdrift-plan --name configdrift-dashboard --runtime "PYTHON:3.12"
   ```

2. **Set the Startup Command & Port**:
   ```bash
   az webapp config set --resource-group configdrift-rg --name configdrift-dashboard --startup-file "bash startup.sh"
   az webapp config appsettings set --resource-group configdrift-rg --name configdrift-dashboard --settings WEBSITES_PORT=8000 SCM_DO_BUILD_DURING_DEPLOYMENT=true
   ```
   > **Note:** Enable WebSockets if your App Service tier requires it (`az webapp config set --web-sockets-enabled true`). Streamlit requires WebSockets for interactive UI updates.

3. **Deploy Code**:
   ```bash
   az webapp up --resource-group configdrift-rg --name configdrift-dashboard --runtime "PYTHON:3.12"
   ```

---

## Option 2: Azure Container Apps (Docker — Recommended for Streamlit)

Azure Container Apps handles Streamlit WebSockets and scaling out-of-the-box using the included `Dockerfile`.

1. **Build and Deploy directly from local source**:
   ```bash
   az containerapp up \
     --name configdrift-dashboard \
     --resource-group configdrift-rg \
     --location eastus \
     --source . \
     --ingress external \
     --target-port 8501
   ```

2. **Health Check**:
   Streamlit exposes `/_stcore/health` on the configured port. `startup.sh` reads `$PORT` (injected by Azure as `8000`; default `8501` for local/Container Apps). Set `WEBSITES_PORT=8000` for App Service so the platform routes traffic correctly.

---

## Pre-Deployment Checklist

- `.streamlit/config.toml` has `headless = true` and `gatherUsageStats = false` (prevents interactive email prompt hangs).
- `data/outputs/`, `data/results/`, `data/annotations/`, and `config/` are bundled in the repo (~27 MB) so the dashboard renders full empirical results without needing DuckDB or live GitHub tokens.
- Simulated reviewer assessments are demo-only inputs under `data/annotations/` and are not displayed as results. Simulated agreement was removed from `data/results/rq2_classification.json` and quarantined under `data/quarantine/simulated_agreement/`.
- `data/results/rq2_classification.json` reports human annotation as pending and contains no kappa.
- If running `run_pipeline.py` inside Azure to mine new repositories, set `GITHUB_TOKEN` in Application Settings / Container Env Vars.
- Python 3.12 is the tested runtime (badge in README reflects 3.13 — either works; requirements.txt is pinned against 3.12).

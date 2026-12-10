#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8501}"

exec python -m streamlit run dashboard/app.py \
  --server.port="${PORT}" \
  --server.address=0.0.0.0 \
  --server.headless=true \
  --server.enableCORS=false \
  --server.enableXsrfProtection=false \
  --browser.gatherUsageStats=false

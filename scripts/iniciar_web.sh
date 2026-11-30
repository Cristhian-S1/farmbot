#!/usr/bin/env bash
# Uso: bash scripts/iniciar_web.sh [preparar|iniciar]
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${SABUESO_VENV_WEB:-$RAIZ/datos/venv-web}"
if [[ -d "$VENV" ]]; then VENV="$(cd "$VENV" && pwd)"; fi
PY="$VENV/bin/python"
if [[ -x "$VENV/Scripts/python.exe" ]]; then PY="$VENV/Scripts/python.exe"; fi
case "${1:-iniciar}" in
  preparar)
    if [[ ! -x "$PY" ]]; then
      "${SABUESO_PYTHON_PC:-python3}" -m venv "$VENV"
      if [[ -x "$VENV/Scripts/python.exe" ]]; then PY="$VENV/Scripts/python.exe"; fi
    fi
    "$PY" -m pip install -r "$RAIZ/ui/api/requirements.txt"
    (cd "$RAIZ/ui/web" && npm ci && npm run build)
    ;;
  iniciar)
    if [[ ! -x "$PY" || ! -f "$RAIZ/ui/web/dist/index.html" ]]; then
      echo "Prepare primero la web: bash scripts/iniciar_web.sh preparar" >&2
      exit 1
    fi
    export SABUESO_UI_HOST="${SABUESO_UI_HOST:-127.0.0.1}"
    cd "$RAIZ/ui/api"
    exec "$PY" app.py
    ;;
  *) echo "uso: $0 [preparar|iniciar]" >&2; exit 2 ;;
esac

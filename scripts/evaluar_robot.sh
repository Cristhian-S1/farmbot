#!/usr/bin/env bash
# Uso: bash scripts/evaluar_robot.sh [usuario@ip] [inventario|cpu|cuda|cuda-mixto]
# Inventario sin cambios en el dock. Los otros modos miden con una entrada sintética 720p.
set -euo pipefail
DESTINO="${1:-unitree@192.168.123.18}"
MODO="${2:-inventario}"
case "$MODO" in
  inventario|cpu|cuda|cuda-mixto) ;;
  *) echo "uso: $0 [usuario@ip] [inventario|cpu|cuda|cuda-mixto]" >&2; exit 2 ;;
esac
ssh -o ConnectTimeout=5 "$DESTINO" bash -s -- "$MODO" <<'DOCK'
set -euo pipefail
BASE="$HOME/Workspace/farmbot"
case "$1" in
  inventario)
    [[ ! -r /proc/device-tree/model ]] || { tr -d '\000' </proc/device-tree/model; printf '\n'; }
    uname -sm
    [[ ! -r /etc/nv_tegra_release ]] || head -n 1 /etc/nv_tegra_release
    python3 --version
    dpkg-query -W nvidia-l4t-core nvidia-jetpack 'libcudnn8*' 'libnvinfer8*' 2>/dev/null || true
    ip -br -4 addr
    ip route get 192.168.123.161 || true
    if command -v nmcli >/dev/null; then
      nmcli -f DEVICE,TYPE,STATE,CONNECTION device status
      nmcli -f GENERAL.DEVICE,WIFI-PROPERTIES.AP,WIFI-PROPERTIES.2GHZ,WIFI-PROPERTIES.5GHZ device show || true
    fi
    for entorno in .venv .venv-gpu; do
      PY="$BASE/$entorno/bin/python"
      if [[ -x "$PY" ]]; then
        echo "$entorno"
        "$PY" -c 'import onnxruntime as ort; print(ort.__version__, ort.get_available_providers())' || true
      fi
    done
    exit 0
    ;;
  cpu) PY="$BASE/.venv/bin/python" ;;
  *) PY="$BASE/.venv-gpu/bin/python" ;;
esac
cd "$BASE/src"
exec "$PY" -m deteccion.evaluar_dock --backend "$1"
DOCK

#!/usr/bin/env bash
# Inicia, detiene o consulta en el dock la web del cliente (ui/api, puerto 5000) y la
# transmisión en vivo de la cámara (src/transmision, puerto 8080), con el .venv del dock.
# Los recorridos se inician después desde la web.
#
# Antes: scripts/preparar_dock.sh (una vez) y scripts/subir_al_robot.sh (en cada cambio).
#
# Uso: scripts/iniciar_en_robot.sh [usuario@ip] [iniciar|detener|estado]
#   iniciar (por defecto) reinicia ambos servicios si ya estaban corriendo.
set -euo pipefail

DESTINO="${1:-unitree@192.168.123.18}"
ACCION="${2:-iniciar}"
case "$ACCION" in
  iniciar|detener|estado) ;;
  *) echo "uso: $0 [usuario@ip] [iniciar|detener|estado]" >&2; exit 1 ;;
esac

ssh "$DESTINO" bash -s -- "$ACCION" <<'DOCK'
set -uo pipefail
ACCION="$1"
BASE="$HOME/Workspace/farmbot"
PY="$BASE/.venv/bin/python"

estado() {
  local web video
  web=$(curl -s -m 3 -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/ || true)
  video=$(curl -s -m 3 http://127.0.0.1:8080/estado || true)
  echo "web (5000): ${web:-sin respuesta}"
  echo "video (8080): ${video:-sin respuesta}"
}

detener() {
  # Termina un recorrido en curso de forma ordenada antes de bajar la API.
  curl -s -m 15 -X POST http://127.0.0.1:5000/api/recorridos/actual/detener >/dev/null 2>&1 || true
  # Patrones con corchetes para no coincidir con este mismo comando.
  pkill -f "[W]orkspace/farmbot/.venv/bin/python app.py" || true
  pkill -f "[W]orkspace/farmbot/.venv/bin/python -m transmision" || true
  sleep 1
}

case "$ACCION" in
  estado) estado; exit 0 ;;
  detener) detener; echo "servicios detenidos"; exit 0 ;;
esac

if [ ! -x "$PY" ] || ! "$PY" -c "import onnxruntime, flask" 2>/dev/null; then
  echo "error: falta el .venv del dock; ejecute antes scripts/preparar_dock.sh" >&2
  exit 1
fi
if [ ! -f "$BASE/datos/modelo/sabueso.onnx" ]; then
  echo "aviso: no está datos/modelo/sabueso.onnx; el recorrido no detectará nada (scripts/subir_al_robot.sh lo copia)" >&2
fi

detener
cd "$BASE/ui/api" && setsid nohup "$PY" app.py >"$BASE/ui_api.log" 2>&1 </dev/null &
cd "$BASE/src" && setsid nohup "$PY" -m transmision >"$BASE/transmision.log" 2>&1 </dev/null &
sleep 5
estado
IP=$(hostname -I | tr ' ' '\n' | grep '^192\.168\.123\.' | head -1)
echo "web: http://${IP:-<ip del robot>}:5000   (registros en ~/Workspace/farmbot/ui_api.log)"
DOCK

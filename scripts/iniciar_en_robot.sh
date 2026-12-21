#!/usr/bin/env bash
# Inicia, detiene o consulta en el dock la web del cliente (ui/api, puerto 5000) y la
# transmisión en vivo de la cámara (src/transmision, puerto 8080), con el .venv del dock.
# Los recorridos se inician después desde la web.
#
# Antes: scripts/preparar_dock.sh (una vez) y scripts/subir_al_robot.sh (en cada cambio).
#
# Uso: scripts/iniciar_en_robot.sh [usuario@ip] [iniciar|detener|estado] [cuda|cuda-mixto|cpu]
#   iniciar (por defecto) reinicia ambos servicios si ya estaban corriendo.
set -euo pipefail

DESTINO="${1:-unitree@192.168.123.18}"
ACCION="${2:-iniciar}"
# El modelo actual tiene operadores que ORT no ejecuta en CUDA (p. ej. RoiAlign): cuda-mixto
# usa CUDA para el trabajo pesado y CPU solo para esos nodos. cuda estricto queda disponible.
BACKEND="${3:-cuda-mixto}"
case "$ACCION" in
  iniciar|detener|estado) ;;
  *) echo "uso: $0 [usuario@ip] [iniciar|detener|estado] [cuda|cuda-mixto|cpu]" >&2; exit 1 ;;
esac
case "$BACKEND" in
  cuda|cuda-mixto|cpu) ;;
  *) echo "backend inválido: $BACKEND" >&2; exit 1 ;;
esac

ssh "$DESTINO" bash -s -- "$ACCION" "$BACKEND" <<'DOCK'
set -uo pipefail
ACCION="$1"
export SABUESO_BACKEND="$2"
BASE="$HOME/Workspace/farmbot"

estado() {
  local web video
  web=$(curl -s -m 3 -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/ || true)
  video=$(curl -fsS -m 3 http://127.0.0.1:8080/estado 2>/dev/null || true)
  echo "web (5000): ${web:-sin respuesta}"
  echo "video (8080): ${video:-sin respuesta}"
  [[ "$web" = 200 && -n "$video" ]]
}

detener() {
  # Termina un recorrido en curso de forma ordenada antes de bajar la API.
  curl -s -m 15 -X POST http://127.0.0.1:5000/api/recorridos/actual/detener >/dev/null 2>&1 || true
  # Patrones con corchetes para no coincidir con este mismo comando.
  local python_farmbot='[W]orkspace/farmbot/\.venv(-gpu[[:alnum:]._-]*)?/bin/python'
  pkill -f "$python_farmbot app\.py\$" || true
  pkill -f "$python_farmbot -m transmision\$" || true
  pkill -f "[W]orkspace/farmbot/\.venv-lidar/bin/python -m obstaculo\$" || true
  # Si la parada ordenada no alcanzó (API caída), no dejar un recorrido huérfano escribiendo.
  pkill -f "$python_farmbot -m recorrido" || true
  sleep 1
}

case "$ACCION" in
  estado) estado; exit $? ;;
  detener) detener; echo "servicios detenidos"; exit 0 ;;
esac

PY="$BASE/.venv/bin/python"
if [[ "$SABUESO_BACKEND" != cpu && -d "$BASE/.venv-gpu" ]]; then
  GPU_VENV="$(readlink -f "$BASE/.venv-gpu")"
  PY="$GPU_VENV/bin/python"
elif [[ "$SABUESO_BACKEND" != cpu ]]; then
  PY="$BASE/.venv-gpu/bin/python"
fi
export SABUESO_PYTHON_ROBOT="$PY"
if [ ! -x "$PY" ] || ! "$PY" -c "import onnxruntime, flask, cv2"; then
  echo "error: falta el entorno $PY para $SABUESO_BACKEND; vea scripts/preparar_dock.sh" >&2
  exit 1
fi
if [[ ! -f "$BASE/ui/web/dist/index.html" ]]; then
  echo "error: falta la web compilada; ejecute scripts/subir_al_robot.sh" >&2
  exit 1
fi
if [[ "$SABUESO_BACKEND" != cpu ]]; then
  (cd "$BASE/src" && "$PY" -m deteccion.evaluar_dock --repeticiones 1) || exit 1
fi
if [ ! -f "$BASE/datos/modelo/sabueso.onnx" ]; then
  echo "aviso: no está datos/modelo/sabueso.onnx; el recorrido no detectará nada (scripts/subir_al_robot.sh lo copia)" >&2
fi

detener
# La redirección va sobre todo el grupo: si el subshell en segundo plano conservara la
# salida de SSH, la sesión no terminaría nunca.
(cd "$BASE/ui/api" && exec setsid nohup "$PY" app.py) >"$BASE/ui_api.log" 2>&1 </dev/null &
(cd "$BASE/src" && exec setsid nohup "$PY" -m transmision) >"$BASE/transmision.log" 2>&1 </dev/null &
# Alerta de obstáculo con el LiDAR: opcional, necesita el entorno .venv-lidar (CycloneDDS) del dock.
if [[ -x "$BASE/.venv-lidar/bin/python" ]]; then
  (cd "$BASE/src" && CYCLONEDDS_URI="file://$HOME/cyclonedds_ws/cyclonedds.xml" \
    LD_LIBRARY_PATH="$HOME/cyclonedds_ws/install/cyclonedds/lib:${LD_LIBRARY_PATH:-}" \
    exec setsid nohup "$BASE/.venv-lidar/bin/python" -m obstaculo) >"$BASE/obstaculo.log" 2>&1 </dev/null &
fi
for intento in {1..10}; do
  if estado >/dev/null; then estado; exit $?; fi
  sleep 1
done
estado
echo "error: revise $BASE/ui_api.log y $BASE/transmision.log" >&2
exit 1
DOCK
if [ "$ACCION" != detener ]; then
  echo "web: http://${DESTINO#*@}:5000   (registros en el dock: ~/Workspace/farmbot/ui_api.log)"
fi

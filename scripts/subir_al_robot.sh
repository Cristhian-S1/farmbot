#!/usr/bin/env bash
# Copia el software desde la PC al dock del Go2, en ~/Workspace/farmbot:
#   src/                       recorrido del robot
#   ui/api/ y ui/web/dist/     web del cliente (la web React se compila antes en la PC)
#   ml/modelos/sabueso.onnx*   modelo de detección, a datos/modelo/
# No copia credenciales de GitHub: el repositorio se clona y actualiza en la PC.
# No toca ~/Workspace/farmbot/.venv ni el resto de los datos (ui/datos y datos/) del dock.
#
# Uso: scripts/subir_al_robot.sh [usuario@ip]
set -euo pipefail

DESTINO="${1:-unitree@192.168.123.18}"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

# Una sola conexión SSH para todo el script: la contraseña se pide una vez.
TMP="$(mktemp -d)"
SSH=(ssh -o ControlPath="$TMP/ssh-%r@%h:%p")
limpiar() {
  "${SSH[@]}" -O exit "$DESTINO" 2>/dev/null || true
  rm -rf "$TMP"
}
trap limpiar EXIT
# Conexión maestra en segundo plano, sin salida conectada a este script (si quedara
# conectada, un $(...) o una tubería esperaría a que se cerrara).
"${SSH[@]}" -fN -o ControlMaster=yes "$DESTINO" </dev/null >/dev/null

if [[ "${SABUESO_WEB_PRECOMPILADA:-0}" = 1 ]]; then
  if [[ ! -f "$RAIZ/ui/web/dist/index.html" ]]; then
    echo "error: falta ui/web/dist/index.html; compile la web antes de salir a campo" >&2
    exit 1
  fi
  echo "usando ui/web/dist preparado en la PC"
elif command -v npm >/dev/null 2>&1; then
  echo "compilando ui/web"
  (cd "$RAIZ/ui/web" && { [ -d node_modules ] || npm ci; } && npm run build >/dev/null)
elif [ ! -f "$RAIZ/ui/web/dist/index.html" ]; then
  echo "error: falta npm para compilar ui/web y no existe ui/web/dist" >&2
  exit 1
else
  echo "aviso: sin npm, se sube ui/web/dist tal como está" >&2
fi

tar -C "$RAIZ" --exclude='__pycache__' --exclude='*.pyc' -czf - src ui/api ui/web/dist \
  | "${SSH[@]}" "$DESTINO" 'mkdir -p ~/Workspace/farmbot && cd ~/Workspace/farmbot && rm -rf src ui/api ui/web && tar -mxzf -'
echo "src/ y ui/ copiados a $DESTINO:~/Workspace/farmbot"

if [ -f "$RAIZ/ml/modelos/sabueso.onnx" ] && [ -f "$RAIZ/ml/modelos/sabueso.onnx.json" ]; then
  tar -C "$RAIZ/ml/modelos" -cf - sabueso.onnx sabueso.onnx.json \
    | "${SSH[@]}" "$DESTINO" 'mkdir -p ~/Workspace/farmbot/datos/modelo && tar -C ~/Workspace/farmbot/datos/modelo -mxf -'
  echo "modelo copiado a $DESTINO:~/Workspace/farmbot/datos/modelo"
else
  echo "aviso: no está ml/modelos/sabueso.onnx(.json); el dock queda con el modelo que tenga" >&2
fi
echo "para iniciar o reiniciar con la versión nueva: scripts/iniciar_en_robot.sh $DESTINO"

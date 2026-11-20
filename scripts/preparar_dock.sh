#!/usr/bin/env bash
# Prepara el entorno de Python del dock del Go2 (~/Workspace/farmbot/.venv) sin internet
# en el robot: la PC descarga los paquetes de scripts/dock/requirements.txt para el dock
# (aarch64, Python 3.8), verifica sus hashes, los copia por SSH y los instala ahí.
#
# El .venv se crea con --system-site-packages para usar el OpenCV con GStreamer de la
# imagen del dock. No toca el Python del sistema ni nada fuera de ~/Workspace/farmbot.
# Se puede repetir sin problema (por ejemplo, después de cambiar una versión).
#
# Requisitos en la PC: internet y un Python con pip (por defecto el .venv del repositorio,
# o el que indique SABUESO_PYTHON_PC).
#
# Uso: scripts/preparar_dock.sh [usuario@ip]
set -euo pipefail

DESTINO="${1:-unitree@192.168.123.18}"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
REQ="$RAIZ/scripts/dock/requirements.txt"

PY="${SABUESO_PYTHON_PC:-}"
if [ -z "$PY" ]; then
  if [ -x "$RAIZ/.venv/bin/python" ]; then PY="$RAIZ/.venv/bin/python"; else PY=python3; fi
fi
if ! "$PY" -m pip --version >/dev/null 2>&1; then
  echo "error: $PY no tiene pip; defina SABUESO_PYTHON_PC con un Python que lo tenga" >&2
  exit 1
fi

TMP="$(mktemp -d)"
# Una sola conexión SSH para todo el script: la contraseña se pide una vez.
SSH=(ssh -o ControlPath="$TMP/ssh-%r@%h:%p")
limpiar() {
  "${SSH[@]}" -O exit "$DESTINO" 2>/dev/null || true
  rm -rf "$TMP"
}
trap limpiar EXIT
# Conexión maestra en segundo plano, sin salida conectada a este script (si quedara
# conectada, un $(...) o una tubería esperaría a que se cerrara).
"${SSH[@]}" -fN -o ControlMaster=yes "$DESTINO" </dev/null >/dev/null

echo "descargando paquetes para el dock (aarch64, Python 3.8)"
"$PY" -m pip download -q --no-deps --require-hashes --only-binary=:all: \
  --platform manylinux_2_28_aarch64 --platform manylinux2014_aarch64 \
  --python-version 3.8 --implementation cp --abi cp38 \
  -r "$REQ" -d "$TMP/wheels"
cp "$REQ" "$TMP/wheels/requirements.txt"

echo "copiando a $DESTINO"
# shellcheck disable=SC2016  # $d se expande en el dock, no en la PC
REMOTO="$(tar -C "$TMP" -czf - wheels | "${SSH[@]}" "$DESTINO" 'd=$(mktemp -d) && tar -C "$d" -xzf - && echo "$d"')"

echo "instalando en $DESTINO:~/Workspace/farmbot/.venv"
"${SSH[@]}" "$DESTINO" bash -s -- "$REMOTO" <<'DOCK'
set -euo pipefail
W="$1/wheels"
trap 'rm -rf "$1"' EXIT
mkdir -p ~/Workspace/farmbot
cd ~/Workspace/farmbot
if [ ! -x .venv/bin/python ]; then
  echo "creando .venv"
  python3 -m venv --system-site-packages --without-pip .venv
fi
if ! grep -q "include-system-site-packages = true" .venv/pyvenv.cfg; then
  echo "error: .venv no usa los paquetes del sistema y no vería el OpenCV con GStreamer;" >&2
  echo "       renómbrelo y vuelva a ejecutar este script" >&2
  exit 1
fi
# pip nuevo primero (se ejecuta desde su propio wheel), luego el resto con hash verificado.
PIP_WHL="$(ls "$W"/pip-*.whl)"
.venv/bin/python "$PIP_WHL/pip" install -q --no-index --no-deps "$PIP_WHL"
.venv/bin/python -m pip install -q --no-index --no-deps --require-hashes \
  --find-links "$W" -r "$W/requirements.txt"
.venv/bin/python - <<'PY'
import cv2, flask, numpy, onnxruntime
from importlib.metadata import version
gst = [l for l in cv2.getBuildInformation().splitlines() if "GStreamer" in l]
print("numpy", numpy.__version__, "| onnxruntime", onnxruntime.__version__,
      onnxruntime.get_available_providers(), "| flask", version("flask"), "| opencv", cv2.__version__)
if not any("YES" in l for l in gst):
    raise SystemExit("error: el OpenCV que ve el .venv no tiene GStreamer; la cámara no funcionará")
print("dock listo")
PY
DOCK

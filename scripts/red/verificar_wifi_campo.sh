#!/usr/bin/env bash
# Uso: bash scripts/red/verificar_wifi_campo.sh <ip-wifi-del-dock>
# Comprueba HTTP y un cuadro real. Úselo con el cable PC–robot y la WAN desconectados.
set -euo pipefail
[[ $# = 1 && "$1" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || {
  echo "uso: $0 <ip-wifi-del-dock>" >&2; exit 2;
}
IP="$1"
curl --noproxy '*' -fsS --max-time 5 -o /dev/null "http://$IP:5000/"
echo "PASA web"
curl --noproxy '*' -fsS --max-time 5 -o /dev/null "http://$IP:5000/api/estructura"
echo "PASA API"
ESTADO="$(curl --noproxy '*' -fsS --max-time 5 "http://$IP:8080/estado")"
printf '%s\n' "$ESTADO"
if ! grep -Eq '"video"[[:space:]]*:[[:space:]]*true([[:space:]]*[,}])' <<< "$ESTADO"; then
  echo "FALLA la cámara no está entregando cuadros recientes" >&2
  exit 1
fi
curl --noproxy '*' -fsS --max-time 10 -o /dev/null "http://$IP:8080/foto.jpg"
echo "PASA cámara"

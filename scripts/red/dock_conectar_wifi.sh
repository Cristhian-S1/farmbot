#!/usr/bin/env bash
# Conecta el dock del Go2 a una Wi-Fi existente (modo STA) con NetworkManager.
# No toca eth0, la IP 192.168.123.18 ni el cyclonedds.xml.
#
# Uso: sudo ./dock_conectar_wifi.sh --ssid "MiRed" [--password "..."] [--iface wlan0] [--name sabueso-wifi]
#      sudo ./dock_conectar_wifi.sh --ssid "MiRed"          # pide la contraseña por terminal
#      sudo ./dock_conectar_wifi.sh --name sabueso-wifi --delete
# Copiar al dock: scp scripts/red/dock_conectar_wifi.sh unitree@192.168.123.18:~/
set -euo pipefail

SSID=""
PASSWORD=""
IFACE="wlan0"
NOMBRE="sabueso-wifi"
BORRAR=0

uso() {
  sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ssid) SSID="$2"; shift 2 ;;
    --password) PASSWORD="$2"; shift 2 ;;
    --iface) IFACE="$2"; shift 2 ;;
    --name) NOMBRE="$2"; shift 2 ;;
    --delete) BORRAR=1; shift ;;
    -h|--help) uso 0 ;;
    *) echo "Opción desconocida: $1" >&2; uso 1 ;;
  esac
done

[[ $EUID -eq 0 ]] || { echo "Ejecutar con sudo." >&2; exit 1; }
command -v nmcli >/dev/null || { echo "Se requiere NetworkManager (nmcli)." >&2; exit 1; }

if [[ $BORRAR -eq 1 ]]; then
  nmcli connection delete "$NOMBRE" 2>/dev/null || true
  echo "Perfil '$NOMBRE' eliminado (si existía)."
  exit 0
fi

[[ -n "$SSID" ]] || { echo "Falta --ssid <nombre de la red>." >&2; uso 1; }
ip link show "$IFACE" >/dev/null 2>&1 || { echo "No existe la interfaz $IFACE." >&2; exit 1; }
if ! nmcli -f GENERAL.TYPE device show "$IFACE" 2>/dev/null | grep -q "wifi"; then
  echo "La interfaz $IFACE no es Wi-Fi." >&2
  exit 1
fi

if [[ -z "$PASSWORD" ]]; then
  if [[ -t 0 ]]; then
    read -rsp "Contraseña Wi-Fi para '$SSID': " PASSWORD
    printf '\n'
  else
    echo "Falta --password y no hay terminal para pedirla." >&2
    exit 1
  fi
fi
[[ -n "$PASSWORD" ]] || { echo "La contraseña no puede estar vacía." >&2; exit 1; }

nmcli connection delete "$NOMBRE" 2>/dev/null || true
nmcli connection add type wifi con-name "$NOMBRE" ifname "$IFACE" ssid "$SSID" \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PASSWORD" \
  connection.autoconnect yes \
  connection.autoconnect-priority 10 \
  connection.autoconnect-retries 0
nmcli connection up "$NOMBRE"

echo "Conectado a '$SSID' con el perfil '$NOMBRE'."
nmcli -f GENERAL.STATE,GENERAL.CONNECTION,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS device show "$IFACE"
echo "Ruta por defecto:"
ip route show default

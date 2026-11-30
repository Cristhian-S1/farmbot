#!/usr/bin/env bash
# Conecta el dock del Go2 a una Wi-Fi existente (modo STA) con NetworkManager.
# No toca eth0, la IP 192.168.123.18 ni el cyclonedds.xml.
#
# Uso: sudo ./dock_conectar_wifi.sh --ssid "MiRed" [--iface wlan0] [--name sabueso-wifi] [--solo-local]
#      sudo ./dock_conectar_wifi.sh --ssid "MiRed"          # pide la contraseña por terminal
#      sudo ./dock_conectar_wifi.sh --name sabueso-wifi --delete
# Copiar al dock: scp scripts/red/dock_conectar_wifi.sh unitree@192.168.123.18:~/
set -euo pipefail

SSID=""
PASSWORD=""
IFACE="wlan0"
NOMBRE="sabueso-wifi"
BORRAR=0
SOLO_LOCAL=0

uso() {
  sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ssid|--password|--iface|--name)
      [[ $# -ge 2 && -n "$2" ]] || { echo "Falta el valor de $1." >&2; exit 2; }
      ;;
  esac
  case "$1" in
    --ssid) SSID="$2"; shift 2 ;;
    --password) PASSWORD="$2"; shift 2 ;;
    --iface) IFACE="$2"; shift 2 ;;
    --name) NOMBRE="$2"; shift 2 ;;
    --delete) BORRAR=1; shift ;;
    --solo-local) SOLO_LOCAL=1; shift ;;
    -h|--help) uso 0 ;;
    *) echo "Opción desconocida: $1" >&2; uso 1 ;;
  esac
done

[[ $EUID -eq 0 ]] || { echo "Ejecutar con sudo." >&2; exit 1; }
command -v nmcli >/dev/null || { echo "Se requiere NetworkManager (nmcli)." >&2; exit 1; }

if [[ $BORRAR -eq 1 ]]; then
  nmcli connection delete id "$NOMBRE" 2>/dev/null || true
  echo "Perfil '$NOMBRE' eliminado (si existía)."
  exit 0
fi

[[ -n "$SSID" ]] || { echo "Falta --ssid <nombre de la red>." >&2; uso 1; }
ip link show "$IFACE" >/dev/null 2>&1 || { echo "No existe la interfaz $IFACE." >&2; exit 1; }
if ! nmcli -f GENERAL.TYPE device show "$IFACE" 2>/dev/null | grep -q "wifi"; then
  echo "La interfaz $IFACE no es Wi-Fi." >&2
  exit 1
fi

if nmcli connection show id "$NOMBRE" >/dev/null 2>&1; then
  echo "El perfil '$NOMBRE' ya existe. Use otro nombre o elimínelo desde un acceso de respaldo." >&2
  exit 1
fi
if [[ -z "$PASSWORD" && ! -t 0 ]]; then
  echo "Se necesita una terminal para ingresar la contraseña (use ssh -t)." >&2
  exit 1
fi
opciones=(wifi-sec.key-mgmt wpa-psk connection.autoconnect no
  connection.autoconnect-priority 10 connection.autoconnect-retries 0)
if [[ "$SOLO_LOCAL" = 1 ]]; then
  opciones+=(ipv4.never-default yes ipv4.ignore-auto-dns yes
    ipv6.never-default yes ipv6.ignore-auto-dns yes)
fi
if [[ -n "$PASSWORD" ]]; then opciones+=(wifi-sec.psk "$PASSWORD"); fi
nmcli connection add type wifi con-name "$NOMBRE" ifname "$IFACE" ssid "$SSID" "${opciones[@]}"
if ! nmcli --ask connection up id "$NOMBRE"; then
  nmcli connection delete id "$NOMBRE"
  exit 1
fi
nmcli connection modify id "$NOMBRE" connection.autoconnect yes

echo "Conectado a '$SSID' con el perfil '$NOMBRE'."
nmcli -f GENERAL.STATE,GENERAL.CONNECTION,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS device show "$IFACE"
echo "Ruta por defecto:"
ip route show default

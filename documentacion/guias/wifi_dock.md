# Wi-Fi en el dock del Go2

**Estado:** configuración verificada el 19/11/2026 sobre el dock `192.168.123.18`, con acceso SSH por Ethernet y por Wi-Fi. Este documento describe lo que se instaló, cómo agregar otra red y qué falta para que el robot emita su propia red en el huerto.

## 1. Resumen

El dock se conectó a una Wi-Fi existente en modo **STA** (cliente), usando NetworkManager. No se modificó `eth0`, la IP `192.168.123.18` ni el `cyclonedds.xml`.

Conexión de referencia:

| Dato | Valor |
| --- | --- |
| Interfaz | `wlan0` |
| Adaptador | Realtek RTL8188EUS (`0bda:8179`) |
| Driver | `r8188eu` |
| SSID configurado | `WiFi Laboratorio Azufre 2G` |
| Perfil NetworkManager | `azufre-2g` |
| IP del dock por Wi-Fi | `192.168.71.199/23` |
| Puerta de enlace | `192.168.70.3` |
| DNS | `146.83.108.144`, `146.83.108.152`, `146.83.183.94`, `8.8.8.8`, `8.8.4.4` |

La contraseña **no se guarda en este repositorio**. NetworkManager la almacena en el perfil del dock, con permisos de root.

## 2. Estado del adaptador

El adaptador funciona como cliente Wi-Fi, pero no como punto de acceso:

```text
WIFI-PROPERTIES.2GHZ:  yes
WIFI-PROPERTIES.5GHZ:  no
WIFI-PROPERTIES.WPA2:  yes
WIFI-PROPERTIES.AP:    no
```

Consecuencias:

- Solo puede conectarse a redes de **2.4 GHz**. Un SSID de 5 GHz no aparece en el escaneo.
- Puede escanear y unirse a redes WPA2 existentes.
- No puede emitir una red propia con este driver. `hostapd` y `dnsmasq` están instalados, pero el driver `r8188eu` no ofrece modo AP utilizable.
- El comando `iw dev info` falla con este driver; NetworkManager y `wpa_supplicant` sí funcionan para STA.

## 3. Rutas y prioridad

Después de conectar el Wi-Fi, el dock quedó con dos rutas por defecto:

```text
default via 192.168.70.3     dev wlan0 metric 600   # Wi-Fi, preferida
default via 192.168.123.222  dev eth0  metric 700   # Ethernet/VM, respaldo
```

La ruta Wi-Fi gana por tener menor métrica. Por eso el dock usa internet por Wi-Fi aunque el cable Ethernet siga conectado. La red interna del robot (`192.168.123.0/24`) sigue saliendo por `eth0`.

El perfil quedó persistente:

```text
connection.autoconnect:          yes
connection.autoconnect-priority: 10
connection.autoconnect-retries:  0 (forever)
```

Al encender el dock, NetworkManager intentará conectarse solo a esa red cuando esté en rango.

## 4. Acceso desde la VM

La VM tiene `enp0s3` en `192.168.71.0/23`, la misma subred que el Wi-Fi del dock. Por eso llega directamente:

```bash
ssh unitree@192.168.71.199
```

La llave SSH del dock se verificó contra la huella del acceso por Ethernet antes de agregarla a `known_hosts`. No hace falta cambiar nada en la VM para este acceso.

Notas:

- `enp0s8` es el puente Ethernet hacia el robot; si se desconecta el cable, ese camino desaparece, pero el SSH por Wi-Fi sigue funcionando.
- La IP `192.168.71.199` es DHCP y puede cambiar al reiniciar o reconectar. Se consulta en el dock con `ip -br addr show wlan0`.
- El acceso al control `192.168.123.161` desde la VM por Wi-Fi no está configurado. El dock sigue hablando con `.161` por `eth0`; para llevar DDS desde la VM por Wi-Fi habría que configurar al dock como router/NAT.

### 4.1. Desplegar y abrir la web por Wi-Fi

Los scripts del repositorio aceptan `usuario@ip`. Con el dock en Wi-Fi:

```bash
scripts/subir_al_robot.sh unitree@192.168.71.199
scripts/iniciar_en_robot.sh unitree@192.168.71.199
```

La web queda en `http://192.168.71.199:5000`. `iniciar_en_robot.sh` muestra la URL con la IP usada para conectarse, así que no depende de `192.168.123.18`. Si el dock todavía no tiene el `.venv`, ejecute primero:

```bash
scripts/preparar_dock.sh unitree@192.168.71.199
```

Esto permite trabajar sin el cable Ethernet; el puerto `.18` sigue existiendo para la red interna del robot.

## 5. Agregar otra red Wi-Fi

Se agregó el script [`dock_conectar_wifi.sh`](../../scripts/red/dock_conectar_wifi.sh). Crea o reemplaza un perfil de NetworkManager, pide la contraseña por terminal y deja el perfil con `autoconnect`.

### 5.1. Uso

Desde la raíz del repositorio, con el dock accesible por Ethernet:

```bash
scp scripts/red/dock_conectar_wifi.sh unitree@192.168.123.18:~/
ssh -t unitree@192.168.123.18 'sudo bash ~/dock_conectar_wifi.sh --ssid "MiRed"'
```

O por Wi-Fi, si ya está conectado:

```bash
scp scripts/red/dock_conectar_wifi.sh unitree@192.168.71.199:~/
ssh -t unitree@192.168.71.199 'sudo bash ~/dock_conectar_wifi.sh --ssid "MiRed"'
```

El script pide la contraseña de la Wi-Fi. También acepta opciones:

```bash
sudo bash ~/dock_conectar_wifi.sh --ssid "MiRed" --iface wlan0 --name mi-red
sudo bash ~/dock_conectar_wifi.sh --name mi-red --delete
```

- `--ssid`: nombre de la red (obligatorio salvo con `--delete`).
- `--password`: contraseña; si se omite, se pide por terminal. Evite usarla en shells compartidos porque queda en el historial y en la lista de procesos.
- `--iface`: interfaz Wi-Fi, por defecto `wlan0`.
- `--name`: nombre del perfil, por defecto `sabueso-wifi`.
- `--delete`: elimina el perfil indicado.

Si tu copia del script no tiene permiso de ejecución, usa `bash` (como en los ejemplos) o ejecuta `chmod +x ~/dock_conectar_wifi.sh`.

El script no toca `eth0` ni la IP `192.168.123.18`. La contraseña queda en el perfil de NetworkManager del dock, no en el repositorio.

### 5.2. Hotspot del teléfono

Para el huerto, el hotspot debe estar en **2.4 GHz**; si el teléfono lo configura solo en 5 GHz, el adaptador no lo verá. El flujo es el mismo: crear el hotspot, ejecutar el script con el SSID y la contraseña, y conectarse desde el notebook a la IP que reciba `wlan0`.

## 6. Mejora pendiente: que el robot emita su propia red

El adaptador actual **no puede hacer AP**. Para que el dock emita una red propia hay tres caminos:

### 6.1. Router de viaje conectado a `eth0` (recomendado para el huerto)

Un router portátil conectado al `eth0` del dock emite Wi-Fi 2.4/5 GHz y el notebook se conecta a él. Ventajas:

- No depende del driver Wi-Fi del Jetson.
- No requiere `hostapd` ni cambiar el adaptador actual.
- Mantiene `eth0` y la IP `192.168.123.18` para la red interna del robot.
- Permite seguir usando la VM con un cable corto al router, si se necesita el puente Ethernet.

Hay que configurar la LAN del router para que no choque con `192.168.123.0/24`. Una opción es usar otra subred en la LAN del router y una ruta/NAT hacia `192.168.123.0/24`; otra es asignar al router una IP libre de esa red, por ejemplo `192.168.123.2`, y dejar el DHCP en un rango que no incluya `.18` ni `.161`. La configuración exacta depende del modelo.

### 6.2. Adaptador USB con AP real

Cambiar el RTL8188EUS por un adaptador que soporte AP en Linux. Candidatos a verificar con JetPack 5.1.1 y kernel 5.10:

- AR9271 (`ath9k_htc`), 2.4 GHz, soporte AP en mainline.
- MT7612U (`mt76x2u`), 2.4/5 GHz, soporte AP en mainline.

La implementación sería `hostapd` + `dnsmasq` + una unidad systemd:

- AP en `wlan0` con IP `10.42.0.1/24`.
- DHCP para los clientes.
- `ip_forward=1` y NAT/MASQUERADE de `10.42.0.0/24` hacia `eth0`.
- **No** poner `eth0` en un puente con `wlan0`: el `cyclonedds.xml` y la comunicación con `.161` usan `eth0`, y un puente cambiaría ese camino.
- Contraseña WPA2 fuera del repositorio, en un archivo root-only o en el perfil de NetworkManager.

Antes de comprar, conviene probar el modelo exacto en el dock y confirmar que el driver aparezca en `iw list` con `AP` entre los modos soportados.

### 6.3. Hotspot 2.4 GHz + adaptador actual

Es la opción más simple y ya está probada: el teléfono o el notebook crea un hotspot 2.4 GHz y el dock se conecta como STA. Depende de que el hotspot esté encendido y de que su SSID/contraseña estén configurados.

## 7. Verificación

En el dock:

```bash
nmcli -f GENERAL.STATE,GENERAL.CONNECTION,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS device show wlan0
ip route show default
ping -c 3 192.168.70.3
getent hosts github.com
curl -fsS -o /dev/null -m 15 https://archive.ubuntu.com && echo INTERNET_OK
```

En la VM:

```bash
ping -c 3 192.168.71.199
ssh unitree@192.168.71.199 'echo WIFI_SSH_OK; ip -br -4 addr show wlan0'
```

Resultado esperado:

- `wlan0` en estado `connected`.
- Ruta por defecto Wi-Fi con métrica menor que la de `eth0`.
- DNS y HTTPS funcionando.
- SSH por la IP Wi-Fi del dock.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
| --- | --- | --- |
| El SSID no aparece | Red de 5 GHz o fuera de rango | Usar una red de 2.4 GHz; acercarse al AP |
| `nmcli connection up` falla | Contraseña incorrecta o SSID mal escrito | Volver a ejecutar el script y revisar el SSID |
| La IP cambió | DHCP del laboratorio | `ip -br addr show wlan0` en el dock, o revisar el router |
| SSH: advertencia por host key | La IP cambió o el dock se reinstaló | Verificar la huella y actualizar `known_hosts` |
| Sin internet por Wi-Fi | DNS o puerta de enlace del AP | `nmcli device show wlan0`, `resolvectl status` |
| Se quiere volver al cable | — | Conectar `eth0`; el perfil Wi-Fi puede quedar como respaldo |

Rollback de un perfil:

```bash
sudo nmcli connection delete azufre-2g
```

El acceso por Ethernet a `192.168.123.18` sigue disponible mientras el cable esté conectado.

## 9. Seguridad

- La contraseña de la Wi-Fi no se versiona. Queda en `/etc/NetworkManager/system-connections/`, con permisos de root.
- El script pide la contraseña por terminal; evitar `--password` en comandos que queden en el historial.
- Para un AP futuro, usar WPA2 y una contraseña fuera del repositorio. No reutilizar la clave del laboratorio.
- El adaptador actual no ofrece AP; no forzar `hostapd` con `r8188eu`, porque el driver no lo soporta de forma confiable.

## 10. Referencias

- [README del repositorio](../../README.md).
- [Guía de VirtualBox y red del operador](guia_virtualbox_robot.md).
- [Script para conectar el dock a una Wi-Fi existente](../../scripts/red/dock_conectar_wifi.sh).
- [Script de salida a internet del dock](../../scripts/red/dock_salida_internet.sh).

# Opciones de conexión inalámbrica en el huerto (sin Internet)

Propuestas para que el PC del operario y el dock del Go2 se comuniquen por Wi-Fi en el huerto, sin cable y sin Internet. Documento de referencia para mejoras futuras; no describe nada implementado salvo lo indicado como verificado.

## Punto de partida (verificado el 21/12/2026)

- El dock usa el adaptador USB RTL8188EUS (`0bda:8179`). Funciona **solo como cliente (STA) en 2,4 GHz** y **no puede emitir su propia red**: `iw`/NetworkManager lo informan sin modo AP y la guía [`wifi_dock.md`](wifi_dock.md) lo confirma.
- Con el dock conectado a una Wi-Fi existente (`azufre-2g`, IP `192.168.70.203`) se comprobó SSH y la web (`:5000`, HTTP 200) desde el PC por Wi-Fi, sin usar el Ethernet.
- Por Wi-Fi no se llega al control del robot (`192.168.123.161`): el dock lo habla solo por `eth0`. Sirve para la API, la web y el video, no para DDS desde el PC.

## Resumen ordenado por recomendación

| # | Opción | Viabilidad | Costo | Estado | Comentario breve |
|---|---|---|---|---|---|
| 1 | Router portátil de 2,4 GHz, sin WAN, con DHCP | Alta | Router de viaje | Propuesta (`operacion_campo.md`), sin probar | La más simple y robusta. Mejora futura por la compra. |
| 2 | Raspberry Pi como punto de acceso (hotspot) | Alta | Pi 3/4/5 o Zero 2 W + power bank | Sin probar | Equivale a la 1 si ya se tiene la Pi. Requiere SD y configuración. |
| 3 | Hotspot del celular o del PC (2,4 GHz) | Alta | Ninguno | Sin probar | Ideal para demos. Forzar la banda de 2,4 GHz. |
| 4 | Adaptador USB con modo AP (p. ej. MT7612U) | Media | Adaptador USB | Sin probar | El dock emite su propia red con `nmcli ... hotspot`. Verificar el driver en JetPack 5.1.1. |
| 5 | Puente Wi-Fi a Ethernet (router o repetidor en modo cliente) | Media | Router o repetidor | Sin probar | Único caso que también da acceso a `192.168.123.161`. Queda un cable corto dentro del robot. |
| 6 | Wi-Fi AP integrado del Go2 | Incierta | Ninguno | Sin probar | Se activa desde la app de Unitree por Bluetooth. Falta comprobar si desde ese AP el PC llega a `192.168.123.18`. Al activarlo, el Go2 apaga su Wi-Fi cliente. |
| 7 | Parche `rtl8xxxu` con AP para el 8188EU | Baja | Ninguno | Parche en revisión en el kernel (v5, dic. 2026) | Con pérdida de tramas conocida. No recomendado en campo. |
| 8 | 4G del Go2 | No aplica | Plan de datos | — | Sirve para salir a Internet y necesita cobertura. No resuelve el enlace local. |

## Detalle de las opciones

### 1. Router portátil de 2,4 GHz sin WAN
El dock y el PC se conectan a la misma red local. En el dock se guarda el SSID con `scripts/red/dock_conectar_wifi.sh`. Sin WAN no hay Internet, pero la API y la web funcionan. Criterios de aceptación en [`operacion_campo.md`](operacion_campo.md).

### 2. Raspberry Pi como punto de acceso
Su Wi-Fi integrado soporta modo AP. Se crea la red con `nmcli device wifi hotspot` (o hostapd y dnsmasq) y el dock y el PC se unen a ella. Alimentar con un power bank de 5 V y 3 A. La Zero 2 W aguanta pocos clientes y tiene poco alcance; para dock y PC alcanza. Con un cable Ethernet entre la Pi y el robot también hace de puente (opción 5).

### 3. Hotspot del celular o del PC
El dock se conecta como cliente, igual que a `azufre-2g`. Forzar 2,4 GHz: algunos equipos emiten en 5 GHz por defecto y el adaptador no la ve.

### 4. Adaptador USB con modo AP
Con un adaptador que soporte AP (por ejemplo ALFA AWUS036ACM, chip MT7612U, usado en guías para Jetson Orin) el dock emite su propia red y el PC se conecta directo. Verificar antes que el driver cargue en JetPack 5.1.1 y que exponga el modo AP (`iw list`).

### 5. Puente Wi-Fi a Ethernet
Un router o repetidor en modo cliente, conectado por cable al puerto Ethernet del robot, y el PC unido a esa red. No depende del adaptador del dock y permite alcanzar `192.168.123.161`.

### 6. AP integrado del Go2
La documentación de Unitree indica que el Go2 admite Wi-Fi STA, Wi-Fi AP y 4G, y que solo uno de STA o AP está activo a la vez. Prueba pendiente:
1. Activar el Wi-Fi AP desde la app de Unitree y anotar nombre y contraseña.
2. Conectar el PC a ese AP.
3. Verificar SSH y web en `192.168.123.18` y acceso a `192.168.123.161`.

## Recomendación

- **Para el huerto:** opción 1, o la 2 si ya se tiene una Raspberry Pi.
- **Para demos:** opción 3.
- **Para operar sin cable y controlar el robot:** opción 5.
- **Para un dock autónomo, sin equipo externo:** opción 4.

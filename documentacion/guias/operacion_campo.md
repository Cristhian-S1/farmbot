# Operación de Sabueso en campo sin Internet

Conecte el notebook y el dock a un **router portátil de 2,4 GHz con DHCP**, los dos por Wi‑Fi. Alimente el router desde una batería y deje su puerto WAN libre. Use el adaptador del dock en modo estación (**STA**). La red externa del huerto puede funcionar sin cobertura móvil, DNS público ni acceso a Internet.

```mermaid
flowchart LR
  PC["Notebook / navegador"] <-->|"Wi-Fi 2,4 GHz"| AP["Router de campo / DHCP"]
  AP <-->|"Wi-Fi STA / wlan0"| DOCK["Dock Go2 / Flask 5000 / MJPEG 8080"]
  CAM["Cámara / control 192.168.123.161"] -->|"eth0 interno / RTP multicast"| DOCK
  DOCK --> DB["SQLite y fotos en el dock"]
```

El acceso Wi‑Fi en modo STA ya se registró en el laboratorio el 19/11/2026. El RTL8188EUS del dock, con el driver `r8188eu`, declara 2,4 GHz y WPA2 pero marca `WIFI-PROPERTIES.AP: no`. Consulte las mediciones de referencia en [Wi‑Fi en el dock](wifi_dock.md). La topología con router de campo queda pendiente de la prueba física descrita abajo.

## Alternativas

| Opción | Viabilidad | Condición para usarla |
| --- | --- | --- |
| Router portátil como LAN Wi‑Fi, con DHCP y sin WAN | Alta. Recomendado para los recorridos | WPA2-AES, 2,4 GHz, comunicación entre clientes, reserva DHCP y batería suficiente. Si el equipo ofrece modo *AP puenteado*, confirme quién presta DHCP. |
| Notebook Linux como AP con un adaptador compatible | Media. Útil como respaldo | Compruebe `iw list` y `nmcli -f WIFI-PROPERTIES.AP device show <interfaz>`. NetworkManager puede crear un hotspot con DHCP. Verifique que ofrezca WPA2 y que funcione con la WAN desconectada. |
| Hotspot de Windows | Condicionada a la versión de Windows y el driver | La función oficial comparte una conexión elegida. Pruebe si mantiene la red y asigna IP al dock sin Internet, incluso después de reiniciar. |
| Hotspot 2,4 GHz de teléfono | Media como respaldo temporal | Pruebe primero con los datos apagados. Algunos teléfonos u operadores condicionan el hotspot a una conexión móvil o aíslan clientes. Compruebe el acceso al dock desde el notebook y el tiempo antes de suspensión automática. |
| Datos móviles como WAN de un router LTE/5G o por USB al router | Opcional para asistencia remota | Requiere cobertura y plan. Use el router como LAN estable, con los servicios locales del dock accesibles aunque se pierda la WAN. Mantenga los puertos 22, 5000 y 8080 fuera de Internet. |
| USB Wi‑Fi que emita desde el dock | Condicionada a compatibilidad física | Seleccione por chipset y revisión. Valide soporte AP y WPA2 con la imagen de Unitree, consumo USB, asociación, DHCP y reinicio. Configure una subred propia en la interfaz Wi‑Fi. |
| Router con cable corto conectado al dock | Alternativa si el dock carece de Wi‑Fi funcional | Requiere un cable en el robot y un diseño de red que preserve cámara y control. Evite compartir DHCP con `eth0` interno o puentearlo con Wi‑Fi durante la puesta en marcha. |
| Repetidor o malla | Solo si la cobertura medida lo exige | Requiere un AP raíz y alimentación. Mida latencia, estabilidad y ancho de banda en ambos extremos. Un repetidor por sí solo no presta la LAN. |

Fuentes para las alternativas. [OpenWrt, configuración inalámbrica y aislamiento](https://openwrt.org/docs/guide-user/network/wifi/basic), [GL.iNet, LAN y DHCP](https://docs.gl-inet.com/router/en/4/interface_guide/lan_4.11/), [NetworkManager, nmcli](https://networkmanager.dev/docs/api/latest/nmcli/), [Microsoft, zona con cobertura inalámbrica móvil](https://support.microsoft.com/en-us/windows/use-your-windows-device-as-a-mobile-hotspot-c89b0fad-72d5-41e8-f7ea-406ad9036b85), [Android, capacidades de Soft AP](https://source.android.com/docs/core/connect/wifi-softap).

## Preparar en el laboratorio

1. Configure el router en modo router/LAN con LAN `10.42.10.1/24`, DHCP habilitado y SSID `Sabueso-Campo` de 2,4 GHz. Use un rango como `10.42.10.100–199` y reserve `10.42.10.110` para la MAC Wi‑Fi que el dock usa con ese SSID. Ajuste la reserva según el panel del router. Escoja otra subred si coincide con una red local o VPN. Desactive *client/AP isolation*, use una clave propia y desactive reenvíos de puertos.
2. Entre por Ethernet o consola para agregar el perfil del dock. El perfil utiliza DHCP y `--solo-local` evita que el Wi‑Fi del huerto instale una ruta por defecto o DNS. Compruebe el nombre real con `nmcli device status`. El script utiliza NetworkManager para pedir la contraseña y elimina el perfil nuevo si falla la activación.

   ```bash
   scp scripts/red/dock_conectar_wifi.sh unitree@192.168.123.18:~/
   ssh -t unitree@192.168.123.18 \
     'sudo bash ~/dock_conectar_wifi.sh --ssid Sabueso-Campo --name sabueso-campo --solo-local'
   ```

3. Conecte el notebook a ese SSID y compruebe la IP del dock en el router. Valide la huella SSH con la que obtuvo en el acceso directo. Desde Windows puede abrir la web en el navegador del host. Si usa WSL o VirtualBox para desplegar, pruebe el SSH desde ese entorno y seleccione la interfaz que llegue a la subred Wi‑Fi.

   ```bash
   ssh unitree@10.42.10.110 'ip -br -4 addr; ip route get 192.168.123.161'
   bash scripts/evaluar_robot.sh unitree@10.42.10.110 inventario
   ```

4. Con Internet en la PC, prepare los paquetes y la compilación. El dock recibe sus wheels por SSH. El modo CPU permite comprobar la puesta en marcha mientras se califica CUDA. El [procedimiento para GPU](gpu_dock.md) documenta la selección del wheel y la prueba estricta.

   ```bash
   bash scripts/preparar_dock.sh unitree@10.42.10.110
   bash scripts/subir_al_robot.sh unitree@10.42.10.110
   bash scripts/iniciar_en_robot.sh unitree@10.42.10.110 iniciar cpu
   ```

5. Para un despliegue posterior sin WAN, conserve el repositorio local, el entorno instalado en el dock y `ui/web/dist` correspondiente a la revisión. Use `SABUESO_WEB_PRECOMPILADA=1 bash scripts/subir_al_robot.sh unitree@10.42.10.110` para copiar esa compilación. Si solo desea reiniciar servicios, ejecute `iniciar_en_robot.sh` con el modo validado.

## Aceptación en el huerto

1. Desconecte la WAN y el cable Ethernet **entre el notebook y el robot**. Mantenga la red interna de cámara y control. Reinicie el router, el dock y el notebook una vez. Confirme que el dock recupera su perfil, IP y SSH.
2. Con servicios en marcha, ejecute `bash scripts/red/verificar_wifi_campo.sh 10.42.10.110`. Deben responder la portada, `/api/estructura` y una foto real de `/foto.jpg`. Compruebe también que `/estado` indique `"video": true`. Si falla en WSL/VM, repita desde el host para aislar el problema de red del entorno invitado.
3. Abra la web por la IP Wi‑Fi. Con el robot quieto, inicie un recorrido desde la interfaz, compruebe que aparecen capturas, consulte el estado del detector y detenga el recorrido. Verifique después que la captura quedó en el historial.
4. Repita en la primera y la última hilera y en los puntos donde haya sombra de señal. Registre distancia, canal, banda, RSSI si está disponible, pérdidas, tiempo de reconexión, latencia web y cortes del video. Como criterio inicial, complete un recorrido con 10 minutos de video continuo y recupere web y SSH tras apagar y encender el router. Ajuste estos objetivos con datos del predio.
5. Si el enlace se corta durante un recorrido, pruebe la recuperación de la interfaz y la persistencia de capturas. Como la API corre en el dock, el registro suele continuar localmente cuando se pierde solo el enlace con el notebook. Un fallo de la API activa la cola del robot.

La red de campo da acceso a SSH y a la aplicación. El control Unitree en `192.168.123.161` y el multicast de cámara permanecen en la red interna `eth0`. La prueba de campo usa los puertos de la aplicación y el control físico indicado en los requisitos del proyecto.

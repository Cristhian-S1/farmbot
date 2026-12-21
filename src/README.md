# src

Software del robot Unitree Go2 EDU que corre en el dock Jetson (192.168.123.18): durante un recorrido lee la cámara, detecta frutos verdes y maduros, y envía cada captura a la web del cliente (`ui/`).

## Estructura

| Ruta | Contenido |
| --- | --- |
| `recorrido/` | Recorrido: cámara → detección → envío de capturas |
| `camara/` | Lectura de la cámara frontal del Go2 |
| `deteccion/` | Detección de frutos de tomate con un modelo ONNX (entrenado con `ml/`) |
| `seguimiento/` | Rastreador: da a cada fruto un número que se mantiene entre cuadros, para contarlo una vez |
| `registro/` | Envío de las capturas a `ui/`, con cola local si la web no responde |
| `transmision/` | Video en vivo de la cámara para la web del cliente |
| `config.py` | Cámara, web, datos y configuración de detección (`SABUESO_MODELO`, `SABUESO_UMBRAL`, `SABUESO_BACKEND`) |

Flujo: `camara` → `deteccion` → `seguimiento` → `registro` → HTTP `POST /api/capturas` → `ui/`.

## Requisitos en el dock

Python 3.8 y OpenCV con GStreamer, ya instalados en la imagen del dock. Para detectar hacen falta además `onnxruntime` y NumPy reciente, que `scripts/preparar_dock.sh` instala en `~/Workspace/farmbot/.venv` (el `python3` del sistema no los tiene), y el modelo `sabueso.onnx` con su `sabueso.onnx.json` en `~/Workspace/farmbot/datos/modelo/` (o la ruta de `SABUESO_MODELO`). El modelo entregado está versionado en `ml/modelos/` y `scripts/subir_al_robot.sh` lo copia ahí. Sin modelo, el recorrido arranca pero avisa por stderr y no registra nada; si `SABUESO_MODELO` apunta a un archivo que no existe, falla al iniciar. `SABUESO_UMBRAL` (por defecto 0.5) fija el puntaje mínimo. Latencia medida en el dock: 0,46 s por cuadro en CPU; ver `ml/README.md`.

## Subir el código al robot

El repositorio se clona y actualiza en la PC; en el dock no se guardan credenciales de GitHub.

```bash
scripts/subir_al_robot.sh
```

Copia `src/` y la web del cliente (`ui/api` y `ui/web/dist`, que compila antes con `npm`) a `~/Workspace/farmbot` del dock, y el modelo de `ml/modelos/` a `datos/modelo/`. No toca `.venv` ni el resto de los datos del dock.

## Iniciar un recorrido

Desde la web: sección "Recorrido", elegir hilera y zona y "Iniciar recorrido". La API lanza el mismo comando que se puede usar a mano en el dock:

```bash
cd ~/Workspace/farmbot/src
SABUESO_UI_URL=http://<equipo-de-ui>:5000 ../.venv/bin/python -m recorrido --hilera 1
```

Cada captura es una foto (sin cajas dibujadas) con todas sus detecciones, cada una con su número de seguimiento. Solo se envía una captura cuando aparece un fruto nuevo; si no aparece ninguno, igual se envía una captura cada `CAPTURA_ZONA_S` segundos para marcar la zona como observada. `Ctrl+C` o "Detener recorrido" lo terminan y se avisa a la web. Las capturas que no se pudieron enviar quedan en `~/Workspace/farmbot/datos/pendientes/` y se reenvían en el siguiente envío.

El rastreador asocia con asignación húngara (no voraz), rechaza cajas de tamaño muy distinto, permite que una detección de baja confianza solo actualice pistas existentes y compensa el movimiento global de la cámara con correlación de fase (`SABUESO_SEGUIMIENTO_CMC=0` lo desactiva).

## Transmisión en vivo

En el dock, en otra terminal (puede correr junto a un recorrido):

```bash
cd ~/Workspace/farmbot/src
../.venv/bin/python -m transmision
```

`scripts/iniciar_en_robot.sh` la inicia junto con la web. El script usa el mismo entorno de inferencia en la transmisión y en los recorridos. Para pruebas a mano el backend predeterminado es `cpu`. Consulte los modos `cuda` y `cuda-mixto` y el comando de perfilado en la [guía GPU](../documentacion/guias/gpu_dock.md).

La web del cliente la muestra en la sección "Recorrido". También se puede abrir directamente:

| Ruta | Respuesta |
| --- | --- |
| `http://192.168.123.18:8080/video` | Video MJPEG |
| `http://192.168.123.18:8080/video?seguimiento=1` | Video con cada fruto encuadrado y numerado (el análisis corre solo mientras alguien lo mira; ~2 cuadros analizados por segundo en la CPU del dock) |
| `POST http://192.168.123.18:8080/seguimiento/reiniciar` | Vuelve a contar frutos desde cero |
| `http://192.168.123.18:8080/foto.jpg` | Último cuadro |
| `http://192.168.123.18:8080/estado` | FPS, disponibilidad de video y estado del detector con backend, proveedores y señal de error, en JSON |

## Modo demo y ajustes de seguimiento

Sin robot se puede usar una imagen fija o un video en bucle como cámara:

```bash
python -m transmision --imagen ../datos/demo/foto.jpg --puerto 8080
python -m recorrido --imagen ../datos/demo/foto.jpg --hilera 1 --zona 1 --duracion 30
python -m recorrido --video ../datos/demo/clip.mp4 --duracion 30
```

`python scripts/demo_offline.py` (desde la raíz) levanta la demo completa. En el recorrido real se mantiene la cámara GStreamer del Go2 (`--imagen/--video` solo se usan si se indican).

Ajustes de seguimiento (variables de entorno, ver `src/config.py`):

- `SABUESO_UMBRAL` (0,5): corte del detector para hallazgos.
- `SABUESO_UMBRAL_TRACKER` (0,3): corte bajo para que el rastreador reciba detecciones dudosas; solo actualizan pistas existentes (segunda etapa tipo ByteTrack). `SABUESO_UMBRAL_TRACKER_ALTO` (0,5) es el corte para crear pistas nuevas.
- `SABUESO_SEGUIMIENTO_MIN_GOLPES` (3) y `SABUESO_SEGUIMIENTO_MAX_PERDIDOS` (5).
- `SABUESO_SEGUIMIENTO_CMC` (0 por defecto): compensación de movimiento por correlación de fase; activar con `1` tras validarla con video del Go2.
- `SABUESO_ORT_INTRA_HILOS`, `SABUESO_ORT_INTER_HILOS`, `SABUESO_ORT_SPINNING`: ajustes opcionales de CPU para ONNX Runtime.
- `SABUESO_ESPERA_CAMARA_S` (12): si no llega el primer cuadro, el recorrido se cierra incompleto en vez de quedar "en curso". La zona activa se relee de `SABUESO_ZONA_ACTIVA` si la API la cambia en caliente.

## Pendiente

- Modelo de detección: entrenado (`ml/modelos/`, mAP@.5 0,731 en test) y funcionando en el dock con la GPU del dock (unos 85 ms por cuadro); falta medir su precisión con imágenes del Go2. Solo detecta `tomate_verde` y `tomate_maduro`: el huerto no tiene maleza ni deterioro del follaje.
- Movimiento del robot por las hileras, solo a través de un módulo de seguridad.
- Hilera y zona según la posición del robot.
- Evitar registrar varias veces el mismo hallazgo en cuadros seguidos.

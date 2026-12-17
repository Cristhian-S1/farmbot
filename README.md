# Sabueso

Sistema de monitoreo preventivo del cultivo de tomate para el predio Pampa Concordia (Arica). Proyecto IV, 2026.

## Contenido

| Ruta | Contenido |
| --- | --- |
| `documentacion/` | Contexto del proyecto: requisitos, informes, rúbrica, diagramas y planificación; guías operativas en `guias/` |
| `src/` | Software del robot Unitree Go2 EDU y del procesamiento de datos |
| `ui/` | Interfaz de usuario (plataforma web de consulta) |
| `ml/` | Entrenamiento, evaluación y exportación del detector; el modelo entregado está en `ml/modelos/` |
| `scripts/` | Arranque web local, despliegue al robot e inventario y evaluación de inferencia |
| `scripts/red/` | Red VM/PC ↔ robot: IP fija, NAT, salida a internet del dock y verificación |

## Puesta en marcha desde una PC nueva

La PC compila la web y despliega al dock del Go2 por SSH. El dock no necesita internet ni guarda credenciales de GitHub. Los scripts son de Bash: Linux, WSL o la VM de la [guía de VirtualBox](documentacion/guias/guia_virtualbox_robot.md).

Requisitos en la PC: Git, Node 20 o superior con npm, Python 3 con pip (solo para descargar los paquetes del dock) y cliente SSH.

1. **Clonar** el repositorio. Si la red bloquea el puerto 22 de GitHub, agregue a `~/.ssh/config`:
   ```
   Host github.com
     Hostname ssh.github.com
     Port 443
   ```
2. **Red con el robot**: cable Ethernet al Go2 encendido e IP fija en la PC dentro de `192.168.123.0/24` (por ejemplo `192.168.123.222/24`; `.18` y `.161` son del robot). Comprobar con `ping 192.168.123.18`.
3. **Preparar el dock** (una vez por robot, o al cambiar `scripts/dock/requirements.txt`): crea `~/Workspace/farmbot/.venv` con onnxruntime, NumPy y Flask para Python 3.8, sin internet en el robot.
   ```bash
   scripts/preparar_dock.sh            # por defecto unitree@192.168.123.18
   ```
4. **Subir** código, web y modelo (en cada cambio):
   ```bash
   scripts/subir_al_robot.sh
   ```
5. **Iniciar** la web y la transmisión de la cámara en el dock, y abrir `http://192.168.123.18:5000`. Para la primera prueba con el entorno CPU del paso 3:
   ```bash
   scripts/iniciar_en_robot.sh unitree@192.168.123.18 iniciar cpu
   ```
   El modo predeterminado del script es CUDA estricto. Prepare y valide el [entorno GPU](documentacion/guias/gpu_dock.md) antes de usarlo. Los recorridos se inician en la sección "Recorrido" de la web. El movimiento se realiza con el control físico.

Cada script pide la contraseña del dock por SSH. Si el robot está conectado por otra red (por ejemplo, el Wi-Fi del laboratorio), los tres scripts aceptan su dirección como primer argumento, `scripts/subir_al_robot.sh unitree@<ip>`, y la web queda en `http://<ip>:5000`. Para entrenar o reexportar el modelo en la PC, ver [`ml/README.md`](ml/README.md) (Python 3.10 o superior, `pip install -r ml/requirements.txt`).

## Red y VM

Para conectar **PC y robot por Wi‑Fi sin Internet**, consulte la [guía de operación en campo](documentacion/guias/operacion_campo.md). Use el mismo destino SSH en los scripts y la IP Wi‑Fi en el navegador.

La [guía de VirtualBox](documentacion/guias/guia_virtualbox_robot.md) explica cómo preparar la VM Ubuntu, fijar la IP `192.168.123.222/24`, compartir internet con el dock y verificar la conexión. También incluye cómo exportar la VM como OVA para otro operador.

## Web local y detector

- En Linux o WSL, prepare con `bash scripts/iniciar_web.sh preparar` e inicie con `bash scripts/iniciar_web.sh`. Abra `http://127.0.0.1:5000`. La preparación descarga dependencias y compila React. Consulte la [guía de la web](ui/README.md).
- La [evaluación del detector](documentacion/investigacion/reports/evaluacion_detector.md) interpreta los resultados y deja el plan de comparación con datos del Go2.

## Demo sin robot (defensa)

Para mostrar la web y la detección sin depender del dock ni de la red de campo, con un Python que tenga Flask, OpenCV y onnxruntime (por ejemplo `.venv`):

```bash
python scripts/demo_offline.py
# abrir http://127.0.0.1:5000
```

El script carga un escenario reproducible en `datos/demo_web` (no toca `ui/datos`), levanta la API y una cámara simulada con `python -m transmision --imagen ...`. En la sección **Recorrido**, "Iniciar recorrido" graba 30 s desde la imagen fija con el detector real; se puede cambiar la zona activa sin reiniciar. El escenario incluye por defecto alertas sintéticas de maleza/follaje y una captura pendiente para mostrar todos los estados del mapa; use `python scripts/cargar_demo.py --sin-alertas` si solo quiere frutos. La web avisa que el modelo actual solo evalúa frutos.

Opciones útiles: `--sin-video` (solo web), `--sin-modelo` (cajas sintéticas al cargar la semilla), `--abrir` (abre el navegador). `--camara-puerto` solo debe cambiarse si se recompila la web con `VITE_CAMARA_URL` acorde.

## Seguridad

Todo movimiento de un robot debe pasar por un único módulo de seguridad, y las pruebas con movimiento requieren a un operador presente con el control remoto físico. No suba contraseñas ni llaves al repositorio.

## Seguimiento

Las tareas del plan están en Beads (`bd ready`, `bd list`), con el prefijo `sabueso`.

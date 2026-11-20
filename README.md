# Sabueso

Sistema de monitoreo preventivo del cultivo de tomate para el predio Pampa Concordia (Arica). Proyecto IV, 2026.

## Contenido

| Ruta | Contenido |
| --- | --- |
| `documentacion/` | Contexto del proyecto: requisitos, informes, rúbrica, diagramas y planificación; guías operativas en `guias/` |
| `src/` | Software del robot Unitree Go2 EDU y del procesamiento de datos |
| `ui/` | Interfaz de usuario (plataforma web de consulta) |
| `ml/` | Entrenamiento, evaluación y exportación del detector; el modelo entregado está en `ml/modelos/` |
| `scripts/` | Despliegue al robot (`preparar_dock.sh`, `subir_al_robot.sh`, `iniciar_en_robot.sh`) |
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
5. **Iniciar** la web y la transmisión de la cámara en el dock, y abrir `http://192.168.123.18:5000`:
   ```bash
   scripts/iniciar_en_robot.sh         # o: scripts/iniciar_en_robot.sh unitree@192.168.123.18 detener|estado
   ```
   Los recorridos se inician desde la web, sección "Recorrido". El software no mueve el robot: se mueve con su control.

Cada script pide la contraseña del dock por SSH. Si el robot está conectado por otra red (por ejemplo, el Wi-Fi del laboratorio), los tres scripts aceptan su dirección como primer argumento, `scripts/subir_al_robot.sh unitree@<ip>`, y la web queda en `http://<ip>:5000`. Para entrenar o reexportar el modelo en la PC, ver [`ml/README.md`](ml/README.md) (Python 3.10 o superior, `pip install -r ml/requirements.txt`).

## Red y VM

La [guía de VirtualBox](documentacion/guias/guia_virtualbox_robot.md) explica cómo preparar la VM Ubuntu, fijar la IP `192.168.123.222/24`, compartir internet con el dock y verificar la conexión. También incluye cómo exportar la VM como OVA para otro operador.

## Seguridad

Todo movimiento de un robot debe pasar por un único módulo de seguridad, y las pruebas con movimiento requieren a un operador presente con el control remoto físico. No suba contraseñas ni llaves al repositorio.

## Seguimiento

Las tareas del plan están en Beads (`bd ready`, `bd list`), con el prefijo `sabueso`.

# Alerta de obstáculo con el LiDAR

El servicio `python -m obstaculo` (`src/obstaculo/`) lee la nube de puntos del LiDAR del Go2 y la pose del robot por DDS. Escribe `ui/datos/obstaculo.json` con el nivel (`libre`, `aviso` o `critico`) y la distancia al obstáculo de la franja frontal. La API lo entrega en `GET /api/obstaculo` y la web muestra un aviso fijo arriba en la sección «Recorrido». El aviso no frena al robot: el operario sigue conduciendo con el control remoto.

## Entorno en el dock (una vez)

Necesita `cyclonedds==0.10.2`, que no tiene paquete precompilado para aarch64 y Python 3.8: pip lo compila contra el CycloneDDS del SDK de Unitree (`~/cyclonedds_ws`, ya instalado en el dock). Se instala en un entorno aparte, `.venv-lidar`, para no tocar el de la detección. El dock necesita Internet y la hora correcta; si el reloj está atrasado, pip falla con `certificate is not yet valid`.

```bash
cd ~/Workspace/farmbot
python3 -m venv --without-pip .venv-lidar        # el dock no trae ensurepip
.venv/bin/python -m pip --python .venv-lidar/bin/python install numpy==1.24.4 typing_extensions
CYCLONEDDS_HOME=$HOME/cyclonedds_ws/install/cyclonedds \
  .venv/bin/python -m pip --python .venv-lidar/bin/python install cyclonedds==0.10.2
```

Estos comandos son los que se usaron para armar el entorno actual; no se repitieron desde cero después, porque el reloj del dock estaba atrasado y los certificados de PyPI no se validaban.

## Arranque

`scripts/iniciar_en_robot.sh <usuario@ip> iniciar <cpu|cuda-mixto>` arranca el servicio si existe `.venv-lidar`. Usa `~/cyclonedds_ws/cyclonedds.xml` (interfaz `eth0`) y escribe `obstaculo.log`. Sin `.venv-lidar` el resto del sistema funciona y la web muestra el aviso solo cuando hay datos.

## Qué mide

Tópicos `rt/utlidar/cloud_deskewed` (nube en el marco odom, unos 15 Hz) y `rt/utlidar/robot_pose`. La nube se pasa al marco del cuerpo con la pose. Cuenta solo una franja frontal; las plantas a los costados no disparan la alerta.

| Variable | Valor | Significado |
| --- | --- | --- |
| `SABUESO_OBSTACULO_ANCHO` | 0,5 m | Ancho de la franja, centrada en el robot |
| `SABUESO_OBSTACULO_ALCANCE` | 1,5 m | Hasta dónde mira, desde la nariz |
| `SABUESO_OBSTACULO_Z_MIN` / `Z_MAX` | 0,15 / 0,80 m | Altura sobre el suelo; descarta el suelo |
| `SABUESO_OBSTACULO_AVISO` | 1,5 m | Nivel `aviso` |
| `SABUESO_OBSTACULO_CRITICO` | 0,7 m | Nivel `critico` |
| `SABUESO_OBSTACULO_MIN_PUNTOS` | 8 | Mínimo de puntos para no alertar por ruido |
| `SABUESO_OBSTACULO_FRENTE` | 0,33 m | Del centro del cuerpo a la nariz |

La distancia es el percentil 10 de las distancias de los puntos de la franja. Se informa la lectura más cercana de los últimos 2 s, porque el LiDAR alterna entre distancias con el robot quieto. La API marca `sin_datos` si el archivo tiene más de 2 s.

## Pruebas

- Automáticas, sin LiDAR: `python -m pytest tests/test_obstaculo.py` y la clase `PruebasObstaculo` de `ui/api/test_api.py`.
- En el dock, 21 de diciembre de 2026: con el robot parado frente al borde de una mesa a ~1,2 m, el servicio entregó `aviso` a 1,21–1,22 m y la web mostró «Obstáculo al frente a 1,2 m».
- Sin probar: nivel `critico` con un objeto real, un poste del huerto, el robot en marcha y la calibración de los umbrales en terreno.

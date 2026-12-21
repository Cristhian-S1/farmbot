"""Publica en un archivo JSON el nivel de obstáculo al frente (lo lee la API).

Uso, en el dock, con CYCLONEDDS_URI apuntando a la interfaz del robot:
    python -m obstaculo
"""
import json
import os
import time

import numpy as np
from cyclonedds.domain import DomainParticipant
from cyclonedds.sub import DataReader
from cyclonedds.topic import Topic

from obstaculo.lidar import a_cuerpo, distancia_frontal, nivel, yaw_de
from obstaculo.mensajes import PointCloud2, PoseStamped

TOPICO = "rt/utlidar/cloud_deskewed"  # en el marco odom; la pose del cuerpo lo lleva al marco del robot
TOPICO_POSE = "rt/utlidar/robot_pose"
POSE_VIGENTE_S = 1.0
SALIDA = os.environ.get("SABUESO_OBSTACULO_ARCHIVO", os.path.join(os.path.dirname(__file__), "..", "..", "ui", "datos", "obstaculo.json"))
MANTENER_S = 1.0  # una alerta no parpadea: dura al menos esto tras la última lectura cercana


def escribir(estado):
    tmp = SALIDA + ".tmp"
    with open(tmp, "w") as f:
        json.dump(estado, f)
    os.replace(tmp, SALIDA)


def main():
    os.makedirs(os.path.dirname(os.path.abspath(SALIDA)), exist_ok=True)
    dp = DomainParticipant(0)
    lector = DataReader(dp, Topic(dp, TOPICO, PointCloud2))
    lector_pose = DataReader(dp, Topic(dp, TOPICO_POSE, PoseStamped))
    pose, pose_t = None, 0.0
    ultimo = {"nivel": "libre", "distancia_m": None}
    cercano_hasta = 0.0
    visto = 0.0  # última nube recibida: si el LiDAR calla, la API lo ve como «sin datos»
    while True:
        for q in lector_pose.take(20):
            o, p = q.pose.orientation, q.pose.position
            pose, pose_t = ((p.x, p.y, p.z), yaw_de(o.x, o.y, o.z, o.w)), time.monotonic()
        mensajes = lector.take(20)
        if mensajes and pose and time.monotonic() - pose_t < POSE_VIGENTE_S:
            m = mensajes[-1]
            visto = time.time()
            xyz = np.frombuffer(bytes(m.data), dtype=np.uint8).reshape(-1, m.point_step)[:, :12].copy().view(np.float32).reshape(-1, 3)
            d = distancia_frontal(a_cuerpo(xyz, *pose))
            n = nivel(d)
            ahora = time.monotonic()
            if n != "libre":
                cercano_hasta = ahora + MANTENER_S
                ultimo = {"nivel": n, "distancia_m": round(d, 2)}
            elif ahora < cercano_hasta:
                pass  # conserva la última alerta
            else:
                ultimo = {"nivel": "libre", "distancia_m": None}
        if visto:
            escribir(dict(ultimo, t=visto))
        time.sleep(0.1)


if __name__ == "__main__":
    main()

"""Distancia al obstáculo frontal a partir de la nube de puntos del LiDAR (sin dependencias de DDS)."""
import os

import numpy as np

ALCANCE_M = float(os.environ.get("SABUESO_OBSTACULO_ALCANCE", "1.5"))  # medido desde la nariz del robot
ANCHO_M = float(os.environ.get("SABUESO_OBSTACULO_ANCHO", "0.5"))  # franja frontal, centrada en el robot
Z_MIN_M = float(os.environ.get("SABUESO_OBSTACULO_Z_MIN", "0.15"))  # altura sobre el suelo; descarta el suelo
Z_MAX_M = float(os.environ.get("SABUESO_OBSTACULO_Z_MAX", "0.80"))
AVISO_M = float(os.environ.get("SABUESO_OBSTACULO_AVISO", "1.5"))
CRITICO_M = float(os.environ.get("SABUESO_OBSTACULO_CRITICO", "0.7"))
MIN_PUNTOS = int(os.environ.get("SABUESO_OBSTACULO_MIN_PUNTOS", "8"))  # evita alertas por ruido
FRENTE_M = float(os.environ.get("SABUESO_OBSTACULO_FRENTE", "0.33"))  # del centro del cuerpo a la nariz


def yaw_de(qx, qy, qz, qw):
    return float(np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz)))


def a_cuerpo(xyz, posicion, yaw):
    """Pasa una nube en el marco odom a coordenadas del robot: x al frente, y a la izquierda,
    z la altura sobre el suelo (en odom, z = 0 es el suelo). `posicion` y `yaw` son la pose del cuerpo en odom."""
    d = xyz - np.asarray(posicion, dtype=np.float32)
    c, s = np.cos(yaw), np.sin(yaw)
    x = d[:, 0] * c + d[:, 1] * s
    y = -d[:, 0] * s + d[:, 1] * c
    z = xyz[:, 2]  # en odom el suelo está en z = 0, aunque el robot esté agachado
    return np.stack([x, y, z], axis=1)


def distancia_frontal(cuerpo):
    """Distancia (m) desde la nariz al obstáculo más cercano en la franja frontal, o None.

    cuerpo: arreglo (N, 3) de `a_cuerpo`. Solo cuenta lo que está delante y dentro de ANCHO_M:
    las plantas a los costados no molestan.
    """
    x, y, z = cuerpo[:, 0] - FRENTE_M, cuerpo[:, 1], cuerpo[:, 2]
    en_franja = (x > 0.0) & (x < ALCANCE_M) & (np.abs(y) < ANCHO_M / 2) & (z > Z_MIN_M) & (z < Z_MAX_M)
    if np.count_nonzero(en_franja) < MIN_PUNTOS:
        return None
    return float(np.percentile(x[en_franja], 10))


def nivel(distancia):
    if distancia is None:
        return "libre"
    if distancia <= CRITICO_M:
        return "critico"
    return "aviso" if distancia <= AVISO_M else "libre"


def mas_cercana(lecturas, ahora, distancia, ventana_s):
    """Guarda la lectura en `lecturas` (deque) y devuelve la menor de los últimos `ventana_s` segundos."""
    if distancia is not None:
        lecturas.append((ahora, distancia))
    while lecturas and ahora - lecturas[0][0] > ventana_s:
        lecturas.popleft()
    return min((d for _, d in lecturas), default=None)

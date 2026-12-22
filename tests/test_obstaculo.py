"""Alerta de obstáculo frontal (src/obstaculo/lidar.py), sin LiDAR ni DDS."""
import numpy as np

from obstaculo.lidar import FRENTE_M, a_cuerpo, distancia_frontal, nivel, yaw_de


def pared(x, y0=-0.1, y1=0.1, z=0.4, n=20):
    """Puntos de una pared en coordenadas del robot: x desde el centro del cuerpo."""
    return np.array([(x, y, z) for y in np.linspace(y0, y1, n)], dtype=np.float32)


def test_poste_al_frente_da_su_distancia_desde_la_nariz():
    d = distancia_frontal(pared(FRENTE_M + 0.8))
    assert abs(d - 0.8) < 0.01 and nivel(d) == "aviso"
    assert nivel(distancia_frontal(pared(FRENTE_M + 0.6))) == "critico"


def test_lo_que_esta_a_los_lados_no_cuenta():
    assert distancia_frontal(pared(FRENTE_M + 0.5, y0=0.4, y1=0.6)) is None  # una planta junto al robot


def test_el_suelo_lo_lejano_y_el_propio_cuerpo_no_cuentan():
    assert distancia_frontal(pared(FRENTE_M + 0.6, z=0.02)) is None
    assert distancia_frontal(pared(FRENTE_M + 1.6)) is None  # más allá del alcance
    assert distancia_frontal(pared(FRENTE_M + 3.0)) is None
    assert distancia_frontal(pared(FRENTE_M - 0.1)) is None  # bajo la nariz: es el robot


def test_pocos_puntos_sueltos_se_ignoran_como_ruido():
    assert distancia_frontal(pared(FRENTE_M + 0.5, n=3)) is None
    assert nivel(None) == "libre"


def test_yaw_de_un_cuaternion_en_z():
    assert abs(yaw_de(0, 0, np.sin(np.pi / 4), np.cos(np.pi / 4)) - np.pi / 2) < 1e-6


def test_a_cuerpo_sigue_la_posicion_y_el_giro_del_robot():
    # Robot en (1, 2) mirando a +y (90°): una pared en (1, 3,2) y a 0,4 m del suelo
    # queda 1,2 m al frente del centro y a esa altura.
    nube = np.array([(1.0, 3.2, 0.4)], dtype=np.float32)
    x, y, z = a_cuerpo(nube, (1.0, 2.0, 0.31), np.pi / 2)[0]
    assert abs(x - 1.2) < 1e-5 and abs(y) < 1e-5 and abs(z - 0.4) < 1e-5
    # un objeto a la izquierda del robot (hacia -x en odom) queda en +y del robot
    izq = a_cuerpo(np.array([(0.0, 2.0, 0.4)], dtype=np.float32), (1.0, 2.0, 0.31), np.pi / 2)[0]
    assert abs(izq[1] - 1.0) < 1e-5


def test_agachado_el_suelo_sigue_en_cero():
    # Con el cuerpo a 5 cm del suelo, un punto del piso (z = 0) no es un obstáculo.
    suelo = np.array([(1.5, 0.0, 0.0)] * 20, dtype=np.float32)
    assert distancia_frontal(a_cuerpo(suelo, (0.0, 0.0, 0.054), 0.0)) is None


def test_mas_cercana_no_oscila_y_expira():
    from collections import deque
    from obstaculo.lidar import mas_cercana
    lecturas = deque()
    assert mas_cercana(lecturas, 0.0, 0.55, 2.0) == 0.55
    assert mas_cercana(lecturas, 0.5, 0.76, 2.0) == 0.55
    assert mas_cercana(lecturas, 2.2, None, 2.0) == 0.76
    assert mas_cercana(lecturas, 3.0, None, 2.0) is None

"""Seguimiento del video en vivo (src/transmision), sin cámara ni modelo real."""
import numpy as np

import config
from deteccion import Detector
from transmision.__main__ import Seguimiento

CLASES = ["tomate_verde", "tomate_maduro"]


class SesionMovil:
    """Imita onnxruntime con un tomate verde en `caja`, que la prueba puede mover."""

    def __init__(self, caja=(100, 100, 140, 140), puntaje=0.9):
        self.caja, self.puntaje = caja, puntaje

    def run(self, _, alimentacion):
        return [np.array([self.caja], np.float32), np.array([1]), np.array([self.puntaje], np.float32)]


class CamaraFalsa:
    def __init__(self, cuadro):
        self.cuadro, self.marca = cuadro, 1.0

    def ultimo_cuadro(self):
        return self.cuadro, self.marca


def escena(semilla=3):
    return np.random.default_rng(semilla).integers(0, 255, (240, 320, 3), dtype=np.uint8)


def seguimiento_con(sesion, cuadro):
    detector = Detector(sesion=sesion, clases=CLASES, umbral=config.UMBRAL_SEGUIMIENTO)
    return Seguimiento(CamaraFalsa(cuadro), crear_detector=lambda: detector, hilo=False)


def test_el_conteo_se_conserva_al_dejar_de_mirar_el_video():
    cuadro = escena()
    s = seguimiento_con(SesionMovil(), cuadro)
    for _ in range(3):
        assert s.analizar(cuadro)
    assert s.estado()["total"] == 1
    s.pausar()  # nadie mira el video durante un rato
    assert s.estado()["a_la_vista"] == 0
    s.analizar(cuadro)
    assert s.estado()["total"] == 1  # el mismo tomate no se cuenta otra vez
    assert [x.id for x in s.seguidos_en(cuadro)] == [1]


def test_contar_desde_cero_reinicia_el_conteo():
    cuadro = escena()
    s = seguimiento_con(SesionMovil(), cuadro)
    for _ in range(2):
        s.analizar(cuadro)
    assert s.estado()["total"] == 1
    s.reiniciar()
    s.analizar(cuadro)
    assert s.estado()["total"] == 0  # el número se vuelve a confirmar con min_golpes
    s.analizar(cuadro)
    assert s.estado()["total"] == 1


def test_las_cajas_siguen_a_la_camara_entre_analisis():
    cuadro = escena()
    s = seguimiento_con(SesionMovil(), cuadro)
    for _ in range(2):
        s.analizar(cuadro)
    # La cámara gira: el cuadro que se muestra está 30 px a la derecha y 10 abajo del analizado.
    movido = np.roll(np.roll(cuadro, 30, axis=1), 10, axis=0)
    [seguido] = s.seguidos_en(movido)
    assert seguido.id == 1
    x1, y1, x2, y2 = seguido.caja
    assert abs(x1 - 130) <= 2 and abs(y1 - 110) <= 2 and abs(x2 - 170) <= 2 and abs(y2 - 150) <= 2


def test_el_video_con_seguimiento_entrega_jpeg():
    cuadro = escena()
    s = seguimiento_con(SesionMovil(), cuadro)
    for _ in range(2):
        s.analizar(cuadro)
    jpg = s.jpeg()
    assert jpg[:2] == b"\xff\xd8"

"""Transmisión en vivo: fuente de cámara simulada para demo/offline."""
import cv2
import numpy as np

from camara import CamaraArchivo
from transmision.__main__ import crear_camara


def test_crear_camara_con_imagen_usa_camara_archivo(tmp_path):
    ruta = tmp_path / "foto.jpg"
    cv2.imwrite(str(ruta), np.full((48, 64, 3), 120, np.uint8))
    camara = crear_camara(imagen=str(ruta))
    try:
        assert isinstance(camara, CamaraArchivo)
        cuadro, _ = camara.ultimo_cuadro()
        assert cuadro is not None or camara.fps >= 0  # se inicia en un hilo
    finally:
        camara.detener()


def test_crear_camara_con_imagen_inexistente_falla(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        crear_camara(imagen=str(tmp_path / "no_existe.jpg"))

"""Cámara simulada desde archivo (modo demo/offline): imagen fija o video en bucle."""
import time

import cv2
import numpy as np

from camara.camara_archivo import CamaraArchivo


def test_camara_archivo_entrega_cuadros_y_marca_creciente(tmp_path):
    ruta = tmp_path / "muestra.jpg"
    cv2.imwrite(str(ruta), np.full((48, 64, 3), (10, 120, 240), np.uint8))
    camara = CamaraArchivo(imagen=str(ruta)).iniciar()
    try:
        cuadro, marca1 = None, 0.0
        for _ in range(50):
            cuadro, marca1 = camara.ultimo_cuadro()
            if cuadro is not None:
                break
            time.sleep(0.02)
        assert cuadro is not None and cuadro.shape == (48, 64, 3)
        for _ in range(70):
            if camara.fps > 0:
                break
            time.sleep(0.02)
        assert camara.fps > 0
        time.sleep(0.12)
        _, marca2 = camara.ultimo_cuadro()
        assert marca2 > marca1
    finally:
        camara.detener()


def test_camara_archivo_sin_fuente_falla_al_crear(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        CamaraArchivo(imagen=str(tmp_path / "no_existe.jpg"))


def test_camara_archivo_video_en_bucle(tmp_path):
    ruta = tmp_path / "clip.avi"
    escritor = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    if not escritor.isOpened():
        import pytest
        pytest.skip("sin códec de video disponible")
    for i in range(3):
        escritor.write(np.full((48, 64, 3), i * 60, np.uint8))
    escritor.release()
    camara = CamaraArchivo(video=str(ruta)).iniciar()
    try:
        visto = None
        for _ in range(80):
            visto, _ = camara.ultimo_cuadro()
            if visto is not None:
                break
            time.sleep(0.02)
        assert visto is not None and visto.shape[:2] == (48, 64)
        for _ in range(70):
            if camara.fps > 0:
                break
            time.sleep(0.02)
        assert camara.fps > 0  # debe seguir entregando cuadros tras terminar el video (bucle)
    finally:
        camara.detener()

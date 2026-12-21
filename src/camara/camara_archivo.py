"""Cámara simulada desde un archivo para demo/offline y pruebas sin robot.

- `imagen`: repite la misma foto como si fuera un video (útil para la defensa).
- `video`: reproduce un clip en bucle.

Expone la misma interfaz que `CamaraFrontal` (`iniciar`, `detener`, `ultimo_cuadro`, `fps`).
"""
import os
import threading
import time

import cv2


class CamaraArchivo:
    def __init__(self, imagen=None, video=None, intervalo_imagen=0.12):
        if bool(imagen) == bool(video):
            raise ValueError("indica una imagen o un video, no ambos")
        self.imagen = None
        self.video = None
        if imagen:
            if not os.path.isfile(imagen):
                raise FileNotFoundError("no existe la imagen: %s" % imagen)
            cuadro = cv2.imread(imagen)
            if cuadro is None:
                raise ValueError("no se pudo leer la imagen: %s" % imagen)
            self.imagen = cuadro
        else:
            if not os.path.isfile(video):
                raise FileNotFoundError("no existe el video: %s" % video)
            cap = cv2.VideoCapture(video)
            if not cap.isOpened():
                raise ValueError("no se pudo abrir el video: %s" % video)
            cap.release()
            self.video = video
        self.intervalo_imagen = max(float(intervalo_imagen), 0.01)
        self._lock = threading.Lock()
        self._cuadro = None
        self._marca = 0.0
        self._detener = threading.Event()
        self._hilo = None
        self._fps = 0.0
        self._cuadros = 0

    @property
    def fps(self):
        return self._fps

    def iniciar(self):
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()
        return self

    def detener(self):
        self._detener.set()
        if self._hilo:
            self._hilo.join(timeout=3)

    def ultimo_cuadro(self):
        with self._lock:
            return self._cuadro, self._marca

    def _publicar(self, cuadro):
        with self._lock:
            self._cuadro = cuadro
            self._marca = time.time()
            self._cuadros += 1

    def _bucle(self):
        t0, cuenta = time.time(), 0
        if self.imagen is not None:
            while not self._detener.is_set():
                self._publicar(self.imagen.copy())
                cuenta += 1
                ahora = time.time()
                if ahora - t0 >= 1.0:
                    self._fps, t0, cuenta = cuenta / (ahora - t0), ahora, 0
                self._detener.wait(self.intervalo_imagen)
            return

        cap = cv2.VideoCapture(self.video)
        fps_video = cap.get(cv2.CAP_PROP_FPS) or 0.0
        pausa = min(max(1.0 / fps_video, 0.01), 0.5) if fps_video > 0 else 0.05
        try:
            while not self._detener.is_set():
                ok, cuadro = cap.read()
                if not ok:
                    # Fin del clip: vuelve al inicio para dejar la demo en bucle.
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, cuadro = cap.read()
                    if not ok:
                        self._detener.wait(0.2)
                        continue
                self._publicar(cuadro)
                cuenta += 1
                ahora = time.time()
                if ahora - t0 >= 1.0:
                    self._fps, t0, cuenta = cuenta / (ahora - t0), ahora, 0
                self._detener.wait(pausa)
        finally:
            cap.release()

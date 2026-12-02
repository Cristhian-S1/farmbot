"""Transmisión en vivo de la cámara frontal (MJPEG por HTTP) para la web del cliente.

Uso en el dock, desde src/:
    python3 -m transmision [--puerto 8080]

Puede correr junto a un recorrido: la cámara es multicast y admite varios lectores.

| Ruta                          | Respuesta                                              |
| /video                        | Video MJPEG                                            |
| /video?seguimiento=1          | Video MJPEG con los frutos detectados y su número      |
| /foto.jpg                     | Último cuadro                                          |
| /estado                       | {"fps", "video", "seguimiento": {...}} en JSON          |
| POST /seguimiento/reiniciar   | Vuelve a contar los frutos desde cero                  |

El seguimiento (detector + rastreador) solo trabaja mientras alguien mira
/video?seguimiento=1: sin espectadores no consume CPU. El conteo se conserva
durante la pausa y solo vuelve a cero con POST /seguimiento/reiniciar: al volver
a mirar, los frutos que siguen a la vista recuperan su número en vez de contarse
otra vez. Entre un análisis y el siguiente (~1 s en la CPU del dock), las cajas se
desplazan con el movimiento de la cámara para seguir a cada tomate en el video.
"""
import argparse
import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

import config
from camara import CamaraFrontal
from seguimiento import crear_rastreador, desplazar, estimar_desplazamiento

# Si no llega un cuadro nuevo en este tiempo, se informa que no hay video.
SIN_VIDEO_S = 3.0
# Sin espectadores del video con seguimiento durante este tiempo, el análisis se pausa.
SIN_ESPECTADORES_S = 5.0


class Codificador:
    """Convierte cada cuadro nuevo a JPEG una sola vez para todos los clientes."""

    def __init__(self, camara):
        self.camara = camara
        self._lock = threading.Lock()
        self._jpeg = None
        self._marca = 0.0

    def jpeg(self):
        cuadro, marca = self.camara.ultimo_cuadro()
        if cuadro is None:
            return None
        with self._lock:
            if marca != self._marca:
                ok, buf = cv2.imencode(".jpg", cuadro, [cv2.IMWRITE_JPEG_QUALITY, config.CALIDAD_JPEG])
                if ok:
                    self._jpeg, self._marca = buf.tobytes(), marca
            return self._jpeg


def crear_detector_seguimiento():
    from deteccion import Detector

    # El rastreador recibe también las detecciones dudosas para no perder frutos que ya sigue.
    return Detector(umbral=config.UMBRAL_SEGUIMIENTO)


class Seguimiento:
    """Analiza en un hilo el último cuadro con el detector y el rastreador, y dibuja encima
    de cada cuadro del video las cajas del último análisis con el número de cada fruto.

    `hilo=False` no arranca el hilo de análisis: las pruebas llaman a `analizar` directamente."""

    def __init__(self, camara, crear_detector=None, hilo=True):
        self.camara = camara
        self._crear_detector = crear_detector or crear_detector_seguimiento
        self._detector = None
        self._lock = threading.Lock()
        # Aparte del de análisis: la correlación de fase y el JPEG de cada cuadro del video no
        # deben bloquear la actualización del rastreador.
        self._lock_jpeg = threading.Lock()
        self._rastreador = None
        self._seguidos = []
        self._anterior = None
        self._desplazamiento = (0.0, 0.0)
        self._ultimo_uso = 0.0
        self._fps = 0.0
        self._reiniciar = False
        self._error_detector = False
        self._jpeg, self._marca = None, 0.0
        if hilo:
            threading.Thread(target=self._bucle, daemon=True).start()

    def usar(self):
        self._ultimo_uso = time.monotonic()

    def reiniciar(self):
        self._reiniciar = True

    def activo(self):
        return time.monotonic() - self._ultimo_uso < SIN_ESPECTADORES_S

    def _bucle(self):
        marca_analizada = 0.0
        while True:
            if not self.activo():
                self.pausar()
                time.sleep(0.2)
                continue
            cuadro, marca = self.camara.ultimo_cuadro()
            if cuadro is None or marca == marca_analizada:
                time.sleep(0.02)
                continue
            marca_analizada = marca
            if not self.analizar(cuadro):
                time.sleep(3)

    def pausar(self):
        """Sin espectadores no se analiza, pero el rastreador y su conteo se conservan."""
        with self._lock:
            self._seguidos, self._fps = [], 0.0
            # Tras la pausa la escena puede haber cambiado: no se compensa la cámara a través
            # de ella. Las pistas viejas se reencuentran por posición o caducan solas.
            self._anterior = None
            self._desplazamiento = (0.0, 0.0)

    def analizar(self, cuadro):
        """Detecta y rastrea un cuadro. Devuelve False si falló el detector."""
        inicio = time.monotonic()
        try:
            if self._detector is None:
                self._detector = self._crear_detector()
            detecciones = self._detector.detectar(cuadro)
        except Exception:
            logging.exception("falló el detector (%s)", config.BACKEND_DETECCION)
            with self._lock:
                self._detector = self._rastreador = None
                self._seguidos, self._fps = [], 0.0
                self._error_detector = True
            return False
        with self._lock:
            self._error_detector = False
            if self._rastreador is None or self._reiniciar:
                self._rastreador, self._reiniciar = crear_rastreador(), False
                self._anterior = None
            desplazamiento = (0.0, 0.0)
            if config.SEGUIMIENTO_CMC and self._anterior is not None:
                desplazamiento, _ = estimar_desplazamiento(self._anterior, cuadro)
            self._desplazamiento = desplazamiento
            self._anterior = cuadro.copy()
            self._seguidos = self._rastreador.actualizar(detecciones, desplazamiento)
            duracion = max(time.monotonic() - inicio, 1e-3)
            self._fps = 1.0 / duracion if not self._fps else 0.8 * self._fps + 0.2 / duracion
        return True

    def seguidos_en(self, cuadro):
        """Frutos del último análisis con sus cajas llevadas a `cuadro`, un cuadro posterior del
        video. El detector tarda ~1 s; sin esto, si la cámara se mueve, las cajas quedan atrás
        del tomate hasta el siguiente análisis."""
        with self._lock:
            seguidos, analizado = self._seguidos, self._anterior
        if not seguidos or not config.SEGUIMIENTO_CMC or analizado is None:
            return seguidos
        (dx, dy), _ = estimar_desplazamiento(analizado, cuadro)
        if not (dx or dy):
            return seguidos
        alto, ancho = cuadro.shape[:2]
        return desplazar(seguidos, dx, dy, ancho, alto)

    def jpeg(self):
        """Último cuadro con las cajas del último análisis, en JPEG."""
        cuadro, marca = self.camara.ultimo_cuadro()
        if cuadro is None:
            return None
        with self._lock_jpeg:
            if marca != self._marca:
                detector = self._detector
                dibujado = detector.dibujar(cuadro, self.seguidos_en(cuadro)) if detector else cuadro
                ok, buf = cv2.imencode(".jpg", dibujado, [cv2.IMWRITE_JPEG_QUALITY, config.CALIDAD_JPEG])
                if ok:
                    self._jpeg, self._marca = buf.tobytes(), marca
            return self._jpeg

    def estado(self):
        with self._lock:
            r = self._rastreador
            return {
                "activo": self.activo(),
                "modelo": bool(self._detector is not None and getattr(self._detector, "_sesion", None) is not None),
                "backend": config.BACKEND_DETECCION,
                "proveedores": getattr(self._detector, "proveedores", []),
                "error_detector": self._error_detector,
                "analisis_fps": round(self._fps, 1),
                "a_la_vista": len(self._seguidos),
                "total": r.total if r else 0,
                "conteo": r.conteo() if r else {},
                "desplazamiento": [round(self._desplazamiento[0], 1), round(self._desplazamiento[1], 1)],
            }


def crear_manejador(camara, codificador, seguimiento):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            ruta, _, consulta = self.path.partition("?")
            if ruta == "/video":
                if "seguimiento=1" in consulta.split("&"):
                    self._transmitir(seguimiento)
                else:
                    self._transmitir(codificador)
            elif ruta == "/foto.jpg":
                jpg = codificador.jpeg()
                if jpg is None:
                    self._responder(503, "text/plain; charset=utf-8", b"sin video")
                else:
                    self._responder(200, "image/jpeg", jpg)
            elif ruta == "/estado":
                _, marca = camara.ultimo_cuadro()
                hay_video = marca > 0 and time.time() - marca < SIN_VIDEO_S
                cuerpo = json.dumps({"fps": round(camara.fps, 1) if hay_video else 0, "video": hay_video,
                                     "seguimiento": seguimiento.estado()})
                self._responder(200, "application/json", cuerpo.encode())
            else:
                self._responder(404, "text/plain; charset=utf-8", b"no encontrado")

        def do_POST(self):
            if self.path.split("?")[0] == "/seguimiento/reiniciar":
                seguimiento.reiniciar()
                self._responder(200, "application/json", b'{"ok": true}')
            else:
                self._responder(404, "text/plain; charset=utf-8", b"no encontrado")

        def _transmitir(self, fuente):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=cuadro")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            anterior = None
            try:
                while True:
                    if fuente is seguimiento:
                        seguimiento.usar()
                    jpg = fuente.jpeg()
                    if jpg is None or jpg is anterior:
                        time.sleep(0.01)
                        continue
                    anterior = jpg
                    self.wfile.write(b"--cuadro\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            # La web del cliente corre en otro puerto u otro equipo y consulta /estado.
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(cuerpo)

    return Manejador


def main():
    parser = argparse.ArgumentParser(description="Transmisión en vivo de la cámara frontal")
    parser.add_argument("--puerto", type=int, default=config.TRANSMISION_PUERTO)
    args = parser.parse_args()

    camara = CamaraFrontal(config.CAMARA_INTERFAZ, config.CAMARA_GRUPO, config.CAMARA_PUERTO).iniciar()
    servidor = ThreadingHTTPServer(("0.0.0.0", args.puerto), crear_manejador(camara, Codificador(camara), Seguimiento(camara)))
    print("transmision en http://0.0.0.0:%d/video" % args.puerto, flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        camara.detener()


if __name__ == "__main__":
    main()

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
/video?seguimiento=1: sin espectadores no consume CPU. Al volver a mirarlo tras
una pausa, el conteo empieza de nuevo.
"""
import argparse
import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

import config
from camara import CamaraArchivo, CamaraFrontal
from seguimiento import Rastreador, estimar_desplazamiento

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


class Seguimiento:
    """Analiza en un hilo el último cuadro con el detector y el rastreador, y dibuja encima
    de cada cuadro del video las cajas del último análisis con el número de cada fruto."""

    def __init__(self, camara, crear_detector=None):
        self.camara = camara
        self._crear_detector = crear_detector
        self._detector = None
        self._lock = threading.Lock()
        self._rastreador = None
        self._seguidos = []
        self._anterior = None
        self._desplazamiento = (0.0, 0.0)
        self._ultimo_uso = 0.0
        self._fps = 0.0
        self._reiniciar = False
        self._error_detector = False
        self._jpeg, self._marca = None, 0.0
        threading.Thread(target=self._bucle, daemon=True).start()

    def _nuevo_rastreador(self):
        return Rastreador(config.SEGUIMIENTO_MIN_GOLPES, config.SEGUIMIENTO_MAX_PERDIDOS,
                          umbral_alta=config.SEGUIMIENTO_UMBRAL_ALTA,
                          umbral_baja=config.UMBRAL_SEGUIMIENTO)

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
                # Al volver a mirar se empieza de nuevo: las pistas viejas ya no sirven.
                with self._lock:
                    self._rastreador, self._seguidos, self._fps = None, [], 0.0
                    self._anterior = None
                    self._desplazamiento = (0.0, 0.0)
                time.sleep(0.2)
                continue
            cuadro, marca = self.camara.ultimo_cuadro()
            if cuadro is None or marca == marca_analizada:
                time.sleep(0.02)
                continue
            marca_analizada = marca
            inicio = time.monotonic()
            try:
                if self._detector is None:
                    if self._crear_detector:
                        self._detector = self._crear_detector()
                    else:
                        from deteccion import Detector

                        self._detector = Detector()
                detecciones = self._detector.detectar(
                    cuadro, umbral=min(config.UMBRAL_DETECCION, config.UMBRAL_SEGUIMIENTO))
            except Exception:
                logging.exception("falló el detector (%s)", config.BACKEND_DETECCION)
                with self._lock:
                    self._detector = self._rastreador = None
                    self._seguidos, self._fps = [], 0.0
                    self._error_detector = True
                time.sleep(3)
                continue
            with self._lock:
                self._error_detector = False
                if self._rastreador is None or self._reiniciar:
                    self._rastreador, self._reiniciar = self._nuevo_rastreador(), False
                    self._anterior = None
                desplazamiento = (0.0, 0.0)
                if config.SEGUIMIENTO_CMC and self._anterior is not None:
                    desplazamiento, _ = estimar_desplazamiento(self._anterior, cuadro)
                self._desplazamiento = desplazamiento
                self._anterior = cuadro.copy()
                self._seguidos = self._rastreador.actualizar(detecciones, desplazamiento)
                duracion = max(time.monotonic() - inicio, 1e-3)
                self._fps = 1.0 / duracion if not self._fps else 0.8 * self._fps + 0.2 / duracion

    def jpeg(self):
        """Último cuadro con las cajas del último análisis, en JPEG."""
        cuadro, marca = self.camara.ultimo_cuadro()
        if cuadro is None:
            return None
        with self._lock:
            if marca != self._marca:
                dibujado = self._detector.dibujar(cuadro, self._seguidos) if self._detector else cuadro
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
                "cargando": self._detector is None and not self._error_detector,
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


def crear_camara(imagen=None, video=None):
    """Cámara real del Go2 o cámara simulada desde archivo (modo demo/offline)."""
    if imagen or video:
        return CamaraArchivo(imagen=imagen, video=video).iniciar()
    return CamaraFrontal(config.CAMARA_INTERFAZ, config.CAMARA_GRUPO, config.CAMARA_PUERTO).iniciar()


def main():
    parser = argparse.ArgumentParser(description="Transmisión en vivo de la cámara frontal")
    parser.add_argument("--puerto", type=int, default=config.TRANSMISION_PUERTO)
    parser.add_argument("--imagen", default=None, help="modo demo: usar una imagen fija como cámara")
    parser.add_argument("--video", default=None, help="modo demo: usar un video en bucle como cámara")
    args = parser.parse_args()

    camara = crear_camara(args.imagen, args.video)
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

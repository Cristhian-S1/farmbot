"""Inicio y término del recorrido desde la web.

La API corre en el dock del Go2, así que lanza `python3 -m recorrido` de src/
como un proceso hijo. El recorrido solo activa cámara, detección y registro:
no mueve el robot. El movimiento queda para el módulo de seguridad.
"""
import json
import os
import signal
import subprocess
import sys
import threading
from datetime import datetime

ESPERA_DETENCION_S = 10
LINEAS_SALIDA = 20


class RecorridoEnCurso(Exception):
    pass


class RecorridoNoEnCurso(Exception):
    pass


class ControlRecorrido:
    def __init__(self, almacenamiento, src_dir, python, ui_url, datos_dir):
        self.almacenamiento = almacenamiento
        self.src_dir = src_dir
        self.python = python
        self.ui_url = ui_url
        self.ruta_salida = os.path.join(datos_dir, "recorrido.log")
        self.ruta_zona = os.path.join(datos_dir, "recorrido_zona.json")
        self._lock = threading.Lock()
        self._proceso = None
        self._recorrido_id = None
        self._detenido = False
        self._hilera = None
        self._zona = None

    def _escribir_zona(self, hilera, zona):
        os.makedirs(os.path.dirname(self.ruta_zona), exist_ok=True)
        temporal = self.ruta_zona + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump({"hilera": hilera, "zona": zona}, f)
            f.flush()
        os.replace(temporal, self.ruta_zona)

    def cambiar_zona(self, hilera, zona):
        """Cambia la zona activa del proceso en curso sin reiniciarlo (la lee el recorrido)."""
        with self._lock:
            self._revisar()
            if self._proceso is None:
                raise RecorridoNoEnCurso()
            self._escribir_zona(hilera, zona)
            self._hilera, self._zona = hilera, zona
            return {"hilera": hilera, "zona": zona}

    def iniciar(self, hilera=None, zona=None, iniciado_por="web"):
        with self._lock:
            self._revisar()
            if self._proceso is not None:
                raise RecorridoEnCurso(self._recorrido_id)
            recorrido_id = datetime.now().strftime("%Y%m%d-%H%M%S")
            comando = [self.python, "-u", "-m", "recorrido", "--id", recorrido_id]
            if hilera:
                comando += ["--hilera", str(hilera)]
            if zona:
                comando += ["--zona", str(zona)]
            # Modo demo/offline: la API puede lanzar el recorrido sobre una imagen o video.
            imagen_demo = os.environ.get("SABUESO_DEMO_IMAGEN")
            video_demo = os.environ.get("SABUESO_DEMO_VIDEO")
            if imagen_demo and video_demo:
                raise OSError("define solo SABUESO_DEMO_IMAGEN o SABUESO_DEMO_VIDEO, no ambos")
            fuente_demo = imagen_demo or video_demo
            if fuente_demo:
                if not os.path.isfile(fuente_demo):
                    raise OSError("no existe la fuente de demo: %s" % fuente_demo)
                comando += ["--imagen" if imagen_demo else "--video", fuente_demo]
                duracion = os.environ.get("SABUESO_DEMO_DURACION", "30")
                try:
                    duracion = float(duracion)
                except ValueError:
                    raise OSError("SABUESO_DEMO_DURACION no es un número: %s" % duracion)
                if duracion > 0:
                    comando += ["--duracion", ("%g" % duracion)]
            entorno = dict(os.environ, SABUESO_UI_URL=self.ui_url, SABUESO_ZONA_ACTIVA=self.ruta_zona)
            if os.path.exists(self.ruta_zona):
                try:
                    os.remove(self.ruta_zona)
                except OSError:
                    pass
            if hilera and zona:
                self._escribir_zona(hilera, zona)
            salida = open(self.ruta_salida, "w")
            opciones = {}
            if sys.platform == "win32":
                # Grupo propio para poder enviar CTRL_BREAK_EVENT al hijo sin afectar a la API.
                opciones["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            try:
                self._proceso = subprocess.Popen(comando, cwd=self.src_dir, env=entorno,
                                                 stdout=salida, stderr=subprocess.STDOUT, **opciones)
            except OSError:
                self._proceso = None
                raise
            finally:
                salida.close()
            self._recorrido_id = recorrido_id
            self._detenido = False
            self._hilera, self._zona = hilera, zona
            self.almacenamiento.iniciar_recorrido(recorrido_id, iniciado_por)
            return recorrido_id

    def detener(self):
        with self._lock:
            self._revisar()
            if self._proceso is None:
                return None
            self._detenido = True
            self._detener_proceso(self._proceso)
            recorrido_id = self._recorrido_id
            self._revisar()
            return recorrido_id

    @staticmethod
    def _detener_proceso(proceso):
        """Pide una parada ordenada y, si no responde, termina el proceso (también en Windows)."""
        try:
            if sys.platform == "win32":
                # En Windows CTRL_BREAK_EVENT no siempre llega a un hijo sin consola: espera corta y terminate.
                proceso.send_signal(signal.CTRL_BREAK_EVENT)
                proceso.wait(2)
            else:
                proceso.send_signal(signal.SIGINT)
                proceso.wait(ESPERA_DETENCION_S)
            return
        except (subprocess.TimeoutExpired, ValueError, OSError):
            pass
        if proceso.poll() is None:
            proceso.kill()
            proceso.wait()

    def estado(self):
        with self._lock:
            self._revisar()
            return {
                "corriendo": self._proceso is not None,
                "recorrido": self._recorrido_id,
                "hilera": self._hilera if self._proceso is not None else None,
                "zona": self._zona if self._proceso is not None else None,
                "salida": self._ultimas_lineas(),
            }

    def _revisar(self):
        """Si el proceso terminó, cierra el recorrido: completado si lo detuvo la web, incompleto si se cayó."""
        if self._proceso is None or self._proceso.poll() is None:
            return
        estado = "completado" if self._detenido else "incompleto"
        cerrado = self.almacenamiento.cerrar_recorrido(self._recorrido_id, estado)
        # Si el propio robot ya avisó su fin (p. ej. Ctrl+C manual), no se duplica la incidencia.
        if cerrado and not self._detenido:
            self.almacenamiento.registrar_incidencia(
                self._recorrido_id, "proceso",
                "el recorrido terminó solo (código %s)" % self._proceso.returncode,
            )
        self._proceso = None
        self._hilera = None
        self._zona = None

    def _ultimas_lineas(self):
        try:
            with open(self.ruta_salida) as f:
                return f.read().splitlines()[-LINEAS_SALIDA:]
        except OSError:
            return []


def python_robot(src_dir=None):
    """Python con el que se lanza el recorrido.

    Orden: `SABUESO_PYTHON_ROBOT`; si no, el `.venv` del repositorio (junto a `src/`), que en
    el dock ve el OpenCV con GStreamer del sistema y además tiene onnxruntime
    (`scripts/preparar_dock.sh`); si no existe, `python3` del sistema.
    """
    elegido = os.environ.get("SABUESO_PYTHON_ROBOT")
    if elegido:
        return elegido
    if src_dir:
        bin_dir = "Scripts" if sys.platform == "win32" else "bin"
        exe = "python.exe" if sys.platform == "win32" else "python"
        venv = os.path.join(os.path.abspath(src_dir), "..", ".venv", bin_dir, exe)
        if os.path.isfile(venv):
            return os.path.normpath(venv)
    return "python3" if sys.platform != "win32" else sys.executable

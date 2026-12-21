"""Análisis visual de frutos de tomate (y, cuando haya datos, maleza).

Carga un modelo ONNX exportado con `ml/exportar.py` (junto a un `.json` con las clases)
y lo ejecuta con onnxruntime. Sin modelo, `detectar()` devuelve una lista vacía y avisa
una vez por stderr: el recorrido sigue funcionando, pero solo envía capturas sin hallazgos.
"""
import hashlib
import json
import os
import re
import sys
from collections import namedtuple

import cv2
import numpy as np

import config

# caja = (x1, y1, x2, y2) en píxeles del cuadro.
Deteccion = namedtuple("Deteccion", ["clase", "confianza", "caja"])

COLORES = {
    "maleza": (0, 200, 255),
    "tomate_verde": (0, 200, 0),
    "tomate_maduro": (0, 0, 230),
}


CPU = "CPUExecutionProvider"
CUDA = "CUDAExecutionProvider"
# Torchvision exporta un reshape ambiguo cuando la RPN produce cero propuestas.
ROI_SIN_PROPUESTAS = re.compile(
    r"Name:'/modelo/roi_heads/Reshape'.*Input shape:\{0,\d+\}, requested shape:\{0,-1\}",
    re.DOTALL,
)


def aplicar_opciones_rendimiento(opciones):
    """Ajustes opcionales de CPU para ONNX Runtime (SABUESO_ORT_*); sin variables no cambia nada."""
    for variable, atributo in (("SABUESO_ORT_INTRA_HILOS", "intra_op_num_threads"),
                               ("SABUESO_ORT_INTER_HILOS", "inter_op_num_threads")):
        valor = os.environ.get(variable)
        if not valor:
            continue
        try:
            hilos = int(valor)
        except ValueError:
            continue
        if hilos > 0:
            setattr(opciones, atributo, hilos)
    spinning = os.environ.get("SABUESO_ORT_SPINNING")
    if spinning is not None and spinning.strip() != "":
        apagado = spinning.strip().lower() in ("0", "false", "no")
        opciones.add_session_config_entry("session.intra_op.allow_spinning", "0" if apagado else "1")


def crear_sesion(ruta, backend, perfil=None):
    import onnxruntime

    opciones = onnxruntime.SessionOptions()
    aplicar_opciones_rendimiento(opciones)
    if perfil is not None:
        opciones.enable_profiling = True
        opciones.profile_file_prefix = perfil
    proveedores = [CPU]
    if backend != "cpu":
        if CUDA not in onnxruntime.get_available_providers():
            raise RuntimeError("CUDAExecutionProvider no está disponible en este ONNX Runtime")
        proveedores = [CUDA]
        if backend == "cuda":
            opciones.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
        else:
            proveedores.append(CPU)
    sesion = onnxruntime.InferenceSession(ruta, providers=proveedores, sess_options=opciones)
    # ORT puede recrear una sesión de CPU si falla durante la creación.
    if sesion.get_providers()[:1] != proveedores[:1]:
        raise RuntimeError("ONNX Runtime no activó %s: %s" % (proveedores[0], sesion.get_providers()))
    sesion.disable_fallback()
    return sesion


def identificar_modelo(ruta):
    """Nombre del archivo sin extensión y los primeros 8 caracteres de su SHA-256 como versión:
    dos exportaciones distintas quedan registradas como modelos distintos."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return os.path.splitext(os.path.basename(ruta))[0], h.hexdigest()[:8]


class Detector:
    # Se registra con cada captura para saber con qué modelo se analizó.
    nombre = "sin_modelo"
    version = "0"

    def __init__(self, modelo=None, umbral=None, sesion=None, clases=None, backend=None, perfil=None):
        """`modelo`: ruta al .onnx (por defecto config.MODELO_RUTA). `sesion` y `clases` solo
        se pasan en pruebas, para no necesitar un modelo real."""
        self.umbral = config.UMBRAL_DETECCION if umbral is None else umbral
        self.backend = config.BACKEND_DETECCION if backend is None else backend
        if self.backend not in ("cpu", "cuda", "cuda-mixto"):
            raise ValueError("SABUESO_BACKEND debe ser cpu, cuda o cuda-mixto")
        self._sesion, self.clases = sesion, clases or []
        if sesion is not None:
            return
        ruta = modelo or config.MODELO_RUTA
        if not os.path.exists(ruta):
            if modelo or self.backend != "cpu" or "SABUESO_MODELO" in os.environ:
                raise FileNotFoundError("no existe el modelo: %s" % ruta)
            print("detector: sin modelo en %s, no se detectará nada" % ruta, file=sys.stderr, flush=True)
            return

        with open(ruta + ".json") as f:
            self.clases = json.load(f)["clases"]
        self._sesion = crear_sesion(ruta, self.backend, perfil)
        self.nombre, self.version = identificar_modelo(ruta)

    @property
    def proveedores(self):
        return self._sesion.get_providers() if self._sesion is not None else []

    def terminar_perfil(self):
        return self._sesion.end_profiling()

    def detectar(self, cuadro, umbral=None):
        """Devuelve una lista de Deteccion para un cuadro BGR.

        `umbral` permite bajar el corte para la segunda etapa del rastreador sin cambiar
        el umbral por defecto del detector.
        """
        if self._sesion is None:
            return []
        limite = self.umbral if umbral is None else umbral
        rgb = cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB)
        entrada = np.ascontiguousarray(rgb.transpose(2, 0, 1), dtype=np.float32) / 255.0
        try:
            cajas, etiquetas, puntajes = self._sesion.run(None, {"imagen": entrada})
        except Exception as error:
            if ROI_SIN_PROPUESTAS.search(str(error)):
                return []
            raise
        alto, ancho = cuadro.shape[:2]
        salida = []
        for c, e, p in zip(cajas, etiquetas, puntajes):
            if p < limite:
                continue
            x1, y1 = max(int(round(c[0])), 0), max(int(round(c[1])), 0)
            x2, y2 = min(int(round(c[2])), ancho), min(int(round(c[3])), alto)
            if x2 > x1 and y2 > y1:
                salida.append(Deteccion(self.clases[int(e) - 1], float(p), (x1, y1, x2, y2)))
        return salida

    def dibujar(self, cuadro, detecciones):
        """Dibuja las detecciones sobre una copia del cuadro. Si traen `id` (seguimiento.Seguido),
        la etiqueta empieza por el número del fruto: "#12 tomate_maduro 87%"."""
        if not detecciones:
            return cuadro
        salida = cuadro.copy()
        for d in detecciones:
            x1, y1, x2, y2 = d.caja
            color = COLORES.get(d.clase, (255, 255, 255))
            cv2.rectangle(salida, (x1, y1), (x2, y2), color, 2)
            texto = "%s %.0f%%" % (d.clase, d.confianza * 100)
            if getattr(d, "id", None) is not None:
                texto = "#%d %s" % (d.id, texto)
            (ancho, alto), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            y = max(y1 - 6, alto + 4)
            cv2.rectangle(salida, (x1, y - alto - 4), (x1 + ancho + 6, y + 4), color, -1)
            cv2.putText(salida, texto, (x1 + 3, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        return salida

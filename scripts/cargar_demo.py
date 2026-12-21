"""Carga un escenario de demostración reproducible en una carpeta de datos de la API.

No toca `ui/datos` por defecto: escribe en `datos/demo_web` (ignorada por Git). Genera dos
recorridos completos (ayer y hoy) sobre todas las hileras y zonas de `estructura.json`, con
una captura por zona y detecciones únicamente de frutos (`tomate_verde` y `tomate_maduro`).
No crea alertas de maleza ni de follaje porque el modelo entregado no evalúa esos grupos.

Uso:
    python scripts/cargar_demo.py [--datos datos/demo_web] [--sin-modelo] [--limpiar]
"""
import argparse
import base64
import glob
import json
import os
import shutil
import sys
import uuid
from datetime import datetime, time, timedelta

import cv2

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "ui", "api"))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from almacenamiento import Almacenamiento  # noqa: E402

IMAGEN_POSTER = os.path.join(RAIZ, "documentacion", "fases", "poster", "assets", "deteccion_ejemplo.jpg")
PREP_TEST = os.path.join(RAIZ, "datos", "aerialyield", "prep", "test")
CLASES_FRUTO = ("tomate_verde", "tomate_maduro")


def imagen_demo():
    """Primera imagen disponible para la cámara simulada (preferentemente de AerialYield)."""
    candidatas = sorted(glob.glob(os.path.join(PREP_TEST, "*.jpg")))
    if candidatas:
        return candidatas[0]
    if os.path.isfile(IMAGEN_POSTER):
        return IMAGEN_POSTER
    return None


def _imagenes_demo(cantidad=24):
    rutas = sorted(glob.glob(os.path.join(PREP_TEST, "*.jpg")))
    if not rutas and os.path.isfile(IMAGEN_POSTER):
        rutas = [IMAGEN_POSTER]
    if not rutas:
        raise SystemExit("no hay imágenes para el demo (revisa %s o %s)" % (PREP_TEST, IMAGEN_POSTER))
    # Muestra repartida para que las zonas no repitan siempre la misma foto.
    paso = max(1, len(rutas) // cantidad)
    return rutas[::paso][:cantidad]


def _leer_estructura():
    with open(os.path.join(RAIZ, "ui", "api", "estructura.json"), encoding="utf-8") as f:
        return json.load(f)


def _detector_si_se_puede(usar_modelo):
    if not usar_modelo:
        return None
    ruta = os.path.join(RAIZ, "ml", "modelos", "sabueso.onnx")
    if not (os.path.isfile(ruta) and os.path.isfile(ruta + ".json")):
        return None
    try:
        from deteccion import Detector
        return Detector(modelo=ruta, backend="cpu")
    except Exception as e:  # sin onnxruntime/modelo legible: se usan cajas sintéticas
        print("demo: no se pudo cargar el detector real (%s); se usan cajas sintéticas" % e, file=sys.stderr)
        return None


def _cajas_sinteticas(ancho, alto):
    """Cuatro frutos sintéticos en posiciones estables dentro de la foto."""
    base = [
        ("tomate_verde", 0.86, (0.12, 0.18, 0.28, 0.42)),
        ("tomate_verde", 0.81, (0.42, 0.30, 0.56, 0.52)),
        ("tomate_maduro", 0.91, (0.62, 0.16, 0.78, 0.40)),
        ("tomate_maduro", 0.78, (0.30, 0.58, 0.46, 0.84)),
    ]
    return [{"clase": clase, "confianza": conf,
             "caja": [int(x1 * ancho), int(y1 * alto), int(x2 * ancho), int(y2 * alto)]}
            for clase, conf, (x1, y1, x2, y2) in base]


def _detecciones_de_cuadro(detector, cuadro, maximo=30):
    alto, ancho = cuadro.shape[:2]
    detecciones = []
    if detector is not None:
        try:
            detecciones = [{"clase": d.clase, "confianza": round(float(d.confianza), 3),
                            "caja": [int(v) for v in d.caja]}
                           for d in detector.detectar(cuadro, umbral=0.5)
                           if d.clase in CLASES_FRUTO]
        except Exception as e:
            print("demo: falló la inferencia sobre una imagen (%s); se usan cajas sintéticas" % e, file=sys.stderr)
    if not detecciones:
        detecciones = _cajas_sinteticas(ancho, alto)
    detecciones.sort(key=lambda d: -d["confianza"])
    return detecciones[:maximo]


def _preparar_imagen(imagen_path, detector, cache):
    """Lee una imagen una vez, codifica el JPEG y calcula sus detecciones base."""
    if imagen_path in cache:
        return cache[imagen_path]
    cuadro = cv2.imread(imagen_path)
    if cuadro is None:
        raise ValueError("no se pudo leer la imagen de demo: %s" % imagen_path)
    detecciones = _detecciones_de_cuadro(detector, cuadro)
    ok, jpg = cv2.imencode(".jpg", cuadro, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise ValueError("no se pudo codificar la imagen de demo: %s" % imagen_path)
    cache[imagen_path] = {
        "foto_jpeg": base64.b64encode(jpg.tobytes()).decode(),
        "detecciones": detecciones,
    }
    return cache[imagen_path]


def _captura(recorrido_id, entrada, hilera, zona, fecha, siguiente, modelo):
    detecciones = []
    for base in entrada["detecciones"]:
        d = dict(base)
        d["seguimiento"] = siguiente
        siguiente += 1
        detecciones.append(d)
    captura = {
        "id": uuid.uuid4().hex,
        "recorrido": recorrido_id,
        "fecha": fecha,
        "hilera": str(hilera),
        "zona": str(zona),
        "modelo": modelo,
        "analisis": "listo",
        "detecciones": detecciones,
        "foto_jpeg": entrada["foto_jpeg"],
    }
    return captura, siguiente


def cargar_demo(datos_dir, usar_modelo=True, limpiar=False):
    """Crea la base y las fotos del demo. Devuelve un resumen con recorridos y conteos."""
    datos_dir = os.path.abspath(datos_dir)
    if limpiar and os.path.isdir(datos_dir):
        shutil.rmtree(datos_dir)
    os.makedirs(datos_dir, exist_ok=True)
    almacenamiento = Almacenamiento(datos_dir, _leer_estructura())
    detector = _detector_si_se_puede(usar_modelo)
    imagenes = _imagenes_demo()
    hoy = datetime.now().date()
    ayer = hoy - timedelta(days=1)
    modelo = {"nombre": detector.nombre, "version": detector.version} if detector else {"nombre": "demo", "version": "0"}
    resumen = {"datos_dir": datos_dir, "imagen": imagen_demo(), "modelo": modelo["nombre"],
               "imagenes_usadas": len(imagenes), "recorridos": [], "detecciones": 0}
    cache = {}

    # Dos recorridos completos: cada uno pasa por todas las hileras y zonas una vez.
    plan = [(ayer, time(9, 0)), (hoy, time(9, 0))]
    for numero_dia, (dia, hora) in enumerate(plan):
        rid = dia.strftime("%Y%m%d") + "-" + hora.strftime("%H%M%S")
        inicio = datetime.combine(dia, hora)
        almacenamiento.iniciar_recorrido(rid, "demo", inicio=inicio.isoformat(timespec="seconds"))
        siguiente = 1
        capturas = 0
        minuto = 0
        indice = 0
        for hilera in almacenamiento.estructura()["sector"]["hileras"]:
            for zona in hilera["zonas"]:
                imagen_path = imagenes[(indice + numero_dia * 5) % len(imagenes)]
                indice += 1
                entrada = _preparar_imagen(imagen_path, detector, cache)
                fecha = (inicio + timedelta(minutes=minuto)).isoformat(timespec="seconds")
                minuto += 1
                captura, siguiente = _captura(rid, entrada, hilera["numero"], zona["numero"], fecha, siguiente, modelo)
                if almacenamiento.guardar_captura(captura):
                    capturas += 1
                    resumen["detecciones"] += len(captura["detecciones"])
        fin = (inicio + timedelta(minutes=minuto)).isoformat(timespec="seconds")
        almacenamiento.cerrar_recorrido(rid, "completado", fin=fin)
        resumen["recorridos"].append({"id": rid, "dia": dia.isoformat(), "capturas": capturas})
    return resumen


def main():
    parser = argparse.ArgumentParser(description="Carga un escenario de demostración reproducible (solo frutos)")
    parser.add_argument("--datos", default=os.path.join(RAIZ, "datos", "demo_web"),
                        help="carpeta de datos de la API (por defecto datos/demo_web)")
    parser.add_argument("--sin-modelo", action="store_true", help="usa cajas sintéticas en vez del ONNX")
    parser.add_argument("--limpiar", action="store_true", help="borra la carpeta de datos antes de cargar")
    args = parser.parse_args()
    resumen = cargar_demo(args.datos, usar_modelo=not args.sin_modelo, limpiar=args.limpiar)
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

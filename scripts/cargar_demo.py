"""Carga un escenario de demostración reproducible en una carpeta de datos de la API.

No toca `ui/datos` por defecto: escribe en `datos/demo_web` (ignorada por Git). Genera dos
recorridos (ayer con las 12 zonas sin alertas; hoy con 11 zonas observadas y todos los estados
del mapa) usando el detector real si está disponible o cajas sintéticas si no.

Uso:
    python scripts/cargar_demo.py [--datos datos/demo_web] [--sin-alertas] [--sin-modelo] [--limpiar]
"""
import argparse
import base64
import glob
import json
import os
import shutil
import sys
import uuid
from datetime import datetime, timedelta

import cv2

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "ui", "api"))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from almacenamiento import Almacenamiento  # noqa: E402

IMAGEN_POSTER = os.path.join(RAIZ, "documentacion", "fases", "poster", "assets", "deteccion_ejemplo.jpg")
PREP_TEST = os.path.join(RAIZ, "datos", "aerialyield", "prep", "test")


def imagen_demo():
    """Primera imagen disponible para la cámara simulada (preferentemente de AerialYield)."""
    candidatas = sorted(glob.glob(os.path.join(PREP_TEST, "*.jpg")))
    if candidatas:
        return candidatas[0]
    if os.path.isfile(IMAGEN_POSTER):
        return IMAGEN_POSTER
    return None


def _imagenes_demo(cantidad=6):
    rutas = sorted(glob.glob(os.path.join(PREP_TEST, "*.jpg")))
    if not rutas and os.path.isfile(IMAGEN_POSTER):
        rutas = [IMAGEN_POSTER]
    if not rutas:
        raise SystemExit("no hay imágenes para el demo (revisa %s o %s)" % (PREP_TEST, IMAGEN_POSTER))
    # Toma una muestra repartida para no cargar las mismas fotos en todas las zonas.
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


def _detecciones_de_cuadro(detector, cuadro, maximo=12):
    alto, ancho = cuadro.shape[:2]
    detecciones = []
    if detector is not None:
        try:
            detecciones = [{"clase": d.clase, "confianza": round(float(d.confianza), 3),
                            "caja": [int(v) for v in d.caja]}
                           for d in detector.detectar(cuadro, umbral=0.5)]
        except Exception as e:
            print("demo: falló la inferencia sobre una imagen (%s); se usan cajas sintéticas" % e, file=sys.stderr)
    if not detecciones:
        detecciones = _cajas_sinteticas(ancho, alto)
    detecciones.sort(key=lambda d: -d["confianza"])
    return detecciones[:maximo]


def _captura(recorrido_id, imagen_path, detector, hilera, zona, fecha, seguimiento_siguiente,
             analisis="listo", extra=None, cache=None):
    cuadro = cv2.imread(imagen_path)
    if cuadro is None:
        raise ValueError("no se pudo leer la imagen de demo: %s" % imagen_path)
    if analisis == "pendiente":
        detecciones = []
    else:
        # La inferencia depende solo de la imagen: se cachea para que la demo inicie en segundos.
        if cache is not None and imagen_path in cache:
            base = cache[imagen_path]
        else:
            base = _detecciones_de_cuadro(detector, cuadro)
            if cache is not None:
                cache[imagen_path] = base
        detecciones = [dict(d) for d in base]
        for d in detecciones:
            d["seguimiento"] = seguimiento_siguiente
            seguimiento_siguiente += 1
        alto, ancho = cuadro.shape[:2]
        for clase, confianza in (extra or []):
            # Caja sintética para demostrar el estado de alerta en el mapa (no la produce el modelo de frutos).
            x1, y1 = int(0.08 * ancho), int(0.62 * alto)
            detecciones.append({"clase": clase, "confianza": confianza,
                                "caja": [x1, y1, min(x1 + int(0.22 * ancho), ancho), min(y1 + int(0.25 * alto), alto)],
                                "seguimiento": None})
    ok, jpg = cv2.imencode(".jpg", cuadro, [cv2.IMWRITE_JPEG_QUALITY, 80])
    modelo = {"nombre": detector.nombre, "version": detector.version} if detector else {"nombre": "demo", "version": "0"}
    return {
        "id": uuid.uuid4().hex,
        "recorrido": recorrido_id,
        "fecha": fecha,
        "hilera": str(hilera),
        "zona": str(zona),
        "modelo": modelo,
        "analisis": analisis,
        "detecciones": detecciones if analisis != "pendiente" else [],
        "foto_jpeg": base64.b64encode(jpg.tobytes()).decode() if ok else None,
    }, seguimiento_siguiente


def cargar_demo(datos_dir, escenario_completo=True, usar_modelo=True, limpiar=False):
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
    resumen = {"datos_dir": datos_dir, "imagen": imagen_demo(), "modelo": detector.nombre if detector else "demo",
               "recorridos": [], "detecciones": 0}
    cache = {}

    plan = [
        # (día, omitir zona, alertas de demostración, captura pendiente)
        (ayer, None, False, False),
        (hoy, (3, 4), escenario_completo, escenario_completo),
    ]
    for dia, omitir, con_alertas, con_pendiente in plan:
        rid = dia.strftime("%Y%m%d") + "-090000"
        almacenamiento.iniciar_recorrido(rid, "demo", inicio=dia.isoformat() + "T09:00:00")
        siguiente = 1
        minuto = 0
        capturas = 0
        for hilera in almacenamiento.estructura()["sector"]["hileras"]:
            for zona in hilera["zonas"]:
                if omitir and (hilera["numero"], zona["numero"]) == omitir:
                    continue
                for k in range(2):
                    extra = []
                    analisis = "listo"
                    if con_alertas and (hilera["numero"], zona["numero"]) == (1, 2) and k == 0:
                        extra = [("maleza", 0.88)]
                    if con_alertas and (hilera["numero"], zona["numero"]) == (2, 3) and k == 0:
                        extra = [("follaje_mancha", 0.84)]
                    if con_pendiente and (hilera["numero"], zona["numero"]) == (2, 4) and k == 1:
                        analisis = "pendiente"
                    fecha = "%sT09:%02d:00" % (dia.isoformat(), minuto)
                    minuto += 2
                    imagen = imagenes[(minuto + capturas) % len(imagenes)]
                    captura, siguiente = _captura(rid, imagen, detector, hilera["numero"], zona["numero"], fecha,
                                                  siguiente, analisis=analisis, extra=extra, cache=cache)
                    if almacenamiento.guardar_captura(captura):
                        capturas += 1
                        resumen["detecciones"] += len(captura["detecciones"])
        almacenamiento.cerrar_recorrido(rid, "completado", fin=dia.isoformat() + "T09:50:00")
        resumen["recorridos"].append({"id": rid, "dia": dia.isoformat(), "capturas": capturas})
    return resumen


def main():
    parser = argparse.ArgumentParser(description="Carga un escenario de demostración reproducible")
    parser.add_argument("--datos", default=os.path.join(RAIZ, "datos", "demo_web"),
                        help="carpeta de datos de la API (por defecto datos/demo_web)")
    parser.add_argument("--sin-alertas", action="store_true",
                        help="no agrega maleza/follaje sintéticos (solo el modelo de frutos)")
    parser.add_argument("--sin-modelo", action="store_true", help="usa cajas sintéticas en vez del ONNX")
    parser.add_argument("--limpiar", action="store_true", help="borra la carpeta de datos antes de cargar")
    args = parser.parse_args()
    resumen = cargar_demo(args.datos, escenario_completo=not args.sin_alertas,
                          usar_modelo=not args.sin_modelo, limpiar=args.limpiar)
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

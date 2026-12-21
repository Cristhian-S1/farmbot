"""Prueba de integración sin robot del informe final (secciones 4.4 y 4.5).

A. Conteo: el detector ONNX entregado sobre las 95 imágenes de test de AerialYield-T2M (split
   preparado a 960 px) frente a las cajas anotadas, por imagen, clase y fuente.
B. Integración S2 -> S3 -> S4: capturas reales del detector enviadas con ClienteRegistro a la API,
   con la API caída al inicio (cola local), reenvío, duplicado deliberado y consistencia del mapa.

Requiere datos/aerialyield/prep (ml/preparar_datos.py) y el modelo de ml/modelos/. Deja la API
de prueba corriendo en el puerto 5077 para revisar la web; detenerla con el PID que imprime al final.

    python scripts/prueba_integracion.py [carpeta_de_salida]
"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request

import cv2

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from deteccion.detector import Detector  # noqa: E402
from registro import ClienteRegistro  # noqa: E402
from recorrido.__main__ import crear_captura  # noqa: E402

SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "datos", "prueba_integracion")
PUERTO = 5077
URL = "http://127.0.0.1:%d" % PUERTO
PREP = os.path.join(RAIZ, "datos", "aerialyield", "prep")
CLASES = ["tomate_verde", "tomate_maduro"]


def conteo_vs_anotacion(detector, imagenes):
    filas, lat = [], []
    for im in imagenes:
        cuadro = cv2.imread(os.path.join(PREP, "test", im["archivo"]))
        t0 = time.perf_counter()
        dets = detector.detectar(cuadro)
        lat.append((time.perf_counter() - t0) * 1000)
        fila = {"archivo": im["archivo"], "fuente": im["fuente"]}
        for i, c in enumerate(CLASES, start=1):
            fila["real_" + c] = sum(1 for e in im["etiquetas"] if e == i)
            fila["pred_" + c] = sum(1 for d in dets if d.clase == c)
        filas.append(fila)
    return filas, lat


def resumen(filas, etiqueta):
    out = {"grupo": etiqueta, "imagenes": len(filas)}
    for c in CLASES + ["total"]:
        if c == "total":
            real = [f["real_tomate_verde"] + f["real_tomate_maduro"] for f in filas]
            pred = [f["pred_tomate_verde"] + f["pred_tomate_maduro"] for f in filas]
        else:
            real = [f["real_" + c] for f in filas]
            pred = [f["pred_" + c] for f in filas]
        err = [p - r for p, r in zip(pred, real)]
        out[c] = {
            "real": sum(real), "pred": sum(pred),
            "error_relativo_total_pct": round(100.0 * (sum(pred) - sum(real)) / max(sum(real), 1), 1),
            "mae_por_imagen": round(statistics.mean(abs(e) for e in err), 2),
            "sesgo_por_imagen": round(statistics.mean(err), 2),
            "error_relativo_mediano_pct": round(statistics.median(
                [100.0 * abs(e) / r for e, r in zip(err, real) if r > 0] or [0]), 1),
        }
    return out


def get(ruta):
    with urllib.request.urlopen(URL + ruta, timeout=10) as r:
        return json.loads(r.read())


def esperar_api():
    for _ in range(60):
        try:
            get("/api/estructura")
            return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    os.makedirs(SALIDA, exist_ok=True)
    detector = Detector(modelo=os.path.join(RAIZ, "ml", "modelos", "sabueso.onnx"), umbral=0.5, backend="cpu")
    imagenes = json.load(open(os.path.join(PREP, "test.json")))

    # A. Conteo frente a anotación
    filas, lat = conteo_vs_anotacion(detector, imagenes)
    lat_ord = sorted(lat)
    resultado = {
        "latencia_ms": {"mediana": round(statistics.median(lat), 1), "p95": round(lat_ord[int(0.95 * len(lat)) - 1], 1)},
        "conteo": [resumen(filas, "todas"),
                   resumen([f for f in filas if f["fuente"] == "mobile"], "movil"),
                   resumen([f for f in filas if f["fuente"] == "drone"], "dron")],
    }
    json.dump(filas, open(os.path.join(SALIDA, "conteo_por_imagen.json"), "w"), indent=1)

    # B. Integración con la API
    datos_api = os.path.join(SALIDA, "datos_api")
    shutil.rmtree(datos_api, ignore_errors=True)
    pendientes = os.path.join(SALIDA, "pendientes")
    shutil.rmtree(pendientes, ignore_errors=True)
    cliente = ClienteRegistro(URL, pendientes, timeout=3)

    moviles = [im for im in imagenes if im["fuente"] == "mobile"]
    recorridos = [("20261127-100000", "2026-11-27T10:%02d:00", moviles[0:24]),
                  ("20261128-100000", "2026-11-28T10:%02d:00", moviles[24:48])]
    enviadas, por_zona = [], {}
    for rid, plantilla_fecha, lote in recorridos:
        for k, im in enumerate(lote):
            hilera, zona = k // 8 + 1, (k // 2) % 4 + 1
            cuadro = cv2.imread(os.path.join(PREP, "test", im["archivo"]))
            dets = detector.detectar(cuadro)
            cap = crear_captura(rid, detector, dets, cuadro, str(hilera), str(zona))
            cap["fecha"] = plantilla_fecha % k
            enviadas.append(cap)
            clave = (rid, hilera, zona)
            por_zona[clave] = por_zona.get(clave, 0) + len(dets)

    # B1. API caída: las 3 primeras capturas quedan en la cola local
    caidas = [cliente.registrar(c) for c in enviadas[:3]]
    en_cola = len(os.listdir(pendientes))

    # B2. Se inicia la API y se envía el resto; el primer envío vacía la cola
    # El invernadero de prueba es de 3 hileras x 4 zonas, aunque ui/api/estructura.json describa el real.
    estructura = os.path.join(SALIDA, "estructura.json")
    with open(estructura, "w") as f:
        json.dump({"sector": "Invernadero A", "predio": "Pampa Concordia", "hileras": 3, "zonas_por_hilera": 4,
                   "clases_evaluadas": CLASES}, f)
    entorno = dict(os.environ, SABUESO_UI_DATOS=datos_api, SABUESO_UI_PUERTO=str(PUERTO), SABUESO_UI_HOST="127.0.0.1",
                   SABUESO_ESTRUCTURA=estructura)
    api = subprocess.Popen([sys.executable, os.path.join(RAIZ, "ui", "api", "app.py")], env=entorno,
                           stdout=open(os.path.join(SALIDA, "api.log"), "w"), stderr=subprocess.STDOUT)
    if not esperar_api():
        raise SystemExit("la API no respondió")
    t_envio = []
    ok = []
    for c in enviadas[3:]:
        t0 = time.perf_counter()
        ok.append(cliente.registrar(c))
        t_envio.append((time.perf_counter() - t0) * 1000)
    cola_final = len(os.listdir(pendientes))

    # B3. Reenvío deliberado de una captura ya registrada (idempotencia)
    duplicado_ok = cliente.registrar(enviadas[5])
    for rid, _, _ in recorridos:
        cliente.finalizar(rid, "completado")

    # B4. Consistencia: lo que muestra la API frente a lo enviado
    total_det_enviadas = sum(len(c["detecciones"]) for c in enviadas)
    capturas_api = get("/api/capturas?limite=500&recorrido=20261127-100000") + get("/api/capturas?limite=500&recorrido=20261128-100000")
    recorridos_api = get("/api/recorridos")
    mapa = get("/api/mapa?recorrido=20261128-100000")
    resultado["integracion"] = {
        "capturas_generadas": len(enviadas),
        "envios_con_api_caida_exitosos": sum(caidas),
        "capturas_en_cola_tras_caida": en_cola,
        "envios_con_api_arriba_exitosos": sum(ok),
        "cola_al_final": cola_final,
        "reenvio_duplicado_aceptado": duplicado_ok,
        "capturas_en_api": len(capturas_api),
        "ids_unicos_en_api": len({c.get("id") for c in capturas_api}),
        "detecciones_enviadas": total_det_enviadas,
        "envio_ms": {"mediana": round(statistics.median(t_envio), 1), "max": round(max(t_envio), 1)},
        "recorridos_api": recorridos_api,
        "mapa_muestra": mapa if isinstance(mapa, dict) else str(mapa)[:2000],
    }
    json.dump(resultado, open(os.path.join(SALIDA, "resultado.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: v for k, v in resultado.items() if k != "integracion"}, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in resultado["integracion"].items() if k not in ("recorridos_api", "mapa_muestra")},
                     indent=1, ensure_ascii=False))
    print("API_PID", api.pid)


if __name__ == "__main__":
    main()

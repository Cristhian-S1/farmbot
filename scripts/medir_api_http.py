"""Mide por HTTP la ficha, el historial y el mapa de la API con 200 zonas sintéticas (RFN4, sección 4.6).

Usa los datos de scripts/medir_modelo_datos.py y levanta la API en el puerto 5099. La cifra describe
este equipo y estos datos; no sustituye la medición en el dock.

    python3 scripts/medir_api_http.py
"""
import os, statistics, sys, tempfile, threading, time, urllib.request
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
sys.path.insert(0, os.path.join(RAIZ, "ui", "api"))
from medir_modelo_datos import cargar  # noqa
from app import crear_app  # noqa
from werkzeug.serving import make_server  # noqa

class ControlFalso:
    def estado(self): return {"activo": False}

def medir(url, n):
    ms = []
    for _ in range(n):
        t0 = time.perf_counter()
        with urllib.request.urlopen(url) as r:
            r.read()
        ms.append((time.perf_counter() - t0) * 1000)
    ms.sort()
    return statistics.median(ms), ms[int(len(ms) * 0.95) - 1], ms[-1]

with tempfile.TemporaryDirectory() as tmp:
    alm, zonas = cargar(tmp)
    app = crear_app(alm, ControlFalso(), web_dir=tmp)
    srv = make_server("127.0.0.1", 5099, app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with alm._conectar() as db:
        print("zonas %d, recorridos %d, capturas %d, detecciones %d" % tuple(
            db.execute(q).fetchone()[0] for q in ("SELECT COUNT(*) FROM zonas", "SELECT COUNT(*) FROM recorridos",
                                                   "SELECT COUNT(*) FROM capturas", "SELECT COUNT(*) FROM detecciones")))
    base = "http://127.0.0.1:5099"
    for nombre, plantilla, n in (("ficha", "/api/zonas/%d?recorrido=R49", 1), ("historial", "/api/zonas/%d/historial", 1)):
        res = []
        for z in zonas[:100]:
            t0 = time.perf_counter()
            with urllib.request.urlopen(base + plantilla % z) as r:
                r.read()
            res.append((time.perf_counter() - t0) * 1000)
        res.sort()
        print("%-9s 100 zonas: mediana %.1f ms, p95 %.1f ms, max %.1f ms" % (nombre, statistics.median(res), res[94], res[-1]))
    print("mapa      30 rep.:  mediana %.1f ms, p95 %.1f ms, max %.1f ms" % medir(base + "/api/mapa?recorrido=R49", 30))
    srv.shutdown()

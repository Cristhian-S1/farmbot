"""Mide el Detector desplegado y comprueba dónde ejecuta sus operadores ONNX."""
import argparse
import json
import os
import tempfile
import time
from collections import Counter

import cv2
import numpy as np

import config
from deteccion.detector import CPU, CUDA, Detector


def positivos(valor):
    n = int(valor)
    if n < 1:
        raise argparse.ArgumentTypeError("debe ser mayor que cero")
    return n


def medir(backend, modelo, cuadro, repeticiones):
    inicio = time.perf_counter()
    detector = Detector(modelo=modelo, backend=backend)
    carga_ms = (time.perf_counter() - inicio) * 1000
    detector.detectar(cuadro)  # Calentamiento fuera de la medición.
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        detecciones = detector.detectar(cuadro)
        tiempos.append((time.perf_counter() - inicio) * 1000)
    info = {
        "backend": backend,
        "modelo": detector.nombre,
        "version": detector.version,
        "proveedores": detector.proveedores,
        "forma_bgr": list(cuadro.shape),
        "repeticiones": repeticiones,
        "carga_ms": round(carga_ms, 2),
        "p50_ms": round(float(np.median(tiempos)), 2),
        "p95_ms": round(float(np.percentile(tiempos, 95)), 2),
        "detecciones": len(detecciones),
    }
    del detector
    # El perfil se toma aparte para que la instrumentación no afecte la latencia.
    with tempfile.TemporaryDirectory() as tmp:
        detector = Detector(modelo=modelo, backend=backend, perfil=os.path.join(tmp, "ort"))
        try:
            detector.detectar(cuadro)
        finally:
            ruta_perfil = detector.terminar_perfil()
        with open(ruta_perfil, encoding="utf-8") as f:
            eventos = json.load(f)
    nodos = Counter(
        ev["args"]["provider"]
        for ev in eventos
        if ev.get("cat") == "Node" and ev.get("args", {}).get("provider")
    )
    info["eventos_de_nodo_por_proveedor"] = dict(nodos)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cpu", "cuda", "cuda-mixto"), default=config.BACKEND_DETECCION)
    parser.add_argument("--modelo", default=config.MODELO_RUTA)
    parser.add_argument("--imagen", help="foto en el equipo que ejecuta la prueba")
    parser.add_argument("--repeticiones", type=positivos, default=10)
    args = parser.parse_args()
    # Una entrada negra puede dejar la RPN vacía y no ejecutar el grafo completo.
    cuadro = cv2.imread(args.imagen) if args.imagen else np.random.default_rng(42).integers(
        0, 256, (720, 1280, 3), dtype=np.uint8
    )
    if cuadro is None:
        parser.error("no se pudo leer la imagen: %s" % args.imagen)
    info = medir(args.backend, args.modelo, cuadro, args.repeticiones)
    info["entrada"] = "foto" if args.imagen else "sintética"
    print(json.dumps(info, ensure_ascii=False, indent=2), flush=True)
    nodos = info["eventos_de_nodo_por_proveedor"]
    if args.backend != "cpu" and not nodos.get(CUDA):
        raise SystemExit("No se observó ejecución de nodos en CUDA.")
    if args.backend == "cuda" and nodos.get(CPU):
        raise SystemExit("El modo CUDA estricto ejecutó nodos en CPU.")
    if args.backend == "cpu" and not nodos.get(CPU):
        raise SystemExit("El perfil no contiene ejecución de nodos en CPU.")


if __name__ == "__main__":
    main()

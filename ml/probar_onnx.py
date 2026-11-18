"""Prueba un modelo ONNX de `ml/exportar.py` sobre una imagen, sin PyTorch.

Lee las clases del `<modelo>.json` que queda al lado, imprime las detecciones y la
latencia, y opcionalmente guarda una copia con las cajas dibujadas.

    python ml/probar_onnx.py --modelo sabueso.onnx --imagen foto.jpg --salida dibujada.jpg
"""
import argparse
import json
import time

import cv2
import numpy as np
import onnxruntime as ort


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--modelo", required=True, help="ruta al .onnx (su .json va al lado)")
    p.add_argument("--imagen", required=True)
    p.add_argument("--umbral", type=float, default=0.5)
    p.add_argument("--repeticiones", type=int, default=5)
    p.add_argument("--salida", default=None, help="imagen con las cajas dibujadas")
    a = p.parse_args()

    with open(a.modelo + ".json") as f:
        clases = json.load(f)["clases"]
    sesion = ort.InferenceSession(a.modelo, providers=ort.get_available_providers())
    cuadro = cv2.imread(a.imagen)
    if cuadro is None:
        raise SystemExit("no se puede leer la imagen: %s" % a.imagen)

    rgb = cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB)
    x = np.ascontiguousarray(rgb.transpose(2, 0, 1), dtype=np.float32) / 255.0
    entrada = sesion.get_inputs()[0].name
    salida = sesion.run(None, {entrada: x})
    t0 = time.perf_counter()
    for _ in range(max(a.repeticiones, 1)):
        salida = sesion.run(None, {entrada: x})
    ms = (time.perf_counter() - t0) / max(a.repeticiones, 1) * 1000

    cajas, etiquetas, puntajes = salida
    print("modelo: %s" % a.modelo)
    print("clases: %s" % ", ".join(clases))
    print("proveedores: %s" % ", ".join(sesion.get_providers()))
    print("imagen: %dx%d | latencia media %.0f ms (%d repeticiones)"
          % (cuadro.shape[1], cuadro.shape[0], ms, max(a.repeticiones, 1)))

    elegidas = [(float(s), int(e), c) for c, e, s in zip(cajas, etiquetas, puntajes) if s >= a.umbral]
    elegidas.sort(key=lambda d: -d[0])
    cuenta = {}
    for _, e, _ in elegidas:
        cuenta[clases[e - 1]] = cuenta.get(clases[e - 1], 0) + 1
    print("detecciones >= %.2f: %d %s" % (a.umbral, len(elegidas), cuenta or ""))
    for s, e, c in elegidas[:10]:
        print("  %-14s %.3f  [%.0f, %.0f, %.0f, %.0f]" % (clases[e - 1], s, c[0], c[1], c[2], c[3]))

    if a.salida:
        dibujo = cuadro.copy()
        for s, e, c in elegidas:
            x1, y1 = max(int(round(c[0])), 0), max(int(round(c[1])), 0)
            x2, y2 = min(int(round(c[2])), dibujo.shape[1]), min(int(round(c[3])), dibujo.shape[0])
            color = (0, 200, 0) if clases[e - 1] == "tomate_verde" else (0, 0, 230)
            if clases[e - 1] not in ("tomate_verde", "tomate_maduro"):
                color = (0, 200, 255)
            cv2.rectangle(dibujo, (x1, y1), (x2, y2), color, 2)
            cv2.putText(dibujo, "%s %.0f%%" % (clases[e - 1], s * 100), (x1, max(y1 - 6, 12)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
        cv2.imwrite(a.salida, dibujo)
        print("dibujada: %s" % a.salida)


if __name__ == "__main__":
    main()

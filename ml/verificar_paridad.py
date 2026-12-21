"""Compara PyTorch y ONNX sobre varias imágenes emparejando cajas por IoU (no por orden).

Uso (desde la raíz, con torch + onnxruntime + opencv instalados):
    python ml/verificar_paridad.py --pesos datos/ml/mejor.pt --onnx ml/modelos/sabueso.onnx \
        --imagenes datos/aerialyield/prep/test/*.jpg --limite 20 --umbral 0.5

Salida: JSON por imagen y resumen; código de salida 1 si hay diferencias de cajas > 1 px,
cambios de clase o conteos distintos por encima del umbral.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def emparejar_por_iou(cajas_a, etiquetas_a, cajas_b, etiquetas_b, iou_min=0.5):
    """Empareja por clase y mayor IoU (voraz); devuelve (pares, solo_a, solo_b)."""
    candidatos = []
    for i, caja_a in enumerate(cajas_a):
        for j, caja_b in enumerate(cajas_b):
            if int(etiquetas_a[i]) != int(etiquetas_b[j]):
                continue
            valor = iou(caja_a, caja_b)
            if valor >= iou_min:
                candidatos.append((valor, i, j))
    candidatos.sort(reverse=True)
    usados_a, usados_b, pares = set(), set(), []
    for _, i, j in candidatos:
        if i in usados_a or j in usados_b:
            continue
        usados_a.add(i)
        usados_b.add(j)
        pares.append((i, j))
    solo_a = [i for i in range(len(cajas_a)) if i not in usados_a]
    solo_b = [j for j in range(len(cajas_b)) if j not in usados_b]
    return pares, solo_a, solo_b


def comparar_salidas(ref, onnx, umbral=0.5, iou_min=0.5):
    """Compara (cajas, etiquetas, puntajes) de PyTorch y ONNX por encima de `umbral`."""
    cajas_r, etiquetas_r, puntajes_r = [np.asarray(v) for v in ref]
    cajas_o, etiquetas_o, puntajes_o = [np.asarray(v) for v in onnx]
    mascara_r = puntajes_r >= umbral
    mascara_o = puntajes_o >= umbral
    cajas_r, etiquetas_r, puntajes_r = cajas_r[mascara_r], etiquetas_r[mascara_r], puntajes_r[mascara_r]
    cajas_o, etiquetas_o, puntajes_o = cajas_o[mascara_o], etiquetas_o[mascara_o], puntajes_o[mascara_o]
    pares, solo_r, solo_o = emparejar_por_iou(cajas_r, etiquetas_r, cajas_o, etiquetas_o, iou_min)
    dif_caja = float(max((np.abs(cajas_r[i] - cajas_o[j]).max() for i, j in pares), default=0.0))
    dif_puntaje = float(max((abs(float(puntajes_r[i]) - float(puntajes_o[j])) for i, j in pares), default=0.0))
    return {
        "n_ref": int(len(cajas_r)),
        "n_onnx": int(len(cajas_o)),
        "emparejadas": len(pares),
        "solo_ref": len(solo_r),
        "solo_onnx": len(solo_o),
        "dif_max_caja": round(dif_caja, 4),
        "dif_max_puntaje": round(dif_puntaje, 6),
    }


def comparar_imagenes(imagenes, pesos, ruta_onnx, umbral=0.5, iou_min=0.5, dispositivo="cpu"):
    """Carga PyTorch y ONNX y devuelve la lista de comparaciones por imagen."""
    import cv2
    import onnxruntime as ort
    import torch

    sys.path.insert(0, AQUI)
    from comun import crear_modelo

    modelo = crear_modelo(preentrenado=False)
    modelo.load_state_dict(torch.load(pesos, map_location="cpu"))
    modelo.to(dispositivo).eval()
    sesion = ort.InferenceSession(ruta_onnx, providers=["CPUExecutionProvider"])
    resultados = []
    with torch.no_grad():
        for ruta in imagenes:
            cuadro = cv2.imread(ruta)
            if cuadro is None:
                resultados.append({"imagen": os.path.basename(ruta), "error": "no se pudo leer"})
                continue
            rgb = cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB)
            x = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0
            salida = modelo([x.to(dispositivo)])[0]
            ref = (salida["boxes"].cpu().numpy(), salida["labels"].cpu().numpy(), salida["scores"].cpu().numpy())
            onnx_salida = sesion.run(None, {"imagen": x.numpy()})
            fila = {"imagen": os.path.basename(ruta)}
            fila.update(comparar_salidas(ref, onnx_salida, umbral, iou_min))
            resultados.append(fila)
    return resultados


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pesos", required=True)
    parser.add_argument("--onnx", required=True)
    parser.add_argument("--imagenes", nargs="+", required=True, help="rutas o patrones glob")
    parser.add_argument("--limite", type=int, default=20)
    parser.add_argument("--umbral", type=float, default=0.5)
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--dispositivo", default="cpu")
    args = parser.parse_args()
    imagenes = []
    for patron in args.imagenes:
        encontradas = sorted(glob.glob(patron)) or ([patron] if os.path.isfile(patron) else [])
        imagenes.extend(encontradas)
    imagenes = imagenes[:args.limite]
    if not imagenes:
        raise SystemExit("no se encontraron imágenes")
    filas = comparar_imagenes(imagenes, args.pesos, args.onnx, args.umbral, args.iou, args.dispositivo)
    validas = [f for f in filas if "error" not in f]
    resumen = {
        "imagenes": len(validas),
        "conteo_ref": sum(f["n_ref"] for f in validas),
        "conteo_onnx": sum(f["n_onnx"] for f in validas),
        "emparejadas": sum(f["emparejadas"] for f in validas),
        "solo_ref": sum(f["solo_ref"] for f in validas),
        "solo_onnx": sum(f["solo_onnx"] for f in validas),
        "dif_max_caja": max((f["dif_max_caja"] for f in validas), default=0.0),
        "dif_max_puntaje": max((f["dif_max_puntaje"] for f in validas), default=0.0),
    }
    print(json.dumps({"resumen": resumen, "por_imagen": filas}, indent=2, ensure_ascii=False))
    hay_diferencias = any(
        f["solo_ref"] or f["solo_onnx"] or f["dif_max_caja"] > 1.0 for f in validas if "error" not in f)
    if hay_diferencias:
        sys.exit(1)


if __name__ == "__main__":
    main()

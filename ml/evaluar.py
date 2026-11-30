"""Evalúa un detector en un split: mAP (COCO), precisión/recall/F1, matriz de confusión y latencia.

    python ml/evaluar.py --datos datos/aerialyield/prep --pesos datos/ml/mejor.pt --split test
"""
import argparse
import contextlib
import io
import json
import os
import time

import numpy as np
import torch
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
from torchvision.ops import box_iou

from comun import CLASES, Conjunto, crear_modelo, dispositivo_auto


@torch.no_grad()
def predecir(modelo, conjunto, dispositivo):
    """Devuelve (predicciones, ms_por_imagen). La latencia excluye leer y decodificar la imagen."""
    modelo.eval()
    salidas, tiempos = [], []
    for i in range(len(conjunto)):
        img = conjunto[i][0].to(dispositivo)
        if dispositivo.type == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        r = modelo([img])[0]
        if dispositivo.type == "cuda":
            torch.cuda.synchronize()
        tiempos.append((time.perf_counter() - t0) * 1000)
        salidas.append({k: v.cpu() for k, v in r.items()})
    return salidas, tiempos


def _coco_gt(conjunto):
    imgs, anns = [], []
    for i, it in enumerate(conjunto.items):
        imgs.append({"id": i, "width": it["ancho"], "height": it["alto"]})
        for c, e in zip(it["cajas"], it["etiquetas"]):
            anns.append({"id": len(anns) + 1, "image_id": i, "category_id": e, "iscrowd": 0,
                         "bbox": [c[0], c[1], c[2] - c[0], c[3] - c[1]], "area": (c[2] - c[0]) * (c[3] - c[1])})
    gt = COCO()
    gt.dataset = {"images": imgs, "annotations": anns, "categories": [{"id": k + 1, "name": n} for k, n in enumerate(CLASES)]}
    with contextlib.redirect_stdout(io.StringIO()):
        gt.createIndex()
    return gt


# Rangos de área de COCO (px²): small <32², medium 32²-96², large >96².
TAMANOS = (("all", 0.0, 1e10), ("small", 0.0, 32 ** 2), ("medium", 32 ** 2, 96 ** 2), ("large", 96 ** 2, 1e10))


def mapa(conjunto, preds):
    """mAP@[.5:.95], mAP@.5, AP@.5 por clase y AP por tamaño (COCO) con pycocotools."""
    gt = _coco_gt(conjunto)
    dets = [{"image_id": i, "category_id": int(l), "score": float(s), "bbox": [float(b[0]), float(b[1]), float(b[2] - b[0]), float(b[3] - b[1])]}
            for i, p in enumerate(preds) for b, l, s in zip(p["boxes"], p["labels"], p["scores"])]
    if not dets:
        vacio = {"AP": None, "AP50": None, "AP75": None}
        return {"mAP": 0.0, "mAP50": 0.0, "AP50_por_clase": {n: 0.0 for n in CLASES},
                "AP_por_tamano": {n: dict(vacio) for n, _, _ in TAMANOS}}
    with contextlib.redirect_stdout(io.StringIO()):
        ev = COCOeval(gt, gt.loadRes(dets), "bbox")
        ev.evaluate(); ev.accumulate(); ev.summarize()
    ap50 = {}
    for k, n in enumerate(CLASES):
        p = ev.eval["precision"][0, :, k, 0, 2]
        ap50[n] = float(np.mean(p[p > -1])) if (p > -1).any() else 0.0
    return {"mAP": float(ev.stats[0]), "mAP50": float(ev.stats[1]), "AP50_por_clase": ap50,
            "AP_por_tamano": _ap_por_tamano(ev)}


def _ap_por_tamano(ev):
    """AP/AP50/AP75 por rango de tamaño reutilizando la evaluación ya acumulada."""
    precision = ev.eval["precision"]  # [T, R, K, A, M]
    r = {}
    for area, (nombre, _, _) in enumerate(TAMANOS):
        valores = {}
        for etiqueta, iou in (("AP", None), ("AP50", 0.5), ("AP75", 0.75)):
            p = precision[:, :, :, area, -1]  # maxDets=100
            if iou is not None:
                t = int(np.argmin(np.abs(ev.params.iouThrs - iou)))
                p = p[t:t + 1]
            p = p[p > -1]
            valores[etiqueta] = float(np.mean(p)) if p.size else None
        r[nombre] = valores
    return r


def cajas_por_tamano(conjunto):
    """Cajas reales por rango de tamaño de COCO, para interpretar el AP small/medium/large."""
    r = {"total": 0, "small": 0, "medium": 0, "large": 0}
    for it in conjunto.items:
        for c in it["cajas"]:
            area = (c[2] - c[0]) * (c[3] - c[1])
            r["total"] += 1
            r["small" if area < 32 ** 2 else "medium" if area < 96 ** 2 else "large"] += 1
    return r


def sesion(archivo):
    """Sesión de captura a partir del nombre: `20260416_123459_000309.jpg` → `20260416_123459`."""
    raiz = os.path.splitext(os.path.basename(archivo))[0]
    return raiz.rsplit("_", 1)[0] if "_" in raiz else raiz


def confusion(conjunto, preds, umbral=0.5, iou=0.5):
    """Matriz [real][predicho] con la última fila/columna = fondo (omitido / falso positivo)."""
    n = len(CLASES)
    m = np.zeros((n + 1, n + 1), dtype=int)
    for it, p in zip(conjunto.items, preds):
        gt = torch.tensor(it["cajas"], dtype=torch.float32).reshape(-1, 4)
        gl = [e - 1 for e in it["etiquetas"]]
        sel = p["scores"] >= umbral
        pb, pl = p["boxes"][sel], (p["labels"][sel] - 1).tolist()
        usados = set()
        if len(gt) and len(pb):
            ious = box_iou(gt, pb)
            for g in range(len(gt)):  # cada real toma la predicción libre con más IoU
                j = int(ious[g].argmax())
                if ious[g, j] >= iou:
                    usados.add(j)
                    ious[:, j] = -1
                    m[gl[g], pl[j]] += 1
                else:
                    m[gl[g], n] += 1
        else:
            for g in gl:
                m[g, n] += 1
        for j in range(len(pb)):
            if j not in usados:
                m[n, pl[j]] += 1
    return m


def prf(m):
    """Precisión, recall y F1 por clase desde la matriz de confusión."""
    r = {}
    for k, nombre in enumerate(CLASES):
        tp, fp, fn = m[k, k], m[:, k].sum() - m[k, k], m[k, :].sum() - m[k, k]
        p = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        r[nombre] = {"precision": round(float(p), 3), "recall": round(float(rec), 3),
                     "f1": round(float(2 * p * rec / (p + rec)) if p + rec else 0.0, 3)}
    return r


class Vista:
    """Vista mínima de un subconjunto de imágenes para reutilizar mapa() y confusion()."""

    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)


def _metricas(conjunto, preds, umbral):
    m = confusion(conjunto, preds, umbral)
    return {"imagenes": len(conjunto), **mapa(conjunto, preds), "por_clase": prf(m),
            "cajas_por_tamano": cajas_por_tamano(conjunto),
            "confusion": {"filas_real_columnas_predicho": CLASES + ["fondo"], "matriz": m.tolist()}}


def por_fuente(conjunto, preds, umbral=0.5):
    """Mismas métricas separadas por fuente (mobile/drone): el dominio cambia mucho entre ambas."""
    salida = {}
    for fuente in sorted({it["fuente"] for it in conjunto.items}):
        idx = [i for i, it in enumerate(conjunto.items) if it["fuente"] == fuente]
        vista = Vista([conjunto.items[i] for i in idx])
        salida[fuente] = _metricas(vista, [preds[i] for i in idx], umbral)
    return salida


def por_sesion(conjunto, preds, umbral=0.5):
    """Mismas métricas por sesión de captura (prefijo del nombre): revela si el test es optimista."""
    salida = {}
    for nombre in sorted({sesion(it["archivo"]) for it in conjunto.items}):
        idx = [i for i, it in enumerate(conjunto.items) if sesion(it["archivo"]) == nombre]
        vista = Vista([conjunto.items[i] for i in idx])
        salida[nombre] = _metricas(vista, [preds[i] for i in idx], umbral)
    return salida


def evaluar(modelo, conjunto, dispositivo, umbral=0.5):
    preds, tiempos = predecir(modelo, conjunto, dispositivo)
    return {"umbral": umbral, **_metricas(conjunto, preds, umbral),
            "por_fuente": por_fuente(conjunto, preds, umbral),
            "por_sesion": por_sesion(conjunto, preds, umbral),
            "latencia_ms": {"media": round(float(np.mean(tiempos)), 1), "p95": round(float(np.percentile(tiempos, 95)), 1),
                            "dispositivo": str(dispositivo)}}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--datos", default="datos/aerialyield/prep")
    p.add_argument("--pesos", required=True)
    p.add_argument("--split", default="test")
    p.add_argument("--umbral", type=float, default=0.5)
    p.add_argument("--dispositivo", default="auto")
    p.add_argument("--maximo", type=int, default=0)
    p.add_argument("--salida", default=None)
    a = p.parse_args()
    d = dispositivo_auto(a.dispositivo)
    modelo = crear_modelo(preentrenado=False)
    modelo.load_state_dict(torch.load(a.pesos, map_location="cpu"))
    r = evaluar(modelo.to(d), Conjunto(a.datos, a.split, maximo=a.maximo), d, a.umbral)
    texto = json.dumps(r, indent=2, ensure_ascii=False)
    print(texto)
    if a.salida:
        os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
        with open(a.salida, "w") as f:
            f.write(texto)


if __name__ == "__main__":
    main()

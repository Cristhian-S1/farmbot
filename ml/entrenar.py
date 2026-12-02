"""Ajusta el detector sobre los datos preparados y guarda el mejor modelo según mAP@.5 en val.

    python ml/entrenar.py --datos datos/aerialyield/prep --salida datos/ml --epocas 20

Con GPU conviene subir --batch y --workers; si se corta, repetir el mismo comando con --reanudar.
"""
import argparse
import json
import os
import random

import cv2
import numpy as np
import torch

from comun import CLASES, EMA, P3, Conjunto, agrupar, crear_modelo, dispositivo_auto
from evaluar import evaluar

# Iteraciones de calentamiento lineal del learning rate al inicio de la primera época (como
# en las referencias de torchvision para detección): sin él, SGD con lr alto puede divergir.
CALENTAMIENTO_ITER = 100


def _iniciar_worker(_):
    cv2.setNumThreads(0)  # un hilo de OpenCV por proceso, para no saturar la CPU


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--datos", default="datos/aerialyield/prep")
    p.add_argument("--salida", default="datos/ml")
    p.add_argument("--epocas", type=int, default=20)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--workers", type=int, default=0, help="procesos que leen y aumentan imágenes (0 = en el principal)")
    p.add_argument("--lr", type=float, default=0.01)
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--dispositivo", default="auto")
    p.add_argument("--maximo", type=int, default=0, help="imágenes por split (prueba de humo)")
    p.add_argument("--reanudar", action="store_true", help="continúa desde <salida>/ultimo.pt")
    p.add_argument("--ema", type=float, default=0.0, help="decaimiento de la media móvil de pesos (0 = desactivada; 0,999 típico)")
    p.add_argument("--sin-preentrenar", action="store_true")
    a = p.parse_args()

    random.seed(a.semilla); np.random.seed(a.semilla); torch.manual_seed(a.semilla)
    d = dispositivo_auto(a.dispositivo)
    os.makedirs(a.salida, exist_ok=True)
    print("dispositivo: %s %s" % (d, torch.cuda.get_device_name(d) if d.type == "cuda" else ""), flush=True)

    train = Conjunto(a.datos, "train", entrenamiento=True, maximo=a.maximo)
    val = Conjunto(a.datos, "val", maximo=a.maximo)
    cargador = torch.utils.data.DataLoader(
        train, batch_size=a.batch, shuffle=True, collate_fn=agrupar, num_workers=a.workers,
        persistent_workers=a.workers > 0, worker_init_fn=_iniciar_worker)

    modelo = crear_modelo(preentrenado=not a.sin_preentrenar).to(d)
    ema = EMA(modelo, a.ema) if a.ema else None
    params = [q for q in modelo.parameters() if q.requires_grad]
    opt = torch.optim.SGD(params, lr=a.lr, momentum=0.9, weight_decay=1e-4)
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(a.epocas, 1))
    amp = torch.amp.GradScaler(enabled=d.type == "cuda")
    calentamiento = min(CALENTAMIENTO_ITER, len(cargador) - 1)

    mejor, historial, inicio = -1.0, [], 1
    ultimo = os.path.join(a.salida, "ultimo.pt")
    if a.reanudar:
        if not os.path.exists(ultimo):
            raise SystemExit("no existe %s: no hay nada que reanudar" % ultimo)
        estado = torch.load(ultimo, map_location=d)
        modelo.load_state_dict(estado["modelo"])
        opt.load_state_dict(estado["optimizador"])
        plan.load_state_dict(estado["planificador"])
        amp.load_state_dict(estado["amp"])
        inicio = estado["epoca"] + 1
        mejor = estado["mejor"]
        historial = estado["historial"]
        if ema is not None and estado.get("ema") is not None:
            ema.modelo.load_state_dict(estado["ema"])
        print("reanudando en la época %d (mejor mAP50 val %.3f)" % (inicio, mejor), flush=True)

    for ep in range(inicio, a.epocas + 1):
        modelo.train()
        perdidas = []
        for it, (imgs, objetivos, _) in enumerate(cargador):
            if ep == 1 and it < calentamiento:
                f = 0.001 + 0.999 * it / calentamiento
                for g in opt.param_groups:
                    g["lr"] = a.lr * f
            elif ep == 1 and it == calentamiento:
                for g in opt.param_groups:
                    g["lr"] = a.lr
            imgs = [i.to(d) for i in imgs]
            objetivos = [{k: v.to(d) for k, v in o.items()} for o in objetivos]
            with torch.autocast(d.type, enabled=d.type == "cuda"):
                perdida = sum(modelo(imgs, objetivos).values())
            if not torch.isfinite(perdida):
                raise SystemExit("la pérdida dejó de ser finita en la época %d, iteración %d: baja --lr" % (ep, it))
            opt.zero_grad()
            amp.scale(perdida).backward()
            amp.step(opt)
            amp.update()
            if ema is not None:
                ema.actualizar(modelo)  # por paso: con 0,999 por época el EMA quedaría casi en los pesos iniciales
            perdidas.append(float(perdida.detach()))
        plan.step()
        r = evaluar(modelo, val, d)
        registro = {"epoca": ep, "perdida": round(float(np.mean(perdidas)), 4),
                    "mAP50_val": r["mAP50"], "mAP_val": r["mAP"]}
        elegido, r_elegido = modelo, r
        if ema is not None:
            r_ema = evaluar(ema.modelo, val, d)
            registro["mAP50_val_ema"], registro["mAP_val_ema"] = r_ema["mAP50"], r_ema["mAP"]
            if r_ema["mAP50"] > r["mAP50"]:
                elegido, r_elegido = ema.modelo, r_ema
        historial.append(registro)
        print(historial[-1], flush=True)
        if r_elegido["mAP50"] > mejor:
            mejor = r_elegido["mAP50"]
            torch.save(elegido.state_dict(), os.path.join(a.salida, "mejor.pt"))
            with open(os.path.join(a.salida, "metricas_val.json"), "w") as f:
                json.dump(r_elegido, f, indent=2, ensure_ascii=False)
        torch.save({"modelo": modelo.state_dict(), "optimizador": opt.state_dict(), "planificador": plan.state_dict(),
                    "amp": amp.state_dict(), "ema": ema.modelo.state_dict() if ema is not None else None,
                    "epoca": ep, "mejor": mejor, "historial": historial}, ultimo)
        with open(os.path.join(a.salida, "historial.json"), "w") as f:
            json.dump({"argumentos": vars(a), "clases": CLASES, "p3": P3, "historial": historial}, f, indent=2)
    print("mejor mAP50 val: %.3f -> %s" % (mejor, os.path.join(a.salida, "mejor.pt")))


if __name__ == "__main__":
    main()

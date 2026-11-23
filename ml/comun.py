"""Piezas compartidas por preparar_datos, entrenar, evaluar y exportar."""
import copy
import json
import os

import cv2
import torch
from torchvision.models import MobileNet_V3_Large_Weights, mobilenet_v3_large
from torchvision.models.detection import FasterRCNN, FasterRCNN_MobileNet_V3_Large_FPN_Weights, fasterrcnn_mobilenet_v3_large_fpn
from torchvision.models.detection.anchor_utils import AnchorGenerator
from torchvision.models.detection.backbone_utils import _mobilenet_extractor
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

# Clases del producto. La etiqueta de torchvision es la posición + 1 (0 es el fondo).
# SABUESO_CLASES permite otro conjunto (por ejemplo "maleza") sin tocar este archivo; hay
# que exportar el mismo valor en entrenar, evaluar y exportar. Por defecto, las dos de fruto.
# Cada fuente solo anota sus clases, así que se entrena un modelo por conjunto de clases.
CLASES = [c.strip() for c in os.environ.get("SABUESO_CLASES", "tomate_verde,tomate_maduro").split(",") if c.strip()]

# AerialYield-T2M tiene 6 etapas de madurez (Silal): 1 Green, 2 Breakers, 3 Turning,
# 4 Pink, 5 Light Red, 6 Red. Se agrupan en las 2 clases del producto: verde = menos
# de 40 % de color, maduro = 40 % o más. Decisión de producto, ajustable aquí.
MAPA_AERIALYIELD = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2}

TAM_MIN, TAM_MAX = int(os.environ.get("SABUESO_MIN", 640)), int(os.environ.get("SABUESO_MAX", 960))

# El FPN por defecto de torchvision entrega dos mapas de stride 32 y uno de 64: no hay P3/P4.
# SABUESO_P3=1 añade los niveles de stride 8 y 16 y anclas de 16-128 px, pensados para frutos
# pequeños. Hay que usar el mismo valor al entrenar, evaluar y exportar; el checkpoint no es
# compatible con el modelo de dos niveles.
P3 = os.environ.get("SABUESO_P3", "0") == "1"


def crear_modelo(preentrenado=True, p3=None):
    """Faster R-CNN con MobileNetV3-Large FPN: ligero y con cabeza reemplazable.

    `p3=True` (o SABUESO_P3=1) usa FPN con P3/P4/P5/P6 y anclas pequeñas; por defecto se
    conserva la arquitectura de dos niveles para que los pesos actuales sigan cargando.
    """
    if p3 is None:
        p3 = P3
    if p3:
        pesos = MobileNet_V3_Large_Weights.DEFAULT if preentrenado else None
        backbone = _mobilenet_extractor(mobilenet_v3_large(weights=pesos), True, 3, returned_layers=[2, 3, 4])
        anclas = AnchorGenerator(((16, 32, 64, 128),) * 4, ((0.75, 1.0, 1.33),) * 4)
        return FasterRCNN(backbone, len(CLASES) + 1, rpn_anchor_generator=anclas,
                          min_size=TAM_MIN, max_size=TAM_MAX, box_score_thresh=0.05)
    pesos = FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT if preentrenado else None
    modelo = fasterrcnn_mobilenet_v3_large_fpn(weights=pesos, weights_backbone=None,
                                               min_size=TAM_MIN, max_size=TAM_MAX, box_score_thresh=0.05)
    entradas = modelo.roi_heads.box_predictor.cls_score.in_features
    modelo.roi_heads.box_predictor = FastRCNNPredictor(entradas, len(CLASES) + 1)
    return modelo


def dispositivo_auto(nombre="auto"):
    if nombre != "auto":
        return torch.device(nombre)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


class Conjunto(torch.utils.data.Dataset):
    """Lee `<carpeta>/<split>.json` generado por preparar_datos.py."""

    def __init__(self, carpeta, split, entrenamiento=False, maximo=0):
        self.carpeta, self.split, self.entrenamiento = carpeta, split, entrenamiento
        with open(os.path.join(carpeta, split + ".json")) as f:
            self.items = json.load(f)
        if maximo:
            self.items = self.items[:maximo]

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        it = self.items[i]
        img = cv2.cvtColor(cv2.imread(os.path.join(self.carpeta, self.split, it["archivo"])), cv2.COLOR_BGR2RGB)
        cajas = torch.tensor(it["cajas"], dtype=torch.float32).reshape(-1, 4)
        etiquetas = torch.tensor(it["etiquetas"], dtype=torch.int64)
        if self.entrenamiento:
            if torch.rand(1) < 0.5:  # volteo horizontal
                img = img[:, ::-1]
                ancho = img.shape[1]
                cajas = torch.stack([ancho - cajas[:, 2], cajas[:, 1], ancho - cajas[:, 0], cajas[:, 3]], 1)
            # luz variable en el invernadero: brillo y contraste leves
            img = cv2.convertScaleAbs(img, alpha=float(0.8 + 0.4 * torch.rand(1)), beta=float(40 * torch.rand(1) - 20))
        tensor = torch.from_numpy(img.copy()).permute(2, 0, 1).float() / 255.0
        return tensor, {"boxes": cajas, "labels": etiquetas}, it


def agrupar(lote):
    return tuple(zip(*lote))


class EMA:
    """Media móvil exponencial de los pesos, para evaluar una versión más estable del modelo.

    Se actualiza una vez por época (o por lote, si se prefiere) y se evalúa en modo eval.
    Los buffers enteros (por ejemplo `num_batches_tracked`) se copian tal cual.
    """

    def __init__(self, modelo, decaimiento=0.999):
        if not 0.0 <= decaimiento < 1.0:
            raise ValueError("el decaimiento de EMA debe estar en [0, 1)")
        self.decaimiento = float(decaimiento)
        self.modelo = copy.deepcopy(modelo).eval()
        for parametro in self.modelo.parameters():
            parametro.requires_grad_(False)

    def actualizar(self, modelo):
        with torch.no_grad():
            for destino, origen in zip(self.modelo.state_dict().values(), modelo.state_dict().values()):
                if destino.dtype.is_floating_point:
                    destino.mul_(self.decaimiento).add_(origen, alpha=1.0 - self.decaimiento)
                else:
                    destino.copy_(origen)

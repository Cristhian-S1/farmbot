# Mejora de arquitectura y entrenamiento del detector de tomates (Sabueso / Unitree Go2)

Notas de investigación para el detector de frutos de Sabueso. Se parte del baseline ya verificado por el equipo (Faster R-CNN + MobileNetV3-Large FPN de torchvision, 1280×720, ONNX Runtime CPU en el dock, 677 imágenes, 2 clases) y se busca responder qué cambiar, en qué orden y con qué evidencia.

**Convención del documento.** En *Cited Findings* solo se incluyen hechos, cifras o afirmaciones que aparecen en una fuente enlazada. En *Inferences* se marca el juicio de ingeniería propio: puede combinar varias fuentes, medidas locales o razonamiento sobre el caso concreto, pero no es un resultado publicado. Las estimaciones de impacto se etiquetan como tales.

**Medidas locales reproducibles.** Además de las fuentes, se hicieron comprobaciones sobre el propio repositorio y sobre torchvision 0.29.2 (CPU de este portátil, Windows):

- `datos/aerialyield/prep/train.json`, `val.json`, `test.json`: estadísticas de cajas, tamaños, clases y sesiones.
- `torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn(...)`: mapa de features real del backbone a 720×1280.
- Variantes del mismo modelo cambiando `returned_layers` del backbone y el `AnchorGenerator`, cronometradas en CPU local (no en el dock).
- dHash de 64 bits entre frames de train y test para medir cercanía visual.

Estas medidas locales se citan con la ruta o el comando, no como papers.

**Recomendaciones de un vistazo**

1. **No migrar todavía.** El mayor problema es que el FPN actual no tiene P3/P4: añadir niveles stride 8/16 y anclas pequeñas es el cambio con mejor coste/impacto y mantiene todo el pipeline.
2. **Medir antes de optimizar:** AP small/medium/large, por clase y fuente, IC por bootstrap agrupado y validación cruzada por sesión; el test actual comparte sesiones con train y ya se usó para elegir 960 vs 1280.
3. **Quick wins de entrenamiento:** augmentación con Albumentations, EMA, gradient clipping y selección por mAP@[.5:.95]; ~2–3 h por run.
4. **Retador a benchmarkear:** D-FINE-N/S (Apache-2.0, export ONNX/TensorRT oficial), no YOLO11 salvo que se acepte AGPL.
5. **Largo plazo:** datos del dominio Go2 y TensorRT FP16 en la GPU; INT8, poda y destilación solo si la latencia sigue siendo el cuello.

---

## 1. ¿Faster R-CNN MobileNetV3-FPN sigue siendo buena elección a 1280 px?

### Takeaway

La familia Faster R-CNN sigue siendo razonable para objetos pequeños, pero **la configuración concreta de torchvision con MobileNetV3-Large FPN no lo es**: en torchvision 0.29.2 ese backbone entrega al FPN solo mapas de stride 32 y 64, sin P3 (stride 8) ni P4 (stride 16). A 1280×720 un tomate de 20–30 px cae en una celda de feature map o menos. Antes de cambiar de familia, el cambio con mejor relación coste/impacto es **añadir P3/P4 al FPN y anclas pequeñas**; si se puede asumir una migración, **D-FINE-N/S o RT-DETRv2-S (Apache-2.0)** son los competidores más prometedores para el dock, y YOLO11 solo si el proyecto puede publicarse bajo AGPL-3.0.

### Cited Findings

**El baseline COCO de la arquitectura actual es flojo en objetos pequeños**

- `fasterrcnn_mobilenet_v3_large_fpn` (COCO v1) reporta **32.8 box mAP**, 19.4 M parámetros y 4.49 GFLOPs en torchvision; el mismo modelo con entrada 320 reporta 22.8 mAP — [torchvision models](https://docs.pytorch.org/vision/stable/models) (consultado 2026-11-20).
- En la validación COCO de la PR que añadió el modelo alta resolución: **AP@[.5:.95] = 0.328, AP@.5 = 0.525, AP@.75 = 0.343, AP small = 0.127, AP medium = 0.363, AP large = 0.502**, y **0.8409 s/imagen en CPU** — [pytorch/vision PR #3265](https://github.com/pytorch/vision/pull/3265) (2021-01-19). El AP small de 12.7 es la señal de alarma: el modelo es usable en objetos medianos/grandes, no en frutos pequeños.
- Para comparar, `fasterrcnn_resnet50_fpn_v2` reporta **46.7 box mAP** con 43.7 M parámetros y **280.37 GFLOPs** — [torchvision models](https://docs.pytorch.org/vision/stable/models). Es mucho mejor, pero demasiado caro para CPU a 1280.

**Hallazgo local: el FPN de MobileNetV3 en torchvision no tiene P3/P4**

- En torchvision 0.29.2, `fasterrcnn_mobilenet_v3_large_fpn(weights=None, weights_backbone=None, min_size=853, max_size=1280)` con una entrada `1×3×720×1280` devuelve del backbone:
  - `0`: `23×40` (stride 32)
  - `1`: `23×40` (stride 32, otra vez)
  - `pool`: `12×20` (stride 64)
- El mismo test con `fasterrcnn_resnet50_fpn_v2` devuelve `180×320` (stride 4), `90×160` (8), `45×80` (16), `23×40` (32), `12×20` (64).
- La causa está en `backbone_utils._mobilenet_extractor`: si `returned_layers is None`, usa `[num_stages-2, num_stages-1]`; en MobileNetV3-Large las dos últimas etapas son ambas stride 32. El `LastLevelMaxPool` añade stride 64, pero no hay ningún nivel stride 8/16 — [torchvision backbone_utils.py](https://github.com/pytorch/vision/blob/main/torchvision/models/detection/backbone_utils.py), [torchvision faster_rcnn.py](https://github.com/pytorch/vision/blob/main/torchvision/models/detection/faster_rcnn.py).
- Peor aún: `MultiScaleRoIAlign` filtra por `featmap_names=['0','1','2','3']`, así que el nivel `pool` (stride 64) ni siquiera se usa en la cabeza ROI; las ROI se muestrean solo de mapas stride 32 — [torchvision poolers.py](https://github.com/pytorch/vision/blob/main/torchvision/ops/poolers.py).
- Con ese backbone, el `AnchorGenerator` por defecto sigue teniendo 5 tamaños `(32, 64, 128, 256, 512)` pero solo 3 mapas, así que usa los tres primeros; el ancla más pequeña es 32 px en un mapa stride 32. Para un fruto de 20 px, el ancla más pequeña ya es más grande que el objeto.

**Comparación con detectores modernos (COCO, resoluciones no idénticas; no es una comparación controlada)**

| Modelo | AP COCO | AP small | Params | GFLOPs | Latencia publicada | Licencia | ONNX/TensorRT |
|---|---:|---:|---:|---:|---|---|---|
| Faster R-CNN MBV3-L FPN (torchvision) | 32.8 | 12.7 | 19.4 M | 4.5 | 0.84 s/imagen CPU x86 | BSD-3 | ONNX sí; TensorRT difícil |
| Faster R-CNN R50-FPN v2 (torchvision) | 46.7 | n.d. | 43.7 M | 280.4 | no viable en CPU a 1280 | BSD-3 | ONNX sí; TensorRT difícil |
| YOLOX-S | 40.5 | n.d. | 9.0 M | 26.8 | 9.8 ms V100 | Apache-2.0 | Sí |
| YOLOX-M | 46.9 | 26.3 | 25.3 M | 73.8 | 12.3 ms V100 | Apache-2.0 | Sí |
| YOLOX-L | 49.7 | 29.8 | 54.2 M | 155.6 | 14.5 ms V100 | Apache-2.0 | Sí |
| YOLOv8-S | 44.9 | 25.7 | 11 M | 29 | 6.96 ms T4 | AGPL-3.0 / Enterprise | Sí |
| YOLOv8-M | 50.2 | 32.0 | 26 M | 79 | 9.66 ms T4 | AGPL-3.0 / Enterprise | Sí |
| YOLOv8-L | 52.9 | 35.3 | 43 M | 165 | 12.31 ms T4 | AGPL-3.0 / Enterprise | Sí |
| YOLO11-S | 47.0 | 29.0 | 9 M | 22 | 2.86 ms T4 (NMS tuning) | AGPL-3.0 / Enterprise | Sí |
| YOLO11-M | 51.5 | 33.4 | 20 M | 68 | 4.95 ms T4 | AGPL-3.0 / Enterprise | Sí |
| YOLO11-L | 53.4 | 35.6 | 25 M | 87 | 10.28 ms T4 | AGPL-3.0 / Enterprise | Sí |
| YOLOv12-N | 40.6 | n.d. | ~2.6 M | n.d. | 1.64 ms T4 | AGPL-3.0 | Sí, pero CPU más lento |
| RT-DETR-R18 | 46.5 | 28.4 | 20 M | 60 | 4.63 ms T4 | Apache-2.0 | Sí |
| RT-DETR-R50 | 53.1 | 34.8 | 42 M | 136 | 9.12 ms T4 | Apache-2.0 | Sí |
| D-FINE-N | 42.8 | 22.9 | 4 M | 7 | 2.12 ms T4 | Apache-2.0 | Sí, oficial |
| D-FINE-S | 48.5 | 29.1 | 10 M | 25 | 3.49 ms T4 | Apache-2.0 | Sí, oficial |
| D-FINE-L | 54.0 | 36.5 | 31 M | 91 | 8.07 ms T4 | Apache-2.0 | Sí, oficial |
| EfficientDet-D0 | 34.6 | 12.4 | 3.9 M | 2.5 | 10.2 ms V100 | Apache-2.0 | TF; ONNX community |
| EfficientDet-D4 | 49.7 | 30.7 | 20.7 M | 55 | 42.8 ms V100 | Apache-2.0 | TF; ONNX community |

Fuentes de la tabla: torchvision y PR #3265 para Faster R-CNN; [YOLOX repo](https://github.com/Megvii-BaseDetection/YOLOX) y [YOLOX paper](https://arxiv.org/abs/2107.08430) para YOLOX; [DEIM CVPR 2025 supplementary, Table 11](https://openaccess.thecvf.com/content/CVPR2025/supplemental/Huang_DEIM_DETR_with_CVPR_2025_supplemental.pdf) para YOLOv8-S/M, YOLO11-S/M y RT-DETR-R18; [D-FINE paper, Table 1](https://arxiv.org/abs/2410.13842) para YOLOv8-L, YOLO11-L, RT-DETR-R50 y D-FINE; [D-FINE repo](https://github.com/Peterande/D-FINE) para D-FINE-N/S y latencias; [YOLOv12 paper](https://arxiv.org/abs/2502.12524) para YOLOv12-N; [EfficientDet repo](https://github.com/google/automl/tree/master/efficientdet) y [paper](https://arxiv.org/abs/1911.09070) para EfficientDet. Las latencias son de GPUs distintas (T4/V100) y no incluyen el mismo pre/post-procesado; sirven para orden de magnitud, no para elegir por milisegundos.

**Licencias (dato primario)**

- Ultralytics YOLO (YOLOv5, YOLOv8, YOLO11, YOLO12, YOLO26) es **AGPL-3.0**; la propia empresa afirma que la licencia cubre también los modelos entrenados con su código, incluso si se entrenan desde cero, y que el uso comercial cerrado requiere licencia Enterprise — [Ultralytics License](https://www.ultralytics.com/license) y [artículo de licencias, 2026-11-17](https://www.ultralytics.com/blog/is-yolo-free-for-commercial-use).
- YOLOX es **Apache-2.0** — [YOLOX repo](https://github.com/Megvii-BaseDetection/YOLOX).
- RT-DETR (repositorio original de lyuwenyu) es **Apache-2.0** — [RT-DETR repo](https://github.com/lyuwenyu/RT-DETR).
- D-FINE es **Apache-2.0** — [D-FINE repo](https://github.com/Peterande/D-FINE).
- EfficientDet (Google AutoML) es **Apache-2.0** — [EfficientDet repo](https://github.com/google/automl/tree/master/efficientdet).

**Lo que se sabe de estos modelos en el dock**

- El modelo actual corre en ONNX Runtime CPU a **0,46 s de mediana por cuadro 1280×720** y **0,81 s** con una imagen de test de 31 tomates; el modelo carga en 0,7 s. No se probó la GPU de la Jetson — `ml/README.md`, sección Estado (medición 2026-11-19).
- En una Jetson AGX Orin, YOLOv8 a 640×640 tarda **470 ms en PyTorch CPU, 184 ms en ONNX Runtime CPU, 20,84 ms en PyTorch GPU y 10,57 ms en TensorRT** — [Benchmarking Edge Inference Strategies, arXiv 2607.11356](https://arxiv.org/html/2607.11356v1) (2026-07-13).
- En una Jetson Orin Nano Super, YOLOv8n a 640 tarda **20,88 ms en PyTorch FP32, 8,36 ms en TensorRT FP32, 4,43 ms FP16 y 3,49 ms INT8** — [Hokwang Choi, benchmarks](https://hokwangchoi.com/blog/vision-benchmarks/) (abril 2026).
- D-FINE tiene exportación oficial a ONNX y TensorRT (`tools/deployment/export_onnx.py`, `trtexec --fp16`) — [D-FINE repo](https://github.com/Peterande/D-FINE). Su exportación con batch dinámico tuvo problemas, pero el batch estático funciona — [issue #18](https://github.com/Peterande/D-FINE/issues/18).

### Inferences

- **La familia no es el problema; la configuración sí.** Faster R-CNN con un FPN multiescala real (P2–P5) es históricamente fuerte en objetos pequeños. El problema es que este MobileNetV3-FPN de torchvision no tiene P3/P4: es un “FPN” de dos niveles a stride 32 más un pool. A 1280, un fruto de 20 px ocupa 0,6 celdas en stride 32; no hay resolución espacial para localizarlo bien. [Inferencia a partir de las formas medidas y del paper de FPN, arXiv 1612.03144]
- **El primer experimento arquitectónico debe ser P3.** Pasar `returned_layers=[2,3,4]` en `mobilenet_backbone` da niveles stride 8, 16, 32 y 64; con anclas `(16, 32, 64, 128)` y ratios `(0.75, 1.0, 1.33)` se cubre el rango real de cajas (mediana 32–39 px, p10 ≈ 13 px). En este portátil, esa variante tardó **958 → 1325 ms** (+38 %) en PyTorch CPU a 720×1280; la variante P2 (stride 4) tardó **2224 ms** (+132 %). Son medidas locales, no del dock; el orden relativo es lo útil. Para no perder el preentrenamiento COCO, cargar el `state_dict` actual con `strict=False`: las claves de `backbone.body`, `rpn.head`, `roi_heads.box_head` y `box_predictor` son compatibles; el FPN nuevo se inicializa. [Medida local; estimación de impacto: la mayor ganancia en AP small, sin número publicado para este cambio exacto]
- **P2 no parece justificar su coste inicial.** Con 51 % de cajas small y mediana 32 px, P3 (stride 8) ya multiplica por 4 la resolución efectiva respecto a stride 32. P2 (stride 4) duplica el coste y solo tiene sentido como segunda etapa de zoom sobre regiones candidatas, no como backbone completo.
- **D-FINE-N es el competidor más interesante para CPU.** 4 M parámetros, 7 GFLOPs, 42,8 AP y 22,9 AP small en COCO; en Orin Nano Super, D-FINE-N ONNX FP32 a 640 corre a **17,5 FPS (57 ms)** — [Vision Analysis, 2026-07-03](https://www.visionanalysis.org/articles/onnx-fp32-vs-pytorch-fp32-jetson-orin). Extrapolando a 1280×720 (2,25× píxeles; ~4× si se letterboxea a cuadrado) serían ~130–230 ms, aún por debajo de los 460 ms actuales, con más AP small. Es una extrapolación, no una medida del dock.
- **D-FINE-S es el competidor de precisión.** 48,5 AP / 29,1 AP small con 10 M y 25 GFLOPs; a 1280 en CPU probablemente quede cerca de los 460 ms actuales. Si el cuello es precisión y no latencia, es el primer benchmark a probar. Riesgo: DETR con 677 imágenes puede sobreajustar; habría que fine-tunear con cuidado y comparar 2–3 semillas.
- **YOLO11 es la opción más madura, pero AGPL.** Si el repositorio completo puede publicarse bajo AGPL-3.0, YOLO11-S/M a 960–1280 es probablemente la vía más rápida a más precisión y mejor despliegue. Si no, no es una opción sin licencia Enterprise. YOLOv8 queda por debajo de YOLO11 en AP small con más GFLOPs (S: 25,7 vs 29,0 con 29 vs 22 GFLOPs), así que no hay razón para elegir v8 sobre v11 salvo compatibilidad. YOLOv12 no lo recomendaría para CPU: la propia Ultralytics advierte entrenamiento inestable, más memoria y peor throughput en CPU — [Ultralytics YOLO12 docs](https://docs.ultralytics.com/models/yolo12).
- **RT-DETR es correcto pero menos eficiente que D-FINE en el rango pequeño.** RT-DETR-R18 (20 M, 60 GFLOPs) da 46,5 AP / 28,4 AP small; D-FINE-N da 42,8 / 22,9 con 4 M y 7 GFLOPs. Para CPU, D-FINE-N es más atractivo; para precisión, D-FINE-S. RT-DETR tiene más madurez de despliegue y también es Apache-2.0, pero conviene usar el repositorio original de lyuwenyu: la copia dentro de Ultralytics hereda la licencia AGPL del paquete.
- **EfficientDet no resuelve el problema.** D0 tiene el mismo AP small (12,4) que el Faster R-CNN actual y D4 (30,7 AP small) necesita 55 GFLOPs y 42,8 ms V100; no es una mejora para CPU a 1280. [Inferencia a partir de la tabla]
- **Cambiar a ResNet50-FPN no es viable en CPU.** 280 GFLOPs y 43,7 M parámetros; el AP small sería mucho mejor, pero la latencia en el dock se dispararía. Solo tendría sentido como profesor de destilación, no como modelo desplegado.
- **La decisión estratégica es un fork:** (a) quedarse en FRCNN y arreglar P3 + augmentación + EMA (barato, bajo riesgo, mantiene todo el pipeline), o (b) migrar a D-FINE/RT-DETR y usar TensorRT FP16 en la GPU de la Jetson (más caro, pero mucho más margen). No haría las dos cosas a la vez.

### Gaps

- No hay un benchmark público de Faster R-CNN MobileNetV3-FPN vs D-FINE/RT-DETR **sobre tomate** ni a 1280×720; la comparación de la tabla es COCO y mezcla resoluciones.
- No se midió la variante P3 en la Jetson; el +38 % es de este portátil con PyTorch CPU. Habría que medir en el dock con ONNX Runtime.
- No se sabe si la cámara del Go2 puede entregar 1920×1080; el código actual no fija resolución y el stream H264 parece 1280×720. Sin más resolución de captura, subir la entrada a 1536 solo interpola.
- No hay datos de entrenamiento de D-FINE/RT-DETR con 677 imágenes en este dominio; el riesgo de sobreajuste es real y no está cuantificado.

---

## 2. Detección de objetos pequeños: resolución, FPN, SAHI/tiling y copy-paste

### Takeaway

La evidencia reciente es clara: **si se puede entrenar a más resolución, eso suele superar al tiling con fusión de cajas**; SAHI sigue siendo útil cuando la imagen original es mucho mayor que la resolución entrenable o cuando no se puede subir la resolución de cómputo. En este caso, el primer paso no es SAHI sino **arreglar el FPN (P3) y exprimir la resolución nativa**; después, evaluar un zoom 2×2 solo en regiones candidatas o cuando el robot se detenga. El coste de SAHI es lineal con el número de parches: 4 parches ≈ 4×0,46 s ≈ 1,8 s, más fusión; si se añade la pasada completa que SAHI hace por defecto, ~2,3 s.

### Cited Findings

**El problema es real y está medido en el dataset**

- En test, **50,6 % de las cajas son small (<32² px)**, 43,8 % medium y 5,6 % large; la mediana de ancho es **32,2 px** y el p10 **12,7 px** (medida local sobre `datos/aerialyield/prep/test.json`; 95 imágenes, 2.200 cajas).
- Por fuente: en test, **dron: 35 imágenes, 1.188 cajas, mediana de ancho 21,0 px, 76,7 % small**; **móvil: 60 imágenes, 1.012 cajas, mediana 59,1 px, 20,1 % small**. En train, el dron es 92 imágenes / 3.176 cajas (mediana 23,3 px, 72,5 % small) y el móvil 385 / 6.842 (mediana 56,6 px, 30,8 % small).
- El modelo actual rinde **mAP@.5 0,815 en móvil y 0,639 en dron** en test; en val, **0,772 móvil vs 0,448 dron** — `ml/README.md`, sección Resultados. El agregado 0,731 esconde que el dominio dron (frutos de ~21 px) es mucho más débil.
- El salto de 960 a 1280 en el modelo actual dio **mAP@.5 0,637 → 0,731 en test** (+9,4 puntos) a cambio de **161 → 212 ms** en la PC (+32 %) — `ml/README.md`. Es evidencia local fuerte de que la resolución importa.

**SAHI y tiling: qué dicen los papers**

- SAHI aumenta el AP de detección en VisDrone **+6,8, +5,1 y +5,3 puntos de AP** para FCOS, VFNet y TOOD; con *slicing-aided fine-tuning* el aumento acumulado es **+12,7, +13,4 y +14,5 puntos de AP**. El 25 % de solape entre parches añade hasta **+1,7 puntos de AP**. El coste computacional crece linealmente con el número de parches, manteniendo la memoria fija — [SAHI paper, arXiv 2202.06934](https://arxiv.org/abs/2202.06934) (2022-10-24).
- El paper de 2026 “When Does Sliced Inference Pay Off?” compara nueve detectores densos en VisDrone y DOTA y concluye: **en VisDrone, una sola pasada entrenada a mayor resolución supera al tiling con fusión de cajas para todos los detectores que se pudieron entrenar a esa resolución**; a igual cómputo, más resolución ayuda más que un modelo más grande. En DOTA (imágenes de varios miles de píxeles) el tiling sí paga: con SCAHI, los tiles superan a la mejor pasada única por **4,3–5,6 mAP50 a 2048 px**, y sustituir solo el merge de SAHI por SCAHI añade **2,3–4,0 mAP50** — [arXiv 2611.12657](https://arxiv.org/abs/2611.12657) (v4, 2026-11-16).
- En tomate, un trabajo con panoramas 360° de invernadero usa Faster R-CNN ResNet-50 y SAHI sobre parches de 1333×735; el tamaño medio de fruto es **42 px**, el F1 final **83,09 %**, AP@.5 **0,811** y AP@.75 **0,396**. En la configuración de baja resolución, el AP de objetos pequeños era **prácticamente cero**; el tiempo de predicción crece linealmente con el número de parches y la configuración de baja resolución era **~13× más rápida** que la alta — [Measurement 2022, PDF](https://publikace.k.utb.cz/bitstream/handle/10563/1011191/Postprint_1011191.pdf) / [DOI](https://doi.org/10.1016/j.measurement.2022.111977).
- Un survey de detección de objetos pequeños señala que, en sus experimentos de benchmark, **solo P2 es responsable de la detección** y que el FPN es indispensable; también advierte que el copy-paste de objetos pequeños necesita máscaras precisas y que pegar en posiciones aleatorias puede degradar si los objetos ocupan zonas específicas — [Towards Large-Scale Small Object Detection, arXiv 2207.14096](https://arxiv.org/html/2207.14096v4).

**Copy-paste para objetos pequeños**

- El trabajo clásico de augmentación para objetos pequeños combina oversampling de imágenes con objetos pequeños y copy-paste de los mismos; logra **+9,7 % relativo en segmentación y +7,1 % relativo en detección de objetos pequeños** en COCO, con el mejor resultado al combinar oversampling y augmentación al 50 % — [arXiv 1902.07296](https://arxiv.org/html/1902.07296v1).
- Simple Copy-Paste logra **+1,5 box AP en COCO** y mejoras de **+2,8 a +4,4 box AP en LVIS**; en el escenario long-tail, combinar Repeat Factor Sampling con Copy-Paste da **+2,4 AP y +8,7 AP en clases raras** — [arXiv 2012.07177](https://arxiv.org/abs/2012.07177) (CVPR 2021).

### Inferences

- **Primero resolución/FPN, después tiling.** El paper de 2026 y la mejora local 960→1280 apuntan en la misma dirección: mientras se pueda entrenar y ejecutar a más resolución, el tiling con fusión de cajas es una forma cara de comprar resolución. Aquí la cámara ya entrega 1280×720; el límite no es la imagen sino el stride del FPN. P3 es más barato que SAHI y ataca la causa.
- **SAHI sigue teniendo sentido como segunda etapa.** Si tras P3 el AP small sigue siendo bajo, un zoom 2×2 sobre regiones candidatas (no sobre toda la imagen) puede recuperar frutos de 10–20 px. Coste: 4 parches de 640×360 reescalados a 1280×720 ≈ 4× el coste actual (~1,8 s), más NMS/merge. Solo es aceptable si el robot se detiene a inspeccionar o si se ejecuta cada N frames.
- **El “focus-and-detect” suele ser más eficiente que el tiling completo.** Ejecutar el detector a 1280 en el cuadro completo, agrupar detecciones/regiones con frutos y re-ejecutar solo en 2–4 crops alrededor de esos grupos reduce el coste frente a 4 parches fijos. Es la misma idea que ClusDet/Focus&Detect, pero implementada de forma simple. [Inferencia de ingeniería; evidencia cualitativa en el survey 2207.14096]
- **El zoom en entrenamiento no sustituye al zoom en inferencia.** Entrenar con crops 2× ayuda a que el modelo vea frutos grandes, pero en test los frutos siguen pequeños si no se hace zoom. Para que el tiling pague, hay que entrenar y evaluar con parches (slicing-aided fine-tuning), no solo aumentar.
- **El coste de SAHI en el dock es el factor decisivo.** 4 parches a 0,46 s = 1,84 s por cuadro (0,54 FPS); 2 parches = 0,92 s (1,1 FPS). Si el Go2 avanza despacio y el detector corre cada 0,5–1 s, puede ser aceptable; si necesita reaccionar a 5–10 FPS, no. Medir el presupuesto temporal del recorrido antes de elegir.
- **La resolución nativa de la cámara manda.** Si el H264 del Go2 es 1280×720, subir la entrada del modelo a 1536 solo interpola; puede mejorar la respuesta del CNN pero no crea detalle. La ganancia real vendría de capturar a 1920×1080 (si la cámara lo permite) o de hacer zoom óptico/digital antes del detector. [Inferencia; gap: no se verificó la resolución máxima de la cámara]
- **El copy-paste de frutos pequeños es prometedor pero no es un quick win con cajas.** Sin máscaras, el pegado rectangular introduce artefactos; la evidencia en peces muestra +3,65 mAP50 al *añadir* imágenes aumentadas, pero −2,85 mAP50-95 al *reemplazar* originales — [ICABCD 2025](https://dl.acm.org/doi/full/10.1145/3759023.3759122). En tomate no encontré una ablación específica; tratarlo como experimento, no como certeza.

### Gaps

- No hay evidencia pública de SAHI/tiling específicamente sobre **tomate a 1280×720**; el paper de tomate usa panoramas 360° y parches 1333×735, no el caso del Go2.
- No se midió el coste real de SAHI en la Jetson del dock; la estimación 4×0,46 s es aritmética, no una medida.
- No se sabe si el cuello real es el FPN o la calidad de las anotaciones de frutos pequeños; sin AP por tamaño del modelo actual no se puede separar.
- No hay una ablación de copy-paste con cajas (sin máscaras) en tomate; la evidencia más cercana es de peces y de detección genérica.

---

## 3. Data augmentation: qué añadir con Albumentations y cuánto aporta

### Takeaway

Con 477 imágenes, la augmentación es una de las palancas más baratas, pero **no toda augmentación ayuda**. La evidencia consistente favorece mosaic, variaciones fotométricas suaves y copy-paste que **añade** imágenes (no que reemplaza); mixup es mixto y depende del tamaño del modelo; el etiquetado suave (label smoothing) puede ser negativo en detección. En este dominio, el **jitter de hue debe ser pequeño**: verde vs maduro es una tarea de color y un hue agresivo puede convertir una clase en otra. El mosaic debe vigilar que las cajas pequeñas no caigan por debajo de 4 px.

### Cited Findings

**YOLOv4: ablación de “bag of freebies” (COCO, CSPResNeXt50-PANet-SPP, 512×512)**

- Baseline: **38,0 AP / 60,0 AP50**.
- Mosaic solo: **39,1 AP / 61,8 AP50** (+1,1 AP).
- Cosine annealing solo: **38,7 AP / 60,7 AP50** (+0,7 AP).
- Label smoothing solo: **33,0 AP / 55,4 AP50** (−5,0 AP).
- Blurring solo: **37,7 AP / 59,9 AP50** (−0,3 AP).
- Combinación de varias BoF (S+M+IT+GA con CIoU): **41,5 AP / 64,0 AP50**; con DM+OA+GIoU: **42,4 AP / 64,4 AP50**.
— [YOLOv4, arXiv 2004.10934, Table 4](https://arxiv.org/html/2004.10934) (2020-04-23).

**Imbalance en detección: ablación controlada (YOLOv5s, COCO-ZIPF)**

- Sin mosaic: **25,4 mAP / 35,8 mAP50**; con mosaic (baseline): **32,0 / 43,8**.
- Mosaic + class-aware sampling: **31,4 / 43,2** (−0,6 / −0,6).
- Mosaic + repeat factor: **31,1 / 42,3** (−0,9 / −1,5).
- Mosaic + loss weights: **31,2 / 41,9** (−0,8 / −1,9).
- Mosaic + mixup (p=0,3): **34,3 / 47,1** (+2,3 / +3,3).
— [Class Imbalance in Object Detection, arXiv 2403.07113, Table 1](https://arxiv.org/html/2403.07113v1) (2024-03-11).

**Copy-paste: añadir vs reemplazar (peces, dataset pequeño)**

- Sin copy-paste: **83,43 mAP50 / 64,45 mAP50-95**.
- Copy-paste p=0,7 **añadiendo** imágenes: **87,08 mAP50 / 67,06 mAP50-95** (+3,65 / +2,61).
- Copy-paste p=0,5 **reemplazando** originales: **83,32 mAP50 / 61,60 mAP50-95** (−0,11 / −2,85).
- Copy-paste p=0,7 reemplazando: **78,74 / 57,57** (−4,69 / −6,88).
— [ICABCD 2025](https://dl.acm.org/doi/full/10.1145/3759023.3759122) (2025-11-25).

**Copy-paste aleatorio vs contextual (PASCAL VOC 2012)**

- BlitzNet con copy-paste aleatorio: **+0,18 mAP**; con copy-paste guiado por contexto: **+1,19 mAP**; el detector YOLO/Faster R-CNN/SSD512 mejora ~1,0–1,1 mAP con el guiado — [MDPI Electronics 2023](https://www.mdpi.com/2079-9292/12/18/3781) (2023-08-08).

**YOLOX: la augmentación depende del tamaño del modelo**

- MixUp mejora YOLOX-L **+0,9 AP**, pero para modelos pequeños (S/Tiny/Nano) conviene **quitar mixup y debilitar mosaic** (rango de escala [0,5, 1,5] en vez de [0,1, 2,0]); eso mejora YOLOX-Nano de **24,0 a 25,3 AP** — [YOLOX paper, arXiv 2107.08430](https://arxiv.org/html/2107.08430v2).

**Albumentations**

- Albumentations soporta augmentaciones con cajas en formato Pascal VOC/COCO/YOLO, con `min_visibility` para descartar cajas muy ocluidas y `label_fields` para mantener etiquetas — [Albumentations bbox docs](https://albumentations.ai/docs/getting_started/bounding_boxes_augmentation/) (consultado 2026-11-20).

### Inferences

**Pipeline recomendado (empezar simple, medir cada bloque)**

```python
import albumentations as A
import cv2

train_tf = A.Compose([
    A.HorizontalFlip(p=0.5),
    A.Rotate(limit=10, border_mode=cv2.BORDER_REFLECT_101, p=0.3),
    # Escala/recorte suave: simula distancia y altura de cámara
    A.RandomResizedCrop(size=(720, 1280), scale=(0.75, 1.0), ratio=(0.9, 1.1), p=0.3),
    A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.5),
    # Hue MUY suave: verde vs maduro depende del color
    A.HueSaturationValue(hue_shift_limit=5, sat_shift_limit=15, val_shift_limit=15, p=0.3),
    A.GaussianBlur(blur_limit=(3, 5), p=0.1),
    A.MotionBlur(blur_limit=5, p=0.1),
    # En Albumentations >= 1.4: std_range; en versiones antiguas: var_limit
    A.GaussNoise(std_range=(0.02, 0.08), p=0.1),
    A.ImageCompression(quality_range=(60, 95), p=0.2),
    A.Perspective(scale=(0.02, 0.05), p=0.2),
], bbox_params=A.BboxParams(format="pascal_voc", min_visibility=0.3, label_fields=["labels"]))
```

> Ajustar los nombres de argumentos a la versión instalada de Albumentations (`quality_lower/upper` y `var_limit` en versiones antiguas). El pipeline es ilustrativo; lo importante es el orden y las probabilidades.

- **Horizontal flip + rotación ±10° + perspectiva suave** son seguros y atacan la variabilidad de orientación del Go2. Evitar flip vertical y rotaciones de 90°: los tomates cuelgan y la gravedad/luz cambia de forma no física.
- **Brillo/contraste y compresión JPEG** son importantes para el dominio del dock: el stream H264 y la luz de invernadero cambian. La compresión JPEG (calidad 60–95) simula artefactos de video y no cambia etiquetas.
- **Hue ±5, no ±30.** La clase `tomate_maduro` se define por color (etapas Breakers→Red); un hue agresivo puede convertir un verde en maduro o al revés. Aumentar saturación/valor es más seguro que aumentar hue. [Inferencia basada en la taxonomía del README y en el riesgo de confusión de clases]
- **Mosaic: usar p=0,3–0,5 y desactivarlo en las últimas 10–15 épocas.** Aporta contexto y escala (+1,1 AP en YOLOv4; +6,6 mAP en el estudio de imbalance), pero con 50 % de cajas small puede reducir objetos por debajo de 4 px y borrarlos. YOLOX encontró que los modelos pequeños necesitan mosaic más suave. Implementarlo con `scale` que no reduzca demasiado y descartar cajas <4 px después.
- **Mixup: p=0,1–0,2 como máximo, y solo si el modelo es grande.** La evidencia es contradictoria: +3,3 mAP50 en COCO-ZIPF con YOLOv5s, pero un preprint de 2026 sobre UAV encontró que mixup p=0,1 era peor que el baseline en un dataset difícil (47,8 vs 50,6 mAP50) — [arXiv 2604.19999](https://arxiv.org/pdf/2604.19999) (preprint, no revisado). En detección, mixup mezcla píxeles y cajas; puede crear objetos fantasma. No es un quick win.
- **Copy-paste: añadir, no reemplazar; p=0,3; priorizar la clase rara.** Es la forma más directa de aumentar instancias maduras (1.543 vs 8.475 verdes) sin cambiar el prior de fondo. Sin máscaras, usar crops rectangulares con borde difuminado y ajustar cajas ocluidas. La evidencia en peces muestra que reemplazar imágenes degrada; añadir mejora. En tomate no hay ablación específica, así que medir.
- **CutMix no lo recomendaría al principio.** Mezcla dos imágenes y sus cajas; en escenas densas de tomate puede crear cajas ambiguas y solapamientos que el ROI head no sabe etiquetar. [Opinión de ingeniería, sin evidencia específica en tomate]
- **No usar augmentación en val/test.** El paper de fuga de datos agrícola identifica “augmentación aplicada fuera del split de train” como el discriminador más fuerte de riesgo de leakage — [Jelali 2026, preprint](https://doi.org/10.21203/rs.3.rs-11368884/v1). El pipeline actual ya lo hace bien; mantenerlo.

**Orden de experimentos de augmentación (cada uno ~2–3 h de entrenamiento)**

1. Flip + rotación + brillo/contraste + blur/JPEG (el pipeline base de arriba).
2. Añadir mosaic p=0,4 con apagado en las últimas 10 épocas.
3. Añadir copy-paste de instancias maduras p=0,3 (añadir, no reemplazar).
4. Solo si hay tiempo: mixup p=0,1; hue más amplio; CutMix.

### Gaps

- No hay una ablación publicada de mosaic/copy-paste **en tomate con 677 imágenes y cajas small**; la evidencia es de YOLOv4/COCO, peces y UAV.
- No se sabe cuánto de la mejora de mosaic en el estudio de imbalance se debe a más épocas efectivas/regularización y cuánto a la augmentación en sí.
- No hay evidencia sobre el mejor `min_visibility` para tomate; 0,3 es una elección de ingeniería.
- El efecto del hue jitter sobre la frontera verde/maduro no está medido; habría que hacer una ablación con hue ±5 vs ±15 vs ±30.

---

## 4. Regularización y estabilidad del entrenamiento

### Takeaway

Las mejoras más baratas y con mejor evidencia son **EMA de pesos, gradient clipping y no aplicar weight decay a BN/bias**; después, un A/B de AdamW vs SGD y de backbone congelado vs descongelado. Label smoothing y dropout no son prioridades y pueden empeorar. Con 80 épocas y ~2 h 13 min de entrenamiento, un A/B de 2–3 configuraciones es perfectamente asumible; no hace falta teoría, se mide.

### Cited Findings

**EMA**

- Un estudio sistemático de EMA de pesos muestra que las soluciones EMA **generalizan mejor, son más robustas a ruido de etiquetas, tienen mejor calibración y mejor transferencia** que la última iteración; EMA también requiere menos decaimiento del learning rate porque promedia el ruido — [arXiv 2411.18704](https://arxiv.org/abs/2411.18704) (2024-11-27).
- En detección semi-supervisada, el teacher actualizado por EMA es mejor que el student y que copias periódicas de pesos; EMA en cada iteración da la mayor ganancia — [Humble Teachers, arXiv 2106.10456](https://doi.org/10.48550/arxiv.2106.10456).

**Label smoothing**

- Label smoothing mejora calibración y generalización en clasificación, pero **pierde información de similitud entre clases** y hace que la destilación sea mucho menos efectiva — [When Does Label Smoothing Help?, arXiv 1906.02629](https://arxiv.org/abs/1906.02629).
- En la ablación de YOLOv4, label smoothing solo bajó **38,0 → 33,0 AP** (−5,0) — [YOLOv4, Table 4](https://arxiv.org/html/2004.10934). No es evidencia de que siempre sea malo (en la combinación final sí se usa), pero sí de que no es un “free win”.

**AdamW vs SGD**

- AdamW desacopla el weight decay del gradiente y mejora la generalización frente a L2 en Adam — [Decoupled Weight Decay Regularization, arXiv 1711.05101](https://arxiv.org/abs/1711.05101).
- La evidencia en detección es contradictoria: un estudio con YOLOv11 en VisDrone encuentra **AdamW con 29,6 mAP**, mejor que SGD — [ICICyTA 2024](https://doi.org/10.1109/icicyta64807.2024.10912942); otro estudio con YOLOv11n en COCO-8 clases encuentra **SGD 0,49 mAP frente a 0,41 del peor caso (Adam)**, y concluye que SGD es preferible cuando se pueden ajustar hiperparámetros — [Applied Aspects of IT, 2025](https://dspace.op.edu.ua/jspui/bitstream/123456789/15676/1/2_Kovbasa_Holosha.pdf). No hay un ganador universal; hay que medir.

**Congelar/descongelar**

- Un estudio de 2026 con YOLOv11/YOLO26 y datasets pequeños/medianos concluye que **congelar el backbone y dejar de congelar en el bloque C3k2** suele ser una estrategia efectiva; usó early stopping con paciencia 20 y encontró que no hay una estrategia óptima universal — [Visnyk KPI 2026](https://visnykpb.kpi.ua/article/download/361591/347184).
- En torchvision, `fasterrcnn_mobilenet_v3_large_fpn` usa por defecto `trainable_backbone_layers=3` (de 6 etapas de MobileNetV3); las primeras etapas quedan congeladas — [torchvision docs](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html).

**Scheduler**

- Cosine annealing solo aportó **+0,7 AP** en la ablación de YOLOv4 — [YOLOv4, Table 4](https://arxiv.org/html/2004.10934). Es una elección razonable y estable; no parece el cuello.

### Inferences

**Prioridad de cambios (de más a menos recomendable)**

1. **EMA de pesos (coste ~1 h de código, +2 h de entrenamiento).** Mantener una copia EMA con decay 0,999–0,9995, evaluar ambos modelos en val y guardar el mejor. En 80 épocas y 105 imágenes de val, la evaluación extra cuesta segundos en GPU. Esperado: +0,3–1,0 mAP (estimación; la evidencia es de clasificación y semi-supervisión, no de este detector).
2. **Gradient clipping a 10,0** antes de `amp.step()`. Es una línea, estabiliza AMP y no tiene coste medible. En DETR se usa 0,1; en YOLO 10,0; para FRCNN 10,0 es conservador. [Inferencia estándar]
3. **Excluir BN y bias del weight decay.** El weight decay actual 1e-4 se aplica a todos los parámetros; aplicar 0 a BN/bias suele mejorar en datasets pequeños. Es un cambio de 5 líneas en el optimizer. Si se sube el weight decay en SGD, probar 5e-4–1e-3: el 1e-4 del recipe de torchvision está pensado para COCO, no para 477 imágenes. [Inferencia basada en prácticas de “bag of tricks”; no hay paper específico de FRCNN]
4. **A/B AdamW vs SGD.** Probar AdamW lr 3e-4 y 1e-3, wd 0,01–0,05, con el mismo schedule; comparar en val con mAP@[.5:.95]. Dos runs de ~2 h. La evidencia está dividida, así que el resultado local manda.
5. **A/B backbone 3 vs 6 etapas descongeladas.** Con LR del backbone 1/10 del LR de la cabeza, 30–40 épocas de fine-tuning desde `mejor.pt`. En un dataset pequeño, descongelar más puede ayudar al dominio Go2 o sobreajustar; se mide.
6. **Dropout 0,1–0,2 en la cabeza box** solo si hay una brecha clara train/val. No hay evidencia fuerte en FRCNN; es un regularizador barato pero no prioritario.
7. **Label smoothing: no.** La evidencia en detección es negativa o mixta, y en 2 clases con frontera de color puede difuminar verde/maduro. Si se prueba, 0,02–0,05 y solo como ablación.
8. **Early stopping: no con cosine.** El schedule cosine está pensado para llegar al final; parar antes deja el LR alto y el modelo sin converger. Guardar el mejor checkpoint por val es suficiente. Si se insiste, usar mAP@[.5:.95] en val (no mAP@.5), paciencia 15–20 épocas después de la época 40, y restaurar el mejor. [Heurística de ingeniería; el estudio de YOLO usa paciencia 20]
9. **Scheduler: mantener cosine + warmup.** One-cycle puede converger antes pero es más sensible en fine-tuning; ReduceLROnPlateau interactúa mal con un val ruidoso. No es prioridad.

**Fine-tuning desde el modelo actual**

- Si se mantiene la misma arquitectura, cargar `mejor.pt`, bajar el LR a 0,001–0,002, cosine 30–40 épocas y aplicar la nueva augmentación. Es más barato que repetir 80 épocas desde COCO y conserva las features de tomate.
- Si se cambia a P3, no se puede cargar el FPN tal cual; sí el backbone y la cabeza box (las dimensiones de la cabeza no cambian). Reinitializar el FPN y entrenar 80 épocas desde COCO o desde el backbone actual. [Inferencia de ingeniería]
- No hacer fine-tuning solo de la cabeza sobre el modelo actual: el cuello es la resolución de features, no la cabeza.

### Gaps

- No hay evidencia publicada de EMA específicamente en Faster R-CNN con 677 imágenes; la estimación de +0,3–1,0 mAP es una extrapolación.
- No se sabe si AdamW o SGD ganará en este dataset; los dos estudios citados se contradicen y usan YOLO, no FRCNN.
- No se midió el sobreajuste real (curva train/val) porque no hay `historial.json` local; sin esa curva, la decisión dropout/backbone es a ciegas.
- No hay un paper que compare “congelar 3 vs 6 etapas” en MobileNetV3-FPN; es un A/B empírico.

---

## 5. Desbalance de clases: verde vs maduro

### Takeaway

El desbalance es **5,5:1** (8.475 verdes vs 1.543 maduros en train), pero no es el problema principal: los maduros son más grandes (28,7 % small vs 46,8 % en verdes) y el punto débil es el **verde pequeño de dron** (AP@.5 0,490 en test). Focal loss, oversampling o class-balanced sampling no son el primer movimiento; lo primero es **medir por clase y por tamaño**, añadir copy-paste de maduros si hace falta, y ajustar el umbral de operación por clase. El AP de COCO no cambia con el umbral; el F1 de despliegue sí.

### Cited Findings

**Datos locales**

- Train: **8.475 cajas verdes, 1.543 maduras** (5,5:1). Val: 1.671 verdes, 262 maduras. Test: 1.996 verdes, 204 maduras — medida local sobre `train.json`/`val.json`/`test.json`.
- En train, **46,8 % de las cajas verdes son small**, frente a **28,7 % de las maduras**; las maduras son, en promedio, más grandes y fáciles.
- En test, AP@.5 por clase y fuente: móvil verde **0,775**, móvil maduro **0,856**, dron verde **0,490**, dron maduro **0,788** — `ml/README.md`, tabla de resultados. El dron maduro tiene solo **22 cajas** en 35 imágenes, así que ese 0,788 es ruido; el dron verde es el problema real.

**Pérdidas y muestreo**

- Focal loss: con RetinaNet R50-FPN a 600 px, la CE balanceada da **31,1 AP** y focal loss **34,0 AP** (+2,9 AP) — [Focal Loss, arXiv 1708.02002, Table 1](https://arxiv.org/html/1708.02002).
- Equalization loss: **+4,1 AP en clases raras y +4,8 AP en comunes** en LVIS, frente a Mask R-CNN — [CVPR 2020](https://openaccess.thecvf.com/content_CVPR_2020/papers/Tan_Equalization_Loss_for_Long-Tailed_Object_Recognition_CVPR_2020_paper.pdf).
- Copy-Paste + Repeat Factor Sampling: **+2,4 AP global y +8,7 AP en clases raras** en LVIS — [Simple Copy-Paste, arXiv 2012.07177](https://arxiv.org/abs/2012.07177).
- Oversampling de imágenes con objetos pequeños: 3× mejora el AP small **+1 punto**, pero perjudica el AP large; la mejor combinación fue oversampling + copy-paste al 50 % — [arXiv 1902.07296](https://arxiv.org/html/1902.07296v1).
- En la ablación de COCO-ZIPF, **class-aware sampling y repeat factor sampling empeoraron** el mAP (−0,6 y −0,9), y los pesos de pérdida ajustados también (−1,9 mAP50); mixup fue lo que mejor funcionó (+3,3 mAP50) — [arXiv 2403.07113](https://arxiv.org/html/2403.07113v1).

### Inferences

- **No empezar por focal loss.** Focal loss está diseñada para la enorme proporción de negativos fáciles de un detector denso (RPN/anclas), no para el ROI head de dos etapas, que ya muestrea 512 proposals por imagen. En este caso, el desbalance 5,5:1 es moderado; una CE con peso 2–3 para maduro es más simple y más fácil de depurar. [Inferencia; la evidencia de +2,9 AP es de RetinaNet, no de FRCNN]
- **El problema no es “hay pocos maduros”, es “los verdes pequeños son difíciles”.** El verde de dron tiene AP 0,490 y es la clase mayoritaria; añadir más verdes no ayuda. Lo que ayuda es P3, más resolución/zoom y datos de dron/Go2. El copy-paste de maduros puede subir el AP maduro, pero no arregla el verde pequeño.
- **Copy-paste de maduros: sí, como experimento.** Añadir 1–2 instancias maduras por imagen con p=0,3, sin reemplazar originales, es la forma más directa de subir el prior de maduros sin tocar el sampler. Si el AP maduro ya es 0,856 en móvil, la ganancia estará sobre todo en dron y en escenas densas.
- **Class-balanced sampling: no.** La evidencia local y la ablación de COCO-ZIPF coinciden en que puede empeorar; además, cambiar el prior de imágenes cambia la calibración y el umbral de despliegue.
- **Ajuste de umbral por clase: sí, para desplegar.** El AP integra todas las confianzas y no cambia al mover el umbral; pero el robot necesita un punto de operación. Elegir en val el umbral de verde y de maduro que maximice F2 (priorizando recall, porque un fruto no detectado es peor que un falso positivo) y reportar precisión/recall/F1 a ese umbral. No usar test para elegirlo.
- **Si se prueba una pérdida long-tail, empezar por class-weighted CE, no por equalization/seesaw.** Equalization loss está pensada para 1.000+ clases y un long-tail extremo; con 2 clases y 5,5:1 es overkill y añade hiperparámetros. [Inferencia]

### Gaps

- No hay una ablación de focal loss/class weighting **en Faster R-CNN con este dataset**; la evidencia es de RetinaNet/LVIS.
- No se sabe cuánto del AP bajo del verde de dron se debe al tamaño (21 px) y cuánto al color/oclusión; faltan métricas por tamaño y una matriz de confusión por fuente.
- El número de cajas maduras de dron en test (22) es demasiado pequeño para conclusiones estables; haría falta agrupar varios test o usar bootstrap.

---

## 6. Optimización para el dock: INT8, poda, destilación, modelos pequeños, TensorRT

### Takeaway

**El mayor gana de latencia no es INT8: es usar la GPU con TensorRT FP16.** En Orin, TensorRT FP16 multiplica por 2–5 la velocidad frente a PyTorch/ONNX CPU, con pérdida de precisión casi nula. INT8 añade solo 12–21 % sobre FP16 y puede costar 1–3 puntos de mAP; en el caso de Faster R-CNN, además, la cuantización de torchvision es problemática (ROIAlign/NMS) y el INT8 de ONNX Runtime no es plug-and-play. Poda y destilación son posteriores; el modelo actual ya es pequeño y el cuello es la resolución de features, no el número de parámetros.

### Cited Findings

**Situación actual del dock**

- ONNX Runtime 1.18.1 en CPU (Jetson Orin, JetPack 5.1.1): **0,46 s de mediana por cuadro 1280×720**, **0,81 s** con una imagen de 31 tomates, carga 0,7 s. No se probó la GPU — `ml/README.md` (2026-11-19).
- En Jetson AGX Orin, YOLOv8 a 640: **470 ms PyTorch CPU, 184 ms ONNX Runtime CPU, 20,84 ms PyTorch GPU, 10,57 ms TensorRT** — [arXiv 2607.11356](https://arxiv.org/html/2607.11356v1) (2026-07-13).
- En 55 modelos sobre Orin Nano Super, ONNX Runtime FP32 solo da una **mediana de 1,02×** sobre PyTorch FP32; muchos modelos van más lentos. D-FINE-N ONNX FP32: **17,5 FPS (57 ms)** a 640 — [Vision Analysis](https://www.visionanalysis.org/articles/onnx-fp32-vs-pytorch-fp32-jetson-orin) (2026-07-03).

**TensorRT FP16/INT8**

- Orin Nano Super, YOLOv8n 640: PyTorch FP32 **20,88 ms**, TensorRT FP32 **8,36 ms**, FP16 **4,43 ms**, INT8 **3,49 ms** — [Hokwang Choi](https://hokwangchoi.com/blog/vision-benchmarks/) (abril 2026).
- Ultralytics YOLO26n en Orin Nano Super: FP16 **mAP 0,4800 a 4,57 ms**; INT8 **mAP 0,4490 a 3,80 ms** (−3,1 puntos por 17 % menos latencia). En AGX Orin: FP16 **0,4789 a 2,62 ms**; INT8 **0,4640 a 2,30 ms** — [Ultralytics Jetson guide](https://docs.ultralytics.com/guides/nvidia-jetson).
- Faster R-CNN R50-FPN INT8 (ONNX Model Zoo, Intel Neural Compressor): **mAP 0,3437 → 0,3399** (−1,1 % relativo) y **1,43×** de mejora en un Xeon — [ONNX Model Zoo Faster R-CNN](https://github.com/onnx/models/tree/main/vision/object_detection_segmentation/faster-rcnn).

**Problemas específicos de FRCNN en ONNX/TensorRT**

- La cuantización de modelos `torchvision.detection` con ONNX Runtime falla en el preprocesado (symbolic shape inference) y en nodos `ReduceMax`; el issue quedó cerrado sin solución — [onnxruntime issue #19544](https://github.com/microsoft/onnxruntime/issues/19544) (2024-02-16).
- En TensorRT EP, `RoiAlign`, `NonMaxSuppression` y `NonZero` se filtran a CUDA/CPU, generando muchas particiones y memcpy; para Faster R-CNN, TRT EP era **~30 % más lento que CUDA EP en FP32**, y solo FP16 casi igualaba — [onnxruntime issue #17434](https://github.com/microsoft/onnxruntime/issues/17434) (2023-09-06).
- NVIDIA indica que Faster R-CNN **no funciona out-of-the-box** en TensorRT: requiere plugins del OSS (`proposalPlugin`, `cropAndResizePlugin`, y ROIAlign) y preprocesado del grafo — [TAO FasterRCNN deployment](https://docs.nvidia.com/tao/tao-toolkit/latest/text/ds_tao/frcnn_ds.html) y [foro NVIDIA](https://forums.developer.nvidia.com/t/conversion-of-fasterrcnn-onnx-model-to-tensorrt-fails/313065) (2024-11-12).
- D-FINE sí tiene exportación oficial ONNX y TensorRT, con `trtexec --fp16`; el batch dinámico dio problemas, pero el estático funciona — [D-FINE repo](https://github.com/Peterande/D-FINE), [issue #18](https://github.com/Peterande/D-FINE/issues/18).

**Poda y destilación**

- No encontré un benchmark reproducible de poda estructurada en este detector concreto. La poda de canales puede reducir FLOPs, pero la ganancia real en CPU depende de que el runtime acelere las capas podadas y de que el cuello no sean las ROI/NMS; no hay número verificado para este caso. [Gap]
- La destilación de un detector grande a uno pequeño puede recuperar varios puntos de AP, pero requiere un teacher entrenado, un schedule de destilación y más cómputo; no es un quick win. [Inferencia; no se encontró un número reproducible para FRCNN MobileNetV3 en tomate]

### Inferences

- **TensorRT FP16 es la palanca grande.** Si la Jetson puede ejecutar en GPU, pasar de ONNX CPU (0,46 s) a TensorRT FP16 debería reducir a decenas de milisegundos para un modelo tipo YOLO/D-FINE; para el FRCNN actual el camino es difícil por ROIAlign/NMS. La decisión práctica: si se migra a D-FINE/YOLO, TensorRT FP16 es casi obligatorio; si se queda en FRCNN, la GPU no dará el mismo retorno sin trabajo de plugins.
- **D-FINE/RT-DETR simplifican el despliegue por ser NMS-free.** Su export ONNX incluye el postproceso (labels/boxes/scores) y no necesitan plugin de NMS, a diferencia de FRCNN; eso reduce las particiones de TensorRT y el riesgo de cuellos en CPU. [Inferencia a partir de la documentación de exportación de D-FINE y RT-DETR]
- **INT8 no es el primer movimiento.** La ganancia sobre FP16 es pequeña (12–21 % en los benchmarks de YOLO) y el coste en mAP es real (1–3 puntos en modelos nano; 1,1 % relativo en FRCNN R50). En un dataset pequeño, 1–3 puntos de mAP pueden ser más valiosos que 0,7 ms. Si se necesita INT8, hacer QAT o calibrar con 300–500 imágenes del dominio y validar el umbral de confianza, porque INT8 desplaza las puntuaciones — [Ultralytics TensorRT guide](https://docs.ultralytics.com/integrations/tensorrt/).
- **La cuantización del FRCNN actual no es plug-and-play.** El issue de ONNX Runtime y los problemas de ROIAlign/NMS indican que habría que invertir días/semanas en hacer funcionar INT8, y la ganancia esperada en CPU es 1,4×. No lo priorizaría frente a P3/augmentación.
- **Poda: no antes de cambiar arquitectura.** El modelo tiene ~19 M parámetros y 4,5 GFLOPs; no es un modelo “gordo”. El coste a 1280 está dominado por las activaciones espaciales y las ROI, no por los pesos. Una poda del 30 % probablemente no dé un 30 % de latencia y sí riesgo de AP. [Inferencia]
- **Destilación: solo si hay que mantener un modelo muy pequeño.** Un teacher FRCNN ResNet50-FPN o D-FINE-L podría enseñar a un student MobileNetV3-P3; pero el student ya existe y el teacher cuesta entrenarlo. Es un proyecto de semanas, no de días.
- **Modelos más pequeños no son automáticamente mejores.** D-FINE-N es más rápido, pero su AP small es menor (22,9 frente a 29,1 de D-FINE-S). Si el objetivo es precisión en frutos de 20 px, bajar de tamaño puede empeorar. El orden correcto es: P3 → D-FINE-N/S → poda/destilación.
- **Frame skipping + tracker.** Si el detector tarda 0,46 s, no hace falta ejecutarlo en cada frame de 30 FPS: el tracker puede mantener las cajas entre detecciones. El repositorio ya tiene `src/seguimiento/rastreador.py`; usar el detector cada 0,5–1 s y el tracker en medio es una mejora de sistema barata. [Inferencia; fuera del alcance del detector, pero relevante para el robot]
- **Medir end-to-end.** 0,46 s probablemente incluye pre/post; al optimizar, separar captura, preprocesado, inferencia, postproceso (NMS) y dibujo. Un modelo más rápido puede no mejorar el FPS si el cuello es la decodificación H264 o el postproceso. [Inferencia]

### Gaps

- No se midió TensorRT en el dock; no se sabe si la GPU está disponible/compilada en JetPack 5.1.1 ni si el modelo actual se puede convertir sin plugins.
- No hay un número de INT8 para este FRCNN exacto en Orin; el 1,43× es de un Xeon con otra implementación.
- No se sabe cuánto de los 0,46 s es inferencia pura vs pre/post; sin ese desglose, la optimización es a ciegas.
- No hay evidencia de poda/destilación en este dominio; las estimaciones son cualitativas.

---

## 7. Protocolo de evaluación: mAP@.5 vs mAP@[.5:.95], por fuente/tamaño, CV por sesión y test honesto

### Takeaway

El protocolo actual reporta mAP@.5, mAP@[.5:.95] global y AP@.5 por clase, pero **no reporta AP por tamaño**, y el split oficial no es independiente por sesión: train, val y test comparten las mismas sesiones de captura. Eso hace que el 0,731 de test sea optimista para un invernadero/robot nuevo. El protocolo mínimo honesto es: **mAP@[.5:.95] como métrica principal, AP small/medium/large, por clase y por fuente, intervalos de confianza por bootstrap agrupado por sesión, y validación cruzada dejando una sesión fuera**. El test actual debería congelarse y usarse una sola vez por arquitectura.

### Cited Findings

**Qué mide COCO**

- COCO define AP como la media de 10 umbrales IoU de 0,50 a 0,95, y reporta AP small (<32² px), medium (32²–96²) y large (>96²) — [COCO paper, arXiv 1405.0312](https://arxiv.org/abs/1405.0312). mAP@.5 es solo uno de los 10 umbrales; puede saturar y ocultar errores de localización.
- Un survey de métricas de detección muestra que mAP@.5 no es suficiente para comparar detectores y que hace falta analizar varios umbrales de IoU — [Padilla et al., 2020](https://doi.org/10.1109/IWSSIP48289.2020.9145130).

**Qué muestra el caso local**

- El modelo actual tiene **mAP@.5 0,724 en val y 0,731 en test**; el README solo reporta mAP@.5 y mAP@[.5:.95] global, no AP por tamaño — `ml/README.md`.
- En el paper de tomate con SAHI, el detector tenía **AP@.5 0,811 pero AP@.75 0,396**; el mAP@.5 ocultaba una localización mediocre, que importa para centrar el fruto o planificar la pinza — [Measurement 2022](https://publikace.k.utb.cz/bitstream/handle/10563/1011191/Postprint_1011191.pdf).
- El split oficial es por **bloques de 300 fotogramas**, no por sesión: las sesiones `20260416_123109`, `20260416_123330`, `20260416_123459`, `dji_124858` y `dji_125744` aparecen en train y en val; test comparte `20260416_123459` (60 imágenes) y `dji_125744` (35 imágenes) con train — `ml/README.md` y conteo local de nombres de archivo.
- dHash de 64 bits: la distancia mínima mediana de un frame de test a un frame de train es **18 bits**, frente a **32 bits** para pares aleatorios train-train; **9/95 frames de test** tienen distancia ≤10 a un frame de train de la misma sesión de dron. No prueba duplicados exactos, pero sí que el test está visualmente mucho más cerca del train de lo que estaría una sesión nueva.
- El README ya documenta que la exportación YOLO del mismo dataset repite archivos: **158 nombres coinciden entre train y val, 134 entre train y test, y 40 comparados eran idénticos píxel a píxel**; por eso se usa COCO. Es un buen control de fuga, pero no resuelve la correlación por sesión.

**Fuga de datos en agricultura**

- Un análisis de 2026 aplica 12 criterios de fuga a 33 artículos de PlantDoc: **7 “Strong”, 7 “Minor Gaps”, 15 “Material Gaps”, 4 “Serious”**; el factor que más discrimina es si la augmentación se restringió al split de train. El paper describe autocorrelación temporal/espacial, efectos de lote, frames de video secuenciales y near-duplicates como causas típicas — [Jelali 2026, preprint Research Square](https://doi.org/10.21203/rs.3.rs-11368884/v1) (2026-10-15).
- En tomate, un estudio de interoperabilidad entre invernaderos reporta **AP@.5 0,973 en el mismo invernadero, 0,962 en otro invernadero con condiciones controladas, y ~0,80 cuando la diversidad del train es baja o se infiere sobre apariencia no vista** — [AgriEngineering 2024](https://www.mdpi.com/2624-7402/6/2/106) (2024-04-30). El dominio importa tanto como el modelo.

**Intervalos de confianza**

- El bootstrap por imágenes es el método estándar para comparar detectores en VOC; se resamplean imágenes con reemplazo y se calcula la diferencia de AP en cada réplica — [Everingham et al., 2013](https://lirias.kuleuven.be/handle/123456789/464046).
- Cuando las imágenes vienen de sesiones/pacientes/días, resamplear imágenes individuales subestima la incertidumbre; hay que **resamplear el cluster completo** (sesión, recorrido) — [TEA, bootstrap CIs](https://alan-turing-institute.github.io/tea-techniques/techniques/bootstrap-confidence-intervals-for-evaluation-metrics/). Con 95 imágenes de test, un IC del 95 % para mAP puede ser del orden de ±0,02–0,05; para las 204 cajas maduras, ±0,04–0,08. [Inferencia; el ancho exacto depende de la correlación]

### Inferences

**Protocolo mínimo recomendado**

1. **Métrica principal: mAP@[.5:.95].** Reportar también mAP@.5 y AP@.75. Para el robot, AP@.75 es más informativo que AP@.5 porque la caja se usa para centrar/planificar.
2. **AP por tamaño:** small/medium/large de COCO, por clase y por fuente. Añadir esto a `ml/evaluar.py` es ~30 líneas con `COCOeval` (`ev.eval["precision"]` con `areaRng`).
3. **Por clase y por fuente:** ya existe `por_fuente`; añadir por clase × fuente × tamaño. Con 95 imágenes, algunas celdas tendrán 10–30 cajas; marcarlas como “baja muestra”.
4. **IC por bootstrap agrupado por sesión:** 1.000 réplicas, resampleando sesiones completas (no imágenes sueltas) o, si no hay suficientes sesiones, imágenes con un modelo jerárquico. Reportar IC del 95 % y, para comparar dos modelos, bootstrap pareado sobre las mismas imágenes/sesiones.
5. **Validación cruzada dejando una sesión fuera (LOSO):** 5 sesiones → 5 folds; entrenar en 4, evaluar en 1. Es la única forma de estimar generalización a una sesión nueva con los datos actuales. Los folds no serán iguales (hay sesiones de solo 10 imágenes), así que reportar media ± desviación y el resultado por fold, no un solo número.
6. **Congelar el test actual.** Ya se usó para comparar 960 vs 1280; cada evaluación adicional lo desgasta. A partir de ahora, todas las decisiones en val; el test se evalúa una vez por arquitectura candidata, al final.
7. **Umbral de operación:** elegir en val el umbral por clase que maximice F2 (recall ponderado), reportar precisión/recall/F1 a ese umbral. No elegir el umbral en test.
8. **Auditoría de etiquetas:** revisar 50–100 cajas small y la frontera verde/maduro; el 28,7 % de maduras small y la definición por color son fuentes de ruido. Un error sistemático en la frontera puede valer más que un cambio de modelo.

**Por qué el 0,731 no es el número que hay que optimizar**

- El test comparte sesiones con train y está dominado por móvil (60/95); el dron (35/95) tiene AP 0,639 y es el dominio más parecido a un robot que se mueve. Un modelo que suba 2 puntos en móvil pero baje 5 en dron empeoraría para el Go2. La métrica de decisión debería ser, como mínimo, **media ponderada por fuente** o directamente **AP dron + AP small**.
- El test mezcla 50,6 % de cajas small con 43,8 % medium y 5,6 % large; un modelo que ignore los frutos small puede mantener un AP global alto porque los medium/large son más fáciles. AP small es la métrica que correlaciona con el caso de uso.
- El modelo se selecciona por mAP@.5; cambiar a mAP@[.5:.95] o a una combinación `0,5·AP + 0,3·AP_S + 0,2·AP_dron` alinearía la selección con el robot. [Inferencia; la ponderación es una decisión de producto]

### Gaps

- No hay AP por tamaño del modelo actual; sin ese número no se sabe cuánto del 0,731 es fruto pequeño.
- No hay resultados de LOSO; no se puede estimar la generalización a una sesión nueva con los datos actuales.
- El bootstrap agrupado por sesión con 5 sesiones tiene pocos clusters; los IC serán anchos y aproximados. Haría falta más sesiones para intervalos estables.
- No se auditó la calidad de las etiquetas; no se sabe cuántas cajas small están mal localizadas o cuántas fronteras verde/maduro son ambiguas.

---

## 8. Plan recomendado en 3 horizontes

### Takeaway

Con ~2 h 13 min por entrenamiento de 80 épocas en la RTX 5070, se pueden hacer 4–6 experimentos en un día. El plan debe empezar por **medir bien** (AP por tamaño/fuente, IC, test congelado), seguir por **P3 + augmentación + EMA** (barato, ataca el cuello real), y dejar la migración a D-FINE/RT-DETR y la recolección de datos del Go2 para las semanas siguientes. No empezar por INT8, poda ni modelos más pequeños: no atacan el problema principal.

### Cited Findings

- El entrenamiento actual de 80 épocas tardó **2 h 13 min** en la RTX 5070 compartiendo GPU; el modelo de 1280 tiene **mAP@.5 0,731 en test** y **0,637** el de 960 — `ml/README.md`.
- El dataset tiene **477/105/95 imágenes**, **10.018/1.933/2.200 cajas** en train/val/test (conteo local; el README dice 10.042/1.936/2.202, diferencia por el filtro de cajas <4 px).
- El split oficial comparte sesiones entre train/val/test; el test tiene 35/95 imágenes de dron y solo 204 cajas maduras — `ml/README.md` y conteo local.
- D-FINE-N/S son Apache-2.0, con exportación ONNX/TensorRT oficial y AP small 22,9/29,1 en COCO — [D-FINE repo](https://github.com/Peterande/D-FINE), [paper](https://arxiv.org/abs/2410.13842).
- SAHI cuesta linealmente con el número de parches; 4 parches a 0,46 s ≈ 1,84 s — [SAHI paper](https://arxiv.org/abs/2202.06934) y medición local del dock.
- La resolución pesa más que el tiling cuando se puede entrenar a esa resolución — [arXiv 2611.12657](https://arxiv.org/abs/2611.12657).

### Inferences

#### Horizonte A — Quick wins (<1 día, 4–6 experimentos)

| # | Acción | Coste | Cómo medir | Impacto esperado |
|---|---|---|---|---|
| A1 | Instrumentar evaluación: AP small/medium/large, AP@.75, por clase × fuente, bootstrap agrupado por sesión, guardar top-3 checkpoints | 2–3 h | `ml/evaluar.py` extendido; comparar con el test actual | Sin mejora de modelo, pero permite decidir; evita optimizar el número equivocado |
| A2 | Cambiar selección de checkpoint de mAP@.5 a mAP@[.5:.95] (o `0,5·AP + 0,3·AP_S + 0,2·AP_dron`) | 1 h + 2,5 h train | Val, misma semilla; comparar AP, AP@.75 y AP_S | Puede mejorar AP@[.5:.95] y AP@.75; el AP@.5 puede bajar ligeramente (estimación) |
| A3 | P3 FPN: `returned_layers=[2,3,4]`, anclas `(16,32,64,128)`, ratios `(0,75,1,0,1,33)` | 1–2 h código + 2,5 h train | Val AP_S y AP; latencia ONNX en el dock | La mayor ganancia esperada en AP_S; +38 % latencia local (medida), medir dock |
| A4 | Augmentación v2 con Albumentations (flip, rot ±10°, escala 0,75–1,0, brillo/contraste, hue ±5, blur/JPEG, perspectiva) | 2 h código + 2,5 h train | A/B contra A3, misma semilla | +1–3 mAP@.5 (rango basado en YOLOv4/mosaic; estimación) |
| A5 | EMA + gradient clipping 10 + sin weight decay en BN/bias | 1 h código + 2,5 h train | A/B contra A4; evaluar raw vs EMA | +0,3–1,0 mAP (estimación) |
| A6 | Copy-paste de maduros p=0,3 (añadir, no reemplazar), con bordes difuminados | 3 h código + 2,5 h train | AP maduro por fuente; AP global | +0–2 AP maduro; puede no mover el global (estimación) |
| A7 | Ajuste de umbral por clase en val para F2; reportar P/R/F1 al umbral de operación | 1 h | Val, curvas PR por clase | +1–5 puntos F1 al mismo recall; AP no cambia |

**Nota:** A3, A4, A5 y A6 se pueden encadenar; si A3 ya da una ganancia grande, no hace falta probar todo a la vez. Usar 2 semillas (42 y 123) para las decisiones importantes; con 95 imágenes de test, un +0,01 puede ser ruido.

#### Horizonte B — 1–2 semanas

1. **Benchmark D-FINE-N/S y RT-DETRv2-S (Apache-2.0) con los mismos splits.**
   - Entrenar a 640 y 1280; fine-tuning desde COCO (mejor que Objects365 si hay dudas legales: los checkpoints Objects365 pueden estar sujetos a los términos de ese dataset); 2 semillas.
   - Exportar ONNX estático a 1280×720; medir en el dock con ONNX Runtime y, si se puede, TensorRT FP16. La exportación se hace en la PC (Python 3.11); el dock solo ejecuta ONNX con ORT 1.18.1/Python 3.8, así que validar el grafo con esa versión antes de dar por buena la migración. Para RT-DETR, usar el repo original (Apache-2.0), no la implementación de Ultralytics (AGPL).
   - Criterio: si D-FINE-S iguala o supera el AP actual con latencia ≤0,6 s, migrar; si no, quedarse en FRCNN-P3.
   - Riesgo: DETR con 677 imágenes; usar augmentación fuerte, congelar backbone al principio y validar con LOSO.
2. **SAHI/zoom adaptativo:** evaluar 2×2 parches completo vs zoom solo en regiones candidatas (full frame + 2–4 crops). Medir AP small y latencia end-to-end. Criterio: si el AP small sube ≥5 puntos y la latencia es ≤1 s, usarlo cuando el robot se detiene; si no, descartar.
3. **Validación cruzada LOSO por sesión:** 5 folds; reportar media ± desviación. Es la métrica que decide si el modelo sirve para una sesión nueva. Comparar el split oficial vs LOSO para cuantificar el optimismo.
4. **A/B de optimizer y backbone:** SGD vs AdamW; 3 vs 6 etapas descongeladas; LR del backbone 1/10. 4 runs de ~2 h. Criterio: mAP@[.5:.95] y AP_S en val, no test.
5. **Datos del Go2:** grabar 30–60 min de video en el invernadero real, extraer 200–500 frames diversos (altura, ángulo, luz), etiquetar con ayuda del modelo actual (pseudo-label + corrección humana). Es la mayor palanca de dominio; la literatura de interoperabilidad muestra caídas a ~0,80 al cambiar de condiciones.
6. **Auditoría de etiquetas:** 100 cajas small y 100 de frontera verde/maduro; corregir y reentrenar. Barato y a veces sorprendentemente rentable.

#### Horizonte C — 1–2 meses

1. **Dataset propio del Go2 (1.000–3.000 frames) con splits por sesión/recorrido.** Incluir negativos duros (hojas, flores, frutos ocluidos) y las condiciones de luz del invernadero. Con 5+ sesiones, LOSO se vuelve estable. Presupuesto: 3–4 semanas de captura/etiquetado.
2. **Migración a D-FINE/RT-DETR + TensorRT FP16 en la GPU del dock.** Pipeline de exportación, calibración, validación y comparación con ONNX CPU. Si el robot necesita >2 FPS, esta es la vía; el FRCNN en CPU no escalará.
3. **Destilación o poda solo si hay que mantener el modelo pequeño.** Teacher D-FINE-L/FRCNN-R50, student MobileNetV3-P3; medir AP small y latencia. No antes de tener el dataset propio.
4. **INT8/QAT solo si TensorRT FP16 no llega.** Calibrar con 300–500 imágenes del dominio, validar mAP y umbral; aceptar 1–3 puntos de caída si la latencia lo exige.
5. **Monitorización en el robot:** registrar latencia, confianza media, número de detecciones y frames sin detección; detectar deriva de dominio (nuevo invernadero, nueva luz) y reentrenar con los frames fallidos.

**Orden de impacto esperado (cualitativo)**

1. Datos del dominio Go2 (mayor, pero caro).
2. P3 FPN + anclas pequeñas (barato, ataca el cuello arquitectónico).
3. Resolución/zoom/tiling (medio; depende del presupuesto de latencia).
4. Augmentación + EMA (barato, +1–3 mAP).
5. Migración D-FINE/RT-DETR + TensorRT (caro, pero cambia el techo de latencia/precisión).
6. Optimizadores/freeze (ajuste fino, ±1–2 mAP).
7. INT8/poda/destilación (solo si el presupuesto de latencia lo exige).

### Gaps

- No hay una estimación cuantitativa del impacto de P3 en este dataset; el +38 % de latencia es local y el AP es una hipótesis fundamentada, no una medida.
- No se sabe si D-FINE-S con 677 imágenes superará a FRCNN-P3; los DETR suelen necesitar más datos y el riesgo de sobreajuste no está cuantificado.
- No hay presupuesto de latencia del recorrido del Go2 (FPS necesarios, tiempo de parada); sin ese dato, la decisión SAHI/TensorRT es especulativa.
- No se ha verificado la resolución máxima de la cámara del Go2 ni si la GPU de la Jetson está disponible en JetPack 5.1.1.

---

## Fuentes

Todas consultadas el 2026-11-20, salvo que se indique otra fecha.

**Arquitectura y comparativas**

1. torchvision, *Models and pre-trained weights* — https://docs.pytorch.org/vision/stable/models
2. pytorch/vision, PR #3265 “Add High-res FasterRCNN MobileNetV3 and tune Low-res for speed” (2021-01-19) — https://github.com/pytorch/vision/pull/3265
3. torchvision, `backbone_utils.py` — https://github.com/pytorch/vision/blob/main/torchvision/models/detection/backbone_utils.py
4. torchvision, `faster_rcnn.py` — https://github.com/pytorch/vision/blob/main/torchvision/models/detection/faster_rcnn.py
- torchvision, `poolers.py` — https://github.com/pytorch/vision/blob/main/torchvision/ops/poolers.py
- Lin et al., *Feature Pyramid Networks for Object Detection*, arXiv 1612.03144 — https://arxiv.org/abs/1612.03144
5. D-FINE, *Redefine Regression Task in DETRs as Fine-grained Distribution Refinement*, arXiv 2410.13842 (2024-10-17) — https://arxiv.org/abs/2410.13842
6. D-FINE, repositorio y model zoo — https://github.com/Peterande/D-FINE
7. DEIM, *DETR with Improved Matching for Fast Convergence*, CVPR 2025 — https://openaccess.thecvf.com/content/CVPR2025/html/Huang_DEIM_DETR_with_Improved_Matching_for_Fast_Convergence_CVPR_2025_paper.html
8. DEIM, supplementary Table 11 — https://openaccess.thecvf.com/content/CVPR2025/supplemental/Huang_DEIM_DETR_with_CVPR_2025_supplemental.pdf
9. YOLOX, repositorio — https://github.com/Megvii-BaseDetection/YOLOX
10. YOLOX, *Exceeding YOLO Series in 2021*, arXiv 2107.08430 — https://arxiv.org/abs/2107.08430
11. RT-DETR, repositorio oficial (Apache-2.0) — https://github.com/lyuwenyu/RT-DETR
12. RT-DETR, *DETRs Beat YOLOs on Real-time Object Detection*, arXiv 2304.08069 — https://arxiv.org/abs/2304.08069
13. YOLOv12, *Attention-Centric Real-Time Object Detectors*, arXiv 2502.12524 — https://arxiv.org/abs/2502.12524
14. Ultralytics, *YOLO12 docs* — https://docs.ultralytics.com/models/yolo12
15. Ultralytics, *YOLO11 docs* — https://docs.ultralytics.com/models/yolo11
16. Ultralytics, *License* — https://www.ultralytics.com/license
17. Ultralytics, *Is YOLO Free for Commercial Use?* (2026-11-17) — https://www.ultralytics.com/blog/is-yolo-free-for-commercial-use
18. EfficientDet, repositorio — https://github.com/google/automl/tree/master/efficientdet
19. EfficientDet, *Scalable and Efficient Object Detection*, arXiv 1911.09070 — https://arxiv.org/abs/1911.09070

**Objetos pequeños, SAHI y tiling**

20. SAHI, *Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection*, arXiv 2202.06934 (2022-10-24) — https://arxiv.org/abs/2202.06934
21. Becker et al., *When Does Sliced Inference Pay Off? Resolution, Tiling and Dense Fusion for Small Object Detection*, arXiv 2611.12657 (v4, 2026-11-16) — https://arxiv.org/abs/2611.12657
22. Turečková et al., *Slicing aided large scale tomato fruit detection and counting in 360-degree video data from a greenhouse*, Measurement 2022 — https://doi.org/10.1016/j.measurement.2022.111977 ; PDF — https://publikace.k.utb.cz/bitstream/handle/10563/1011191/Postprint_1011191.pdf
23. *Towards Large-Scale Small Object Detection: Survey and Benchmarks*, arXiv 2207.14096 — https://arxiv.org/html/2207.14096v4
24. Kisantal et al., *Augmentation for small object detection*, arXiv 1902.07296 — https://arxiv.org/html/1902.07296v1
25. Ghiasi et al., *Simple Copy-Paste is a Strong Data Augmentation Method for Instance Segmentation*, CVPR 2021 — https://arxiv.org/abs/2012.07177

**Augmentación**

26. Bochkovskiy et al., *YOLOv4: Optimal Speed and Accuracy of Object Detection*, arXiv 2004.10934 — https://arxiv.org/html/2004.10934
27. *Class Imbalance in Object Detection: An Experimental Diagnosis and Study of Mitigation Strategies*, arXiv 2403.07113 — https://arxiv.org/html/2403.07113v1
28. Chieza et al., *Improving fish detection using Copy-Paste Augmentation*, ICABCD 2025 — https://dl.acm.org/doi/full/10.1145/3759023.3759122
29. Zhang et al., *Background Instance-Based Copy-Paste Data Augmentation for Object Detection*, MDPI Electronics 2023 — https://www.mdpi.com/2079-9292/12/18/3781
30. *Adaptive multi-level data augmentation based on Mosaic, Copy-Paste and MixUp*, 2026 — https://doi.org/10.23939/csn2026.02.046 (preprint)
31. Albumentations, *Bounding boxes augmentation* — https://albumentations.ai/docs/getting_started/bounding_boxes_augmentation/

**Regularización y optimización**

32. *Exponential Moving Average of Weights in Deep Learning: Dynamics and Benefits*, arXiv 2411.18704 — https://arxiv.org/abs/2411.18704
33. Tang et al., *Humble Teachers Teach Better Students for Semi-Supervised Object Detection*, arXiv 2106.10456 — https://doi.org/10.48550/arxiv.2106.10456
34. Müller et al., *When Does Label Smoothing Help?*, arXiv 1906.02629 — https://arxiv.org/abs/1906.02629
35. Loshchilov & Hutter, *Decoupled Weight Decay Regularization*, arXiv 1711.05101 — https://arxiv.org/abs/1711.05101
36. Syamsul & Wibowo, *Optimizers Comparative Analysis on YOLOv8 and YOLOv11 for Small Object Detection*, ICICyTA 2024 — https://doi.org/10.1109/icicyta64807.2024.10912942
37. Kovbasa & Holosha, *Research on the impact of optimization algorithms on the accuracy of YOLOv11*, Applied Aspects of IT 2025 — https://dspace.op.edu.ua/jspui/bitstream/123456789/15676/1/2_Kovbasa_Holosha.pdf
38. *Object detection improvement with freezing layers of YOLOv11 and YOLO26*, Visnyk KPI 2026 — https://visnykpb.kpi.ua/article/download/361591/347184

**Desbalance de clases**

39. Lin et al., *Focal Loss for Dense Object Detection*, arXiv 1708.02002 — https://arxiv.org/html/1708.02002
40. Tan et al., *Equalization Loss for Long-Tailed Object Recognition*, CVPR 2020 — https://openaccess.thecvf.com/content_CVPR_2020/papers/Tan_Equalization_Loss_for_Long-Tailed_Object_Recognition_CVPR_2020_paper.pdf

**Despliegue en Jetson / ONNX / TensorRT**

41. *Benchmarking Edge Inference Strategies for Deep Learning*, arXiv 2607.11356 (2026-07-13) — https://arxiv.org/html/2607.11356v1
42. Vision Analysis, *ONNX FP32 vs PyTorch FP32 on Jetson Orin: 55 models* (2026-07-03) — https://www.visionanalysis.org/articles/onnx-fp32-vs-pytorch-fp32-jetson-orin
43. Hokwang Choi, *YOLOv8 on Jetson Orin Nano: From PyTorch to TensorRT INT8* (abril 2026) — https://hokwangchoi.com/blog/vision-benchmarks/
44. Ultralytics, *NVIDIA Jetson guide* — https://docs.ultralytics.com/guides/nvidia-jetson
45. Ultralytics, *TensorRT integration* — https://docs.ultralytics.com/integrations/tensorrt/
46. ONNX Model Zoo, *Faster R-CNN R-50-FPN INT8* — https://github.com/onnx/models/tree/main/vision/object_detection_segmentation/faster-rcnn
47. onnxruntime issue #19544, *Unable to quantize torchvision.detection models* (2024-02-16) — https://github.com/microsoft/onnxruntime/issues/19544
48. onnxruntime issue #17434, *Faster-rcnn [Performance]* (2023-09-06) — https://github.com/microsoft/onnxruntime/issues/17434
49. NVIDIA TAO, *Deploying FasterRCNN to DeepStream* — https://docs.nvidia.com/tao/tao-toolkit/latest/text/ds_tao/frcnn_ds.html
50. NVIDIA Developer Forums, *Conversion of FasterRCNN ONNX model to TensorRT fails* (2024-11-12) — https://forums.developer.nvidia.com/t/conversion-of-fasterrcnn-onnx-model-to-tensorrt-fails/313065
51. ONNX Runtime, *Quantize ONNX models* — https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html

**Evaluación, fuga de datos y dominio**

52. Lin et al., *Microsoft COCO: Common Objects in Context*, arXiv 1405.0312 — https://arxiv.org/abs/1405.0312
53. Padilla et al., *A Survey on Performance Metrics for Object-Detection Algorithms*, 2020 — https://doi.org/10.1109/IWSSIP48289.2020.9145130
54. Everingham et al., *Assessing the significance of performance differences on the PASCAL VOC challenges via bootstrapping*, 2013 — https://lirias.kuleuven.be/handle/123456789/464046
55. TEA, *Bootstrap Confidence Intervals for Evaluation Metrics* — https://alan-turing-institute.github.io/tea-techniques/techniques/bootstrap-confidence-intervals-for-evaluation-metrics/
56. Jelali, *Data Leakage in Agricultural Object Detection Studies: A Critical Analysis, Recipes, and Recommendations*, Research Square preprint (2026-10-15) — https://doi.org/10.21203/rs.3.rs-11368884/v1
57. Naito et al., *Interoperability Analysis of Tomato Fruit Detection Models for Images Taken at Different Facilities, Cultivation Methods, and Times of the Day*, AgriEngineering 2024 — https://www.mdpi.com/2624-7402/6/2/106

**Documentación interna del proyecto**

58. `ml/README.md` — estado, dataset, splits, resultados val/test, latencia del dock (medición 2026-11-19).
59. `ml/entrenar.py` — SGD, cosine, AMP, 80 épocas, selección por mAP@.5, sin EMA/early stopping.
60. `ml/comun.py` — modelo, tamaños 853/1280, augmentación actual (flip + brillo/contraste).
61. `ml/evaluar.py` — mAP/AP50, por clase, por fuente, matriz de confusión; sin AP por tamaño ni IC.
62. `ml/exportar.py` — export ONNX dinámico, comparación PyTorch/ONNX, latencia CPU.

# Sabueso: P3, datos propios y tracker húngaro

La mejora con mayor retorno para Sabueso no es cambiar de modelo, sino dar al FPN resolución P3: hoy solo entrega mapas de stride 32 y 64, y a 1280×720 un tomate de 20–30 px cae en una celda de 32 px. El baseline —Faster R-CNN con MobileNetV3-Large FPN, 677 imágenes y 14.303 instancias de AerialYield-T2M— logra **mAP@.5 0,724 en validación y 0,731 en test**, pero esconde un **0,639 en dron** frente a **0,815 en móvil** y un test que comparte sesiones con entrenamiento. La fuente más rentable de añadir es **AgRobTomato** (449 imágenes, 6.084 cajas reportadas por terceros, ZED de robot, CC BY 4.0); a medio plazo, la palanca decisiva son **1.000–3.000 frames del Go2**. `supervision` no debe entrar en el dock: exige Python ≥3.10, ya no incluye tracker y la rama para 3.8 arrastra OpenCV, SciPy y matplotlib. El tracker **ya existe y está integrado**: conviene evolucionarlo con húngaro, ciclo de vida, dos etapas y CMC, no reemplazarlo por ReID pesado.

## Respuestas directas

- **Fuente actual:** AerialYield-T2M (Zenodo 22071809, CC BY 4.0), **677 imágenes, 14.303 instancias, 3,2 GB**; 535 de teléfono y 142 de dron; splits **477/105/95** y **10.042/1.936/2.202 cajas** a 1280 px. Restringido desde el 2026-11-20.
- **Técnicas usadas:** SGD momentum 0,9, `weight_decay` 1e-4, `lr` 0,01, cosine, AMP, batch 8, 80 épocas, warmup 100, semilla 42; volteo horizontal y brillo/contraste leve.
- **Técnicas ausentes:** early stopping, EMA, dropout, label smoothing, gradient clipping, mosaic, copy-paste, mixup, TTA y selección por mAP@[.5:.95].
- **Diagnóstico:** **50,6 % de cajas small** en test (mediana 32,2 px; dron 21 px y 76,7 % small). El FPN no tiene P3/P4: entrega dos mapas de stride 32 (capas 13 y 16) y un `pool` de stride 64, así que la cabeza ROI muestrea 32/64 y nunca 8/16.
- **Datos:** AgRobTomato primero; BUTom21/ST21 para casos difíciles y tracking; Laboro (9.777) solo si el proyecto es no comercial. Ninguna fuente pública cubre la cámara del Go2.
- **`supervision`:** **no en el dock; parcial offline en la PC; mejor portar el algoritmo**. 0.32.0 (2026-11-18) exige Python ≥3.10 y eliminó ByteTrack en 0.31.0; 0.25.1 (dic-2024) es la última para 3.8.
- **Tracker:** ya está en `src/seguimiento/rastreador.py` y conectado a recorrido, MJPEG, API y React. Evolución: **húngaro → ciclo de vida → dos etapas → gate → CMC → Kalman**; sin ReID pesado.

## El estado actual: 677 imágenes, dos clases y un FPN sin P3

| Componente | Estado verificado |
|---|---|
| **Fuente** | AerialYield-T2M (Zenodo 22071809, CC BY 4.0): 677 imágenes, 14.303 instancias, 3,2 GB; 535 de teléfono y 142 de dron; un invernadero de Silal IO (EAU). Restringido desde el 2026-11-20; copia local de 3,66 GB. |
| **Registros** | Splits 477/105/95; a 1280 px, 10.042/1.936/2.202 cajas. Train: 8.475 verdes y 1.543 maduros. Test: 1.996 verdes y 204 maduros. |
| **Modelo** | Faster R-CNN + MobileNetV3-Large FPN, preentrenado en COCO, cabeza de 3 clases (fondo + 2), lado largo 1280 y corto mínimo 853, `box_score_thresh=0,05`. ONNX en CPU del dock: **0,46 s/cuadro**. |
| **Entrenamiento** | SGD momentum 0,9, `weight_decay` 1e-4, `lr` 0,01, cosine, AMP, batch 8, 4 workers, 80 épocas, warmup 100, semilla 42; checkpoint por mAP@.5. |
| **Métricas** | mAP@.5 **0,724 val / 0,731 test**; mAP@[.5:.95] 0,471/0,460; **móvil 0,815 vs dron 0,639**. |

En torchvision 0.29.2 ese backbone entrega al FPN **dos mapas de stride 32** (capas 13 y 16, la segunda sin cambio de resolución) y un `pool` de stride 64; no hay P3 (8) ni P4 (16). `MultiScaleRoIAlign` declara `featmap_names=['0','1','2','3']`, de modo que la cabeza ROI muestrea los dos mapas de stride 32 y el `pool` de 64: nunca ve 8/16 ([backbone_utils.py](https://github.com/pytorch/vision/blob/main/torchvision/models/detection/backbone_utils.py), [poolers.py](https://github.com/pytorch/vision/blob/main/torchvision/ops/poolers.py)). El ancla más pequeña es de 32 px sobre un mapa de stride 32: para un fruto de 20 px, ya es más grande que el objeto.

### Qué técnicas usa y cuáles faltan

| Técnica | Estado | Evidencia |
|---|---|---|
| Data augmentation | **Parcial** | Volteo horizontal p=0,5 y brillo/contraste (`alpha` 0,8–1,2; `beta` ±20) en `ml/comun.py`. Sin rotación, escala, hue, blur, JPEG, perspectiva, mosaic, copy-paste ni mixup. |
| L2 / weight decay | **Sí** | `SGD(..., weight_decay=1e-4)` en `ml/entrenar.py`, también sobre BN y bias; excluirlos suele ayudar. |
| Early stopping | **No** | 80 épocas fijas. La mejor fue la 19; se ahorrarían ~60, pero con cosine parar antes deja el LR alto. |
| EMA | **No** | Sin media móvil de pesos; es la mejora barata con mejor evidencia. |
| Dropout / label smoothing | **No** | Sin dropout en la cabeza; label smoothing tiene evidencia negativa en detección (YOLOv4: 38,0 → 33,0 AP, [paper](https://arxiv.org/html/2004.10934)). |
| Scheduler | **Sí** | `CosineAnnealingLR` con `T_max=épocas` y warmup de 100 iteraciones. |
| AMP / gradient clipping | **AMP sí; clipping no** | `torch.amp.GradScaler` en CUDA; falta `clip_grad_norm_`, que estabiliza AMP. |
| TTA | **No** | Una sola pasada; sin multi-escala ni flip test. |
| Selección y backbone | **mAP@.5; 3 de 6 etapas** | `if r["mAP50"] > mejor`; sin override de `trainable_backbone_layers`, se descongelan 3 de 6. |

El entrenamiento está **optimizado para el número equivocado**. La pérdida baja a 0,326 en la época 80 mientras el val se queda en ~0,71 desde la 40: converge sin sobreajustar, pero se elige por un IoU laxo. Antes de añadir técnicas hay que medir por tamaño, clase y sesión.

## El problema real: frutos de 21 px, dron a 0,639 y un test que se parece al train

En test, **50,6 % de las cajas son small** (<32² px), 43,8 % medium y 5,6 % large; mediana **32,2 px**, p10 **12,7 px** (medición local sobre `test.json`, 95 imágenes, 2.200 cajas). El dron aporta 35 imágenes y 1.188 cajas con mediana **21,0 px** y **76,7 % small**; el móvil, 60 imágenes y 1.012 cajas con mediana 59,1 px. El AP@.5 del verde de dron es **0,490** frente a 0,775 del verde móvil; el 0,788 del maduro de dron se calcula sobre **22 cajas**, así que es ruido.

Con stride 32, un fruto de 21 px ocupa menos de una celda. Añadir P3 con `returned_layers=[2,3,4]` y anclas `(16,32,64,128)`, ratios `(0,75,1,0,1,33)`, multiplica por cuatro la resolución lineal (16× en área). Medido en esta PC (PyTorch CPU, 720×1280, media de 3 pasadas): **841 ms el modelo actual frente a 1.162 ms con P3 (+38 %)**; P2 costó +132 % y no justifica su precio. Son medidas locales, no del dock, pero **P3 es el cambio con mejor coste/impacto** y conserva preentrenamiento, pipeline e interfaz ONNX. Hay que medir la latencia real en el Orin.

El test es optimista. El split es por **bloques de 300 fotogramas**, no por sesión: `20260416_123109`, `20260416_123330`, `20260416_123459`, `dji_124858` y `dji_125744` aparecen en train y val, y test comparte `20260416_123459` (60 imágenes) y `dji_125744` (35) con train. Un dHash de 64 bits da una distancia mínima mediana de **18 bits** de test a train, frente a **32 bits** entre pares aleatorios; **9/95 frames de test** están a ≤10 bits de uno de train de la misma sesión de dron. El test está mucho más cerca del train que una sesión nueva, y ya se usó para elegir 960 vs 1280. La métrica debe ser **AP small + AP dron**.

El desbalance es **8.475 verdes vs 1.543 maduros** en train (5,5:1), 1.996 vs 204 en test. No es el problema principal: los maduros son más grandes (28,7 % small) que los verdes (46,8 %), y el punto débil es el **verde pequeño de dron**. Añadir verdes no ayuda; focal loss o class-balanced sampling tampoco son el primer movimiento —en COCO-ZIPF el muestreo balanceado empeoró el mAP ([arXiv 2403.07113](https://arxiv.org/html/2403.07113v1))—. Ayuda P3, más resolución o zoom, datos de dron/Go2 y copy-paste que **añade** maduros. El umbral por clase se elige en val maximizando F2: un fruto no detectado pesa más que un falso positivo.

## Qué datos añadir: tres fuentes superan 5.000 cajas y solo una es de robot

| Dataset | Imágenes | Instancias | Dominio | Licencia | Acceso | Utilidad |
|---|---:|---:|---|---|---|---|
| **AerialYield-T2M** | 677 | 14.303 | Invernadero, UAE; 535 teléfono + 142 dron | **CC BY 4.0** | Zenodo, **restringido desde 2026-11-20** | Base actual; ponderar dron. |
| **AgRobTomato** | 449 | **6.084 ≈** | Robot AgRob v16 con ZED, 1280×720; Portugal | **CC BY 4.0** | ZIP de 137 MB | **Añadir primero**: único robot con volumen y licencia limpia; solo 30 “riped”. |
| **Laboro Tomato** | 804 | **9.777** | Dos teléfonos, primeros planos; 3024×4032 | **CC BY-NC-SA 4.0** | S3, 1,65 GB | Volumen y cercanía; **solo investigación**. |
| **tomatOD** | 277 | **2.418** | Invernadero; teléfono, primer plano | **CC BY-NC-SA 4.0** | S3 da **403** | Validación cruzada; no aporta volumen. |
| **BUTom21** | 293 | **s.d.** | RealSense RGB-D, 720×1280; robot; Bonn | **CC BY 4.0** | ZIP de varios GB | Test de estrés: oclusión, frutos diminutos, blur. |
| **BUTom-ST21** | 13.671 frames (217 secuencias) | s.d. por frame | RGB-D y poses; 22 secuencias eval con GT manual | **CC BY 4.0** | ~40 GB en 7 partes | **Mejor referencia para tracking**. |
| **Kaggle / Roboflow** | 895 / 272–3.200 ≈ | **4.930 ≈** / s.d. | Invernadero/campo; mixto | No declarada / varía | Login o API key | Solo para huecos; deduplicar. |

`s.d.` = sin dato publicado; `≈` = reportado por tercero.

Solo tres fuentes públicas documentan más de 5.000 cajas con licencia explícita: AerialYield, **Laboro** (9.777, NC-SA) y **AgRobTomato** (6.084 según Dataset Ninja, no la ficha oficial). AgRobTomato es la más rentable: única perspectiva de robot móvil, 1280×720 e invernadero comercial. Su desbalance es extremo: 5.594 “unriped”, 276 “breaking”, 184 “reddish” y **30 “riped”**; con el mapeo de Sabueso (Breaking→verde) serían ~5.870 verdes y ~214 maduros (3,5 %), y solo 30 plenamente maduros. Sirve para **dominio y verdes**, no para maduros.

La fuente que falta no está publicada: **cámara frontal del Go2 a 0,5–1 m, en movimiento, con luz artificial y un invernadero comercial**. El protocolo mínimo es 1.500–3.000 imágenes en ≥3 sesiones y ≥2 filas, distancias 0,4–1,0 m, varios ángulos y luces, movimiento y negativos duros (hojas, tallos, flores, frutos ocultos, personas). El test debe ser de **200–400 imágenes nunca usadas en entrenamiento**, estratificado por clase y sesión, y congelado antes de experimentar. Sin ese test, cualquier mejora es invisible o se confunde con una mejora en AerialYield.

Para etiquetar, SAM 2 baja el tiempo por máscara de **9,7 s a 1,6–2,1 s**, con **94 % de máscaras propagadas**, aunque su calidad zero-shot en imágenes agrícolas no vistas es inferior a SAM 1 (F2 0,74 vs 0,93): aporta velocidad, no precisión ([Frontiers in AI, 2026](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1748468/full)). Flujo: frames cada 0,5–1 s, pre-cajas con el detector y Grounding DINO, máscaras con SAM 2, revisión en CVAT y control del 10–20 %, mezclando una fracción anotada desde cero. Los sintéticos solo sirven para pre-entrenar o cubrir luz/oclusión extrema: la evidencia en tomate es cualitativa y no aísla la ganancia en mAP.

## Hoja de ruta en tres horizontes

| Horizonte | Acción | Esfuerzo | Impacto esperado | Medición |
|---|---|---|---|---|
| **A. <1 día** | Instrumentar AP small/medium/large, AP@.75, clase × fuente y bootstrap por sesión | 2–3 h | No sube el modelo; evita optimizar el número equivocado | Extender `ml/evaluar.py`; IC en val y test |
| **A** | Selección por mAP@[.5:.95] o `0,5·AP + 0,3·AP_S + 0,2·AP_dron` | 1 h + 2,5 h | Mejor localización y AP small; AP@.5 puede bajar | AP, AP@.75 y AP_S en val, 2 semillas |
| **A** | **P3 FPN**: `returned_layers=[2,3,4]`, anclas `(16,32,64,128)`, ratios `(0,75,1,0,1,33)` | 1–2 h + 2,5 h | Mayor ganancia esperada en AP small | AP_S en val; latencia ONNX en dock |
| **A** | Albumentations v2 (rotación ±10°, escala 0,75–1,0, hue ±5, blur/JPEG) + EMA + gradient clipping 10 + sin weight decay en BN/bias | 3 h + 2,5 h | +1–3 mAP@.5 y +0,3–1,0 mAP (estimaciones) | A/B contra P3; raw vs EMA |
| **A** | Copy-paste de maduros p=0,3 y umbral por clase para F2 | 4 h + 2,5 h | +0–2 AP maduro; mejor punto de operación | AP maduro por fuente; P/R/F1 |
| **B. 1–2 semanas** | Capturar 200–500 frames del Go2 y etiquetarlos con pseudo-etiqueta + corrección | ~1 semana | Primera medida real del dominio | Test Go2 |
| **B** | LOSO 5 folds y auditoría de 100 cajas small y 100 de frontera | 2–3 días | Cuantifica el optimismo y quita ruido sistemático | Media ± desviación; AP antes/después |
| **B** | Benchmark D-FINE-N/S y RT-DETRv2-S (Apache-2.0) a 640/1280, ONNX estático y TensorRT FP16 si se puede | ~1 semana | Más AP small o menos latencia; incierto con 677 imágenes | AP small, AP@[.5:.95], ≤0,6 s en dock |
| **B** | SAHI/zoom adaptativo: 2×2 vs zoom solo en regiones candidatas | 3–5 días | Recupera frutos de 10–20 px; 4 parches ≈1,84 s | AP small y latencia |
| **C. 1–2 meses** | Dataset propio de 1.000–3.000 frames, ≥5 sesiones, ≥2 filas, splits por recorrido | 3–4 semanas | La mayor palanca de dominio | Test Go2 y LOSO |
| **C** | D-FINE/RT-DETR + TensorRT FP16 en la GPU del dock | 2–3 semanas | >2 FPS y mejor techo | Latencia y AP en dock |
| **C** | Destilación, poda o INT8/QAT solo si FP16 no llega; monitorizar deriva | 2–4 semanas | 12–21 % sobre FP16, con 1–3 puntos de mAP de coste | mAP y latencia; calibrar con 300–500 imágenes |

El orden importa: **la instrumentación y la selección por mAP antes que cualquier modelo**, porque sin AP small y sin IC un +0,02 puede ser ruido. P3 y la augmentación atacan el cuello real; EMA y weight decay son refinamientos. D-FINE-S reporta **48,5 AP y 29,1 AP small** en COCO con 10 M de parámetros y exportación oficial ([D-FINE](https://arxiv.org/abs/2410.13842), [repo](https://github.com/Peterande/D-FINE)); D-FINE-N baja a **42,8 / 22,9** con 4 M y 7 GFLOPs. Son de COCO, no de tomate; un DETR puede sobreajustar con 677 imágenes. El criterio es AP small en el test Go2 y latencia ≤0,6 s; TensorRT FP16 es casi obligatorio.

La regla de aceptación: **subir mAP@.5 y AP small en el test Go2 sin caer más de 2–3 puntos en AerialYield test**. Si solo sube AerialYield, no sirve para el robot. Cada experimento se repite con dos semillas; el test se congela y se evalúa una vez por arquitectura.

## El tracker ya existe: de SORT casero a ByteTrack sin dependencias

`src/seguimiento/rastreador.py` implementa un SORT simplificado sin dependencias: predice con la última caja más una velocidad suavizada, puntúa con IoU si `IoU ≥ 0,2` y, si no, con distancia de centros normalizada por 1,2 lados de caja; asigna **vorazmente**, confirma a los **2 avistamientos**, olvida a los **5 análisis** (~2,5 s a 2 FPS) y vota la clase. `src/recorrido` lo usa para enviar solo frutos nuevos; `src/transmision` sirve MJPEG con cajas y números en `/video?seguimiento=1`, expone `/estado` y `/seguimiento/reiniciar`; la API guarda `seguimiento` y cuenta por recorrido, zona y día; React muestra el vídeo y los conteos. Limitación: **no hay re-ID**, así que al repetir planta los IDs son nuevos, y sumar verdes y maduros puede sobrecontar si un ID cambia de clase.

La evolución es incremental y sin dependencias nuevas. Primero, **húngaro** en Python puro: con ≤30 pistas y ≤30 detecciones son ~900 pares y <1 ms; evita que el par de mayor puntaje “robe” la detección de otra pista en un racimo. Segundo, **ciclo de vida**: tentativa (1 golpe) → confirmada (2–3) → perdida (10–15 análisis, 5–7,5 s) → eliminada; `min_golpes=3` reduce falsos positivos a cambio de 0,5 s de retraso. Tercero, **dos etapas por confianza**: bajar el umbral del detector a ~0,3, asociar altas (≥0,5) primero y usar bajas (0,3–0,5) **solo contra pistas existentes**, nunca para crear una; recupera frutos con caídas puntuales sin coste de inferencia y es la idea central de ByteTrack, que mejora IDF1 entre 1 y 10 puntos en nueve trackers ([ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf)). Cuarto, **gate de centro y tamaño**: 0,6–0,8 lados en vez de 1,2, relación de tamaño 0,5–2,0 y límite absoluto en píxeles.

Después, **compensación de movimiento de cámara (CMC)**: estimar una traslación global entre análisis con fase de correlación sobre gris reducido (160×120) o flujo óptico disperso, aplicarla a las cajas predichas y medir con/sin CMC. Es lo más valioso de BoT-SORT/Deep OC-SORT aquí, no el ReID. En uva, AgriSORT —Kalman sin derivadas de velocidad/tamaño más corrección afín— supera a ByteTrack con cámara en movimiento (MOTA 65,93 vs 52,19, IDF1 72,00 vs 56,01, HOTA 48,71 vs 37,15; [AgriSORT](https://arxiv.org/abs/2309.13393)). El **Kalman completo va al final**: a 2 FPS, sin CMC, su predicción es discutible porque el movimiento dominante es el del robot.

**No vale la pena** el ReID pesado (OSNet, CLIP, DINO) por fruto en el Orin: los tomates verdes son auto-similares, la apariencia cambia con la madurez y la luz, y un falso match fusiona dos frutos. En tomate, el ReID solo mejora MOTA a 30 fps; con frame rate reducido, SORT y ByteTrack son más adaptables ([Qi et al., 2025](https://doi.org/10.1016/j.inpa.2025.02.005)). Tampoco vale mover el tracker a la PC: el detector tarda 460 ms y el tracker <5 ms. Para “volver a la misma planta”, usar un **mapa métrico por zona** si hay pose, o aceptar IDs nuevos y contar por zona la mejor pasada.

**Cómo medirlo.** Grabar 10–15 clips de 30–60 s (sol/sombra, racimo denso/ralo, robot rápido/lento, oclusiones), extraer los cuadros de 2 FPS y etiquetarlos en CVAT formato MOT. Calcular HOTA, IDF1, MOTA, IDSW/GT y fragmentación; añadir “IDs por fruto” y, en conteo, MAE/RMSE/sesgo/duplicados por zona. Evaluar con cajas del detector y con cajas *oracle*: si con oracle va bien y con detector mal, el problema es la detección. Criterios: duplicados <10 %, MAE ≤2 frutos por zona, IDSW/GT <0,5, tracker <10 ms y FPS ±5 %.

**Cómo encaja con MJPEG, Flask y React.** Mantener el dibujo en el dock y el MJPEG actual: menor latencia y coste. Si se quiere lista de pistas, añadir un campo **opcional** `pistas` a `EstadoSeguimiento` (id, clase, caja, confianza, edad) consumido a 1 Hz; `/video` y `/estado` no cambian. Dibujar en Flask no es viable sin el vídeo en vivo. Para el conteo, agregar por zona el máximo o la mediana de la mejor pasada y fijar la clase final por ID para que `verdes + maduros` no supere los frutos distintos.

## supervision: no en el dock, sí como banco de pruebas offline

**Veredicto: no introducir `supervision` en el dock; usarla parcialmente en la PC para experimentación offline; portar el algoritmo que gane, no la dependencia.** La versión actual, **0.32.0 (2026-11-18)**, exige **Python ≥3.10** y, desde la **0.31.0 (2026-10-16)**, eliminó `sv.ByteTrack`; el tracker vive en `trackers` (**2.7.0, Apache-2.0, Python ≥3.10**). La última instalable en Python 3.8 es la **0.25.1 (2024-12-13)**, que sí incluye ByteTrack con Kalman, pero es una rama muerta. El dock es Python 3.8 con numpy 1.24.4 y onnxruntime 1.18.1, sin scipy ni torch. La 0.25.1 depende de `scipy`, `opencv-python` y `matplotlib`; `import supervision` carga matplotlib siempre.

El riesgo principal no es el FPS, es el entorno. `pip install supervision==0.25.1` arrastra `opencv-python`, que **puede sombrear el `cv2` de JetPack** y dejar sin GStreamer la captura: en un foro oficial, un Orin Nano con JetPack 6.1 reporta “GStreamer is not recognized by OpenCV” ([forum.opencv.org](https://forum.opencv.org/t/gstreamer-issue-with-opencv-in-virtual-environment-on-jetson-orin-nano-jetpack-6-1/19666), 2025-01-02). Además, el ByteTrack de 0.25.1 devuelve las cajas **predichas por el Kalman**, no las del detector, no tiene CMC y calcula `max_time_lost = int(frame_rate / 30.0 * lost_track_buffer)`: con `frame_rate=2` y buffer 30, la pista se pierde a los **2 cuadros** (~1 s), no a los 30. Hay que pasar `frame_rate=30` o `lost_track_buffer=450`, y `minimum_consecutive_frames=2` para no crear IDs con un falso positivo (con el bug de IDs saltados de la rama 0.25.x, issue #1320).

El plan no toca el robot. **Fase 0 (0,5 días):** grabar 3 clips de 60 s y volcar `xyxy`, `score` y `class_id` a `.npz`; medir IDs, IDs por fruto, cuadros con ID perdido y ms/actualización. **Fase 1 (1 día):** en un venv de la PC con Python ≥3.10, instalar `supervision==0.32.0` para anotación y `trackers==2.7.0` para ByteTrack, cargar los `.npz` y comparar contra el casero; criterio **≥20 % menos ID switches y ≥20 % menos fragmentaciones** sin perder frutos. **Fase 2 (1–2 días):** si gana, copiar los cinco ficheros de `supervision/tracker/byte_tracker/` (MIT, ~900 líneas) a `src/seguimiento/byte_track/`, conservando la cabecera MIT; cambiar `scipy.linalg.cho_solve` por `numpy.linalg.solve`, `linear_sum_assignment` por `lap.lapjv` o un húngaro puro, y adaptar `Detections` a `actualizar(detecciones) -> [Seguido]`. **Fase 3 (1 día):** sombra con `SABUESO_TRACKER=casero|byte_track`; el casero sigue dibujando hasta que la comparación sea concluyente. La salida es una variable de entorno y un reinicio, sin `pip install` ni riesgo para `cv2`.

## Riesgos y decisiones pendientes

**Licencias y acceso.** AerialYield, AgRobTomato y BUTom21/ST21 son CC BY 4.0: uso comercial con atribución; conservar un `NOTICE` con DOI y licencia. Laboro y tomatOD son **CC BY-NC-SA 4.0**: aceptables para un TFG, pero el NC prohíbe el uso comercial y el SA obliga a compartir derivados; un modelo entrenado con ellos es zona gris si el Go2 se comercializa. Kaggle y Roboflow no declaran licencia o cambian por proyecto. AerialYield muestra “Restricted” y la API de archivos da 403 desde el 2026-11-20; puede ser un embargo, así que hay que **respaldar la copia local de 3,66 GB**. Decisiones pendientes: **¿el proyecto es académico o aspira a producto?**, el presupuesto de latencia y si habrá pose/odometría.

**Fuga de frames.** El split por bloques de 300 fotogramas no equivale a uno por sesión: test comparte sesiones con train y un dHash ya muestra 9/95 frames a ≤10 bits. BUTom21 y BUTom-ST21 derivan de las mismas imágenes; Laboro `tomato_mixed` contiene `big` y `little`; AgRobTomato se solapa con INESC TEC; Kaggle y Roboflow repiten la misma colección. Antes de sumar “miles de instancias”, deduplicar por hash perceptual y separar por sesión/recorrido. El test Go2 debe congelarse y no usarse para ajustar hiperparámetros.

**Latencia y conteo.** P3 añadió +38 % en portátil; en el Orin puede dejar el cuadro en ~0,6 s o más. El presupuesto temporal del recorrido no está definido: ¿basta con ~2 FPS o el robot necesita reaccionar más rápido? Sin ese dato, SAHI, TensorRT y la migración son especulativos. Si el H264 es 1280×720, subir la entrada a 1536 solo interpola. Y no se probó TensorRT en el dock: para Faster R-CNN exige plugins de ROIAlign/NMS; para D-FINE/RT-DETR, NMS-free, es más simple. En conteo, sin re-ID el mismo fruto cuenta de nuevo al repetir planta; contar por zona la mejor pasada y fijar la clase final por ID evita duplicados y que `verdes + maduros` se infle. El tracker no es el cuello: el detector tarda 460 ms.

## Fuentes

**Primarias** (consultadas el 2026-11-20): AerialYield-T2M — https://doi.org/10.5281/zenodo.22071809; AgRobTomato — https://zenodo.org/records/5596799; Laboro — https://github.com/laboroai/LaboroTomato; tomatOD — https://github.com/up2metric/tomatOD; BUTom21 — https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/DHTEH1/; BUTom-ST21 — https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/TTPCNV/; torchvision — https://docs.pytorch.org/vision/stable/models y PR #3265 — https://github.com/pytorch/vision/pull/3265; D-FINE — https://arxiv.org/abs/2410.13842 y https://github.com/Peterande/D-FINE; RT-DETR — https://github.com/lyuwenyu/RT-DETR; SAHI — https://arxiv.org/abs/2202.06934; ByteTrack — https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf; AgriSORT — https://arxiv.org/abs/2309.13393; Qi et al. — https://doi.org/10.1016/j.inpa.2025.02.005; supervision — https://pypi.org/pypi/supervision/json (release 0.31.0: https://api.github.com/repos/roboflow/supervision/releases/tags/0.31.0); trackers — https://pypi.org/pypi/trackers/json; SAM 2 — https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1748468/full; COCO — https://arxiv.org/abs/1405.0312.

**Secundarias** (consultadas el 2026-11-20): Dataset Ninja, AgRobTomato — https://datasetninja.com/ag-rob-tomato (6.084 objetos; reportado por tercero); Roboflow Trackers — https://trackers.roboflow.com/latest/evaluations/results/; BoxMOT — https://mikel-brostrom.github.io/boxmot/guides/comparison/; Vision Analysis — https://www.visionanalysis.org/articles/onnx-fp32-vs-pytorch-fp32-jetson-orin.

**Evidencia local** (código y mediciones, no publicaciones): `ml/README.md` (resultados y latencia del dock del 2026-11-19); `ml/entrenar.py`; `ml/comun.py`; `ml/evaluar.py`; `datos/aerialyield/prep/{train,val,test}.json`; `src/seguimiento/rastreador.py`; `src/recorrido/__main__.py`; `src/transmision/__main__.py`; `ui/api/almacenamiento.py`; `ui/web/src/paginas/Recorrido/EnVivo.tsx`; `scripts/dock/requirements.txt`.

## Conclusión

Sabueso no necesita otro modelo grande ni otro dataset académico masivo: necesita **ver mejor los frutos pequeños y medir en el dominio correcto**. P3 con anclas pequeñas, augmentación que respete la frontera verde/maduro y EMA son cambios de un día; AgRobTomato aporta dominio robot con licencia limpia, pero el salto decisivo es capturar el invernadero del Go2. El 0,731 de test es un agregado optimista; la métrica que importa es AP small y AP dron en un test propio congelado. El tracker existe: faltan húngaro, ciclo de vida, dos etapas, gate y CMC. La decisión es de producto: Laboro y tomatOD son aceptables; para comercializar, solo CC BY 4.0 y datos propios.

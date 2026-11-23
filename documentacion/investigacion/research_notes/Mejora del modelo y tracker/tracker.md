# Tracking multiobjeto de tomates para Sabueso: estado del arte y decisión sobre el rastreador

Notas de investigación para decidir si se mantiene y mejora `src/seguimiento/rastreador.py` o se adopta ByteTrack, OC-SORT, BoT-SORT, Deep OC-SORT, Norfair o supervision. El contexto local se verificó leyendo `src/seguimiento/rastreador.py`, `src/recorrido/__main__.py`, `src/transmision/__main__.py`, `src/deteccion/detector.py`, `src/config.py`, `ui/api/almacenamiento.py`, `ui/web/src/paginas/Recorrido/EnVivo.tsx` y `scripts/dock/requirements.txt`. Fecha de cierre de la búsqueda: 2026-11-20.

## 1. Comparativa de trackers: asociación, robustez a baja tasa de FPS, cámara en movimiento, oclusiones e IDs falsos

### Takeaway

A 2 FPS y con cámara en movimiento, la familia correcta es la de trackers de movimiento/posición (SORT, ByteTrack, OC-SORT, AgriSORT), no los de apariencia. ByteTrack y OC-SORT son las mejores bases ligeras; BoT-SORT y Deep OC-SORT añaden compensación de movimiento de cámara (CMC), que es la idea más transferible a Sabueso. Norfair y supervision son envoltorios útiles, pero no resuelven por sí solos el problema de asociación y arrastran dependencias incompatibles con el Python 3.8 del dock.

### Cited Findings

**Mecanismo y resultados en MOT17 (mismo arnés, detecciones YOLOX, parámetros por defecto):**

| Tracker | Cómo asocia | HOTA | IDF1 | MOTA | Robustez (baja FPS / cámara / oclusión) |
|---|---|---:|---:|---:|---|
| SORT | Kalman de velocidad constante + Hungarian + IoU; sin apariencia | 58.4 | 69.9 | 67.2 | Regular / mala / mala; baseline con ID switches en cruces |
| ByteTrack | Kalman + IoU en dos etapas: cajas de alta confianza primero, bajas después; sin apariencia | 60.1 | 73.2 | 74.1 | Buena / regular / buena; recupera ocluidos con bajas |
| OC-SORT | Kalman + actualización "observation-centric" + consistencia de dirección; sin apariencia | 61.9 | 76.4 | 76.0 | Buena / regular / muy buena; mejor en movimiento no lineal |
| BoT-SORT | ByteTrack + compensación global de cámara (GMC) + estado de Kalman mejorado; ReID opcional | 63.7 | 78.7 | 79.2 | Buena / muy buena / buena; sin ReID |
| BoT-SORT + ReID | BoT-SORT + encoder de apariencia | 63.9 | 78.9 | 79.2 | Buena / muy buena / muy buena; la ganancia de ReID es pequeña en MOT17 |
| Deep OC-SORT | OC-SORT + CMC + apariencia adaptativa | 64.9 HOTA (paper, MOT17) | — | — | Buena / muy buena / muy buena; 63.9 HOTA en MOT20 |

Fuente de la tabla: [Tracker Comparison — MOT Benchmark Results, Roboflow Trackers](https://trackers.roboflow.com/latest/evaluations/results/) (consultado 2026-11-20; versión de librería 2.6.0, detecciones YOLOX, test set). La fila de Deep OC-SORT no viene de ese arnés: es el valor del paper y se incluye solo como orden de magnitud. La columna de robustez es una síntesis cualitativa de los mecanismos descritos y de la guía de BoxMOT, no una medición propia. Los valores absolutos dependen del detector y del arnés: el paper original de ByteTrack reporta 80.3 MOTA, 77.3 IDF1 y 63.1 HOTA en MOT17 test con detecciones privadas, y 77.8 / 75.2 / 61.3 en MOT20, a 30 FPS en una V100 — [ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf). BoT-SORT reporta 80.5 MOTA, 80.2 IDF1 y 65.0 HOTA en MOT17 — [BoT-SORT, arXiv:2206.14651](https://arxiv.org/abs/2206.14651) (2022-07-07). Deep OC-SORT reporta 64.9 HOTA en MOT17 y 63.9 HOTA en MOT20 — [Deep OC-SORT, arXiv:2302.11813](https://arxiv.org/abs/2302.11813) (2023-02-23). OC-SORT reporta 700+ FPS en una CPU — [OC-SORT, arXiv:2203.14360](https://arxiv.org/abs/2203.14360) (v3 2023-03-16).

**Qué aporta cada uno y qué cuesta:**

- SORT usa Kalman con velocidad constante, Hungarian e IoU; sin apariencia. Es extremadamente rápido, pero "puede sufrir cambios de identidad y trayectorias fragmentadas bajo oclusiones largas o aglomeración" — [Roboflow Trackers, SORT](https://github.com/roboflow/trackers/blob/develop/docs/trackers/sort.md) (consultado 2026-11-20).
- ByteTrack asocia casi todas las cajas, no solo las de alta confianza: separa `D_high` y `D_low`, asocia primero las altas y después las bajas con las pistas que quedaron sin match. Reporta mejoras de IDF1 de 1 a 10 puntos al aplicarlo a 9 trackers — [ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf).
- **Activación de pistas e IDs falsos.** ByteTrack crea pistas nuevas solo a partir de `D_high`; las cajas de baja confianza se usan para recuperar pistas existentes, no para crear IDs. Eso reduce el riesgo de que un falso positivo de un cuadro consuma un número — [ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf). Norfair expone `initialization_delay` (retraso de confirmación) y `hit_counter_max` (inercia antes de destruir la pista) — [Norfair 2.2 docs](https://tryolabs.github.io/norfair/2.2/). Un tracker sin etapa de baja confianza y sin retraso de confirmación es más vulnerable a falsos positivos.
- OC-SORT argumenta que el Kalman estándar acumula error cuando no hay observaciones (oclusión) y que la velocidad estimada es ruidosa; usa las observaciones para corregir la trayectoria virtual durante la oclusión y añade consistencia de dirección — [OC-SORT, arXiv:2203.14360](https://arxiv.org/abs/2203.14360).
- BoT-SORT añade compensación de movimiento de cámara por registro de imagen y un vector de estado de Kalman más preciso; su motivación explícita es que "predecir la caja correcta puede fallar por el movimiento de cámara, lo que lleva a bajo solape y bajo rendimiento" — [BoT-SORT, arXiv:2206.14651](https://arxiv.org/abs/2206.14651).
- Deep OC-SORT integra apariencia de forma adaptativa sobre OC-SORT y añade CMC; su abstract reconoce que las features de apariencia "contienen ruido significativo por oclusión, motion blur o apariencia similar" — [Deep OC-SORT, arXiv:2302.11813](https://arxiv.org/abs/2302.11813).
- La guía de BoxMOT recomienda: baseline pequeño y rápido → ByteTrack o SFSORT; movimiento abrupto/no lineal → OC-SORT; cámara en movimiento → BoT-SORT o Deep OC-SORT; multitudes y oclusiones largas → StrongSort, DeepOcSort, HybridSort o BoostTrack — [BoxMOT, Compare Trackers and ReID](https://mikel-brostrom.github.io/boxmot/guides/comparison/) (consultado 2026-11-20).
- Norfair es una librería, no un algoritmo con benchmark propio. Usa un filtro de Kalman de `filterpy`, distancias de `scipy.spatial.distance.cdist` y un emparejamiento voraz por mínimo global (`argmin` repetido), no Hungarian; permite distancias personalizadas, ReID y compensación de cámara — [Norfair 2.2 docs](https://tryolabs.github.io/norfair/2.2/) y [código de `tracker.py`](https://raw.githubusercontent.com/tryolabs/norfair/master/norfair/tracker.py) (consultado 2026-11-20). Es compatible con Python 3.7+.
- supervision implementa ByteTrack y utilidades de anotación; la versión actual exige Python >=3.10 y depende de `scipy`, `av`, `matplotlib`, entre otros — [pyproject.toml de supervision](https://raw.githubusercontent.com/roboflow/supervision/develop/pyproject.toml) y [README](https://raw.githubusercontent.com/roboflow/supervision/develop/README.md) (consultado 2026-11-20).
- supervision tiene un detalle práctico relevante para baja tasa: `max_time_lost = int(frame_rate / 30.0 * lost_track_buffer)`. Con los valores por defecto (`frame_rate=30`, `lost_track_buffer=30`) y `frame_rate=2`, la pista se pierde a los 2 cuadros (1 s), no a los 30 — [issue #2202 de supervision](https://github.com/roboflow/supervision/issues/2202) (creado 2026-04-07, cerrado 2026-04-16). Es un ejemplo concreto de que un ByteTrack "de fábrica" no está configurado para 2 FPS.

**Trackers agrícolas (evidencia directa del dominio):**

- AgriSORT (ICRA 2024) es un tracker de solo movimiento para agricultura, con Kalman cuyo estado es `[xc, yc, w, h]` —sin derivadas de velocidad ni tamaño— y corrección por transformación afín del movimiento de cámara. Los autores argumentan que, con cámara en movimiento sobre terreno irregular, "la derivada del movimiento y del tamaño se vuelve perjudicial para la estimación del Kalman". En su dataset de uvas de mesa, AgriSORT supera a ByteTrack, OC-SORT, BoT-SORT y StrongSORT: en `CloseUp1`, MOTA 65.93 / IDF1 72.00 / HOTA 48.71 frente a ByteTrack 52.19 / 56.01 / 37.15, BoT-SORT 48.66 / 72.72 / 40.51 y SORT 48.24 / 44.27 / 31.43 — [AgriSORT, arXiv:2309.13393](https://arxiv.org/abs/2309.13393) y [PDF con Tabla II](https://arxiv.org/pdf/2309.13393v2.pdf) (2023-09; ICRA 2024).
- CropTrack (2025-2026) combina apariencia y movimiento para agricultura. En `TexCot22` obtiene HOTA 72.17 / IDF1 89.86 / 1020 ID switches frente a ByteTrack 70.11 / 85.56 / 1380; en `AgriSORT-Grapes`, HOTA 46.04 / IDF1 59.69 / 23 ID switches frente a ByteTrack 44.59 / 57.64 / 37. La ganancia es real pero modesta en HOTA, y requiere un modelo de ReID — [CropTrack, arXiv:2512.24838](https://arxiv.org/html/2512.24838) (consultado 2026-11-20).
- StableSort-CMC, probado con un robot cuadrúpedo en un huerto de nectarinas, obtiene MOTA 63.4%; añadir compensación de movimiento de cámara mejora MOTA en 2.9 puntos — [StableSort-CMC, IEEE CAC 2024](https://doi.org/10.1109/cac63892.2024.10865478) (2024-11-01).
- En manzanas, ByteTrack (MOTA 0.682; IDF1 0.837; HOTA 0.689) superó a SORT y DeepSORT en un vídeo con cámara en movimiento continuo a lo largo de la hilera — [Gené-Mola et al., MetroAgriFor 2023](https://doi.org/10.1109/metroagrifor58484.2023.10424135) (2023-11-06).
- En racimos de tomate, con RT-DETR, ByteTrack obtiene la mayor precisión de conteo (95.5%) y BoT-SORT el mayor MOTA (84.6%). Los trackers sin ReID (SORT y ByteTrack) fueron "más adaptables a variaciones de frame rate"; a 30 fps el ReID de DeepSORT y BoT-SORT sí mejora MOTA — [Qi et al., Information Processing in Agriculture 2025](https://doi.org/10.1016/j.inpa.2025.02.005) (2025-02-28).
- En fresas, un tracker de información (IBTA) obtuvo MOTA 89.0%, IDF1 88.2% y 34 ID switches, frente a 76.7%, 75.8% y 46 del tracking por centroides; la fruta madura fue la más fácil (MOTA 92.2%) y la inmadura la más difícil (85.2%) — [Strawberry detection and counting, arXiv:2407.12614](https://arxiv.org/pdf/2407.12614) (consultado 2026-11-20).

### Inferences

- Para Sabueso, la decisión no es "SORT vs ByteTrack" en abstracto: a 2 FPS el detector entrega 1/15 de las observaciones de MOT17, y la apariencia de un tomate pequeño, a veces motion-blurred, es poco discriminativa. La familia correcta es movimiento/posición, con CMC si se puede.
- Lo más valioso de ByteTrack no es el Kalman sino la asociación en dos etapas por confianza y el ciclo de vida de pistas; eso se puede portar a `rastreador.py` sin dependencias.
- Lo más valioso de BoT-SORT/Deep OC-SORT para Sabueso es la CMC, no el ReID. Una translación global estimada entre cuadros (fase de correlación o flujo óptico disperso) corrige todas las cajas y es barata.
- Norfair no corrige el emparejamiento voraz: su matching también es voraz por mínimo global. Aporta Kalman, ciclo de vida configurable (`initialization_delay`, `hit_counter_max`) y un marco para ReID; no es una mejora automática de asociación.
- supervision es una buena referencia de implementación, pero su versión actual no corre en Python 3.8 y su ByteTrack necesita ajustar `frame_rate`/`lost_track_buffer` para 2 FPS.

### Gaps

- No hay un benchmark público de estos trackers sobre vídeo de tomate en invernadero a 2 FPS con cámara en movimiento; los datos agrícolas existentes son uva, manzana, fresa, algodón y nectarina.
- Los números de MOT17/MOT20 son de peatones y no se trasladan directamente a frutos estáticos vistos desde un robot.
- Las métricas de los papers originales y las de reimplementaciones (Roboflow, BoxMOT) no son intercambiables; la tabla usa un solo arnés para comparar entre trackers, pero no coincide con los valores de los autores.

## 2. ¿Qué tan malo es el tracker actual a 2 FPS y qué mejoras concretas y baratas hay?

### Takeaway

No es catastrófico, pero está más cerca de un "nearest-centroid con velocidad" que de un SORT completo. A 2 FPS el IoU casi nunca se cumple, así que decide la distancia entre centros; el umbral de 1,2 lados de caja es permisivo, la asignación es voraz y la memoria de 5 análisis (2,5 s) es corta para oclusiones por hojas. Las mejoras baratas y de mayor retorno son: asignación húngara, asociación en dos etapas por confianza, gate más estricto con relación de tamaño, y ciclo de vida con memoria más larga; el Kalman completo y la CMC vienen después.

### Cited Findings

- El tracker actual predice con "última caja + velocidad suavizada" (media 0,5), puntúa con `1 + IoU` si `IoU >= 0,2` y, si no, con `1 - (distancia_centros / lado_caja) / 1,2`; ordena todos los pares y asigna vorazmente — `src/seguimiento/rastreador.py`, líneas 54–122.
- Solo asocia detecciones del mismo grupo (`tomate_verde` y `tomate_maduro` son el mismo fruto); la clase final es la más votada — `src/seguimiento/rastreador.py`, líneas 22–24, 44–52 y 96–97.
- Confirma una pista a las 2 detecciones (`min_golpes=2`), la olvida tras 5 análisis sin verla (`max_perdidos=5`) y reinicia IDs en cada recorrido — `src/seguimiento/rastreador.py`, líneas 71–81; `src/config.py`, líneas 25–29; `src/recorrido/__main__.py`, líneas 19–20 y 65.
- Con ~2 análisis/s, 5 análisis son unos 2,5 s — comentario en `src/config.py`, líneas 25–27.
- El detector es Faster R-CNN MobileNetV3-FPN ONNX a 1280 px, ~0,46 s/cuadro en CPU del dock (~2 FPS), con umbral 0,5 — contexto verificado y `src/deteccion/detector.py`, líneas 63–79; `src/config.py`, línea 23.
- En el dataset GSD (fresas, imágenes cada hora, es decir, FPS extremadamente bajo), ByteTrack obtuvo HOTA 39.8 / MOTA 70.7 / IDF1 39.4; OC-SORT 39.7 / 68.5 / 39.5; DeepSORT 34.5 / 49.3 / 33.0; StrongSORT(λ=0.98) 36.1 / 49.3 / 34.0. Frente a MOT20, ByteTrack cae 21.5 HOTA y 35.8 IDF1; OC-SORT cae 22.4 y 36.4. ByteTrack fue el mejor en HOTA y OC-SORT el mejor limitando ID switches; los autores concluyen que "asociar cajas por inercia es relativamente más aplicable" y que los métodos de apariencia necesitan mejoras para datos tan dispersos — [The Growing Strawberries Dataset, WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Wen_The_Growing_Strawberries_Dataset_Tracking_Multiple_Objects_With_Biological_Development_WACV_2024_paper.pdf) (2024).
- En el paper de racimos de tomate, los trackers sin ReID fueron más adaptables a la reducción de frame rate; el ReID solo ayudó a 30 fps — [Qi et al., 2025](https://doi.org/10.1016/j.inpa.2025.02.005).
- AgriSORT documenta que las derivadas de velocidad/tamaño en el Kalman son perjudiciales con cámara en movimiento y terreno irregular, y que la corrección afín del movimiento global es simple y efectiva — [AgriSORT, arXiv:2309.13393](https://arxiv.org/abs/2309.13393).
- En UAV, el IoU entre cajas del mismo objeto puede ser "muy pequeño (puede ser cero)" cuando la cámara se mueve; mapear la caja anterior con una homografía antes del IoU recupera la asociación — [HomView-MOT, arXiv:2403.10830](https://arxiv.org/html/2403.10830) (consultado 2026-11-20).
- Un estudio que barrió 5–30 FPS en MOT17 reporta que subir de 5 a 30 FPS mejora HOTA entre 6,36 y 6,96 puntos (caída relativa del 14–15% al bajar a 5 FPS), y que a 5 FPS el rango de HOTA entre seis trackers es de 9,2 puntos — [artículo en CyberLeninka](https://cyberleninka.ru/article/n/vliyanie-chastoty-kadrov-i-razmera-modeli-yolov12-na-kachestvo-multiobektnogo-soprovozhdeniya) (consultado 2026-11-20). Es una fuente secundaria, en ruso y de revisión no verificada; se usa solo como orden de magnitud.
- ByteTrack mejora IDF1 entre 1 y 10 puntos en 9 trackers al incorporar cajas de baja confianza en una segunda asociación — [ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf).
- OC-SORT corre a 700+ FPS en CPU y está diseñado para robustez en oclusión y movimiento no lineal — [OC-SORT, arXiv:2203.14360](https://arxiv.org/abs/2203.14360).

### Inferences

- **Orden de magnitud del desplazamiento.** Si el campo horizontal ronda 60° (suposición a confirmar con la cámara real) y el ancho es 1280 px, la focal es aproximadamente `f = 640 / tan(30°) ≈ 1108 px`. A 0,6 m de distancia, un desplazamiento lateral de 0,15 m entre análisis produce ~277 px; incluso 0,05 m producen ~92 px. Una caja de tomate de ~50 px tendría IoU 0 en ambos casos. Conclusión: a 2 FPS el criterio de IoU casi no participa; el tracker es efectivamente un tracker de centro más cercano con predicción de velocidad. Es una estimación geométrica, no una medición de campo; hay que confirmarla con vídeo real.
- **La asignación voraz es el primer problema.** En un racimo, el par de mayor puntaje puede "robar" la detección de otra pista y arrastrar un ID equivocado; el húngaro minimiza el costo total y evita ese caso. Con ≤30 pistas, un húngaro en Python puro cuesta menos de 1 ms; no necesita `scipy`.
- **El gate de 1,2 lados es demasiado ancho.** Permite asociar un fruto con el vecino de al lado (a ~1 lado de distancia) y, con velocidad mal estimada, con el de dos posiciones. Un gate de 0,6–0,8 lados, más una relación de tamaño 0,5–2,0 y un límite absoluto en píxeles, reduce intercambios sin perder el fruto que se mueve.
- **La memoria de 5 análisis es corta.** Una hoja que tapa un fruto durante 3–5 s hace que se pierda el ID y se cuente de nuevo. Subir a 10–15 análisis (5–7,5 s) reduce duplicados, pero exige un gate estricto para no fusionar un fruto nuevo con una pista vieja. Es un intercambio que hay que medir, no fijar a ciegas.
- **`min_golpes=2` a 2 FPS son ~0,5 s (un intervalo entre análisis).** Un falso positivo que aparece en dos análisis consecutivos se cuenta. Subir a 3 reduce falsos positivos pero retrasa el conteo otro intervalo (0,5 s); para conteo de rendimiento, el retraso es aceptable. Medir el trade-off.
- **La velocidad suavizada 0,5 es reactiva al ruido.** Una sola caja mala desplaza la velocidad a la mitad; un filtro alpha-beta con ganancia ~0,3 o un Kalman con incertidumbre es más estable. Pero el movimiento dominante es el del robot, no el del fruto: sin CMC, un modelo de velocidad constante en píxeles solo acierta si el robot avanza a velocidad constante.
- **La asociación en dos etapas es la mejora más rentable después del húngaro.** Bajar el umbral del detector a ~0,3, separar altas (≥0,5) y bajas (0,3–0,5), asociar primero las altas y luego las bajas solo a pistas existentes (nunca crear pista con una baja) reduce huecos por oclusión sin coste extra de inferencia: el detector ya calcula esas cajas, solo hay que no descartarlas antes del tracker. A 2 FPS, la segunda etapa debe usar el mismo costo combinado (IoU o centro normalizado), no solo IoU, porque el desplazamiento entre análisis puede ser mayor que la caja.
- **Prioridad propuesta:** (1) húngaro; (2) ciclo de vida y umbrales; (3) dos etapas por confianza; (4) gate por centro/tamaño; (5) CMC global; (6) Kalman completo. El Kalman es el último porque, sin CMC, su modelo de velocidad constante es discutible a 2 FPS.
- **No hay evidencia de que el tracker actual sea "el cuello de botella".** El detector tarda 460 ms; el tracker probablemente <5 ms. La mejora del tracker reduce duplicados, pero el límite de conteo seguirá siendo la detección (frutos ocluidos que el modelo no ve).

### Gaps

- No existe una medición de ID switches, duplicados o MAE del tracker actual sobre vídeo de Sabueso; sin esa línea base no se puede decir "es X% malo" ni demostrar que una mejora funciona.
- Los umbrales óptimos dependen de la distancia robot-planta, la velocidad, el tamaño de caja y la densidad del racimo; no se pueden copiar de MOT17.
- No se encontró un benchmark de tracking de tomate con cámara en movimiento a 2 FPS; la evidencia más cercana es GSD (FPS extremadamente bajo) y el paper de racimos de tomate (barrido de FPS, sin números detallados en el abstract).

## 3. Re-ID entre pasadas: ¿tiene sentido para contar frutos por planta/zona?

### Takeaway

El Re-ID de apariencia a nivel de cuadro no es la prioridad; el problema de "volver a pasar por la misma planta" es de identidad a largo plazo y se resuelve mejor con un mapa métrico/espacial que con embeddings. El orden recomendado es: aceptar IDs nuevos por recorrido y contar por zona; si hay odometría/pose, construir un registro de frutos en coordenadas de la hilera; dejar el ReID de apariencia como desempate conservador, no como base.

### Cited Findings

- El sistema local reinicia IDs en cada recorrido y la API identifica un hallazgo como `recorrido + ':' + seguimiento`; por tanto, el mismo fruto en dos recorridos cuenta dos veces — `src/recorrido/__main__.py`, líneas 19–20; `ui/api/almacenamiento.py`, líneas 101–103.
- En el mapa 4D de huerto con LiDAR+RGB, la asociación multi-sesión con información posicional, visual y topológica alcanza 96.9% de precisión de conteo en 1.790 manzanas de 60 árboles, con error medio de tamaño de 1,1 cm y +23.7% de precisión de asociación 4D sobre baselines — [Spatio-Temporal Metric-Semantic Mapping for Persistent Orchard Monitoring, arXiv:2409.19786](https://arxiv.org/abs/2409.19786) (v3 2025-05-06).
- Saldanha et al. proponen emparejar "constelaciones" de centroides 3D de frutos (k=5, n=10 vecinos) con un descriptor STaR-i, seguido de Hungarian y RANSAC para alinear nubes de puntos; no usan apariencia y funcionan entre vídeos de fechas distintas, con cambios de luz, tamaño y color — [How to rewrite the stars, arXiv:2602.04722](https://arxiv.org/html/2602.04722) (2026-02-04).
- Riccardi et al. usan nubes de puntos de alta precisión y la topología del entorno del fruto para emparejar frutos entre tiempos, con una función de costo y asignación óptima — [Fruit Tracking Over Time Using High-Precision Point Clouds, ICRA 2023](https://www.ipb.uni-bonn.de/pdfs/riccardi2023icra.pdf) (2023).
- CropTrack muestra que la apariencia ayuda en el dominio agrícola, pero la ganancia es modesta: +1,45 HOTA y 23 vs 37 ID switches en uva (−38%), +2,06 HOTA y 1020 vs 1380 ID switches en algodón (−26%), y requiere un extractor de ReID — [CropTrack, arXiv:2512.24838](https://arxiv.org/html/2512.24838).
- En GSD, los trackers de apariencia (DeepSORT, StrongSORT) rinden peor que ByteTrack/OC-SORT con observaciones muy dispersas; los autores concluyen que la asociación por inercia es más aplicable y que la apariencia necesita mejoras para ese régimen — [GSD, WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Wen_The_Growing_Strawberries_Dataset_Tracking_Multiple_Objects_With_Biological_Development_WACV_2024_paper.pdf).
- En tomate, el ReID solo mejora MOTA a 30 fps; con frame rate reducido, SORT y ByteTrack (sin ReID) son más adaptables — [Qi et al., 2025](https://doi.org/10.1016/j.inpa.2025.02.005).
- Coste indicativo de embeddings: OSNet x0.25 tarda ~1,3 ms por cultivo y OSNet x1.0 ~4,0 ms por cultivo en CPU de portátil (Apple M4, ONNX Runtime, 4 hilos); 8 cultivos con x1.0 ~33,5 ms. Son medidas de un blog, no de Jetson, y deben replicarse en el Orin — [OSNet ReID CPU latency](https://blog.aicu.life/posts/osnet-reid-python-onnx-cpu-benchmark/) (2026-11-03).
- La API ya guarda `hilera` y `zona` por captura y agrega por zona; el conteo actual usa `COUNT(DISTINCT recorrido:seguimiento)` — `ui/api/almacenamiento.py`, líneas 105–114 y 232–240.
- El seguimiento en vivo se reinicia al quedarse sin espectadores 5 s, y el conteo empieza de nuevo al abrir el vídeo — `src/transmision/__main__.py`, líneas 32–33, 85–96 y 118–129.

### Inferences

- **Nivel 0 (barato, recomendado ya):** contar por zona y por recorrido, no sumar IDs entre recorridos. Para una zona, reportar el máximo o la mediana de frutos distintos entre pasadas, no la suma; o guardar un agregado `(dia, zona)` con el conteo de la mejor pasada. Esto evita inflar el total cuando el robot repite hilera, sin ReID.
- **Nivel 1 (medio, si hay pose):** proyectar el centro del fruto a coordenadas de la hilera usando la pose del robot y una hipótesis de plano (suelo o distancia media a la hilera), y agrupar detecciones a 10–15 cm. Con una cámara monocular, la profundidad es la fuente de error; se puede usar el tamaño esperado del fruto o la altura de la planta como prior. El coste de CPU es bajo; el esfuerzo es de calibración e ingeniería (2–4 semanas). Es la opción con mejor relación valor/esfuerzo para "frutos únicos por planta".
- **Nivel 2 (caro, dudoso a 2 FPS):** embedding de apariencia por fruto (OSNet x0.25 o similar) y galería por zona. Sirve como desempate cuando la posición no basta, pero los tomates verdes son auto-similares, la apariencia cambia con la madurez y la iluminación, y un falso match fusiona dos frutos (peor que un duplicado para el conteo). Usar umbral conservador y solo después del filtro métrico.
- **CLIP/DINO no están justificados en el Orin a 2 FPS:** son más pesados que OSNet y no resuelven la ambigüedad entre tomates. Si se quiere apariencia, OSNet pequeño en ONNX es la opción práctica.
- **El ReID entre días/semanas no es el caso de uso actual:** el recorrido es la unidad de conteo y el fruto cambia de color/tamaño; GSD y el paper de tomate muestran que la apariencia falla en ese régimen. Para crecimiento a lo largo de la temporada haría falta el mapa métrico 4D, no un ReID de cuadro.

### Gaps

- No hay benchmark público de re-ID de tomates entre pasadas; los papers de 4D son de manzana y usan LiDAR, no una cámara monocular de robot.
- No se sabe si Sabueso tendrá pose/odometría fiable en el momento del recorrido; `src/recorrido/__main__.py` aún marca "hilera y zona reales según la posición" como pendiente.
- No hay latencia medida de OSNet en el Jetson Orin; el dato del blog es de otro hardware.

## 4. Métricas para evaluar conteo y tracking, y cómo etiquetar un set pequeño

### Takeaway

Hay que separar dos capas: métricas de conteo (MAE/RMSE/sesgo/duplicados por zona) y métricas de tracking (HOTA/IDF1/MOTA/IDSW) sobre un set pequeño etiquetado. Etiquetar los cuadros exactos que ve el tracker (2 FPS), no el vídeo de 30 FPS, y evaluar la asociación con cajas oracle por separado para no confundir errores de detección con errores de tracking.

### Cited Findings

- HOTA equilibra detección, asociación y localización; se descompone en sub-métricas y "se alinea mejor con la evaluación visual humana" que MOTA/IDF1 por separado. MOTA se define como `1 - (FN + FP + IDSW) / gtDet`; IDF1 como `IDTP / (IDTP + 0.5·IDFN + 0.5·IDFP)` — [HOTA, IJCV 2020](https://link.springer.com/article/10.1007/s11263-020-01375-2) (2020-10-08).
- Los papers agrícolas usan estas métricas: manzana ByteTrack MOTA 0.682 / IDF1 0.837 / HOTA 0.689 — [Gené-Mola et al., 2023](https://doi.org/10.1109/metroagrifor58484.2023.10424135); fresa IBTA MOTA 89.0% / IDF1 88.2% — [arXiv:2407.12614](https://arxiv.org/pdf/2407.12614); uva AgriSORT con MOTA/IDF1/HOTA — [AgriSORT](https://arxiv.org/abs/2309.13393); algodón/uva CropTrack con HOTA/MOTA/AssA/IDF1/IDsw/Frag — [CropTrack](https://arxiv.org/html/2512.24838).
- Para conteo, el paper de tomate reporta error medio de conteo (MCE) de 6.6%, 5.0 puntos mejor que ByteTrack y 2.1 mejor que el conteo por línea de cruce — [Wang et al., Agriculture 2025](https://www.mdpi.com/2077-0472/15/13/1353) (2025-05-11).
- El mapa 4D reporta precisión de conteo de 96.9% en 1.790 manzanas — [arXiv:2409.19786](https://arxiv.org/abs/2409.19786).
- AgriSORT anotó su dataset con CVAT en formato MOT, incluyendo secuencias con cambios de dirección, patrones en U y primeros planos — [AgriSORT, arXiv:2309.13393](https://arxiv.org/abs/2309.13393).
- Norfair ofrece extras de métricas (`norfair[metrics]`) y menciona `motmetrics4norfair` para calcular scores MOT17 — [Norfair 2.2 docs](https://tryolabs.github.io/norfair/2.2/).
- El tracker local expone `total`, `conteo()` y `activos()`; la API agrega por `recorrido:seguimiento` y por zona — `src/seguimiento/rastreador.py`, líneas 83–93; `ui/api/almacenamiento.py`, líneas 101–114.

### Inferences

- **Set de métricas de conteo:** MAE = media de `|conteo_predicho - conteo_real|` por zona/planta/pasada; MSE = media de los errores al cuadrado; RMSE = raíz de MSE (penaliza errores grandes); sesgo = media de `predicho - real` (detecta sobre/subconteo sistemático); tasa de duplicados = `Σ max(0, ids_por_fruto - 1) / n_frutos_reales` (IDs extra, sin mezclar omisiones); tasa de omisiones = frutos reales sin ningún ID / frutos reales. Reportar por separado verdes y maduros, porque la clase puede votarse mal.
- **Set de métricas de tracking:** HOTA como métrica principal de asociación; IDF1 para identidad; MOTA para detección (sabiendo que está dominada por FN/FP); IDSW/GT y FM/GT (fragmentación) como métricas de "cuántos IDs por fruto". Añadir "IDs por fruto" = número de IDs distintos asignados a cada fruto real; es la métrica más interpretable para el problema de duplicados.
- **Evaluar con cajas oracle además de con el detector:** correr el tracker sobre las cajas ground-truth de los clips etiquetados. Si con oracle el tracker va bien y con detector va mal, el problema es la detección; si con oracle también falla, es asociación. GSD hizo este desdoblamiento (StrongSORT con GT boxes) y encontró que la mejora de HOTA/IDF1 no era tan grande, mientras que MOTA sí subía — [GSD, WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Wen_The_Growing_Strawberries_Dataset_Tracking_Multiple_Objects_With_Biological_Development_WACV_2024_paper.pdf).
- **Protocolo de etiquetado propuesto:** 10–15 clips de 30–60 s, cubriendo sol/sombra, racimo denso/ralo, robot rápido/lento y oclusiones; extraer los cuadros exactos que analiza el tracker (2 FPS) y las detecciones que produjo; anotar en CVAT formato MOT (id, caja, clase, frame) y guardar un JSONL con la verdad; 2 anotadores en el 10–20% para medir acuerdo; incluir cuadros vacíos y frutos ocluidos; no etiquetar solo frutos fáciles.
- **Tamaño:** 10 clips × 60 s × 2 FPS = 1.200 cuadros; con ~5–15 frutos por cuadro, unos 6.000–18.000 objetos; es manejable en 2–3 días de anotación. Para una primera iteración, 5 clips bien elegidos pueden bastar para detectar regresiones.
- **Coherencia de clase en la base:** la API cuenta verdes y maduros con `COUNT(DISTINCT CASE WHEN d.clase = ... THEN recorrido:seguimiento END)`; si un mismo ID aparece con clases distintas en capturas distintas (por ejemplo, el voto cambia de verde a maduro), se cuenta en ambas columnas y `verdes + maduros` puede superar los frutos distintos. El tracker ya vota una clase por pista, pero la captura guarda la clase del momento; para métricas, fijar la clase final por ID o contar por ID y reportar la clase mayoritaria — `ui/api/almacenamiento.py`, líneas 105–114; `src/seguimiento/rastreador.py`, líneas 142–144.
- **Evitar overfitting:** separar por secuencia/día, no por cuadro; congelar el set de test; reportar media y desviación entre clips, no solo el agregado.
- **Métricas de runtime:** ms/actualización del tracker, FPS de análisis, latencia captura→caja dibujada, uso de CPU/memoria; el tracker debe añadir <10 ms para no bajar los ~2 FPS.

### Gaps

- No hay un set etiquetado de Sabueso; el esfuerzo de anotación es una estimación, no una medición.
- No se conoce el acuerdo entre anotadores ni la tasa de frutos parcialmente ocluidos que se deciden excluir.
- TrackEval/motmetrics no están instalados en el dock; habría que evaluar en la PC.

## 5. Integración en la UI sin romper el MJPEG ni la API

### Takeaway

Mantener el dibujo en el dock y el MJPEG actual: es la opción de menor riesgo, menor latencia y menor coste de cliente, y ya funciona. Añadir JSON solo para datos (lista de pistas, conteos), no para dibujar. Dibujar en la API Flask no es viable sin acceso al vídeo, y una capa WebSocket en el navegador exige sincronizar vídeo y cajas, algo que el MJPEG no facilita.

### Cited Findings

- `transmision` corre el detector y el rastreador en un hilo, dibuja las cajas del último análisis sobre cada cuadro nuevo y codifica JPEG una sola vez para todos los clientes; sirve `multipart/x-mixed-replace` en `/video` y `/video?seguimiento=1` — `src/transmision/__main__.py`, líneas 36–129 y 178–196.
- `/estado` devuelve `fps`, `video` y `seguimiento` (`activo`, `modelo`, `analisis_fps`, `a_la_vista`, `total`, `conteo`); el front lo consulta cada 1 s — `src/transmision/__main__.py`, líneas 131–141 y 162–167; `ui/web/src/paginas/Recorrido/EnVivo.tsx`, líneas 9 y 30–54; `ui/web/src/api/tipos.ts`, líneas 137–150.
- `POST /seguimiento/reiniciar` reinicia el conteo; el front lo llama desde un botón — `src/transmision/__main__.py`, líneas 171–176; `EnVivo.tsx`, líneas 65–67.
- `recorrido` envía capturas con `seguimiento` por detección; la API lo guarda en la columna `seguimiento` y cuenta hallazgos distintos por recorrido — `src/recorrido/__main__.py`, líneas 46–51; `ui/api/almacenamiento.py`, líneas 75, 101–103 y 373–375.
- La web muestra el MJPEG con `<img src={...}>` y los conteos de `estado.seguimiento`; no hay canvas ni overlay — `EnVivo.tsx`, líneas 90–121.

### Inferences

| Opción | Cómo | Ventajas | Desventajas | Veredicto |
|---|---|---|---|---|
| A. Dibujar en el dock (actual) | El hilo de seguimiento dibuja cajas/IDs sobre el cuadro y sirve MJPEG | Una sola fuente de verdad; sin desfase de transporte; cliente barato; no cambia la API | Las cajas son del último análisis (hasta ~0,5 s de antigüedad); el dock gasta CPU en dibujar/codificar (poco a 2 FPS); no hay interacción con cajas; el vídeo con cajas no sirve para análisis limpio | **Mantener** |
| B. Overlay en el navegador | Servir MJPEG limpio + JSON/SSE/WebSocket con cajas y dibujar en `<canvas>` sobre la imagen | UI nítida, tooltips, historial, sin recodificar | Difícil sincronizar: MJPEG no lleva timestamp por frame; a 1 Hz `/estado` el overlay va más atrasado que el vídeo; más código y dos conexiones | Solo si se necesita interactividad |
| C. Dibujar en la API Flask | La API recibe capturas y dibuja | Reutiliza el backend | La API no tiene el vídeo en vivo; habría que duplicar/proxy el stream; añade un salto de red | **Descartar** |
| D. Híbrido | MJPEG con cajas + `/estado` ampliado con `pistas` (id, clase, caja, confianza, edad) | Mantiene lo que funciona y añade datos para una tabla/panel | No mejora el desfase del vídeo; la lista va a 1 Hz | **Recomendado para Fase 1–2** |

- **Latencia:** el análisis tarda ~0,46 s; dibujar y codificar añade decenas de ms. Las cajas que se ven pueden estar hasta ~0,5 s atrasadas respecto al vídeo, y eso es inherente a analizar a 2 FPS. Un overlay WebSocket no reduce ese retraso: solo evita recodificar. La latencia dominante es la inferencia, no el transporte.
- **Recomendación concreta:** no tocar el contrato de `/video` ni el de `/estado`; si se quiere una lista de pistas, añadir un campo opcional `pistas` a `EstadoSeguimiento` (aditivo, el front lo ignora si no está). Mantener `Seguido` como namedtuple con `id, clase, confianza, caja, nuevo` para no romper `Detector.dibujar` ni `crear_captura`.
- **Si algún día se quiere overlay:** añadir `?cajas=0` para vídeo limpio y un endpoint SSE/WebSocket que emita `{t_captura, t_analisis, cajas:[...]}`; el cliente dibuja con un retraso medido. Es un proyecto aparte, no un cambio de una tarde.
- **La API no necesita cambios de esquema** para el tracker: `seguimiento` sigue siendo un entero. Para el conteo por zona, cambiar la consulta de agregación (máximo/mediana por zona) o añadir una tabla de agregados; no hace falta tocar el MJPEG.

### Gaps

- No hay una medición de latencia extremo a extremo (captura→píxel en pantalla); la estimación se basa en el tiempo de inferencia.
- No se probó un overlay WebSocket; la dificultad de sincronización es un análisis de diseño, no una medición.

## 6. ¿Dónde ejecutar el tracker: en el dock (Python 3.8) o en la PC que sirve la web?

### Takeaway

En el dock. El tracker es barato (milisegundos) comparado con el detector (460 ms), y moverlo a la PC obliga a enviar cada cuadro o cada detección por la red, añadiendo latencia y acoplamiento. La restricción real no es la CPU del tracker, sino el Python 3.8 sin `scipy`, `torch` ni `supervision` moderno; por eso conviene implementarlo en Python puro + numpy.

### Cited Findings

- El dock usa Python 3.8 (JetPack 5.1.1, Ubuntu 20.04, aarch64), `numpy==1.24.4`, `onnxruntime==1.18.1`, Flask 3.0.3; la instalación es offline, con hashes, y el `.venv` usa `--system-site-packages` para el OpenCV con GStreamer — `scripts/dock/requirements.txt`, líneas 1–26.
- No hay `scipy`, `torch`, `torchvision`, `filterpy` ni `supervision` en esa lista — `scripts/dock/requirements.txt`.
- La versión actual de supervision (0.31.0.dev0) exige Python >=3.10 y depende de `scipy`, `av`, `matplotlib`, `pillow`, `pyyaml`, `requests`, `tqdm` — [pyproject.toml](https://raw.githubusercontent.com/roboflow/supervision/develop/pyproject.toml) (consultado 2026-11-20).
- Norfair es compatible con Python 3.7+, pero usa `filterpy.kalman.KalmanFilter` y `scipy.spatial.distance.cdist` — [Norfair docs](https://tryolabs.github.io/norfair/2.2/) y [filter.py](https://raw.githubusercontent.com/tryolabs/norfair/master/norfair/filter.py) (consultado 2026-11-20).
- BoxMOT requiere PyTorch y su guía asume un stack de deep learning; puede correr en CPU, pero no encaja en el `.venv` mínimo del dock — [BoxMOT](https://github.com/mikel-brostrom/boxmot) (consultado 2026-11-20).
- El detector tarda ~0,46 s/cuadro en la CPU del dock (~2 FPS); el tracker actual es una parte menor de ese tiempo — contexto verificado y `src/deteccion/detector.py`, líneas 63–79.

### Inferences

- El tracker actual recorre `P × D` pares y ordena; con ≤30 pistas y ≤30 detecciones son ~900 pares, trivial. Un húngaro O(n³) con n≤30 es <1 ms en Python puro; no justifica `scipy`.
- Mover el tracker a la PC implicaría enviar detecciones (pocas, baratas) o cuadros (caros) por la red; para el vídeo en vivo habría que duplicar el stream o proxificarlo. No compensa.
- **La estrategia de menor riesgo:** mantener el tracker en el dock, en Python 3.8, sin dependencias nuevas; si se quiere experimentar con ByteTrack/BoT-SORT/OC-SORT, hacerlo offline en la PC con clips grabados y luego portar solo la lógica que gane. Ese es también el camino para usar `supervision` o `boxmot` sin romper el dock.
- Si en el futuro se añade un detector GPU/TensorRT a ≥10 FPS, el tracker deja de ser el componente limitante y se puede reconsiderar un ByteTrack/BoT-SORT completo en el dock o en la PC.
- No conviene añadir `scipy` solo por el húngaro: suma tamaño, BLAS y mantenimiento offline; un húngaro de ~60 líneas es suficiente para n≤30.

### Gaps

- No se midió el tiempo real del tracker actual en el Orin; la estimación de <5 ms es analítica.
- No se evaluó si el detector ONNX puede correr en GPU/TensorRT en el dock; el contexto dice CPU a 0,46 s, pero no se exploró la aceleración.

## 7. Recomendación concreta y por fases para Sabueso

### Takeaway

No adoptar una librería completa. Evolucionar el tracker casero en tres fases: (0) medir una línea base, (1) mejorar asociación y ciclo de vida sin dependencias, (2) evaluar y contar por zona; dejar el Re-ID entre pasadas para un mapa métrico si hay pose. Reconsiderar ByteTrack/BoT-SORT/OC-SORT solo si el detector sube a ≥10 FPS o hay GPU.

### Cited Findings

- El tracker actual ya tiene las piezas correctas (predicción, votos de clase, confirmación, olvido, IDs) y una interfaz estable (`Seguido`) que usan el dibujo, el recorrido y la API — `src/seguimiento/rastreador.py`; `src/deteccion/detector.py`, líneas 81–98; `src/recorrido/__main__.py`, líneas 46–51.
- ByteTrack demuestra que la asociación en dos etapas por confianza mejora IDF1 1–10 puntos en 9 trackers — [ByteTrack, ECCV 2022](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf).
- OC-SORT demuestra que la corrección basada en observaciones mejora oclusiones y movimiento no lineal, a 700+ FPS CPU — [OC-SORT, arXiv:2203.14360](https://arxiv.org/abs/2203.14360).
- AgriSORT demuestra que un tracker de solo movimiento, con Kalman sin derivadas y compensación afín, supera a ByteTrack/BoT-SORT/OC-SORT en uva — [AgriSORT, arXiv:2309.13393](https://arxiv.org/abs/2309.13393).
- El paper de tomate muestra que ByteTrack logra 95.5% de precisión de conteo con RT-DETR y que los trackers sin ReID son más robustos al frame rate — [Qi et al., 2025](https://doi.org/10.1016/j.inpa.2025.02.005).
- GSD muestra que a FPS muy bajo los trackers de apariencia se degradan mucho y ByteTrack/OC-SORT son la mejor familia — [GSD, WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Wen_The_Growing_Strawberries_Dataset_Tracking_Multiple_Objects_With_Biological_Development_WACV_2024_paper.pdf).
- El mapa 4D con LiDAR+RGB alcanza 96.9% de conteo en manzanas, lo que respalda la vía métrica para identidad entre pasadas — [arXiv:2409.19786](https://arxiv.org/abs/2409.19786).

### Inferences

**Fase 0 — Instrumentar y medir la línea base (1–2 días).**
- Añadir un modo de depuración en `recorrido`/`transmision` que guarde, por análisis, el cuadro JPEG, las detecciones crudas y la salida del tracker en JSONL.
- Elegir 5–10 clips de 30–60 s (sol/sombra, racimo denso/ralo, robot rápido/lento) y contar a mano los frutos por zona.
- Calcular: MAE/RMSE/sesgo, duplicados, omisiones, IDSW/GT, IDs por fruto, ms/actualización y latencia.
- No cambiar el algoritmo todavía. Sin esta línea base no se puede atribuir ninguna mejora.

**Fase 1 — Mejoras baratas de asociación y ciclo de vida (2–4 días).**
- Sustituir el greedy por húngaro en Python puro (o por un greedy con resolución de conflictos); test unitario con dos frutos que se cruzan.
- Bajar el umbral del detector a ~0,3 y añadir asociación en dos etapas: altas ≥0,5 primero, bajas 0,3–0,5 después, solo contra pistas existentes; las bajas nunca crean pista.
- Gate por centro (0,6–0,8 lados), relación de tamaño (0,5–2,0) y límite absoluto en píxeles; eliminar el gate de 1,2 lados o hacerlo configurable.
- Ciclo de vida: tentativa (1 golpe) → confirmada (2–3) → perdida (10–15 análisis) → eliminada; solo las confirmadas cuentan. Mantener `min_golpes` y `max_perdidos` como configuración.
- Votos de clase ponderados por confianza; evitar que un fruto cambie de verde a maduro por un solo cuadro.
- Opcional (1 día): CMC global con fase de correlación sobre gris reducido (160×120) o flujo óptico disperso; trasladar todas las cajas predichas por el desplazamiento dominante y medir con/sin CMC.
- Tests: mantener `tests/test_seguimiento.py` y añadir casos de cruce, oclusión, falso positivo de dos cuadros, fruto que sale y vuelve, y traslación global.

**Fase 2 — Evaluación y conteo por zona (1 semana).**
- Etiquetar el set de validación (CVAT, formato MOT) sobre los cuadros exactos de 2 FPS.
- Calcular HOTA/IDF1/MOTA/IDSW/FM con TrackEval o motmetrics en la PC; calcular MAE/RMSE/sesgo/duplicados por zona.
- Ajustar umbrales y ciclo de vida en validación, no en test; separar por clip/día.
- Cambiar la agregación de la API para que el conteo entre recorridos no sume IDs: por zona, usar el máximo/mediana de la mejor pasada o un agregado diario; mostrar en la UI "frutos por zona" con la unidad correcta ("vistos en la pasada").
- Criterios de aceptación propuestos (a validar): tasa de duplicados <10%; MAE ≤2 frutos por zona; IDSW/GT <0,5; tracker <10 ms; FPS de análisis sin cambios (±5%).

**Fase 3 — Identidad entre pasadas (2–4 semanas, opcional).**
- Si hay pose/odometría: proyectar centros a coordenadas de hilera, agrupar a 10–15 cm y mantener un registro persistente de frutos; validar contra conteo manual en 2–3 pasadas.
- Si no hay pose: aceptar IDs nuevos por pasada y quedarse en el conteo por zona; no invertir en ReID de apariencia.
- Si se quiere apariencia: OSNet x0.25 en ONNX, por cultivo, con umbral conservador y solo como desempate después del filtro métrico; medir latencia en el Orin antes de comprometerse.

**Fase 4 — Reconsiderar librerías (condicional).**
- Si el detector pasa a ≥10 FPS o hay GPU: comparar en la PC, sobre los clips grabados, ByteTrack, OC-SORT, BoT-SORT, Deep OC-SORT y AgriSORT con el mismo detector y las mismas detecciones; adoptar solo si la mejora en HOTA/IDF1/duplicados justifica el coste.
- Si se adopta, hacerlo por porta de la lógica (sin `torch` en el dock) o ejecutando el tracker en la PC con detecciones por red; no meter `supervision`/`boxmot` en el `.venv` del dock.

**Qué medir antes/después (tabla de control):**

| Dimensión | Métrica | Antes | Después | Herramienta |
|---|---|---|---|---|
| Conteo | MAE/RMSE por zona | Línea base Fase 0 | Fase 2 | Script Python |
| Conteo | Sesgo (predicho − real) | Línea base | Fase 2 | Script Python |
| Duplicados | `IDs extra / frutos reales` | Línea base | Fase 1/2 | Script Python |
| Identidad | IDSW/GT, IDs por fruto | Línea base | Fase 1/2 | TrackEval/motmetrics |
| Tracking | HOTA, IDF1, MOTA | Línea base | Fase 2 | TrackEval |
| Runtime | ms/actualización, FPS análisis | Línea base | Cada fase | Logs del dock |
| Latencia | captura→caja en pantalla | Estimada | Medida | Logs + reloj |

### Gaps

- Los esfuerzos son estimaciones de planificación, no medidas de velocidad del equipo.
- No está garantizado que la Fase 1 alcance los criterios; depende de la calidad del detector y de la densidad de frutos.
- La Fase 3 requiere pose/odometría y calibración que el repositorio aún marca como pendientes.

## Fuentes consultadas

Todas las URLs se consultaron el 2026-11-20, salvo que se indique otra fecha de publicación.

**Trackers y benchmarks**

- Zhang et al., *ByteTrack: Multi-Object Tracking by Associating Every Detection Box*, ECCV 2022 — https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136820001.pdf
- Cao et al., *Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking*, arXiv:2203.14360 (v3 2023-03-16) — https://arxiv.org/abs/2203.14360
- Aharon, Orfaig y Bobrovsky, *BoT-SORT: Robust Associations Multi-Pedestrian Tracking*, arXiv:2206.14651 (2022-07-07) — https://arxiv.org/abs/2206.14651
- Maggiolino et al., *Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Re-Identification*, arXiv:2302.11813 (2023-02-23) — https://arxiv.org/abs/2302.11813
- Roboflow Trackers, *Tracker Comparison — MOT Benchmark Results* — https://trackers.roboflow.com/latest/evaluations/results/
- Roboflow Trackers, *SORT* — https://github.com/roboflow/trackers/blob/develop/docs/trackers/sort.md
- BoxMOT, *Compare Trackers and ReID* — https://mikel-brostrom.github.io/boxmot/guides/comparison/
- BoxMOT, repositorio — https://github.com/mikel-brostrom/boxmot
- Tryolabs, *Norfair 2.2 documentation* — https://tryolabs.github.io/norfair/2.2/
- Tryolabs, *Norfair `tracker.py`* — https://raw.githubusercontent.com/tryolabs/norfair/master/norfair/tracker.py
- Tryolabs, *Norfair `filter.py`* — https://raw.githubusercontent.com/tryolabs/norfair/master/norfair/filter.py
- Roboflow, *supervision `pyproject.toml`* — https://raw.githubusercontent.com/roboflow/supervision/develop/pyproject.toml
- Roboflow, *supervision README* — https://raw.githubusercontent.com/roboflow/supervision/develop/README.md
- Roboflow, *issue #2202: Unnecessary frame_rate-parameter in Byte Track* (2026-04-07) — https://github.com/roboflow/supervision/issues/2202
- Luiten et al., *HOTA: A Higher Order Metric for Evaluating Multi-object Tracking*, IJCV 2020 — https://link.springer.com/article/10.1007/s11263-020-01375-2

**Tracking agrícola y conteo de frutos**

- Saraceni et al., *AgriSORT: A Simple Online Real-time Tracking-by-Detection framework for robotics in precision agriculture*, ICRA 2024, arXiv:2309.13393 — https://arxiv.org/abs/2309.13393 ; PDF con Tabla II — https://arxiv.org/pdf/2309.13393v2.pdf
- Muzaddid, James y Beksi, *CropTrack: A Tracking with Re-Identification Framework for Precision Agriculture*, arXiv:2512.24838 — https://arxiv.org/html/2512.24838
- Zhang et al., *StableSort-CMC: A Tracking Algorithm for Robot Dog Based Orchard Fruit Counting*, IEEE CAC 2024 — https://doi.org/10.1109/cac63892.2024.10865478
- Gené-Mola et al., *Video-Based Fruit Detection and Tracking for Apple Counting and Mapping*, MetroAgriFor 2023 — https://doi.org/10.1109/metroagrifor58484.2023.10424135
- Qi et al., *Assessment of the tomato cluster yield estimation algorithms via tracking-by-detection approaches*, Information Processing in Agriculture, 2025 — https://doi.org/10.1016/j.inpa.2025.02.005
- Wen et al., *The Growing Strawberries Dataset: Tracking Multiple Objects With Biological Development Over an Extended Period*, WACV 2024 — https://openaccess.thecvf.com/content/WACV2024/papers/Wen_The_Growing_Strawberries_Dataset_Tracking_Multiple_Objects_With_Biological_Development_WACV_2024_paper.pdf
- *Strawberry detection and counting based on YOLOv7 pruning and information based tracking algorithm*, arXiv:2407.12614 — https://arxiv.org/pdf/2407.12614
- Wang et al., *Tomato Yield Estimation Using an Improved Lightweight YOLO11n Network and an Optimized Region Tracking-Counting Method*, Agriculture 2025 — https://www.mdpi.com/2077-0472/15/13/1353
- Lei et al., *Spatio-Temporal Metric-Semantic Mapping for Persistent Orchard Monitoring: Method and Dataset*, arXiv:2409.19786 (v3 2025-05-06) — https://arxiv.org/abs/2409.19786
- Saldanha et al., *How to rewrite the stars: Mapping your orchard over time through constellations of fruits*, arXiv:2602.04722 (2026-02-04) — https://arxiv.org/html/2602.04722
- Riccardi et al., *Fruit Tracking Over Time Using High-Precision Point Clouds*, ICRA 2023 — https://www.ipb.uni-bonn.de/pdfs/riccardi2023icra.pdf

**Baja tasa de FPS, cámara en movimiento y coste**

- Ji et al., *View-Centric Multi-Object Tracking with Homographic Matching in Moving UAV*, arXiv:2403.10830 — https://arxiv.org/html/2403.10830
- *Влияние частоты кадров и размера модели YOLOv12 на качество мультиобъектного сопровождения*, CyberLeninka (fuente secundaria, revisión no verificada) — https://cyberleninka.ru/article/n/vliyanie-chastoty-kadrov-i-razmera-modeli-yolov12-na-kachestvo-multiobektnogo-soprovozhdeniya
- *OSNet ReID in Python: Choosing a Variant, Exporting to ONNX, and Measuring CPU Latency* (blog, hardware Apple M4) — https://blog.aicu.life/posts/osnet-reid-python-onnx-cpu-benchmark/

**Código y documentación local**

- `src/seguimiento/rastreador.py` — predicción, IoU/distancia, greedy, ciclo de vida, conteo.
- `src/recorrido/__main__.py` — integración del tracker, capturas, limitación de IDs por recorrido.
- `src/transmision/__main__.py` — MJPEG, `/video?seguimiento=1`, `/estado`, `/seguimiento/reiniciar`.
- `src/deteccion/detector.py` — umbral 0,5, dibujo de cajas/IDs.
- `src/config.py` — `SEGUIMIENTO_MIN_GOLPES=2`, `SEGUIMIENTO_MAX_PERDIDOS=5`, `CAPTURA_ZONA_S=10`.
- `ui/api/almacenamiento.py` — `HALLAZGO = recorrido:seguimiento`, agregados por zona.
- `ui/web/src/paginas/Recorrido/EnVivo.tsx` — MJPEG y polling de `/estado` cada 1 s.
- `ui/web/src/api/tipos.ts` — contrato `EstadoSeguimiento`.
- `scripts/dock/requirements.txt` — Python 3.8, numpy 1.24.4, onnxruntime 1.18.1, sin scipy/torch.
- `tests/test_seguimiento.py` — pruebas existentes del tracker.

# roboflow/supervision en el dock del Unitree Go2: viabilidad, versiones y alternativas

> Contexto local (dado por el coordinador, no re-verificado aquí): Jetson Orin con JetPack 5.1.1 y Python 3.8; OpenCV con GStreamer y ONNX Runtime; Faster R-CNN ONNX a 1280 px, ~0,46 s/cuadro (~2 FPS); servidor MJPEG en Python puro; Flask + React/Vite; tracker casero en `src/seguimiento/rastreador.py` (SORT simplificado, IoU + distancia de centros + voto de clase + confirmación a los 2 golpes).
>
> Todos los datos de este documento se consultaron el **2026-11-20**. Las firmas y comportamientos marcados como "verificado en código" se leyeron del wheel `supervision-0.25.1-py3-none-any.whl` y del `pyproject.toml` de la rama `develop` (0.32.0), no de memoria.

---

## 1. Licencia exacta de supervision y de sus dependencias

### Takeaway
El núcleo de supervision es **MIT** y no hay ningún componente copyleft que obligue a publicar el código del robot. Los dos matices: los wheels de SciPy embeben `libgfortran` (GPL-3 con *GCC Runtime Library Exception*) y `libquadmath` (LGPL-2.1), que son bibliotecas de ejecución y no contaminan el código del usuario; y el paquete sucesor `trackers` —donde vive ByteTrack desde 0.31— es **Apache-2.0**, no MIT.

### Cited Findings
- `LICENSE.md` del sdist 0.25.1 dice literalmente "MIT License / Copyright (c) 2022 Roboflow"; la API de GitHub del repositorio también devuelve `license.spdx_id = MIT`, y PyPI expone `license_expression: MIT` desde 0.30.0 — [PyPI supervision 0.25.1](https://pypi.org/pypi/supervision/0.25.1/json) (consultado 2026-11-20); [API GitHub repo](https://api.github.com/repos/roboflow/supervision) (consultado 2026-11-20).
- Dependencias obligatorias de 0.25.1: `contourpy`, `defusedxml`, `matplotlib<3.8`, `numpy>=1.21.2`, `opencv-python>=4.5.5.64`, `pillow>=9.4`, `pyyaml>=5.3`, `requests>=2.26`, `scipy==1.10.0` (para Python <3.9), `tqdm>=4.62.3` — [PyPI supervision 0.25.1](https://pypi.org/pypi/supervision/0.25.1/json) (2026-11-20).
- `opencv-python` se declara con clasificador "License :: OSI Approved :: Apache Software License" — [PyPI opencv-python 4.10.0.84](https://pypi.org/pypi/opencv-python/4.10.0.84/json) (2026-11-20).
- El texto de licencia empaquetado en el wheel de SciPy incluye: `libgfortran` → "GPL-3.0-or-later WITH GCC-exception-3.1" y `libquadmath` → "LGPL-2.1-or-later"; son ficheros `.so` de ejecución, no código enlazado al proyecto — [PyPI scipy 1.10.0](https://pypi.org/pypi/scipy/1.10.0/json) (2026-11-20).
- El paquete `trackers` 2.7.0 (sucesor de `sv.ByteTrack`) es **Apache License 2.0** — [PyPI trackers](https://pypi.org/pypi/trackers/json) (2026-11-20).
- El ByteTrack original (`ifzhang/ByteTrack`) es **MIT**, 6.821 estrellas, último push 2024-06-19 — [API GitHub ByteTrack](https://api.github.com/repos/ifzhang/ByteTrack) (2026-11-20).
- BoxMOT (`26.0.0`) y Ultralytics (`8.4.216`) son **AGPL-3.0-or-later** — [PyPI boxmot](https://pypi.org/pypi/boxmot/json) y [PyPI ultralytics](https://pypi.org/pypi/ultralytics/json) (2026-11-20).

### Inferences
- Se puede usar, copiar y modificar supervision (y el código de ByteTrack) sin abrir el resto del proyecto, conservando el aviso de copyright MIT.
- El AGPL de BoxMOT/Ultralytics sí sería un problema real si el sistema se distribuye fuera del aula: obligaría a liberar el conjunto de la obra. Descartados por licencia, no solo por peso.

### Gaps
- No comprobé fichero a fichero las licencias de numpy, matplotlib, pillow, requests, pyyaml, tqdm y contourpy; sus metadatos de PyPI las declaran permisivas (BSD/PSF/MIT/Apache) y no apareció ninguna mención copyleft en el árbol `supervision/` del wheel.

---

## 2. Versión actual (2026), requisito de Python y última compatible con 3.8

### Takeaway
La última versión es **0.32.0 (2026-11-18)** y exige **Python >= 3.10**; además, desde **0.31.0 (2026-10-16)** el paquete **ya no incluye ningún tracker**: `sv.ByteTrack` fue eliminado y vive en el paquete aparte `trackers`. La última versión instalable en Python 3.8 es **0.25.1 (2024-12-13)**, casi dos años anterior.

### Cited Findings
- `requires_python` por release (PyPI): 0.25.1 → `>=3.8,<4.0` (2024-12-13); 0.26.0 → `>=3.9` (2025-07-16); 0.30.0 → `>=3.10` (2026-08-04); 0.32.0 → `>=3.10` (2026-11-18) — [PyPI supervision](https://pypi.org/pypi/supervision/json) y endpoints por versión (2026-11-20).
- `pyproject.toml` de 0.32.0: `requires-python = ">=3.10"`, `license = "MIT"`, dependencias `av>=14.2`, `defusedxml`, `matplotlib`, `numpy`, `pillow`, `pydeprecate`, `pyyaml`, `requests`, `scipy`, `tqdm` — [pyproject.toml develop](https://raw.githubusercontent.com/roboflow/supervision/develop/pyproject.toml) (2026-11-20).
- `av 14.2.0` exige `requires_python: >=3.9`, así que las versiones de supervision que dependen de PyAV (0.30+) son doblemente incompatibles con 3.8 — [PyPI av 14.2.0](https://pypi.org/pypi/av/14.2.0/json) (2026-11-20).
- Notas de la release 0.31.0: "`sv.ByteTrack` with the `supervision.tracker` package … are gone; the Migration guide has the swaps" y la tabla de reemplazo indica `ByteTrackTracker` del paquete `trackers` (`pip install trackers`), con `update()` en vez de `update_with_detections()` — [Release 0.31.0](https://api.github.com/repos/roboflow/supervision/releases/tags/0.31.0) (publicada 2026-10-16).
- Notas de la release 0.30.0: "Python 3.9 support is dropped - 3.10 is now the minimum"; además OpenCV deja de instalarse por defecto y `av>=14.2` pasa a ser dependencia obligatoria — [Release 0.30.0](https://api.github.com/repos/roboflow/supervision/releases/tags/0.30.0) (publicada 2026-08-04).
- Inspección de los wheels publicados: 0.26.0, 0.27.0 y 0.30.0 contienen `supervision/tracker/byte_tracker/*` (7 ficheros); 0.31.0 y 0.32.0 contienen **0** ficheros de tracker — descarga y listado de `supervision-*.whl` desde PyPI (2026-11-20).
- El `__init__.py` de 0.32.0 no exporta `ByteTrack` ni ningún tracker, y no existe `sv.OCSort` — [src/supervision/__init__.py @0.32.0](https://raw.githubusercontent.com/roboflow/supervision/0.32.0/src/supervision/__init__.py) (2026-11-20).

### Qué se pierde quedándose en 0.25.1
| Capacidad | Versión en que llega | ¿Disponible en 0.25.1? |
|---|---|---|
| ByteTrack estable con `external_track_id` corregido (#1364) | 2024-07-15 | Sí (posterior a 0.25.1) |
| `ByteTrack` deja de mutar el `Detections` de entrada y endurece casos límite (#2413) | 0.30.0 (2026-08-04) | **No** |
| Corrección de reutilización de `tracker_id` entre clases (#1868) | 2025-07-03 | **No** |
| `CameraMotionCompensator` para cámara en movimiento (#2009) | 2026 (PR creado 2025-11-06) | **No** |
| Backend sin OpenCV (`_cv2`, corre sin wheel de cv2) | 0.30.0 | **No** |
| Correcciones de `PolygonZone` con anclas negativas (#2924) y de `DetectionsSmoother` (#2925) | 2026-11-10 | **No** |
| `OCSort` / otros trackers | — | **Nunca existió en supervision** |

Fuentes de la tabla: releases 0.30.0 y 0.31.0 ya citadas; [issue #1868](https://github.com/roboflow/supervision/issues/1868) (2025-07-03); [PR #2009](https://github.com/roboflow/supervision/pull/2009) (2025-11-06); [issue #2924](https://github.com/roboflow/supervision/issues/2924) e [issue #2925](https://github.com/roboflow/supervision/issues/2925) (2026-11-10).

### Inferences
- En el dock no hay elección real: o 0.25.1 o nada. Y 0.25.1 es una rama muerta: no recibirá los arreglos de 2025-2026 porque el proyecto ya declaró 3.8 fuera de soporte.
- Python 3.8 llegó a fin de vida en octubre de 2024; el ecosistema (supervision, PyAV, NumPy 2, `trackers`) ha virado a 3.9/3.10. JetPack 5.1.1 ancla el robot a una versión que ya nadie testea.

### Gaps
- No verifiqué si existe alguna build no oficial de supervision 0.26+ para 3.8 (no la habría en PyPI, y compilar a mano no evita el `requires-python` del resolvedor sin `--ignore-requires-python`).

---

## 3. API real: nombres y firmas verificados

### Takeaway
El subconjunto útil para Sabueso es pequeño y estable: `sv.Detections` (dataclass), `sv.ByteTrack` (solo en ≤0.30), `BoxAnnotator`, `LabelAnnotator`, `TraceAnnotator`, `HeatMapAnnotator`, `PolygonZone`/`PolygonZoneAnnotator`, `VideoInfo`/`VideoSink`. **No hay** `sv.OCSort`, **no hay** cargador ONNX y **no hay** `from_onnx`: las detecciones se construyen a mano.

### Cited Findings
- `Detections` es un dataclass con exactamente estos campos: `xyxy: np.ndarray`, `mask: Optional[np.ndarray] = None`, `confidence`, `class_id`, `tracker_id`, `data: Dict[str, Union[np.ndarray, List]]`, `metadata: Dict[str, Any]` — verificado en `supervision/detection/core.py` del wheel 0.25.1 (2026-11-20).
- Firma de `ByteTrack.__init__`: `track_activation_threshold=0.25`, `lost_track_buffer=30`, `minimum_matching_threshold=0.8`, `frame_rate=30`, `minimum_consecutive_frames=1`; el docstring describe cada parámetro — verificado en `supervision/tracker/byte_tracker/core.py` (wheel 0.25.1).
- `update_with_detections(detections)` construye el tensor con `np.hstack((detections.xyxy, detections.confidence[:, np.newaxis]))`, es decir **`confidence` es obligatorio** (si es `None`, falla) — verificado en el mismo fichero.
- `BoxAnnotator(color=ColorPalette.DEFAULT, thickness=2, color_lookup=ColorLookup.CLASS)`; `LabelAnnotator(color, text_color, text_scale=0.5, text_thickness=1, text_padding=10, text_position=Position.TOP_LEFT, color_lookup, border_radius=0, smart_position=False)`; `TraceAnnotator(color, position=Position.CENTER, trace_length=30, thickness=2, color_lookup)`; `HeatMapAnnotator(position=Position.BOTTOM_CENTER, opacity=0.2, radius=40, kernel_size=25, top_hue=0, low_hue=125)` — verificado en `supervision/annotators/core.py` (wheel 0.25.1).
- `VideoSink(target_path, video_info, codec="mp4v")` escribe con `cv2.VideoWriter`; `VideoInfo` es un dataclass con `width`, `height`, `fps`, `total_frames` y constructor `from_video_path` — verificado en `supervision/utils/video.py` (wheel 0.25.1).
- `PolygonZone` existe con `polygon`, `triggering_anchors` y `frame_resolution_wh`, y **depende de `tracker_id`** (su docstring lo advierte) — verificado en `supervision/detection/tools/polygon_zone.py` (wheel 0.25.1).
- No hay ningún `class OCSort` ni `sv.OCSort`: el directorio `supervision/tracker/` de 0.25.1 solo contiene `byte_tracker/`, y el `__init__.py` de 0.32.0 no exporta trackers — verificado por listado del wheel y por el `__init__.py` de 0.32.0.

### Inferences
- Integrar el detector propio es trivial y no requiere ningún *connector*: basta `sv.Detections(xyxy=..., confidence=..., class_id=...)`. Eso es una ventaja real frente a librerías acopladas a Ultralytics.
- `update_with_detections` **devuelve solo las detecciones emparejadas** (`detections[detections.tracker_id != -1]`), verificado en el código. Si se usa tal cual, los frutos que el tracker no empareja desaparecen del frame anotado; para dibujar todo hay que conservar la lista original y cruzar por índice o por IoU.
- `VideoSink` no sirve para MJPEG: escribe a fichero con `VideoWriter`. Para el streaming actual no aporta nada; el frame anotado es simplemente un `np.ndarray` que puede ir al generador MJPEG.

### Gaps
- No encontré documentación versionada de la API de 0.25.1 (`https://supervision.roboflow.com/0.25.1/trackers/` devuelve 404), así que las firmas se citan del código del wheel, que es la fuente primaria.

---

## 4. Calidad del ByteTrack de supervision

### Takeaway
Sí incluye Kalman completo (estado 8D, velocidad constante) y la asociación en dos etapas del paper, y es funcionalmente equivalente al ByteTrack oficial. Pero **no es el tracker adecuado para este robot**: devuelve cajas *predichas* por el Kalman (no las del detector), no tiene compensación de movimiento de cámara en 0.25.1, no hace voto de clase, y su ventana de "perdido" se encoge de forma contraintuitiva a 2 FPS.

### Cited Findings
- `kalman_filter.py` (205 líneas) implementa el estado `x, y, a, h, vx, vy, va, vh` con modelo de velocidad constante y observación lineal; usa `scipy.linalg` — verificado en el wheel 0.25.1.
- La asociación es la de ByteTrack: primer paso con cajas de score alto (`scores > track_activation_threshold`) y segundo paso con cajas de score bajo (`0.1 < score < track_activation_threshold`), más `fuse_score` — verificado en `byte_tracker/core.py` y `matching.py` (wheel 0.25.1).
- ByteTrack original: MIT, paper "ByteTrack: Multi-Object Tracking by Associating Every Detection Box" (ECCV 2022, arXiv:2110.06864); el repo tiene 6.821 estrellas y sigue sin archivarse — [API GitHub ByteTrack](https://api.github.com/repos/ifzhang/ByteTrack) (2026-11-20). *(El paper no se descargó en esta sesión; se cita como referencia bibliográfica, no como dato verificado.)*
- El propio maintainer reconoce el efecto de la caja predicha: ante un vídeo con cámara en movimiento, SkalskiP responde "In general, the ByteTrack returns a prediction of the new location […] I don't like it either" — [issue #743](https://github.com/roboflow/supervision/issues/743) (2024-01-18).
- Bug de IDs saltados en la rama 0.25.x: un colaborador indica "there is a small bug in supervision that makes the tracker_id's skip several numbers. This can be solved by using `minimum_consecutive_frames=2` for now" — [issue #1320](https://github.com/roboflow/supervision/issues/1320) (2024-07-01, sigue abierto a 2024-09-26).
- La compensación de movimiento de cámara (`CameraMotionCompensator`) se propone en 2025 y no llega a la rama 3.8: el PR describe que "camera movement (panning, shaking, etc.) degrades tracker accuracy, leading to ID switches and lost tracks" — [PR #2009](https://github.com/roboflow/supervision/pull/2009) (2025-11-06).
- Cálculo de la ventana de pérdida en el código: `self.max_time_lost = int(frame_rate / 30.0 * lost_track_buffer)`. Con `frame_rate=2` y `lost_track_buffer=30` el resultado es **2 fotogramas** (~1 s a 2 FPS) — verificado en `byte_tracker/core.py` (wheel 0.25.1).

### Inferences
- A 2 FPS el Kalman de velocidad constante con `dt=1` por fotograma es casi inútil: entre dos análisis el fruto puede desplazarse más de lo que el modelo predice, y la corrección llega tarde. La ventaja de ByteTrack aquí no es el Kalman, sino la **segunda asociación con detecciones de baja confianza**, que evita perder un fruto cuando el detector baja de 0,5 puntualmente.
- `frame_rate` hay que pasarlo como **30**, no como 2, si se quiere conservar el buffer en fotogramas; o bien `frame_rate=2, lost_track_buffer=450`. Es una trampa de configuración documentada solo en el código.
- Con cámara en movimiento (el Go2 se desplaza), ByteTrack 0.25.1 no tiene CMC: los IDs cambiarán al panear. El tracker casero, que asocia por IoU + distancia de centros relativa, es más tolerante a ese caso porque no arrastra una caja predicha.
- El `minimum_consecutive_frames=1` por defecto asigna ID en el primer fotograma, justo lo contrario del `min_golpes=2` actual: un falso positivo de un cuadro consumiría número. Habría que ponerlo a 2 y asumir el bug de IDs saltados de #1320.

### Gaps
- No hay ningún benchmark público de ByteTrack de supervision a 2 FPS ni con cámara en movimiento; las conclusiones anteriores son análisis del código y de los issues, no mediciones.

---

## 5. Rendimiento y convivencia con el entorno del dock

### Takeaway
No pude medir en esta sesión (la máquina no tiene Python ni hay Jetson disponible), así que las cifras de FPS son inferencias del código, no medidas. Lo que sí está verificado es el coste de instalación: **~98 MB de wheels** solo para opencv+scipy+numpy+matplotlib+pillow en aarch64/cp38, y un riesgo alto de romper el `cv2` con GStreamer de JetPack si se instala con `pip install supervision`.

### Cited Findings
- Tamaños de wheel para `cp38`/`aarch64`: `opencv-python 4.10.0.84` = **39,8 MB** (`cp37-abi3-manylinux2014_aarch64`), `scipy 1.10.0` = **29,6 MB**, `numpy 1.24.4` = **13,4 MB**, `matplotlib 3.7.5` = **10,8 MB**, `pillow 10.4.0` = **4,1 MB** — [PyPI opencv-python 4.10.0.84](https://pypi.org/pypi/opencv-python/4.10.0.84/json), [scipy 1.10.0](https://pypi.org/pypi/scipy/1.10.0/json), [numpy 1.24.4](https://pypi.org/pypi/numpy/1.24.4/json), [matplotlib 3.7.5](https://pypi.org/pypi/matplotlib/3.7.5/json), [pillow 10.4.0](https://pypi.org/pypi/pillow/10.4.0/json) (2026-11-20).
- Los wheels de `opencv-python` son "Pre-built CPU-only OpenCV packages"; para módulos adicionales (el README menciona CUDA) hay que compilar a mano — [README de opencv-python](https://github.com/opencv/opencv-python/) (consultado 2026-11-20).
- Foro oficial de OpenCV, Jetson Orin Nano con JetPack 6.1: dentro de un venv con OpenCV instalado por pip, "GStreamer is not recognized by OpenCV"; la respuesta es "yes. there's your problem" — [forum.opencv.org](https://forum.opencv.org/t/gstreamer-issue-with-opencv-in-virtual-environment-on-jetson-orin-nano-jetpack-6-1/19666) (2025-01-02).
- `supervision/draw/color.py` hace `import matplotlib.pyplot as plt` en la cabecera, y `supervision/__init__.py` importa `from supervision.draw.color import Color, ColorPalette`: **`import supervision` carga matplotlib.pyplot siempre**, aunque solo se use ByteTrack — verificado en el wheel 0.25.1 (2026-11-20).
- El único issue etiquetado/relacionado con Jetson en el repo es #550, cerrado, sobre un `AttributeError: partially initialized module 'cv2'` por import circular — [issue #550](https://github.com/roboflow/supervision/issues/550) (2023-10-27).

### Inferences
- **Riesgo principal, no el FPS**: `pip install supervision==0.25.1` arrastra `opencv-python`, que se instala en `site-packages` y **sombrea** el `cv2` de JetPack (el que tiene GStreamer y los bindings de NVIDIA). El resultado típico es que `cv2.VideoCapture("nvarguscamerasrc ! ...")` deja de abrir la cámara. Mitigación obligatoria: `pip install --no-deps supervision==0.25.1` e instalar a mano solo lo necesario.
- `matplotlib` no es opcional en 0.25.1: se importa al cargar el paquete. Son ~11 MB de wheel y decenas de MB de RSS y tiempo de arranque en ARM, a cambio de nada si solo se quiere el tracker. Otro argumento para copiar el algoritmo en vez de instalar la librería.
- `scipy` (29,6 MB) solo se usa para `scipy.linalg.cho_solve` en el Kalman y `linear_sum_assignment` en el emparejamiento. Se puede sustituir por `numpy.linalg.solve` y `lap` (BSD-2, wheel de ~1 MB) o por un greedy, y ahorrar la dependencia entera.
- Coste esperado de los anotadores a 1280×720 y decenas de cajas: `BoxAnnotator`/`LabelAnnotator` son llamadas `cv2.rectangle`/`putText` por caja (del orden de 1-3 ms en x86, probablemente 3-10 ms en ARM); `HeatMapAnnotator` es el caro porque acumula un `float32` de frame completo, aplica `GaussianBlur` y colormap cada fotograma (varios ms a decenas de ms). **Inferencia, no medición.**
- El tracker en sí es despreciable a 2 FPS: Kalman 8×8 por pista y un Hungarian sobre decenas de cajas; incluso en ARM queda por debajo de 1-2 ms. El cuello sigue siendo el detector (0,46 s).

### Gaps
- Sin medición real de FPS/RSS ni en x86 ni en Jetson. Queda pendiente un benchmark con un vídeo grabado y `time.perf_counter()` alrededor de `annotate()` y `update_with_detections()`.
- No verifiqué la versión de numpy que trae JetPack 5.1.1, así que el riesgo de que el resolvedor actualice numpy y rompa `onnxruntime-gpu`/torch es una hipótesis razonable, no un hecho comprobado.

---

## 6. Ejemplos oficiales: ONNX Runtime, MJPEG, Flask

### Takeaway
No hay ningún ejemplo oficial de ONNX Runtime ni de MJPEG/Flask. Los ejemplos del repo son todos Ultralytics/Inference + `VideoSink` a fichero. La integración con ONNX es, eso sí, trivial, porque `Detections` se construye con arrays.

### Cited Findings
- Directorios de `examples/` en 0.32.0: `compact_mask`, `count_people_in_zone`, `depth_showcase`, `heatmap_and_track`, `speed_estimation`, `time_in_zone`, `tracking`, `traffic_analysis`; **ningún path contiene "onnx"** — [árbol del repo @0.32.0](https://api.github.com/repos/roboflow/supervision/git/trees/0.32.0?recursive=1) (2026-11-20).
- El docstring de `update_with_detections` ejemplifica con `ultralytics.YOLO`, no con ONNX — verificado en `byte_tracker/core.py` (wheel 0.25.1).
- `Detections` acepta `xyxy`, `confidence` y `class_id` como arrays de NumPy, que es exactamente lo que devuelve un `InferenceSession.run` de ONNX Runtime — verificado en `detection/core.py` (wheel 0.25.1).

### Inferences
- La integración real cabe en 6 líneas:
  ```python
  import numpy as np, supervision as sv
  dets = sv.Detections(
      xyxy=boxes.astype(np.float32),        # (N, 4) en píxeles
      confidence=scores.astype(np.float32), # (N,)
      class_id=labels.astype(int),          # (N,)
  )
  dets = sv.ByteTrack(frame_rate=30, minimum_consecutive_frames=2).update_with_detections(dets)
  ```
- Para MJPEG no hace falta nada de supervision: el frame anotado (`np.ndarray` BGR) se codifica con `cv2.imencode('.jpg', frame)` en el generador existente. `VideoSink` solo aplica a ficheros.
- Flask no aparece en ningún ejemplo; no hay acoplamiento, la librería es síncrona y sin estado global (salvo el tracker), así que convivir con Flask es un no-problema.

### Gaps
- No encontré ejemplos de la comunidad con ONNX Runtime + supervision que aporten código verificado; solo el patrón genérico de construir `Detections`.

---

## 7. Evidencia comunitaria: actividad, issues y quejas

### Takeaway
El proyecto está muy vivo (51.676 estrellas, ~316.000 descargas/semana, releases semanales en 2026), pero esa actividad **no beneficia a la rama 3.8**. Los problemas de tracking reportados son puntuales y en su mayoría corregidos después de 0.25.1, es decir, justo en la versión que el robot podría usar.

### Cited Findings
- Repositorio: 51.676 estrellas, 4.959 forks, 118 issues abiertos, último push 2026-11-19, licencia MIT — [API GitHub](https://api.github.com/repos/roboflow/supervision) (2026-11-20).
- Descargas PyPI: 52.224 (último día), 316.236 (última semana), 1.392.382 (último mes) — [pypistats.org/api/packages/supervision/recent](https://pypistats.org/api/packages/supervision/recent) (2026-11-20).
- Búsqueda en issues por "jetson": **1 resultado**, #550 (2023-10-27, cerrado, import circular de cv2) — [búsqueda GitHub](https://github.com/roboflow/supervision/issues?q=jetson) (2026-11-20).
- Búsqueda por "python 3.8": 34 resultados, los más recientes son bumps de dependencias, no bugs de compatibilidad — [búsqueda GitHub](https://github.com/roboflow/supervision/issues?q=%22python+3.8%22) (2026-11-20).
- Búsqueda por "arm64 OR aarch64": 42 resultados, ninguno de ellos un fallo específico de ARM (son coincidencias en cuerpos de issues sobre máscaras y métricas) — [búsqueda GitHub](https://github.com/roboflow/supervision/issues?q=arm64) (2026-11-20).
- IDs: #1320 (2024-07-01, abierto) por IDs saltados; #1364 "Fix external track ids" (2024-07-15, cerrado); #1868 "fix(line_zone): tracker-id reuse across classes" (2025-07-03) — [issue #1320](https://github.com/roboflow/supervision/issues/1320), [issue #1364](https://github.com/roboflow/supervision/issues/1364), [issue #1868](https://github.com/roboflow/supervision/issues/1868).
- Tutorial de YouTube que usa YOLOv8 + ByteTrack + supervision para conteo (canal DSwithBappy), sin fecha visible en el resultado y sin benchmark — [youtube.com/watch?v=75ET6mmDL14](https://www.youtube.com/watch?v=75ET6mmDL14) (consultado 2026-11-20).

### Inferences
- Las quejas por IDs son **puntuales y con causa conocida** (bug de contador, reutilización entre clases), no un defecto sistémico del algoritmo. Pero la mayoría de los arreglos son posteriores a 0.25.1: en el dock se sufrirían sin remedio.
- La ausencia de issues de Jetson/ARM no significa que funcione: significa que casi nadie lo usa allí. El silencio no es evidencia de compatibilidad.

### Gaps
- No encontré ningún hilo de Reddit con datos concretos (solo results genéricos); la evidencia social se limita a YouTube y a GitHub.
- No hay ningún benchmark publicado de FPS de los anotadores; las cifras de la sección 5 son inferencias.

---

## 8. Alternativas: tabla comparativa

### Takeaway
Solo dos opciones son viables en Python 3.8: **norfair** (BSD-3, mantenido) y **motpy** (MIT, abandonado desde 2021). Para el caso concreto de Sabueso, la mejor relación coste/beneficio es **copiar el ByteTrack MIT** (~900 líneas) y quitarle scipy, no añadir una dependencia.

### Cited Findings
| Proyecto | Versión (fecha) | Licencia | Python | Dependencias clave | Trackers | Mantenimiento | ¿Dock 3.8? |
|---|---|---|---|---|---|---|---|
| supervision | 0.32.0 (2026-11-18) | MIT | >=3.10 | av, numpy, scipy, matplotlib, pillow, requests | **ninguno** (ByteTrack salió en 0.31) | Muy activo | No |
| supervision | 0.25.1 (2024-12-13) | MIT | >=3.8,<4.0 | opencv-python, numpy, scipy==1.10.0, matplotlib<3.8, pillow, pyyaml, requests, tqdm, defusedxml, contourpy | ByteTrack | Rama muerta | Sí, con `--no-deps` |
| trackers | 2.7.0 (2026-11-05) | Apache-2.0 | >=3.10 | numpy>=2, supervision>=0.31, scipy>=1.13, opencv>=4.8, rich, jsonargparse | ByteTrack + CMC | Activo | No |
| boxmot | 26.0.0 (2026-10-27) | **AGPL-3.0** | >=3.10 | numpy>=2.2, filterpy, lapcpp, gdown, huggingface-hub | ByteTrack, BoT-SORT, OC-SORT, DeepOCSORT, StrongSORT… | Muy activo (150 releases) | No |
| norfair | 2.3.0 (2025-04-30) | BSD-3 | >=3.8 | filterpy, rich, scipy, numpy<2 | Tracker propio con Kalman (sin ByteTrack) | Activo | **Sí** |
| motpy | 0.0.10 (2021-09-22) | MIT | >3.6 | numpy, scipy, filterpy | Kalman + Hungarian multiobjeto | Abandonado | Sí |
| filterpy | 2.0.0 | MIT | — | numpy, scipy, matplotlib | Solo Kalman, sin asociación | Estable | Sí |
| lap | 0.5.14 | BSD-2 | >=3.7 | numpy>=1.21.6 | Solo asignación (Hungarian) | Activo | Sí |
| Ultralytics | 8.4.216 | **AGPL-3.0** | >=3.8 | torch, opencv, matplotlib, pillow… | ByteTrack, BoT-SORT | Muy activo | Sí, pero AGPL y pesado |
| Tracker casero | — | propio | 3.8 | ninguna | SORT simplificado + voto de clase | Propio | Sí |

Fuentes: [PyPI supervision](https://pypi.org/pypi/supervision/json), [PyPI trackers](https://pypi.org/pypi/trackers/json), [PyPI boxmot](https://pypi.org/pypi/boxmot/json), [PyPI norfair](https://pypi.org/pypi/norfair/json), [PyPI motpy](https://pypi.org/pypi/motpy/json), [PyPI filterpy](https://pypi.org/pypi/filterpy/json), [PyPI lap](https://pypi.org/pypi/lap/json), [PyPI ultralytics](https://pypi.org/pypi/ultralytics/json) (todas consultadas 2026-11-20). Fechas de primera/última release obtenidas de los mismos endpoints: motpy 2020-01-08 → 2021-09-22 (5 releases); norfair 2020-08-04 → 2025-04-30 (17 releases); boxmot 2023-05-22 → 2026-10-27 (150 releases).

### Inferences
- **BoxMOT queda descartado por licencia** (AGPL) antes incluso de evaluar su rendimiento, y además exige Python 3.10 y numpy 2.
- **Norfair** es la única alternativa "de librería" que corre en 3.8 sin trucos, pero no implementa ByteTrack: habría que escribir la función de distancia y la asociación de baja confianza a mano, con lo que se acaba en el mismo sitio que copiando ByteTrack, con una dependencia más.
- **motpy** está congelado desde 2021 y su API es de juguete para producción.
- `lap` (BSD-2, ~1 MB) es la pieza que permite eliminar scipy del port de ByteTrack: sustituye `linear_sum_assignment` con el mismo algoritmo, más rápido.

### Gaps
- No evalué la calidad de tracking de norfair/motpy con datos reales del invernadero; la comparación es de coste de integración y mantenimiento, no de precisión.

---

## 9. Veredicto y planes

### Takeaway
**No introducir supervision en el dock.** **Parcial en la PC de la API**, y solo como herramienta offline de experimentación/visualización, nunca como dependencia del servicio. Lo que aporta ByteTrack sobre el tracker casero es la segunda asociación con detecciones de baja confianza; eso se copia en ~900 líneas MIT y se adapta, sin arrastrar OpenCV, SciPy ni matplotlib al robot.

### Cited Findings
- La única versión instalable en 3.8 (0.25.1) exige `opencv-python>=4.5.5.64`, y el `cv2` de pip no trae GStreamer en Jetson — [PyPI supervision 0.25.1](https://pypi.org/pypi/supervision/0.25.1/json); [forum.opencv.org](https://forum.opencv.org/t/gstreamer-issue-with-opencv-in-virtual-environment-on-jetson-orin-nano-jetpack-6-1/19666) (2025-01-02).
- `import supervision` carga `matplotlib.pyplot` por diseño en 0.25.1 — verificado en `supervision/draw/color.py` y `supervision/__init__.py` del wheel.
- ByteTrack 0.25.1 no tiene compensación de movimiento de cámara; se añadió en 2026 — [PR #2009](https://github.com/roboflow/supervision/pull/2009) (2025-11-06).
- El maintainer reconoce que el tracker devuelve la caja predicha por el Kalman y no le gusta el efecto — [issue #743](https://github.com/roboflow/supervision/issues/743) (2024-01-18).
- Los IDs saltados en 0.25.x están reportados y sin arreglar en esa rama — [issue #1320](https://github.com/roboflow/supervision/issues/1320) (2024-07-01).
- El código de ByteTrack es MIT, 5 ficheros (`core.py` 386 líneas, `kalman_filter.py` 205, `matching.py` 69, más `single_object_track.py` y `utils.py`) — verificado en el wheel 0.25.1.

### Inferences
- **Qué se gana** copiando ByteTrack: asociación en dos etapas (recupera frutos con confianza baja puntual), un Kalman que se puede desactivar o limitar a predecir posición (no tamaño), y un contador de IDs probado. Nada de eso justifica 100 MB de wheels ni el riesgo de romper GStreamer.
- **Qué se arriesga** instalándolo: perder la cámara por el `cv2` de pip, actualizar numpy y romper `onnxruntime-gpu`, +40 MB de RSS por matplotlib, y quedarse en una rama sin arreglos. El riesgo supera con creces la ganancia.
- **Qué no se gana**: ni mejor detector, ni más FPS, ni robustez ante cámara en movimiento. ByteTrack no resuelve el problema real del Go2, que es que la cámara se mueve y solo hay 2 FPS.
- En la PC de la API (x86, Python moderno) sí tiene sentido para **offline**: anotar clips, generar heatmaps y comparar trackers con `sv.HeatMapAnnotator`, `sv.PolygonZone` y `sv.metrics`. Allí el coste es irrelevante y la licencia MIT es limpia.

### Plan de integración mínimo (si se decide probar)

**Fase 0 — línea base (0,5 días).** Grabar 3 clips de 60 s con el robot en movimiento y volcar por frame: `xyxy`, `score`, `class_id` a `.npz`. Medir con el tracker actual: número de IDs, IDs por fruto real, fotogramas con ID perdido y FPS del bucle de seguimiento.

**Fase 1 — comparación offline, sin tocar el robot (1 día).** En la PC, en un venv aparte con Python ≥3.10:
```bash
python -m venv .venv-sv && .venv-sv/bin/pip install "supervision==0.32.0"
```
Cargar los `.npz`, construir `sv.Detections` y comparar `ByteTrack(frame_rate=30, minimum_consecutive_frames=2, lost_track_buffer=30)` contra el tracker casero con el mismo clip. Criterio de éxito: **≥20 % menos de ID switches y ≥20 % menos de fragmentaciones**, sin perder frutos confirmados.

**Fase 2 — port al repo, solo si la fase 1 gana (1-2 días).** Copiar los 5 ficheros de `supervision/tracker/byte_tracker/` a `src/seguimiento/byte_track/` con su cabecera MIT y el `LICENSE.md` de attribution. Cambios:
1. `kalman_filter.py`: `scipy.linalg.cho_solve` → `np.linalg.solve`.
2. `matching.py`: `scipy.optimize.linear_sum_assignment` → `lap.lapjv` (o greedy si hay <50 cajas).
3. Sustituir `from supervision.detection.core import Detections` por un adaptador local (`xyxy`, `confidence`, `class_id`, `tracker_id`).
4. Envolverlo en una clase con la misma interfaz que `Rastreador.actualizar(detecciones) -> [Seguido]`, conservando el voto de clase y `min_golpes=2` **fuera** del tracker.

**Fase 3 — sombra en el robot (1 día).** Variable de entorno `SABUESO_TRACKER=casero|byte_track`; ejecutar ambos en paralelo sobre el mismo stream, registrar IDs y comparar. El casero sigue siendo el que dibuja hasta que la comparación sea concluyente.

### Plan de salida
- La interfaz `actualizar(detecciones) -> [Seguido]` no cambia: volver al casero es poner `SABUESO_TRACKER=casero` y reiniciar el servicio.
- No instalar nada en el entorno del dock: el port son ficheros dentro de `src/seguimiento/`, sin `pip install`, así que no hay nada que desinstalar ni riesgo de dejar el `cv2` roto.
- Si se optara por la vía de instalar 0.25.1: hacerlo en un venv aislado con `--no-deps`, `PIP_REQUIRE_VIRTUALENV=1`, y snapshot previo de la OVA; criterio de aborto inmediato si `python -c "import cv2; print(cv2.getBuildInformation())"` deja de listar GStreamer.
- Criterios de aborto adicionales: RSS del proceso +50 MB, FPS del bucle < 2, o cualquier ID duplicado en un fruto ya contado.

### Gaps
- El plan no está ejecutado: no hay medición de la línea base ni comparación real entre trackers. Los umbrales (20 %, 50 MB) son propuestas de aceptación, no resultados.
- No se evaluó si el detector actual (Faster R-CNN a 1280) da suficientes detecciones de confianza media-baja como para que la segunda etapa de ByteTrack aporte algo; si todas las detecciones están por encima de 0,5, la ganancia será menor de lo esperado.

---

## Fuentes

Todas consultadas el **2026-11-20**.

1. PyPI — supervision (todas las versiones y metadatos): https://pypi.org/pypi/supervision/json
2. PyPI — supervision 0.25.1: https://pypi.org/pypi/supervision/0.25.1/json
3. PyPI — supervision 0.26.0: https://pypi.org/pypi/supervision/0.26.0/json
4. PyPI — supervision 0.30.0: https://pypi.org/pypi/supervision/0.30.0/json
5. pyproject.toml de supervision (rama develop, 0.32.0): https://raw.githubusercontent.com/roboflow/supervision/develop/pyproject.toml
6. `__init__.py` de supervision 0.32.0: https://raw.githubusercontent.com/roboflow/supervision/0.32.0/src/supervision/__init__.py
7. Release 0.31.0 (2026-10-16): https://api.github.com/repos/roboflow/supervision/releases/tags/0.31.0
8. Release 0.30.0 (2026-08-04): https://api.github.com/repos/roboflow/supervision/releases/tags/0.30.0
9. Repositorio supervision (estrellas, issues, licencia): https://api.github.com/repos/roboflow/supervision
10. Árbol de ficheros 0.32.0 (ejemplos, ausencia de tracker y de onnx): https://api.github.com/repos/roboflow/supervision/git/trees/0.32.0?recursive=1
11. Issue #743 — ByteTrack con cámara en movimiento (2024-01-18): https://github.com/roboflow/supervision/issues/743
12. Issue #1320 — IDs saltados con ByteTrack (2024-07-01): https://github.com/roboflow/supervision/issues/1320
13. Issue #1364 — fix external track ids (2024-07-15): https://github.com/roboflow/supervision/issues/1364
14. Issue #1868 — tracker-id reuse across classes (2025-07-03): https://github.com/roboflow/supervision/issues/1868
15. Issue #550 — único issue relacionado con Jetson (2023-10-27): https://github.com/roboflow/supervision/issues/550
16. Issue #2924 — PolygonZone, anclas negativas (2026-11-10): https://github.com/roboflow/supervision/issues/2924
17. Issue #2925 — DetectionsSmoother (2026-11-10): https://github.com/roboflow/supervision/issues/2925
18. PR #2009 — CameraMotionCompensator (2025-11-06): https://github.com/roboflow/supervision/pull/2009
19. Wheel `supervision-0.25.1-py3-none-any.whl` (código de tracker, anotadores, `video.py`, `polygon_zone.py`, `color.py`): descargado de https://pypi.org/pypi/supervision/0.25.1/json
20. Repositorio ByteTrack original (MIT, estrellas, último push): https://api.github.com/repos/ifzhang/ByteTrack
21. Paper ByteTrack (ECCV 2022, arXiv:2110.06864) — referencia bibliográfica, no consultado en esta sesión: https://arxiv.org/abs/2110.06864
22. PyPI — trackers 2.7.0: https://pypi.org/pypi/trackers/json
23. PyPI — boxmot 26.0.0: https://pypi.org/pypi/boxmot/json
24. PyPI — norfair 2.3.0: https://pypi.org/pypi/norfair/json
25. PyPI — motpy 0.0.10: https://pypi.org/pypi/motpy/json
26. PyPI — filterpy 2.0.0: https://pypi.org/pypi/filterpy/json
27. PyPI — lap 0.5.14: https://pypi.org/pypi/lap/json
28. PyPI — ultralytics 8.4.216: https://pypi.org/pypi/ultralytics/json
29. PyPI — av 14.2.0 (requires-python >=3.9): https://pypi.org/pypi/av/14.2.0/json
30. PyPI — opencv-python 4.10.0.84 (wheel aarch64 de 39,8 MB, licencia Apache): https://pypi.org/pypi/opencv-python/4.10.0.84/json
31. PyPI — scipy 1.10.0 (wheel cp38 aarch64 de 29,6 MB, licencias embebidas): https://pypi.org/pypi/scipy/1.10.0/json
32. PyPI — numpy 1.24.4 / matplotlib 3.7.5 / pillow 10.4.0 (tamaños aarch64): https://pypi.org/pypi/numpy/1.24.4/json · https://pypi.org/pypi/matplotlib/3.7.5/json · https://pypi.org/pypi/pillow/10.4.0/json
33. README de opencv-python (wheels CPU-only, compilar para módulos extra): https://github.com/opencv/opencv-python/
34. Foro OpenCV — GStreamer no reconocido con cv2 de pip en Jetson Orin Nano (2025-01-02): https://forum.opencv.org/t/gstreamer-issue-with-opencv-in-virtual-environment-on-jetson-orin-nano-jetpack-6-1/19666
35. pypistats — descargas de supervision: https://pypistats.org/api/packages/supervision/recent
36. YouTube — tutorial YOLOv8 + ByteTrack + supervision (sin fecha visible): https://www.youtube.com/watch?v=75ET6mmDL14

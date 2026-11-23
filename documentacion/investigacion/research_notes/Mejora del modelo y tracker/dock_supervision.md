# Viabilidad de `roboflow/supervision` en el dock del Unitree Go2 y alternativas sin tocar el sistema

Alcance: actualizar el Python del dock (Jetson Orin, JetPack 5.1.1, Ubuntu 20.04, Python 3.8) para usar `supervision`, frente a alternativas que no toquen el sistema. Fuentes consultadas el 22-11-2026; se indica la fecha de publicación cuando la página la declara. Cada afirmación se etiqueta como **[hecho]** (documentación oficial, metadatos de PyPI o código del repositorio) o **[terceros]** (blog/foro de usuarios, no confirmado por el fabricante).

Conclusión adelantada: **no merece la pena subir Python para instalar `supervision`**. El rastreador que ya existe en `src/seguimiento/rastreador.py` cubre la asociación en dos etapas y el voto de clase; lo que aportaría `supervision` son ~30 KB de ByteTrack (MIT) que se pueden copiar, y su versión 0.25.1 arrastra `opencv-python` (sin GStreamer) y `scipy`/`matplotlib`. La vía de menor riesgo es mantener Python 3.8 y, si se quiere ByteTrack, portar esos 5 ficheros o usar Norfair (BSD-3, sin torch ni cv2).

---

## 1. ¿Se puede subir Python a 3.10/3.11 en JetPack 5.1.1 sin romper OpenCV/GStreamer ni onnxruntime? ¿Qué caminos hay y qué se rompe? ¿Merece la pena frente a portar 5 ficheros MIT de ByteTrack?

### Takeaway

Sí es posible tener un Python 3.11 paralelo, pero **no se puede heredar lo que está compilado para 3.8**: `cv2`, `gi` (GStreamer) y los paquetes `apt` son extensiones con ABI de CPython 3.8 y no cargan en 3.11. Hay que reconstruir OpenCV con GStreamer para el nuevo intérprete o sustituir la captura por PyGObject + `appsink`, y `deadsnakes` ya no publica paquetes para Ubuntu 20.04. El coste (horas de compilación y una captura reescrita) es muy superior al de portar los 5 ficheros de ByteTrack, que además encajan con el tracker actual.

### Cited Findings

**Punto de partida del dock**

- El dock de expansión del Go2 existe en dos variantes, Orin Nano 8 GB (40 TOPS) y Orin NX 16 GB (100 TOPS); las imágenes de fábrica publicadas por Unitree son `go2_nx_Jetpack5.1.1_20250930.img.bz2` y `go2_nano_Jetpack5.1.1_20250930.img.bz2`. **[hecho]** — [Unitree, Expansion Dock Configuration](https://support.unitree.com/home/en/developer/module_update) (actualizado 2026-07-20)
- La imagen de fábrica del dock es JetPack 5.1.1 / L4T 35.3.1 (Ubuntu 20.04); los módulos NX nuevos llegan con JetPack 6.2 / L4T 36.4.3 y hay que bajarles el firmware QSPI para que arranquen con la imagen de Unitree. **[terceros]** — [PreFure Wiki, Upgrade Expansion Dock](https://www.prefure.com/docs/technology/Robotics/Unitree/upgrade_expansion_dock) (sin fecha declarada)
- En JetPack 5.1.1, el OpenCV que instala SDK Manager sí trae GStreamer; las compilaciones manuales a menudo lo pierden y el foro remite a reconstruir con `-D WITH_GSTREAMER=ON`. **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, OpenCV/Python doesn't support Gstreamer](https://forums.developer.nvidia.com/t/opencv-pythin-doesnt-support-gstreamer/296399) (2024-06-14)

**Camino A: deadsnakes (descartado)**

- El commit `54c42ed "remove EOL focal"` de deadsnakes elimina los directorios y *changelogs* de Ubuntu 20.04 (95 ficheros, 25 321 líneas borradas). **[hecho]** — [deadsnakes/py3.11 commit](https://github.com/deadsnakes/py3.11/commit/54c42edda82a91620e5c26b5e27eeda1527e2cff) (2025-10-01)
- La PPA viva solo declara soporte para jammy (22.04), noble (24.04) y resolute (26.04); `python3.10`/`python3.11` se publican para esas series, no para focal. **[hecho]** — [Launchpad, deadsnakes PPA](https://launchpad.net/~deadsnakes/+archive/ubuntu/ppa)
- Consecuencia práctica reportada: en un Dockerfile con `ubuntu:20.04` el `apt install python3.11` falla con `E: Unable to locate package python3.11` tras la retirada. **[terceros]** — [StableBuild, Deadsnakes removed Ubuntu 20.04 support](https://www.stablebuild.com/blog/deadsnakes-removed-ubuntu-20-04-support) (2026-09-04)

**Camino B: compilar CPython o usar un build standalone**

- `uv` instala y gestiona versiones de Python usando distribuciones de `python-build-standalone`, sin depender del Python del sistema. **[hecho]** — [uv docs, Installing Python](https://docs.astral.sh/uv/guides/install-python/)
- En la última release de `python-build-standalone` (tag `20261110`) existen artefactos `cpython-3.11.18+20261110-aarch64-unknown-linux-gnu-install_only.tar.gz`, pero **no hay ningún artefacto 3.10** (ya EOL). **[hecho]** — [python-build-standalone, release 20261110](https://github.com/astral-sh/python-build-standalone/releases/tag/20261110)
- `onnxruntime` 1.18.1 publica ruedas `manylinux_2_27/2_28_aarch64` para cp38, cp310 y cp311; la 1.23.0 exige Python >=3.10 y ya no tiene cp38. **[hecho]** — [PyPI, onnxruntime 1.18.1](https://pypi.org/project/onnxruntime/1.18.1/#files), [PyPI, onnxruntime 1.23.0](https://pypi.org/project/onnxruntime/1.23.0/)
- `scipy` 1.10.1 y `lap` 0.5.12 también publican ruedas aarch64 para cp38/cp310/cp311. **[hecho]** — [PyPI, scipy 1.10.1](https://pypi.org/project/scipy/1.10.1/#files), [PyPI, lap 0.5.12](https://pypi.org/project/lap/0.5.12/#files)
- `python3-gi` de apt está compilado para la versión de Python del sistema: instalarlo no sirve para un intérprete 3.11; hay que construir `PyGObject` con `pip` y las dependencias `libgirepository1.0-dev`, `libcairo2-dev`, `pkg-config`. **[terceros]** — [GNOME Discourse, ModuleNotFoundError: No module named 'gi'](https://discourse.gnome.org/t/modulenotfounderror-no-module-named-gi/13564) (2023-01-16); procedimiento oficial en [PyGObject, Getting Started](https://pygobject.gnome.org/getting_started.html)
- Caso reportado en Jetson: con Python 3.10 y `pip install PyGObject` el `import gi` funciona; el `python3-gi` de apt seguía sin servir. **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, No module named 'gi' on Jetson Nano](https://forums.developer.nvidia.com/t/modulenotfounderror-no-module-named-gi-while-running-python-3-10-code-on-jetson-nano-16gb-emmc-sd-card-customized/313518) (2024-11-16)

**Camino C: conda-forge / Miniforge**

- No encontré documentación oficial que confirme que el paquete `opencv` de conda-forge para linux-aarch64 se compile con GStreamer y con los decodificadores de JetPack; sin eso, la cámara del Go2 no se puede abrir con `cv2.CAP_GSTREAMER`. **[gap]**

**Camino D: Docker**

- `dusty-nv` (NVIDIA) remite a `jetson-containers` para construir imágenes con PyTorch/ONNX Runtime sobre JetPack; los contenedores L4T son la vía habitual para aislar stacks. **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, Tensorflow and Pytorch](https://forums.developer.nvidia.com/t/installation-of-tensorflow-and-pytorch/311706) (2024-10-30)
- La cámara del Go2 llega por UDP multicast (`230.1.1.1:1720`), no por `/dev/video*`; un contenedor con `--network host` puede recibirla sin pasar dispositivos. **[hecho]** — [Unitree, Multimedia Services](https://support.unitree.com/home/en/developer/Multimedia_Services) (actualizado 2025-11-21)
- Aun así, dentro del contenedor L4T 35.x el Python del sistema sigue siendo 3.8: el problema de `cv2`/`gi` se reproduce, solo que aislado. **[inferencia a partir de los puntos anteriores]**

**Camino E: flashear JetPack 6**

- JetPack 6.0 usa Jetson Linux 36.3, kernel 5.15 y rootfs Ubuntu 22.04, y «soporta todos los módulos y kits de NVIDIA Jetson Orin». **[hecho]** — [NVIDIA, JetPack SDK 6.0](https://developer.nvidia.com/embedded/jetpack-sdk-60)
- En JetPack 6 las ruedas precompiladas de NVIDIA son cp310 porque Python 3.10 es el valor por defecto de Ubuntu 22.04. **[terceros, empleado NVIDIA]** — [NVIDIA Developer Forums, Tensorflow and Pytorch](https://forums.developer.nvidia.com/t/installation-of-tensorflow-and-pytorch/311706) (2024-10-30)
- Existen ruedas `onnxruntime_gpu-1.20.2-cp310-cp310-linux_aarch64` y `1.23.0-cp310` para JP6/cu126 y cu129. **[terceros, foro oficial y PR de Ultralytics]** — [NVIDIA Developer Forums, Onnx runtime GPU](https://forums.developer.nvidia.com/t/onnx-runtime-gpu/327411) (2025-03-18); [ultralytics#22807](https://github.com/ultralytics/ultralytics/pull/22807) (2025-11-26)

**El coste real de portar ByteTrack**

- `supervision` 0.25.1 es MIT, requiere Python `>=3.8,<4.0` y declara como dependencias `opencv-python>=4.5.5.64`, `scipy`, `matplotlib`, `numpy>=1.21.2`, `contourpy`, `pillow`, `pyyaml`, `requests`, `tqdm`. **[hecho]** — [PyPI, supervision 0.25.1](https://pypi.org/project/supervision/0.25.1/)
- El paquete `supervision/tracker/byte_tracker` de la 0.25.0 son 5 ficheros con código (más un `__init__.py` vacío): `core.py` (14 955 B), `kalman_filter.py` (7 291 B), `matching.py` (2 291 B), `single_object_track.py` (5 708 B) y `utils.py` (464 B), ~30 KB en total. **[hecho]** — [GitHub, árbol de supervision 0.25.0](https://github.com/roboflow/supervision/tree/0.25.0/supervision/tracker/byte_tracker)
- `matching.py` solo necesita `numpy`, `scipy.optimize.linear_sum_assignment` y `supervision.detection.utils.box_iou_batch`; el resto del paquete no se usa. **[hecho]** — [matching.py en 0.25.0](https://github.com/roboflow/supervision/blob/0.25.0/supervision/tracker/byte_tracker/matching.py)
- Las ruedas de `opencv-python` en PyPI **no** incluyen GStreamer; para usar `CAP_GSTREAMER` hay que compilar OpenCV desde fuente con `WITH_GSTREAMER=ON`. **[terceros, Stack Overflow]** — [How to get Gstreamer live stream using opencv and python](https://stackoverflow.com/questions/51213730/how-to-get-gstreamer-live-stream-using-opencv-and-python); misma conclusión en [Blue Robotics, OpenCV Python with Gstreamer Backend](https://discuss.bluerobotics.com/t/opencv-python-with-gstreamer-backend/8842) (2021-01-06)
- `supervision` 0.32.0 exige Python >=3.10, sustituye ByteTrack por el paquete externo `trackers` y ya no instala OpenCV. **[hecho]** — [PyPI, supervision 0.32.0](https://pypi.org/project/supervision/0.32.0/); [Supervision FAQ](https://supervision.roboflow.com/latest/faq/)

### Inferences

- **Ningún camino gratuito conserva el `cv2` con GStreamer actual.** Un intérprete nuevo no ve `/usr/lib/python3/dist-packages`; y si se crea el *venv* con `--system-site-packages` para heredar `cv2`, cualquier `pip install opencv-python` (dependencia de `supervision` 0.25.1) lo tapa con una rueda sin GStreamer. En ambos casos se rompe `cv2.VideoCapture(pipeline, CAP_GSTREAMER)`.
- **La ruta más limpia si se insiste en 3.11** es: CPython standalone (`uv python install 3.11`), `pip install onnxruntime==1.18.1`, construir `PyGObject` para 3.11 y sustituir OpenCV en la captura por `Gst.AppSink` + `numpy.frombuffer` (o reconstruir OpenCV 4.x con GStreamer, 1,5-3 h en el Orin). Es técnicamente viable, pero cambia el código de cámara que hoy funciona y añade una superficie de fallo nueva antes de una entrega.
- **Compilar CPython a mano ya no es necesario**: `python-build-standalone` ofrece 3.11 para `aarch64-unknown-linux-gnu`; conviene apuntar a 3.11, no a 3.10, porque la última release ya no publica artefactos 3.10.
- **El port de ByteTrack es de horas, no de días**: 5 ficheros, ~30 KB, con dos sustituciones (IoU en numpy de ~10 líneas y la asignación húngara vía `scipy` o `lap`, ambas con rueda cp38 aarch64). No requiere `supervision` ni `cv2`.
- **El tracker actual no es inferior a ByteTrack en lo que importa al proyecto**: `rastreador.py` ya hace asociación en dos etapas (alta/baja confianza), húngara propia sin dependencias, voto de clase por pista, restricción de grupo (`tomate_verde`/`tomate_maduro` como el mismo fruto), confirmación por `min_golpes` y compensación de desplazamiento global. ByteTrack no aporta voto de clase ni compensación de movimiento, y `supervision` lo marca como obsoleto desde 0.28.
- **Recomendación**: no tocar Python. Si se quiere comparar, portar `byte_tracker` a `src/seguimiento/` como variante experimental y medir con las mismas secuencias; el esfuerzo equivalente invertido en el detector (TensorRT, o una ORT GPU compilada para JP5) ataca el verdadero cuello de botella: 0,46 s/cuadro ≈ 2,2 FPS frente a una cámara de 15 Hz.
- **Si se actualiza el sistema, que sea a JetPack 6, no a un Python suelto**: da 3.10 nativo, OpenCV 4.8 con GStreamer y ruedas cp310 de ONNX Runtime; pero implica el riesgo de la pregunta 2.

### Gaps

- No hay declaración oficial de Unitree sobre JetPack 6 en el Go2 (solo la ausencia de imagen JP6 y guías de terceros). No pude confirmar si flashear afecta a garantía o soporte.
- No verifiqué si el `opencv` de conda-forge para aarch64 se compila con GStreamer.
- No verifiqué si `import supervision` (0.25.1) funciona con `--no-deps` sin `matplotlib` instalado; el grafo de imports podría exigirlo aunque solo se use `update_with_tensors`.
- No medí el tiempo real de compilar OpenCV 4.x con GStreamer en el Orin NX del dock; el rango de 1,5-3 h es una estimación, no un dato.

---

## 2. ¿JetPack 6 está soportado en la Orin del Go2 y permite Python 3.10 con OpenCV+GStreamer y onnxruntime? ¿Qué riesgos tiene flashear el dock?

### Takeaway

JetPack 6 **sí soporta hardware Orin** y da Python 3.10, OpenCV con GStreamer y `onnxruntime-gpu` cp310, pero **Unitree no publica imagen JetPack 6 para el Go2**: solo existen guías de terceros con parches de carrier y *downgrade* de QSPI. El riesgo real no es el software, es dejar el dock en un bootloop o sin el stack de Unitree, y hacerlo sobre un robot que hoy funciona.

### Cited Findings

- JetPack 6.0 = Jetson Linux 36.3, kernel 5.15, rootfs Ubuntu 22.04, CUDA 12.2, TensorRT 8.6; soporta todos los módulos y kits Orin. **[hecho]** — [NVIDIA, JetPack SDK 6.0](https://developer.nvidia.com/embedded/jetpack-sdk-60)
- El Go2 EDU se vende con módulo Orin Nano (40 TOPS) u Orin NX (100 TOPS) opcional; el dock de expansión se alimenta del robot y ofrece USB 3.0, 2×Gigabit Ethernet y Ethernet de 100 Mbps. **[hecho]** — [Unitree, About Go2](https://support.unitree.com/home/en/developer/about_Go2) (actualizado 2026-08-03)
- La imagen de fábrica más reciente del dock sigue siendo `..._Jetpack5.1.1_20250930.img.bz2`. **[hecho]** — [Unitree, Expansion Dock Configuration](https://support.unitree.com/home/en/developer/module_update) (2026-07-20)
- El firmware QSPI de JetPack 5.x y 6.x es incompatible; si no coincide con el rootfs, el arranque no completa el *handshake* y entra en bootloop sin consola. **[terceros]** — [PreFure Wiki](https://www.prefure.com/docs/technology/Robotics/Unitree/upgrade_expansion_dock), citando la guía de flasheo de NVIDIA
- El diseño térmico y de potencia del Go2 está pensado para JetPack 5.1.1; los modos «super» de JP6 (25 W/MAXN) provocarían sobrecalentamiento y sobrecorriente según esa fuente. **[terceros, no confirmado por Unitree]** — [PreFure Wiki](https://www.prefure.com/docs/technology/Robotics/Unitree/upgrade_expansion_dock)
- Guía de terceros que sí flashea JP6.2.1 en el Go2 EDU: requiere host Ubuntu 22.04/24.04, actualiza el UEFI/QSPI a 36.4.x (y avisa de que ya no vuelve a arrancar con JP5), y el rootfs queda sin el stack de Unitree, que hay que reinstalar desde su repositorio. **[terceros]** — [Robolegion, Unitree Go2 EDU: Jetpack 6.2.1 Update](https://robolegion.com/unitree-go2-edu-jetpack-6-2-1-update/) (2025-11-24)
- El mismo autor mantiene un script con ramas por robot (`go2`, `g1`) porque «una imagen estándar de NVIDIA no flashea limpiamente: los carriers de Unitree están cableados distinto»; cubre JP 5.1.6, 6.2.2 y 7.2. **[terceros]** — [Robolegion, Custom Jetpack](https://robolegion.com/unitree-go2-g1-jetpack/) (2026-06-28); código en [legion1581/unitree-jetpack](https://github.com/legion1581/unitree-jetpack)
- En JP6 hay `onnxruntime_gpu` cp310 para cu126/cu129, con `CUDAExecutionProvider` y `TensorrtExecutionProvider` disponibles tras instalar la rueda correcta (la de PyPI no incluye CUDA/TensorRT). **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, Onnx runtime GPU](https://forums.developer.nvidia.com/t/onnx-runtime-gpu/327411) (2025-03-18)
- El índice `jp5/cu114` de `pypi.jetson-ai-lab.io` está reportado como ausente desde 2025; los contenedores para JP4/JP5 fallan y las ruedas antiguas solo se ven en Internet Archive. **[terceros, issue del repo de NVIDIA]** — [jetson-containers#1227](https://github.com/dusty-nv/jetson-containers/issues/1227) (2025-07-22)
- El OpenCV que instala SDK Manager en JP6 trae GStreamer 1.20.3 y se compila para Python 3.10 (`lib/python3.10/dist-packages/cv2`). **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, Gstreamer issue](https://forums.developer.nvidia.com/t/gstreamer-issue/328034) (2025-03-24)

### Inferences

- **Hardware**: la Orin NX/Nano del dock está en la lista de soporte de JP6; no hay incompatibilidad de silicio.
- **Software**: lo que falta es el BSP de Unitree (device tree, carrier, alimentación, LED/ventilación, servicios del robot). Un JP6 genérico arranca, pero no es un Go2 «de fábrica» hasta reinstalar el stack, y eso son horas y un conector USB-C en modo recovery.
- **Riesgo de ladrillo**: el QSPI es una puerta de un solo sentido. Si el rootfs y el QSPI no casan, el dock no arranca y no hay consola; la recuperación exige host x86_64, cable USB-C y volver a flashear. En un TFG con el robot compartido, es un riesgo difícil de justificar.
- **Rendimiento**: JP6 no acelera el detector por sí solo; la ganancia vendría de `onnxruntime-gpu`/TensorRT. En JP5 esa vía está peor: el índice `jp5/cu114` de jetson-ai-lab falta desde 2025 y solo queda en archivos web, así que una ORT GPU en JP5 exigiría compilar o ir directo a TensorRT. El cambio de SO no es la palanca de rendimiento.
- **Veredicto**: JP6 es una vía real y documentada por terceros, pero **no recomendada** para este proyecto: no hay imagen oficial, se pierde el stack de Unitree, hay riesgo de bootloop y la ganancia no está en el tracker.

### Gaps

- No encontré nota oficial de Unitree (soporte/garantía) sobre flashear JP6 en el dock; solo la ausencia de imagen y guías de comunidad.
- No hay medición independiente de temperatura/consumo del dock con JP6 y modo MAXN; la advertencia de PreFure es de terceros.
- No verifiqué si el `unitree_sdk2` y los servicios de cámara/VUI funcionan igual en JP6 tras reinstalar el stack.

---

## 3. Alternativas a `supervision` para detección + tracking en Python 3.8 / ARM / Jetson

### Takeaway

Para Python 3.8 y sin dependencias pesadas, la única biblioteca mantenida que cumple es **Norfair** (BSD-3, `numpy`+`scipy`+`filterpy`, OpenCV opcional). **BoxMOT y Ultralytics quedan fuera por AGPL y por torch**; `trackers` exige Python ≥3.10 y numpy ≥2; **SAHI** arrastra torch aunque se use solo su ByteTrack; **filterpy** no es un tracker, es el filtro de Kalman. La mejor opción sigue siendo el tracker propio o copiar ByteTrack (MIT).

### Cited Findings

| Biblioteca | Licencia | Python | Dependencias clave | ¿Torch? | ¿cv2? | Estado |
|---|---|---|---|---|---|---|
| `supervision` 0.25.1 | MIT | >=3.8,<4.0 | numpy, scipy, matplotlib, **opencv-python**, pillow, pyyaml, requests, tqdm, contourpy | No | **Sí (obligatoria)** | Última para 3.8; ByteTrack deprecado desde 0.28 y eliminado en 0.31 |
| `trackers` (roboflow) 2.7.0 | Apache-2.0 | >=3.10 | numpy>=2.0.2, supervision>=0.31, scipy, opencv-python, rich, requests | No | Sí | Sucesor oficial de ByteTrack; incompatible con py3.8 y numpy 1.24 |
| Norfair 2.3.0 | BSD-3-Clause | ^3.8 (>=3.8,<4.0) | numpy>=1.23, scipy>=1.5.4, filterpy, rich; opencv-python **opcional** (`[video]`) | No | Opcional | 2,7 k estrellas; último push 2025-04-30 |
| motpy 0.0.10 | MIT | >3.6 | numpy, scipy, filterpy | No | No | Alpha (classifier «3 - Alpha»); 535 estrellas; último push 2024-07-25 |
| BoxMOT 26.0.0 | **AGPL-3.0** | >=3.10,<3.14 | filterpy, gdown, torch/torchvision (índices PyTorch), resto de stack | **Sí** | Sí | Muy activo; copyleft fuerte |
| SAHI 0.11.36 | MIT | >=3.8 | **torch>=2.4.1**, opencv-python<=4.11, shapely, pybboxes, fire… | **Sí** | Sí | 0.14 exige >=3.10; incluye un ByteTrack MIT copiable |
| filterpy 1.4.5 | MIT | py2/py3 | numpy, scipy | No | No | Filtros de Kalman, no asociación |
| Ultralytics | **AGPL-3.0** | (según versión) | torch, torchvision, opencv, matplotlib… | **Sí** | Sí | Incluye ByteTrack/BoT-SORT, pero es un stack completo |
| DeepStream + pyds | Propietaria (EULA) | (según JP) | GStreamer, plugins `nvds`, TensorRT | No | No | La licencia de pyds limita a «internal use for test and development… without use in production» |
| ByteTrack (ifzhang) | MIT | — | en el repo: torch, torchvision, lap, cython_bbox, filterpy, motmetrics | Sí (repo completo) | Sí | El tracker es portable; el repo no |

Fuentes de la tabla (metadatos y ficheros de proyecto, consultados 2026-11-22):
[PyPI supervision 0.25.1](https://pypi.org/project/supervision/0.25.1/) · [PyPI supervision 0.32.0](https://pypi.org/project/supervision/0.32.0/) · [trackers/pyproject.toml](https://github.com/roboflow/trackers/blob/develop/pyproject.toml) · [Norfair/pyproject.toml](https://github.com/tryolabs/norfair/blob/master/pyproject.toml) · [motpy/setup.py](https://github.com/wmuron/motpy/blob/master/setup.py) · [BoxMOT/pyproject.toml](https://github.com/mikel-brostrom/boxmot/blob/master/pyproject.toml) y [LICENSE](https://github.com/mikel-brostrom/boxmot/blob/master/LICENSE) · [PyPI sahi 0.11.36](https://pypi.org/project/sahi/0.11.36/) · [SAHI/pyproject.toml](https://github.com/obss/sahi/blob/main/pyproject.toml) · [filterpy/setup.py](https://github.com/rlabbe/filterpy/blob/master/setup.py) · [Ultralytics](https://github.com/ultralytics/ultralytics) · [DeepStream pyds EULA (PDF)](https://developer.download.nvidia.com/assets/Deepstream/Deepstream_python/LicenseAgreement.pdf) · [ByteTrack/requirements.txt](https://github.com/ifzhang/ByteTrack/blob/main/requirements.txt)

- `supervision` documenta que ByteTrack quedó obsoleto en 0.28.0 y se elimina en 0.30/0.31; el reemplazo es `ByteTrackTracker` de `trackers`, que exige Python ≥3.10. **[hecho]** — [Supervision FAQ](https://supervision.roboflow.com/latest/faq/) y [docstring de ByteTrack](https://github.com/roboflow/supervision/blob/2beeda78/src/supervision/tracker/byte_tracker/core.py)
- `trackers` se presenta explícitamente como «Apache 2.0, sin copyleft… a diferencia de alternativas AGPL-3.0 como BoxMOT». **[hecho]** — [roboflow/trackers README](https://github.com/roboflow/trackers/)
- El `ByteTrack` de `supervision` 0.25 usa `scipy.optimize.linear_sum_assignment` y un `box_iou_batch` propio; no necesita `lap` ni `cython_bbox`. **[hecho]** — [matching.py](https://github.com/roboflow/supervision/blob/0.25.0/supervision/tracker/byte_tracker/matching.py)
- `lap` (BSD-2) publica ruedas cp38 aarch64, así que sustituir scipy por `lap` es posible sin compilar. **[hecho]** — [PyPI lap 0.5.12](https://pypi.org/project/lap/0.5.12/#files)
- El repo de ByteTrack pide `torch>=1.7`, `torchvision`, `lap`, `cython_bbox`, `filterpy`, `motmetrics`; su tracker (`yolox/tracker/*`) se puede extraer, pero el `cython_bbox` hay que reemplazarlo por IoU en numpy. **[hecho]** — [ByteTrack/requirements.txt](https://github.com/ifzhang/ByteTrack/blob/main/requirements.txt)
- El tracker actual del proyecto (`src/seguimiento/rastreador.py`, 235 líneas) implementa húngara propia, dos etapas de confianza, voto de clase y compensación de desplazamiento, sin dependencias. **[hecho, código del repositorio]** — `src/seguimiento/rastreador.py`

### Inferences

- **Norfair** es la única opción «de biblioteca» que se instala hoy en el dock con `pip` sin torch ni cv2: `scipy`, `filterpy` y `rich` tienen ruedas puras o aarch64 para 3.8, y numpy 1.24.4 cumple `>=1.23`. Su modelo es distancia + Kalman + húngara; habría que escribir la distancia (IoU/centro) y conservar el voto de clase fuera.
- **motpy** es aún más ligero, pero está en alpha y sin actividad desde 2024; no lo elegiría para una entrega.
- **SAHI** parece ligero por licencia MIT, pero su `install_requires` mete `torch>=2.4.1`; solo sirve como *fuente* para copiar `sahi/trackers/byte_tracker.py`.
- **BoxMOT/Ultralytics** no son opciones: AGPL-3.0 obliga a liberar el código si se distribuye el sistema, ambos exigen torch y BoxMOT además exige Python ≥3.10.
- **DeepStream** resolvería detección + tracking + decode de vídeo con aceleración, pero ata el proyecto a la EULA de NVIDIA, a los plugins `nvds` y a una versión de JetPack; para un TFG con un solo detector ONNX es sobredimensionado.
- **Mejor elección sin dependencias pesadas**: (a) quedarse con el tracker actual y añadirle un Kalman con `filterpy` si se quiere suavizar; o (b) portar ByteTrack de `supervision` 0.25 (MIT, 5 ficheros) manteniendo el voto de clase y la compensación de movimiento del tracker actual.

### Gaps

- No hay benchmarks públicos comparando Norfair/motpy/ByteTrack con detecciones a 2 FPS y cámara en movimiento; la literatura de MOT asume 20-30 FPS.
- No verifiqué el estado exacto de mantenimiento de `filterpy` (última versión 1.4.5, de 2018) más allá de la actividad del repositorio.
- No comprobé si `sahi.trackers.byte_tracker` se puede importar de forma aislada sin arrastrar `torch` (el paquete lo declara como dependencia dura, pero el módulo podría ser autocontenido).

---

## 4. ¿MediaPipe (Tasks/HandLandmarker) corre en Jetson/Python 3.8? ¿Se puede reutilizar el enfoque de manos (landmarks + clasificador + voto temporal) para tomates?

### Takeaway

MediaPipe **sí tiene ruedas aarch64 para Python 3.8, pero se quedó en la 0.10.9**; de 0.10.10 en adelante no hay cp38 para aarch64. El `HandLandmarker` puede correr en CPU en el dock, aunque añade carga a un detector que ya tarda 0,46 s. Para tomates **no se reutilizan los landmarks** (no existen para frutos), pero sí la arquitectura: detector → recorte → clasificador → voto temporal, que de hecho ya está en `rastreador.py`.

### Cited Findings

- `mediapipe` 0.10.9 publica `mediapipe-0.10.9-cp38-cp38-manylinux_2_17_aarch64.manylinux2014_aarch64.whl` (además de cp39, cp310 y cp311). **[hecho]** — [PyPI, mediapipe 0.10.9](https://pypi.org/project/mediapipe/0.10.9/#files)
- `mediapipe` 0.10.10, 0.10.11, 0.10.13 y 0.10.14 **no** tienen rueda cp38 aarch64; la 0.10.14 solo trae cp39-cp312 para aarch64. **[hecho]** — [PyPI, mediapipe 0.10.14](https://pypi.org/project/mediapipe/0.10.14/#files)
- La guía oficial de compilación de MediaPipe soporta Python 3.9-3.14; 3.8 ya no está en el rango. **[hecho]** — [Google AI Edge, Build MediaPipe Python Wheel](https://developers.google.com/edge/mediapipe/solutions/build_python) (actualizado 2026-11-04)
- Existen ruedas comunitarias `mediapipe-0.10.7-cp38-cp38-linux_aarch64.whl` para L4T 35.4.1 (el mismo linaje que JetPack 5.1.1) y una imagen Docker con MediaPipe 0.10.7 + OpenCV 4.8. **[terceros]** — [Jetson Docs, Mediapipe GPU for Python 3.8.10](https://jetson-docs.com/libraries/mediapipe/l4t35.4.1/py3.8.10)
- En Jetson Nano (JetPack 4.6, MediaPipe 0.8 compilado a mano) se reportaron ~13-14 FPS con CPU y ~40 FPS con una build GPU/OpenGL ES; el modelo de manos de MediaPipe pesa ~1,98 MB frente a 85 MB del ejemplo trt_pose_hand. **[terceros, foro oficial NVIDIA]** — [NVIDIA Developer Forums, Jetson Nano trt_pose_hand performance](https://forums.developer.nvidia.com/t/jetson-nano-trt-pose-hand-performance/189633) (2021-09-20)
- En Raspberry Pi 4 y Jetson Nano las primeras versiones de MediaPipe daban 1 FPS (CPU) y 3-4 FPS (GPU), lo que ilustra que el «GPU delegate» en ARM no es gratuito y depende de la build. **[terceros]** — [DevelopersIO, MediaPipe en Jetson Nano](https://dev.classmethod.jp/articles/mediapipe-install-on-jetson-nano-with-cpu-gpu/) (2020-07-11)

### Inferences

- **En el dock, MediaPipe 0.10.9 es la última versión instalable con Python 3.8**; si se quiere una versión más nueva, hay que subir Python (misma disyuntiva de la pregunta 1) o usar la rueda comunitaria 0.10.7.
- **El `HandLandmarker` no aporta nada al conteo de tomates**: los 21 landmarks son específicos de la mano. Lo reutilizable es el patrón de tres etapas del proyecto de manos: (1) detector de la región de interés, (2) modelo pequeño sobre el recorte, (3) agregación temporal de puntuaciones; para tomates, (1) ya lo hace el detector ONNX, (2) sería un MobileNetV2 de madurez/estado y (3) ya existe como `Counter` de votos por pista en `rastreador.py`.
- **Coste**: MediaPipe en CPU compite por los mismos núcleos que el detector; con 0,46 s por cuadro, añadir un segundo modelo por cuadro reduce aún más el FPS efectivo. Si se quiere reutilizar el clasificador, conviene ejecutarlo solo sobre recortes y no cada cuadro.
- **La idea de «voto temporal» es la más valiosa del proyecto de manos** y es independiente de MediaPipe: se puede implementar con numpy puro y asociarla al `id` de pista, como ya se hace con las clases.

### Gaps

- No hay medición publicada de `HandLandmarker` (Tasks) en Orin NX con Python 3.8; los datos de FPS son de Jetson Nano y de la solución antigua `mp.solutions.hands`.
- No confirmé si el GPU delegate de MediaPipe Tasks funciona en el dock sin servidor X/EGL; las ruedas de PyPI son CPU y el delegate GPU requiere build propia.
- No verifiqué la compatibilidad exacta de la rueda comunitaria 0.10.7 con JetPack 5.1.1 (la página es para L4T 35.4.1, no 35.3.1).

---

## 5. Cámara del Go2: ¿qué cámara frontal trae, cómo se accede y alguna librería de tracking condiciona el acceso al vídeo?

### Takeaway

El Go2 emite la cámara frontal como **H.264, 1280×720, 15 Hz, 100°×56°**, por **UDP multicast en 230.1.1.1:1720**; se lee con GStreamer (`udpsrc … rtph264depay … appsink`) y también hay fotos JPEG de 720p por RPC (`VideoClient`). Ninguna biblioteca de tracking condiciona el acceso: todas consumen arrays de numpy. El único riesgo es instalar `opencv-python` y tapar el `cv2` del sistema, que es el que trae GStreamer.

### Cited Findings

- Unitree documenta: «la tasa de vídeo es 15 Hz, la resolución 1280×720, con un ángulo horizontal de 100° y vertical de 56°»; el transporte es UDP y el pipeline de ejemplo es `gst-launch-1.0 udpsrc address=230.1.1.1 port=1720 multicast-iface=<iface> ! application/x-rtp, media=video, encoding-name=H264 ! rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! autovideosink`. **[hecho]** — [Unitree, Multimedia Services](https://support.unitree.com/home/en/developer/Multimedia_Services) (actualizado 2025-11-21)
- La misma página recomienda UDP dirigido en lugar de DDS «porque DDS solo transmite vídeo codificado en H264 y el usuario todavía tiene que decodificarlo»; para fotografía sí se puede usar DDS y obtener JPEG a 720p. **[hecho]** — [Unitree, Multimedia Services](https://support.unitree.com/home/en/developer/Multimedia_Services)
- El ejemplo oficial en Python usa `cv2.VideoCapture(gstreamer_str, cv2.CAP_GSTREAMER)` con el pipeline terminado en `appsink drop=1`. **[hecho]** — [Unitree, Multimedia Services](https://support.unitree.com/home/en/developer/Multimedia_Services)
- El `VideoClient` (RPC) devuelve `GetImageSample` con un JPEG de 720p; el ejemplo oficial lo guarda en disco cada 3 s. **[hecho]** — [unitree_sdk2, go2_video_client.cpp](https://github.com/unitreerobotics/unitree_sdk2/blob/main/example/go2/go2_video_client.cpp)
- El proyecto ya implementa exactamente ese pipeline en `src/camara/camara_frontal.py`, con hilo propio, `max-buffers=1`, `drop=true`, `sync=false` y reconexión; el módulo expone `ultimo_cuadro()` con lock. **[hecho, código del repositorio]** — `src/camara/camara_frontal.py`
- El Go2 EDU puede incluir cámara de profundidad además de la frontal; la ficha de producto la lista como accesorio del EDU. **[hecho]** — [Unitree, About Go2](https://support.unitree.com/home/en/developer/about_Go2) (2026-08-03)

### Inferences

- **No hay acoplamiento entre la cámara y el tracker**: `supervision`, Norfair, motpy o ByteTrack reciben `np.ndarray` BGR; el acceso al vídeo queda en `CamaraFrontal`. Cambiar de tracker no obliga a tocar GStreamer.
- **El único riesgo real es de entorno**: `pip install supervision==0.25.1` instala `opencv-python` (sin GStreamer) y, en un venv con `--system-site-packages`, tapa el `cv2` del sistema; el síntoma sería `cap.isOpened() == False` o frames vacíos, no un error de importación.
- **La arquitectura actual ya es la correcta para 2 FPS**: hilo de captura que descarta frames viejos (`drop=true`, `max-buffers=1`) y consumidor que coge el último cuadro. Con 15 Hz de cámara y 0,46 s de inferencia, sin ese descarte la latencia crecería sin límite.
- **Mejora posible sin cambiar nada**: sustituir `avdec_h264` por `nvv4l2decoder` + `nvvidconv` para decodificar en hardware y liberar CPU; el pipeline actual decodifica en CPU. Es un cambio localizado en `PIPELINE`, con el riesgo de que los caps de salida cambien.
- **El «front camera» del Go2 no es RTSP**: es RTP/H.264 sobre multicast. Cualquier ejemplo de tracking que asuma `rtsp://` o `/dev/video0` hay que adaptarlo al pipeline de Unitree.

### Gaps

- No confirmé el modelo/fabricante exacto del sensor frontal (Unitree solo publica resolución, FOV y tasa); no hay hoja de datos del módulo.
- No verifiqué si la cámara de profundidad del EDU comparte el mismo flujo o tiene un topic propio; la documentación consultada solo cubre la cámara frontal.
- No medí la latencia real del pipeline con `avdec_h264` en el Orin NX; el dato de 0,46 s es del detector, no del vídeo.

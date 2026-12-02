# ml: datos, entrenamiento y exportación del detector

Pipeline en PyTorch para el detector de frutos de tomate de Sabueso. Corre en una PC o una GPU externa, **no en el dock**: el dock solo carga el modelo ONNX exportado (`src/deteccion/detector.py`).

## Estado

| Parte | Estado |
| --- | --- |
| Datos, entrenamiento, evaluación, exportación e inferencia | Implementados y probados de punta a punta (prueba de humo en CPU y entrenamiento real en GPU) |
| Entrenamiento real de frutos | **Hecho**: el modelo entregado es la variante **P3** a 1280 px (2026-11-26): mAP@.5 **0,815 en val** y **0,820 en test**, frente a 0,724 y 0,731 de la línea base sin P3. Ver [Variante P3 (entregada)](#variante-p3-entregada) y [Resultados del entrenamiento real](#resultados-del-entrenamiento-real-frutos) |
| Clases | Solo `tomate_verde` y `tomate_maduro` |
| Maleza, hojas, flor, plaga | Maleza: dataset GROUNDBASED_WEED **verificado (ODbL 1.0)** y `preparar_maleza.py` listo y probado con datos sintéticos, pero la **descarga está bloqueada** por el muro anti-bots de DIGITAL.CSIC (ver [Brechas](#brechas-de-datos)) |
| Latencia en el dock | Medida el 2026-11-19 con onnxruntime 1.18.1 en CPU (Jetson Orin, JetPack 5.1.1): **0,46 s** de mediana por cuadro de la cámara (1280×720) y 0,81 s con una imagen de test de 31 tomates; el modelo carga en 0,7 s. No se probó la GPU de la Jetson. En esta PC (CPU), 212 ms por imagen de 720×1280. El P3 entregado tarda 1,13 s con fotos de test de 1280 px, frente a 0,80 s de la línea base (2026-12-02) |

## Formulación y modelo

- **Detección de objetos con cajas**, porque el contrato `Deteccion(clase, confianza, caja)` necesita localización y una escena tiene muchos frutos. Clasificar la imagen completa (PlantVillage) no sirve.
- **Faster R-CNN con MobileNetV3-Large FPN** de torchvision (licencia BSD), preentrenado en COCO y con la cabeza reemplazada. Es pequeño, no depende de Ultralytics (AGPL-3.0) y su exportación a ONNX funciona. No se probaron alternativas: no hay números para compararlas.
- Entrada al modelo: lado largo 1280 px, lado corto mínimo 853, configurables con `SABUESO_MIN` y `SABUESO_MAX` (el primer modelo usaba 640/960; hay que usar el mismo valor al evaluar y exportar). Aumentos: volteo horizontal y brillo/contraste leves.

## Datos

| Fuente | Enlace | Licencia | Clases | Tamaño | Dominio | Decisión |
| --- | --- | --- | --- | --- | --- | --- |
| AerialYield-T2M (consultada el 2026-11-08) | <https://zenodo.org/records/22071809> | CC BY 4.0 (verificada en la API de Zenodo y en el `LICENSE`) | 6 etapas de madurez, cajas COCO | 677 imágenes, 14.303 instancias, 3,2 GB de imágenes | Invernadero comercial (Emiratos Árabes), 535 cuadros cercanos de teléfono y 142 de dron | **Usada** |
| GROUNDBASED_WEED (consultada el 2026-11-16) | <https://doi.org/10.20350/digitalCSIC/17475> | ODbL 1.0 (leída en el `README.txt` oficial del propio ítem) | 5 especies de maleza, tomate y "no reconocida", cajas VOC/COCO/YOLO | 1.216 imágenes de 5184×3888, 20.991 instancias; 8,32 GB en dos ZIP | Campo abierto de tomate (Santa Amalia, Badajoz, España), cenital a 1–1,5 m | **Bloqueada**: el repositorio sirve un reto Anubis y no entrega los ZIP grandes (ver [Brechas](#brechas-de-datos)) |

Cita: el registro pide citar el *Data Descriptor* de AerialYield-T2M (Azam, A., Khalifa University); revisa la referencia exacta en el registro de Zenodo.

Las demás candidatas (Laboro Tomato, tomatOD, PlantDoc, PlantVillage, DeepWeeds, CWFID, GROUNDBASED_WEED, TomatoweedDet, TomatoMAP y otras) están en [`fuentes_datasets.md`](fuentes_datasets.md). Esa tabla la generó un worker de Codex y **solo AerialYield-T2M y GROUNDBASED_WEED están verificados de nuevo por mí**. Todas quedaron descartadas por ahora por licencia no clara, falta de cajas o campos sin verificar.

### Taxonomía

AerialYield tiene 6 etapas (Silal): Green, Breakers, Turning, Pink, Light Red y Red. Se agrupan así (`MAPA_AERIALYIELD` en `comun.py`):

| Clase de Sabueso | Etapas | Color desarrollado |
| --- | --- | --- |
| `tomate_verde` | Green, Breakers, Turning | menos de 40 % |
| `tomate_maduro` | Pink, Light Red, Red | 40 % o más |

Es una decisión de producto: si "maduro" debe significar listo para cosecha, el corte puede moverse. Cambiar la agrupación obliga a reentrenar. La API y la web guardan `clase` como texto libre, así que no hay que tocarlas.

### Splits

Se usan los splits oficiales del dataset: 477 / 105 / 95 imágenes (train / val / test), con semilla 42 y bloques de 300 fotogramas dentro de cada sesión. No comparten bloques entre particiones, pero **las sesiones no se reservan por separado**: es independencia por bloque, no por sesión ni por invernadero. Por eso las métricas serán optimistas respecto a un invernadero nuevo.

**No se usa la exportación YOLO del mismo registro.** Sus carpetas `train`, `val` y `test` suman 989 imágenes (no 677) y repiten archivos entre particiones: 158 nombres coinciden entre `train` y `val` y 134 entre `train` y `test`, y las 40 comparadas entre `train` y `val` eran píxel a píxel idénticas. Usarla filtraría datos de entrenamiento a la evaluación. Además deforma las imágenes a 1024×1024. `preparar_datos.py` lee en cambio las anotaciones COCO, cuyos splits coinciden exactamente con los oficiales y no se solapan.

### Brechas de datos

| Necesidad | Situación | Qué haría falta |
| --- | --- | --- |
| Maleza | GROUNDBASED_WEED tiene **licencia ODbL 1.0 verificada** y los archivos se localizaron con OAI-PMH, pero DIGITAL.CSIC responde con un reto Anubis y corta la descarga de los ZIP de 6,18 GB y 2,13 GB. Se intentó por HTTP (paralelo y secuencial, con rangos) y desde el navegador, sin éxito. `ml/preparar_maleza.py` está escrito y probado con datos sintéticos, pero **no se ejecutó sobre el dataset real** | Volver a intentar la descarga cuando el repositorio lo permita, o pedir los archivos a los autores; o capturar con el robot |
| Hojas sanas/enfermas | PlantDoc tiene cajas pero derechos de imagen sin auditar | Dataset con licencia de imágenes clara |
| Flor y plaga | Sin conjunto con cajas y licencia clara | Captura propia |
| Dominio | Todo el entrenamiento es de un invernadero y de teléfono/dron, no del Go2 | Capturar y etiquetar un recorrido real: otra altura, luz y fondo |

Plan de captura propia: grabar recorridos con la cámara del Go2 en Pampa Concordia, extraer cuadros espaciados (para no tener cuadros casi idénticos), etiquetar en un formato COCO y reservar recorridos completos (no cuadros sueltos) para val y test.

## Reproducir

Requiere Python 3.10 o más reciente. Desde la raíz del repositorio:

```bash
python -m venv .venv && source .venv/bin/activate     # en Windows: .venv\Scripts\activate
pip install -r ml/requirements.txt                    # con GPU NVIDIA, instala antes torch con el índice de tu CUDA

# 1. Datos (3,2 GB en total; la carpeta datos/ está ignorada por Git)
mkdir -p datos/aerialyield && cd datos/aerialyield
B=https://zenodo.org/api/records/22071809/files
for f in dataset_images.zip dataset_detection_coco.zip splits.zip LICENSE; do curl -L -C - -o $f $B/$f/content; done
md5sum dataset_images.zip   # ae1681d872276fa178c54f4d5740d9d9
python -c "import zipfile; zipfile.ZipFile('dataset_detection_coco.zip').extractall('coco'); zipfile.ZipFile('splits.zip').extractall('splits')"
cd ../..

# 2. Preparar a 1280 (reescala conservando la proporción y agrupa clases)
python ml/preparar_datos.py --origen datos/aerialyield --lado 1280 --salida datos/aerialyield/prep1280

# 3. Entrenar la línea base (80 épocas; aquí tardó 2 h 13 min compartiendo GPU)
SABUESO_MIN=853 SABUESO_MAX=1280 python ml/entrenar.py --datos datos/aerialyield/prep1280 --salida datos/ml --epocas 80 --batch 8 --workers 4
#    Si se corta, repetir el mismo comando con --reanudar: continúa desde ultimo.pt (no cambies --epocas al reanudar).
#    --ema 0.999 prueba también la media móvil de pesos y guarda la mejor de las dos en mejor.pt.
#    El modelo entregado (P3) se entrenó con:
#    SABUESO_P3=1 SABUESO_MIN=853 SABUESO_MAX=1280 python ml/entrenar.py --datos datos/aerialyield/prep1280 --salida datos/ml_p3 --epocas 80 --batch 4 --workers 4 --ema 0.999
#    y se evalúa y exporta igual que abajo, con SABUESO_P3=1 y datos/ml_p3/ en lugar de datos/ml/.

# 4. Evaluar en test (mAP, precisión/recall/F1, matriz de confusión, latencia y desglose por fuente)
SABUESO_MIN=853 SABUESO_MAX=1280 python ml/evaluar.py --datos datos/aerialyield/prep1280 --pesos datos/ml/mejor.pt --split test --salida datos/ml/test.json

# 5. Exportar y comprobar que ONNX coincide con PyTorch
SABUESO_MIN=853 SABUESO_MAX=1280 python ml/exportar.py --pesos datos/ml/mejor.pt --salida datos/ml/sabueso.onnx --imagen datos/aerialyield/prep1280/test/20260416_123459_000309.jpg
```

`SABUESO_MIN` y `SABUESO_MAX` tienen que ser los mismos al preparar, entrenar, evaluar y exportar: definen a qué tamaño se reescala la entrada. Dentro del `.onnx` ya quedan fijos, así que el dock no necesita esas variables.

`SABUESO_P3=1` activa un FPN con P3/P4/P5/P6 y anclas de 16–128 px para frutos pequeños; sin la variable se usa el modelo de dos niveles de la línea base. El modelo entregado es P3, así que para reevaluar o reexportar `datos/ml_p3/mejor.pt` hay que definir `SABUESO_P3=1`. Hay que usar el mismo valor en entrenar, evaluar y exportar, y **un checkpoint P3 no carga en el modelo de dos niveles** (ni al revés). La evaluación agrega `AP_por_tamano` (small/medium/large, COCO), `cajas_por_tamano` y `por_sesion`; los resultados del modelo actual no cambian.

Para entregarlo, copia `sabueso.onnx` y `sabueso.onnx.json` a `ml/modelos/`: `scripts/subir_al_robot.sh` los lleva al dock (`~/Workspace/farmbot/datos/modelo/`).

Prueba de humo (CPU, ~1 minuto): añade `--maximo 12 --epocas 2 --batch 2 --salida datos/ml_humo` al paso 3.

Pruebas sin hardware (no necesitan datos ni modelo): `python -m pytest tests`.

Para entrenar en otra PC con GPU y WSL, [`prompt_entrenamiento_gpu.md`](prompt_entrenamiento_gpu.md) es un prompt listo para un agente: instala WSL y PyTorch, descarga los datos, entrena, evalúa y exporta.

### Maleza (segundo modelo, sin datos por ahora)

El modelo de maleza es **otro modelo**, de una sola clase: AerialYield no anota maleza y GROUNDBASED_WEED no anota frutos, así que mezclarlos enseñaría que lo que no lleva caja es fondo. `SABUESO_CLASES=maleza` cambia `CLASES` en `comun.py`; **hay que exportarlo con el mismo valor en preparar, entrenar, evaluar y exportar**, o el `.onnx` no cargará en el dock.

`ml/preparar_maleza.py` lee las anotaciones Pascal VOC, agrupa las 5 especies de maleza en `maleza`, descarta las imágenes con `NR` (no reconocida), conserva las de solo tomate como negativas y reparte 70/15/15 por bloques de 20 nombres consecutivos con semilla 42. Está probado con datos sintéticos, pero **nunca se ejecutó con el dataset real** porque la descarga está bloqueada.

```bash
SABUESO_CLASES=maleza python ml/preparar_maleza.py --origen datos/groundbased
SABUESO_CLASES=maleza python ml/entrenar.py --datos datos/groundbased/prep --salida datos/ml_maleza --epocas 40 --batch 8 --workers 4
SABUESO_CLASES=maleza python ml/evaluar.py --datos datos/groundbased/prep --pesos datos/ml_maleza/mejor.pt --split test --salida datos/ml_maleza/test.json
SABUESO_CLASES=maleza python ml/exportar.py --pesos datos/ml_maleza/mejor.pt --salida datos/ml_maleza/sabueso_maleza.onnx --imagen <una imagen de test>
```

## Resultados del entrenamiento real (frutos)

### Variante P3 (entregada)

Entrenada el 2026-11-26 con `SABUESO_P3=1`, las mismas imágenes a 1280 px y el mismo split: 80 épocas, batch 4, semilla 42 y EMA 0,999 actualizado en cada paso. La mejor época fue la 58, con los pesos EMA. Resultados en `datos/ml_p3/` (no versionado).

| Medida | Línea base | P3 |
| --- | --- | --- |
| Val mAP@.5 / mAP | 0,724 / 0,471 | **0,815 / 0,542** |
| Test mAP@.5 / mAP | 0,731 / 0,460 | **0,820 / 0,536** |
| Test AP@.5 verde / maduro | 0,614 / 0,849 | **0,775 / 0,865** |
| Test mAP@.5 móvil / dron | 0,815 / 0,639 | **0,834 / 0,824** |
| Dock CPU, foto de test 1280 px (mediana) | 0,80 s | 1,13 s |

La mejora se concentra en los frutos verdes y en las imágenes de dron, donde dominan las cajas pequeñas, que es lo que el nivel P3 busca. El costo es un 41 % más de latencia en la CPU del dock. Precisión, recall y F1 del P3 se calcularon con el emparejamiento corregido de `evaluar.py` y no se comparan directamente con las tablas de abajo; el mAP sí.


Línea base sin P3, entrenada el 2026-11-15 y 16 en esta PC: **NVIDIA GeForce RTX 5070 Laptop (8 GB de VRAM)**, driver 582.05, dentro de WSL2 (Ubuntu 26.04). Versiones: Python 3.14.4, torch 2.15.0+cu132, torchvision 0.29.2, onnxruntime 1.32.0, numpy 2.5.4, OpenCV 5.0.0. Tanto la línea base como el P3 usan **lado largo 1280** (`SABUESO_MIN=853 SABUESO_MAX=1280`); los comandos están en [Reproducir](#reproducir).

`preparar_datos.py` no omitió ninguna imagen. A 1280 salen 477 / 105 / 95 imágenes y 10.042 / 1.936 / 2.202 cajas (a 960 eran 10.018 / 1.933 / 2.200: al haber más resolución se descartan menos cajas de menos de 4 px).

Condiciones del modelo final: 80 épocas, batch 8, 4 procesos de carga, SGD con `lr` 0,01 y `CosineAnnealingLR`, AMP, semilla 42. Tiempo de pared **2 h 13 min**, compartiendo GPU con el experimento de 960 durante la primera mitad. La mejor época fue la **19**; después el val se queda en ~0,71, así que entrenar más no aporta. El modelo se elige por mAP@.5 en val, nunca por test.

### Por qué 1280 y no 960

| Experimento | Mejor época | mAP@.5 val | mAP val |
| --- | --- | --- | --- |
| 960 px, 40 épocas (primer modelo) | 29 | 0,654 | 0,403 |
| 960 px, 80 épocas (cortado en la 53) | 30 | 0,658 | 0,401 |
| **1280 px, 80 épocas (línea base)** | 19 | **0,724** | **0,471** |

Doblar las épocas a 960 no cambió nada; subir la resolución sí. Encaja con el diagnóstico previo: el 51 % de las cajas de test son "small" (menos de 32² px) y el 44 % "medium" (32²–96²), así que el límite eran los frutos pequeños, no el calendario. A 1280 la mejor época también cae temprano (19), de modo que la ganancia viene de la resolución y no de entrenar más.

### Curva

| Época | Pérdida | mAP@.5 val | mAP val |
| --- | --- | --- | --- |
| 1 | 1,01 | 0,626 | 0,351 |
| 5 | 0,616 | 0,701 | 0,447 |
| 10 | 0,532 | 0,714 | 0,462 |
| 19 | 0,455 | **0,724** | 0,471 |
| 40 | 0,379 | 0,709 | 0,466 |
| 80 | 0,326 | 0,709 | 0,465 |

La pérdida de entrenamiento baja hasta el final. El máximo de validación está en la época 19 y mAP@.5 baja de 0,724 a 0,709 en la época 80. El reparto por bloques dentro de un solo invernadero no permite evaluar generalización a otro entorno. Consulte la [evaluación del detector](../documentacion/investigacion/reports/evaluacion_detector.md).

Las matrices y métricas de precisión, recall y F1 son del evaluador original. El emparejamiento diagnóstico ahora busca la mejor predicción libre y puede modificar esos valores al volver a calcularlos. COCO mAP se calcula por separado.

### Val (105 imágenes, `mejor.pt`)

| Medida | Valor |
| --- | --- |
| mAP@[.5:.95] | 0,471 |
| mAP@.5 | 0,724 |
| AP@.5 `tomate_verde` | 0,694 |
| AP@.5 `tomate_maduro` | 0,754 |
| Precisión / recall / F1 `tomate_verde` | 0,749 / 0,673 / 0,709 |
| Precisión / recall / F1 `tomate_maduro` | 0,709 / 0,717 / 0,713 |

Matriz de confusión (filas real, columnas predicho [verde, maduro, fondo]): verde [1125, 12, 534]; maduro [15, 190, 60]; fondo [363, 66, –].

### Test (95 imágenes)

| Medida | Valor |
| --- | --- |
| mAP@[.5:.95] | 0,460 |
| mAP@.5 | 0,731 |
| AP@.5 `tomate_verde` | 0,614 |
| AP@.5 `tomate_maduro` | 0,849 |
| Precisión / recall / F1 `tomate_verde` | 0,629 / 0,607 / 0,618 |
| Precisión / recall / F1 `tomate_maduro` | 0,803 / 0,799 / 0,801 |

Matriz de confusión (mismo orden): verde [1213, 6, 779]; maduro [8, 163, 33]; fondo [706, 34, –].

### Por fuente

Las métricas globales mezclan dos dominios muy distintos. En val, 90 imágenes son de móvil y 15 de dron; en test, 60 y 35.

| Split | Fuente | Imágenes | mAP@.5 | AP@.5 verde | AP@.5 maduro | F1 verde | F1 maduro |
| --- | --- | --- | --- | --- | --- | --- | --- |
| val | móvil | 90 | 0,772 | 0,782 | 0,763 | 0,795 | 0,724 |
| val | dron | 15 | 0,448 | 0,505 | 0,391 | 0,546 | 0,182 |
| test | móvil | 60 | 0,815 | 0,775 | 0,856 | 0,777 | 0,811 |
| test | dron | 35 | 0,639 | 0,490 | 0,788 | 0,510 | 0,731 |

El dron sigue siendo el punto débil (0,639 frente a 0,815), aunque mejoró mucho respecto al modelo de 960 (0,472). Su AP de `tomate_maduro` en val es ruido: hay **3 cajas maduras** en 15 imágenes de dron. En test hay **22 cajas** maduras de dron en 35 imágenes, así que ese 0,788 tampoco es una medida estable.

### ONNX frente a PyTorch

`exportar.py` sobre `20260416_123459_000309.jpg`: **31 detecciones** con puntaje ≥ 0,5 en PyTorch y **31** en ONNX Runtime, con diferencia máxima de cajas de **0,000 px**. Latencia ONNX en CPU de esta PC: **212 ms** por imagen de 720×1280 (con el modelo de 960 eran 161 ms a 540×960: +32 %). En la GPU de esta PC, PyTorch tarda 25,2 ms de media (p95 17,0; la primera imagen incluye el calentamiento). **Ninguna de estas cifras es la latencia del dock.**

El `.onnx` entregado (P3, 67 MB) está versionado en [`modelos/`](modelos/) junto a sus clases y una ficha con los md5; el `.pt` no se versiona. Para probarlo sin PyTorch: `python ml/probar_onnx.py --modelo ml/modelos/sabueso.onnx --imagen foto.jpg`.

### Límites de estos números

- Un solo invernadero (Emiratos Árabes) y cámaras de teléfono y dron, no la del Go2: altura, ángulo, luz y fondo serán distintos.
- En test el 37 % de las imágenes son de dron (35 de 95) frente al 19 % en train (92 de 477).
- `tomate_maduro` tiene 204 cajas en test y solo 22 de ellas son de dron: su AP es ruidoso por fuente.
- Las cajas de menos de 4 px se descartan; a 1280 se pierden menos que a 960, pero siguen fuera los frutos más pequeños.
- El modelo de 1280 es más lento: si el dock no llega, el de 960 queda guardado en `frutos_anterior_960/` y rinde 0,637 de mAP@.5 en test.

## Resultados de la prueba de humo

12 imágenes de entrenamiento, 2 épocas, CPU, evaluada en las 20 primeras imágenes de test. **Solo demuestra que el pipeline funciona.** No es una métrica del modelo.

| Medida | Valor |
| --- | --- |
| Pérdida de entrenamiento (época 1 → 2) | 1,49 → 1,17 |
| mAP@.5 en val (época 1 → 2) | 0,20 → 0,23 |
| `tomate_verde` en test (umbral 0,5) | precisión 0,66, recall 0,28, F1 0,39 |
| `tomate_maduro` en test | 0 (no aprendió la clase con tan pocos datos) |
| Matriz de confusión, filas real, columnas predicho [verde, maduro, fondo] | verde [78, 0, 201]; maduro [23, 0, 67]; fondo [17, 0, –] |
| ONNX frente a PyTorch | 6 y 6 detecciones sobre 0,5, diferencia máxima de cajas 0,000 px |

Latencia, medida en un AMD Ryzen 7 7730U (CPU, sin GPU), por imagen de 540×960:

| Ruta | Latencia |
| --- | --- |
| PyTorch, media (p95) | 660 ms (741 ms) |
| ONNX Runtime | 447 ms |

**Esto no es la latencia del dock.** La Jetson puede ir más rápido con GPU o más lento en CPU; hay que medirla allí.

## Límites conocidos

- Hay modelo de frutos entrenado y métricas reales (sección anterior), pero de un solo invernadero y con cámaras de teléfono y dron: falta medirlo en el dominio del Go2.
- Los datos vienen de un solo invernadero, con teléfono y dron. Con el Go2 la altura, el ángulo y la luz serán distintos y la precisión puede bajar mucho.
- Hay desbalance: tras agrupar, train tiene 8.475 cajas `tomate_verde` y 1.543 `tomate_maduro` (val 1.671 y 262; test 1.996 y 204). Con solo 204 maduros en test, el AP de esa clase será ruidoso. La proporción de dron en test (35 de 95 imágenes) es mayor que en train (92 de 477): por eso `evaluar.py` también reporta las métricas por fuente (`por_fuente`).
- Las clases se evalúan por la agrupación de etapas; las etapas intermedias (Turning, Pink) son ambiguas incluso para una persona.
- La referencia medida en el dock usa ONNX Runtime 1.18.1 en CPU, a unos 2 cuadros por segundo. El arranque permite calificar un wheel CUDA propio de JetPack mediante el [procedimiento GPU](../documentacion/guias/gpu_dock.md).
- El registro puede repetir el mismo fruto en cuadros seguidos (pendiente ya anotado en `src/recorrido`).

## Siguientes pasos

1. Reducir el desajuste de dominio: capturar y etiquetar un recorrido con el Go2 y reentrenar.
2. Decidir si 0,46 s por cuadro en la CPU del dock alcanza para el recorrido o si se prueba la GPU de la Jetson.
3. Resolver la licencia de un dataset de maleza en tomate, o capturar y etiquetar un recorrido con el Go2 (esto también cubre el desajuste de dominio).
4. Con datos propios, reentrenar con las clases ampliadas y reservar recorridos completos para val y test.

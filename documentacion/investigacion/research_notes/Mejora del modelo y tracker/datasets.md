# Datasets públicos para detección de tomate (fruto) y tracking

**Fecha de consulta:** 2026-11-20

**Alcance:** fuentes con cajas de fruto de tomate, licencia explícita y cifras verificables; foco 2024-2026.

**Método:** páginas oficiales del dataset (Zenodo, bonndata, 4TU, DIGITAL.CSIC, GitHub del autor, Scientific Data, Frontiers), API de Zenodo y README/raw de GitHub. Cuando un número solo aparece en un agregador (Dataset Ninja, Roboflow, Hugging Face) se marca como **reportado por terceros**. No se usaron blogs.

**Baseline local (dado, no re-investigado):** AerialYield-T2M, 677 imágenes, 14.303 instancias, CC BY 4.0; tras 1280 px quedan 10.042/1.936/2.202 cajas (477/105/95 imágenes); mAP@.5 0,724 val / 0,731 test; móvil 0,815 vs dron 0,639.

---

## 1. Resumen ejecutivo

1. **No existe un dataset público que cubra el dominio del Go2** (cámara frontal a 0,5-1 m, en movimiento, invernadero comercial, luz artificial). Los datasets grandes son estáticos, de teléfono o dron, y de otros invernaderos/países. La mejora debe venir primero de **captura propia**, no de añadir otro dataset académico.
2. **Solo tres fuentes públicas superan 5.000 cajas de fruto con licencia clara:** AerialYield-T2M (14.303, CC BY 4.0, ya en uso), Laboro Tomato (9.777, CC BY-NC-SA 4.0, solo investigación) y AgRobTomato (6.084 según tercero, CC BY 4.0). BUTom21, la siguiente en calidad de anotación, es pequeña (293 imágenes) y no publica el total de instancias.
3. **La fuente más alineada con el robot es AgRobTomato**: cámara ZED en robot móvil, 1280×720, invernadero, 449 imágenes y 6.084 cajas. Es la única con volumen (>5.000 cajas), perspectiva de robot y licencia comercial-permitida. Su debilidad es el desbalance extremo de madurez (solo 30 cajas "riped").
4. **Para el tracker, BUTom-ST21 es la mejor opción pública**: 217 secuencias, 13.671 imágenes, 22 secuencias de evaluación con etiquetado manual, CC BY 4.0. NeSTCount aporta GT MOT de tomate, pero **no publica los frames** (solo bajo petición), así que no es utilizable directamente.
5. **No recomendable** para este problema: PlantDoc (enfermedades de hoja, no fruto), PhenoBench (remolacha azucarera, no tomate), TomatoweedDet y GROUNDBASED_WEED (malas hierbas, no fruto), TomatoMAP (cajas de regiones de la planta, no frutos individuales).
6. **Etiquetado asistido:** hay evidencia cuantitativa de que SAM 2 reduce el tiempo por máscara de 9,7 s (polígono) a 1,6-2,1 s, con el 94 % de máscaras propagadas en secuencias. Es la vía correcta para las capturas del Go2.
7. **Datos sintéticos:** la evidencia existe pero es débil y cualitativa; sirven para pre-entrenar o aumentar iluminación/oclusión, no para sustituir capturas reales.

### Orden recomendado (detalle en §6)

| Orden | Acción | Esfuerzo | Por qué |
|---|---|---|---|
| 0 | Test set propio del Go2 (200-400 imágenes, nunca entrenado) | Medio | Sin él no se puede saber si algo mejora el dominio real |
| 1 | Captura propia + etiquetado asistido SAM 2 / Grounding DINO | Alto | Único camino para cubrir altura, ángulo, movimiento y luz del Go2 |
| 2 | AgRobTomato (CC BY 4.0) | Bajo | Dominio robot/invernadero, 6.084 cajas, licencia limpia |
| 3 | Laboro Tomato (solo si el proyecto es no comercial) | Medio | 9.777 cajas, alta resolución, primeros planos; NC |
| 4 | BUTom21 como test de estrés (diminutos, ocluidos, blur) | Bajo | Calidad de anotación y casos difíciles; 293 imágenes |
| 5 | tomatOD como validación cruzada | Bajo | 2.418 cajas limpias, invernadero, pero NC |
| 6 | Kaggle 895 / Roboflow 3,2k solo para tapar huecos | Bajo | Útiles pero duplicados y con licencias heterogéneas |
| 7 | Sintéticos + aumento agresivo, con ablación | Medio | Evidencia prometedora pero no concluyente en tomate |

---

## 2. Tabla comparativa

Leyenda: **✓** verificado en la fuente oficial; **≈** reportado por tercero; **s.d.** sin dato publicado; **n/a** no aplica.

| Dataset | Año | Escena / cámara | Imágenes | Instancias con caja | Clases | Licencia | Acceso | Veredicto |
|---|---|---|---|---|---|---|---|---|
| **AerialYield-T2M** (Zenodo 22071809) | 2026 | Invernadero comercial, UAE; 535 frames de vídeo cercano (teléfono) + 142 de dron | 677 ✓ | 14.303 ✓ | 6 etapas → 2 | **CC BY 4.0** ✓ | Zenodo; **archivos restringidos** hoy (ver §4) | Base actual. Mantener; ponderar dron |
| **AgRobTomato** (Zenodo 5596799) | 2021 | Invernadero, Barroselas (Portugal); robot AgRob v16 con ZED, 1280×720, frontal-oblicuo | 449 ✓ | **6.084** ≈ | 4 madurez | **CC BY 4.0** ✓ | ZIP directo 137 MB ✓ | **Añadir primero**. Único dominio robot |
| **Laboro Tomato** (GitHub laboroai) | 2020 | Explotación local (país no indicado); 2 cámaras de teléfono, 3024×4032 / 3120×4160; primer plano | 804 ✓ | **9.777** ✓ (7.781+1.996) | 6 (3 madurez × 2 tamaños) | **CC BY-NC-SA 4.0** ✓ | S3 directo 1,65 GB ✓ | Gran volumen y cercanía; **NC** |
| **tomatOD** (GitHub up2metric) | 2020 | Invernadero (origen no indicado); teléfono, primer plano | 277 ✓ | 2.418 ✓ | 3 madurez | **CC BY-NC-SA 4.0** ✓ | S3 del README devuelve **403** hoy (ver §4) | Validación cruzada; **NC** |
| **BUTom21** (bonndata DHTEH1) | 2021/2026 | Invernadero comercial-like, Bonn (Alemania); RealSense D435i RGB-D, 720×1280; robot | 293 ✓ (123/72/98) | s.d. (COCO completo) | 5 madurez | **CC BY 4.0** ✓ | ZIP ~4 GB, descarga directa ✓ | Test de estrés; todos los frutos anotados |
| **BUTom-ST21** (bonndata TTPCNV) | 2026 | Mismo invernadero; 217 secuencias de vídeo, RGB-D, poses | 13.671 ✓ (7.749+4.536+1.386) | s.d. por frame | 5 madurez + tracking | **CC BY 4.0** ✓ | ~40 GB en 7 partes ✓ | **Mejor para el tracker**; train/val pseudo-etiquetado |
| **TomatoMAP** (Scientific Data) | 2026 | Fenotipado en maceta/turntable; 12 poses × 4 alturas; 1080×1440 y 3648×5472 | 68.080 ✓ | 7 cajas de **región** por imagen (≈476k), no frutos | 50 BBCH + 7 ROI | Artículo CC BY 4.0; depósito por verificar | GitHub + enlace de datos | **No usar para fruto**; sí para madurez/clasificación |
| **TomatoweedDet** (Frontiers Plant Sci.) | 2026 | Campo abierto, Turquía; iPhone 11/14 Pro Max + DJI Mavic 3 Pro | 32.607 ✓ | 44.165 ✓ | 2 especies de malas hierbas | Artículo CC BY 4.0; dataset por verificar | No verificado | **No usar**: no anota fruto |
| **GROUNDBASED_WEED** (DIGITAL.CSIC) | 2025 | Campo, España; Canon PowerShot SX540 HS, **cenital a 1-1,5 m**, 5184×3888 | s.d. | n/a (clasificación de plántulas) | 6 especies de malas hierbas + NR | **ODbL 1.0** ✓ | DIGITAL.CSIC directo | **No usar**: no es fruto |
| **PhenoBench** | 2023 | Dron, campo; remolacha azucarera | 2.179 ✓ (1.407+772) | máscaras semánticas/instancia | cultivo/mala hierba | CC BY-SA 4.0 ✓ | ZIP 7,6 GB ✓ | **No usar**: no es tomate |
| **PlantDoc** | 2019/2020 | Imágenes web de hojas | 2.598 ✓ | cajas de hoja/enfermedad | 13 especies, hasta 17 enfermedades | CC BY 4.0 (según Dataset Ninja) ≈ | GitHub/Kaggle | **No usar**: hoja, no fruto |
| **Roboflow Universe** (varios) | 2021-2024 | Invernadero/campo; mixto | 272-3.200 ≈ | s.d. | 2-3 (ripe/unripe, fresh/rotten) | Varía por proyecto | Requiere cuenta/API key | Solo para huecos; licencia caso a caso |
| **Kaggle `andrewmvd/tomato-detection`** | 2020 | Invernadero de cristal, Chongming (China); 500×400 | 895 ✓ | **4.930** ≈ (espejo HF) | 1 (`tomato`) | No declarada en Kaggle; crédito a MakeML | Kaggle con login; espejo HF sin login | Útil como genérico; sin madurez |
| **Rob2Pheno** (4TU) | 2020/2021 | Invernadero de producción, Enza Zaden (NL); RealSense RGB-D | s.d. (paquete 196 MB) | instancias de fruto | 1-2 clases | **CC0** ✓ | 4TU directo ✓ | Pequeño; interesante por RGB-D y CC0 |
| **NeSTCount** (Zenodo 21636487) | 2026 | Campo, cámara en movimiento; 8 secuencias × 800 frames | 6.400 frames | GT MOT por fruto | 4 cultivos (2 de tomate) | Por verificar | Solo GT; **frames bajo petición** | No utilizable directamente |

---

## 3. Fichas y verificación

### 3.1 AerialYield-T2M (base actual)

- **Verificado en la ficha de Zenodo:** 677 frames RGB, 535 de vídeo cercano y 142 de dron, invernadero comercial de Silal IO (EAU), 14.303 instancias en 6 etapas (Green, Breakers, Turning, Pink, Light Red, Red), máscaras binarias por clase, mapas semánticos, polígonos, cajas, crops de clasificación, conteos por imagen y split determinista por bloques. Licencia **CC BY 4.0**. — [Zenodo 22071809](https://doi.org/10.5281/zenodo.22071809) (consultado 2026-11-20).
- **Verificado localmente (baseline del equipo):** 3,2 GB; 477/105/95 imágenes; 10.042/1.936/2.202 cajas tras 1280 px; 8.475 verdes vs 1.543 maduros en train y 1.996 vs 204 en test.
- **Observación de acceso (2026-11-20):** la página del registro muestra la sección **Files** con el aviso **"Restricted"**, la API devuelve `403` en `/api/records/22071809/files` y `files: []` en el metadato. Es decir, **hoy los archivos no son públicos**, aunque el registro esté publicado con CC BY 4.0 y el equipo ya tenga una copia local. Puede ser un embargo temporal hasta la publicación del Data Descriptor; conviene **conservar y respaldar la copia local** y no asumir que se podrá re-descargar. — [Zenodo 22071809](https://zenodo.org/records/22071809) (consultado 2026-11-20).
- **Uso recomendado:** mantener como base; separar métricas móvil/dron; no entrenar con frames de dron si el test es solo Go2 (o usarlos solo como regularización).

### 3.2 AgRobTomato — la incorporación más rentable

- **Verificado en la ficha oficial:** 449 imágenes de 1280×720, capturadas por el robot móvil AgRob v16 con cámara ZED en un invernadero de Barroselas (Viana do Castelo, Portugal), los días 6 y 8 de agosto de 2020; frames muestreados cada 3 s con ~60 % de solape; 4 clases de madurez (Unriped, Breaking Stage, Reddish, Riped); anotado con CVAT; licencia **CC BY 4.0**; ZIP de 137 MB. — [Zenodo 5596799](https://zenodo.org/records/5596799), [API](https://zenodo.org/api/records/5596799) (consultado 2026-11-20).
- **Reportado por tercero:** 6.084 objetos anotados, 14 imágenes sin anotar; desglose: unriped 5.594, breaking 276, reddish 184, riped 30. — [Dataset Ninja](https://datasetninja.com/ag-rob-tomato) (consultado 2026-11-20). La ficha oficial **no** publica el total de cajas, así que el número es consistente pero no verificado en origen.
- **Implicación:** es el único dataset con perspectiva de robot móvil y licencia que permite uso comercial. El desbalance es extremo: al colapsar a 2 clases quedarían ~5.594 verdes y ~490 maduros (breaking+reddish+riped), es decir ~8 % de maduros. Sirve sobre todo para **dominio y verdes**, no para aprender maduros.
- **Riesgo de duplicados:** las imágenes del 8 de agosto también están en el repositorio de INESC TEC (`rdm.inesctec.pt/dataset/ii-2021-001`). No combinar ambas copias sin deduplicar.

### 3.3 Laboro Tomato — volumen y primeros planos, pero NC

- **Verificado en el README oficial:** 804 imágenes; 643 train / 161 test; 6 clases (`b_fully_ripened`, `b_half_ripened`, `b_green`, `l_fully_ripened`, `l_half_ripened`, `l_green`); 7.781 cajas en train y 1.996 en test (**9.777 total**); resoluciones 3024×4032 y 3120×4160; dos cámaras de teléfono en una explotación local; incluye subsets `tomato_big` (353/89) y `tomato_little` (289/73). Licencia **CC BY-NC-SA 4.0**; uso comercial requiere contacto con Laboro.AI. Descarga directa por S3 (`laboro_tomato.zip`, 1.645.418.377 bytes, HEAD 200 el 2026-11-20). — [GitHub LaboroTomato](https://github.com/laboroai/LaboroTomato) (consultado 2026-11-20).
- **Ventaja para el Go2:** son primeros planos de fruto a distancia corta, con frutos grandes y pequeños, muy alineados con la cámara frontal a 0,5-1 m.
- **Riesgo legal:** NC + SA. Un modelo entrenado con estos datos y usado en un producto comercial es zona gris; para TFG/investigación es aceptable. Los subsets `big`/`little` **solapan** con `tomato_mixed`: no sumar los tres.

### 3.4 tomatOD — pequeño, limpio, NC

- **Verificado en el README oficial:** 277 imágenes, 2.418 cajas, 3 clases (unripe 1.592, semi-ripe 395, fully-ripe 431), invernadero, anotación experta, COCO; split 222/55 imágenes y 1.952/466 cajas; licencia **CC BY-NC-SA 4.0**; el README enlaza `tomatOD_images.zip` y `tomatOD_annotations.zip` en S3, pero **ambas URLs devuelven HTTP 403 el 2026-11-20** (bucket cerrado o enlace caducado). Habría que pedir acceso a los autores o buscar un espejo. — [GitHub tomatOD](https://github.com/up2metric/tomatOD) (consultado 2026-11-20).
- **Uso:** validación cruzada de dominio y comprobación de que el remapeo de clases no rompe; no aporta volumen.

### 3.5 BUTom21 — 293 imágenes, pero las mejores para casos difíciles

- **Verificado en bonndata:** 293 imágenes (123 train / 72 valid / 98 eval), RGB + profundidad ruidosa, dos RealSense D435i, dos días de captura, invernadero comercial-like de la Universidad de Bonn (Campus Klein-Altendorf), tomate "sweeterno"; 5 subclases de madurez (red, mixed_red, green, orange, mixed_orange); **se anotan todos los tomates de la escena**, no solo los del primer plano; COCO con polígonos y cajas; licencia **CC BY 4.0**. — [bonndata DHTEH1](https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/DHTEH1/), [estructura](https://bonndata.uni-bonn.de/catalog/downloads/54969/BUTom21_structure.md) (consultado 2026-11-20).
- **No verificado:** el total de instancias. El README y la ficha no lo publican; el JSON COCO está dentro del ZIP (varios GB; tamaño exacto no comprobado). Es un **vacío** de esta investigación.
- **Valor:** casos de oclusión, frutos diminutos, desenfoque por vibración, variación de iluminación y filas interiores/exteriores; es un test de estrés excelente y barato de evaluar.

### 3.6 BUTom-ST21 — la referencia para tracking

- **Verificado en bonndata:** 217 secuencias (123 train / 72 valid / 22 eval), 13.671 imágenes (7.749 pseudo-etiquetadas en train, 4.536 en valid, 1.386 con GT manual en eval), poses de cámara por secuencia, RGB-D, generadas con un enfoque de neural radiance field a partir de BUTom21; pensado para detección, segmentación, **multi-object tracking** y video instance segmentation; licencia **CC BY 4.0**; archivos en 7 partes (~40 GB: ~30 GB RGB + ~6,7 GB profundidad + 3,3 GB poses). — [bonndata TTPCNV](https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/TTPCNV/) (consultado 2026-11-20).
- **Limitación:** train/valid son pseudo-etiquetas; solo eval es GT humano. Para el tracker, usar eval para medir y train/valid para pre-entrenar con cuidado.
- **Riesgo de fuga:** BUTom21 y BUTom-ST21 derivan de las mismas imágenes; no mezclar una en train y la otra en test.

### 3.7 TomatoMAP — no es un dataset de frutos

- **Verificado en Scientific Data:** 68.080 imágenes RGB; 3.616 macrofotografías 3648×5472 con anotación semántica y 64.464 imágenes 1080×1440 capturadas en 12 poses × 4 alturas; 101 plantas, 32 fechas, 163 días; **cajas manuales para 7 regiones de interés** (hojas, panícula, flores, racimo de frutos, brote axilar, brote y planta entera), no para frutos individuales; 50 clases BBCH; licencia del artículo CC BY 4.0. — [Scientific Data](https://www.nature.com/articles/s41597-026-06926-9) (consultado 2026-11-20).
- **Conclusión:** útil para clasificación de estado fenológico o para pre-entrenar un backbone de plantas, **no** para producir cajas de tomate verde/maduro. Además, el dominio es maceta/turntable, no invernadero de producción.

### 3.8 TomatoweedDet y GROUNDBASED_WEED — malas hierbas, no fruto

- **TomatoweedDet:** 32.607 imágenes y 44.165 cajas, 2 especies de malas hierbas, campo abierto en Turquía, iPhone 11/14 Pro Max y DJI Mavic 3 Pro, 2026. — [Frontiers in Plant Science](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2026.1861020/full) (consultado 2026-11-20). No anota frutos de tomate; **descartar** para este objetivo.
- **GROUNDBASED_WEED:** imágenes RGB de tomate en campo (Badajoz, España, 2021-2022) para **clasificación temprana de malas hierbas**; Canon PowerShot SX540 HS, 5184×3888, cenital desde 1-1,5 m; 6 especies de malas hierbas + clase NR; anotaciones Pascal VOC/YOLO/COCO; licencia **ODbL 1.0**. — [DIGITAL.CSIC](https://doi.org/10.20350/digitalCSIC/17475), [README](https://digital.csic.es/bitstream/10261/396144/9/README.txt) (consultado 2026-11-20). No es detección de fruto; **descartar**.

### 3.9 PhenoBench y PlantDoc — descartar explícitamente

- **PhenoBench:** 1.407 imágenes train + 772 val, 1024×1024, máscaras semánticas e instancia de **remolacha azucarera** y malas hierbas, no tomate; CC BY-SA 4.0; ZIP 7,6 GB. — [phenobench.org](https://www.phenobench.org/dataset.html), [GitHub](https://github.com/PRBonn/phenobench) (consultado 2026-11-20).
- **PlantDoc:** 2.598 imágenes, 13 especies y hasta 17 clases de **enfermedades de hoja**; las imágenes de tomate son hojas, no frutos; licencia CC BY 4.0 según Dataset Ninja (no verificada en la fuente primaria); imágenes raspadas de Google/Ecosia, con riesgo de procedencia. — [GitHub PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) (consultado 2026-11-20).

### 3.10 Roboflow Universe, Kaggle y Hugging Face

- **Kaggle `andrewmvd/tomato-detection`:** 895 imágenes con anotaciones Pascal VOC, una sola clase `tomato`; 4.930 cajas según el espejo de Hugging Face `Project-AgML/tomato_detection_kaggle` (895 filas, 189 MB), que cita el estudio SWMD-YOLO (Agronomy 2025) y describe las fotos como tomadas en un invernadero de cristal en Chongming (Shanghái). — [Kaggle](https://www.kaggle.com/datasets/andrewmvd/tomato-detection), [HF](https://huggingface.co/datasets/Project-AgML/tomato_detection_kaggle) (consultado 2026-11-20). **Licencia no declarada** en Kaggle; el espejo HF no aclara licencia. Riesgo de procedencia.
- **Roboflow Universe:** el proyecto "Tomato Detection" tiene 749 imágenes y 3 clases (ripe, semiripe, unripe); "Tomato Detection Fresh or Rotten" tiene 3,2k imágenes y 2 clases (Fresh/Rotten), con mAP@50 99,2 % reportado por la propia plataforma. — [Tomato Detection](https://universe.roboflow.com/tomato-dataset/tomato-detection-mvx2i), [Fresh/Rotten](https://universe.roboflow.com/tomat-pilnd/tomato-detection-fresh-or-rotten) (consultado 2026-11-20). La descarga requiere cuenta/API key; **la licencia cambia por proyecto** y muchas veces no está clara.
- **Duplicación:** los 895 de Kaggle y varios proyectos de Roboflow son la misma colección re-subida. Si se combinan, **deduplicar por hash perceptual** antes de contar instancias.

### 3.11 Rob2Pheno — pequeño pero CC0 y RGB-D

- **Verificado en 4TU:** dataset de imágenes RGB-D de tomate en invernadero de producción (Enza Zaden BV), cámaras RealSense, anotación a nivel de instancia de fruto para detectores tipo Mask R-CNN/YOLACT; licencia **CC0**; 7 archivos, 196 MB de paquete (RGB.tar.gz 162 MB, Depth.tar.gz 33 MB, JSON train/val de 1 y 2 clases). — [4TU](https://data.4tu.nl/articles/dataset/Rob2Pheno_Annotated_Tomato_Image_Dataset/13173422) (consultado 2026-11-20).
- **No verificado:** número de imágenes. El "7.675" de la página es una estadística de uso, no un conteo de imágenes. El paquete es pequeño, así que no puede tener miles de imágenes de alta resolución; tratar como complemento, no como fuente principal.

### 3.12 NeSTCount — tracking de tomate, pero sin frames

- **Verificado en Zenodo:** 8 secuencias de 800 frames contiguos (4 cultivos, 2 de tomate), GT en formato MOT con identidades globales por fruto, `seqinfo.ini`; **los frames RGB no se incluyen** y se obtienen del autor bajo petición; el ZIP de 10,3 GB no contiene el vídeo. — [Zenodo 21636487](https://zenodo.org/records/21636487) (consultado 2026-11-20).
- **Conclusión:** interesante como referencia metodológica de tracking (Neighborhood Structure-Based Tracking), no como dataset descargable.

---

## 4. Acceso y descarga (estado a 2026-11-20)

| Fuente | Enlace | Método | ¿Registro? | Estado |
|---|---|---|---|---|
| AerialYield-T2M | https://doi.org/10.5281/zenodo.22071809 | Zenodo | No | **Restringido**: la página muestra "Restricted" y la API de archivos devuelve 403; el equipo conserva copia local |
| AgRobTomato | https://zenodo.org/records/5596799 | ZIP directo 137 MB | No | **Verificado** (HEAD 200, 136.994.019 bytes) |
| Laboro Tomato | http://assets.laboro.ai.s3.amazonaws.com/laborotomato/laboro_tomato.zip | S3 directo 1,65 GB | No | **Verificado** (HEAD 200, 1.645.418.377 bytes) |
| tomatOD imágenes | https://datasets-u2m.s3.eu-west-3.amazonaws.com/tomatOD_images.zip | S3 directo | No | **No disponible hoy**: HEAD 403 |
| tomatOD anotaciones | https://datasets-u2m.s3.eu-west-3.amazonaws.com/tomatOD_annotations.zip | S3 directo | No | **No disponible hoy**: HEAD 403 |
| BUTom21 | https://doi.org/10.60507/FK2/DHTEH1 | ZIP de varios GB | No | **Verificado** (ficha, README y estructura; tamaño no comprobado) |
| BUTom-ST21 | https://doi.org/10.60507/FK2/TTPCNV | 7 partes ~40 GB | No | **Verificado** (ficha y archivos listados) |
| TomatoMAP | https://0yj.github.io/tomato_map/ + GitHub 0YJ/TomatoMAP | Enlace del sitio | No | **No verificado** el depósito exacto |
| TomatoweedDet | https://doi.org/10.3389/fpls.2026.1861020 | No indicado | s.d. | **No verificado** |
| GROUNDBASED_WEED | https://doi.org/10.20350/digitalCSIC/17475 | DIGITAL.CSIC | No | **Verificado** (README y licencia) |
| PhenoBench | https://www.phenobench.org/dataset.html | ZIP 7,6 GB | No | **Verificado** |
| PlantDoc | https://github.com/pratikkayal/PlantDoc-Dataset | GitHub / Kaggle | No / sí | **Verificado** el repo; licencia no verificada |
| Kaggle 895 | https://www.kaggle.com/datasets/andrewmvd/tomato-detection | Kaggle | **Sí** | **Verificado** con login |
| Espejo HF 895 | https://huggingface.co/datasets/Project-AgML/tomato_detection_kaggle | `datasets` / HTTP | No | **Verificado** (189 MB, 895 filas) |
| Roboflow Universe | https://universe.roboflow.com/ | SDK/API | **Sí** (cuenta + API key) | **Verificado** el requisito de plataforma; licencia por proyecto |
| Rob2Pheno | https://doi.org/10.4121/13173422 | ZIP 196 MB | No | **Verificado** |
| NeSTCount | https://zenodo.org/records/21636487 | ZIP 10,3 GB (solo GT) | No | **Verificado**; frames bajo petición |

**Conclusión de acceso:** las fuentes grandes y limpias (AgRobTomato, BUTom21/ST21, PhenoBench, Rob2Pheno, Kaggle vía espejo HF) se descargan **sin registro**. **Laboro** también es descarga directa por S3 (1,65 GB). **AerialYield está restringido hoy** y **tomatOD devuelve 403**: son las dos excepciones que obligan a conservar copia local o pedir acceso. **GROUNDBASED_WEED** tiene README y licencia verificados, pero no se probó la descarga de todos sus archivos. Roboflow y Kaggle exigen cuenta. No se detectaron muros anti-bots en Zenodo, bonndata, 4TU ni en el S3 de Laboro.

---

## 5. Vídeo y secuencias para tracking

| Fuente | Secuencias | Frames | GT de tracking | Licencia | Utilidad |
|---|---:|---:|---|---|---|
| **BUTom-ST21** | 217 (123/72/22) | 13.671 | 22 secuencias eval con GT manual; train/val pseudo | CC BY 4.0 | **Alta**: el más completo y descargable con tracking e identidades, RGB-D y poses |
| **NeSTCount** | 8 (2 de tomate) | 6.400 | MOT con IDs globales | Por verificar | Media: GT sí, frames no públicos |
| **AerialYield-T2M** | vídeos de origen | 677 frames | No hay IDs de track | CC BY 4.0 | Baja para tracking; útil para detección |
| **AgRobTomato** | 1 ROSBag original | 449 frames muestreados | No hay IDs | CC BY 4.0 | Baja; los frames ya están muestreados cada 3 s |

**Para el tracker del Go2:** BUTom-ST21 permite entrenar/validar asociación de frutos entre frames y medir MOTA/IDF1/HOTA con GT humano en eval. Su debilidad es que el tren/val es pseudo-etiquetado y el dominio es un invernadero alemán, no el del Go2. Complementar con secuencias propias etiquetadas con el tracker actual (auto-tracking + corrección humana).

---

## 6. Si no hay dataset adecuado: captura propia, etiquetado asistido, sintéticos

### 6.1 Captura propia con el Go2 (prioridad 0)

**Protocolo mínimo sugerido:**

- **Volumen:** 1.500-3.000 imágenes etiquetadas, repartidas en **≥3 sesiones** y **≥2 filas** distintas, para que el test no sea el mismo día/luz.
- **Distancias:** 0,4 / 0,6 / 0,8 / 1,0 m; incluir el rango real de operación.
- **Ángulos:** frontal, 30° arriba/abajo, 30° lateral; el Go2 suele mirar ligeramente hacia arriba por la altura de la cámara.
- **Iluminación:** mañana, mediodía, tarde, luz artificial, contraluz, sombra de hojas.
- **Movimiento:** estático, giro, avance, vibración; incluir frames con blur real (no solo blur sintético).
- **Negativos duros:** hojas, tallos, flores, frutos ocultos, otras plantas, personas, herramientas.
- **Test set:** 200-400 imágenes **nunca usadas en entrenamiento**, estratificadas por verde/maduro y por sesión; congelarlo antes de experimentar.
- **Etiquetado:** cajas ajustadas; para frutos ocluidos, caja de la parte visible (consistente con AerialYield/Laboro); para frutos < ~2 % del área, decidir explícitamente si se ignoran (afecta recall y métricas).

**Por qué primero:** el dominio del Go2 (altura, ángulo, luz, movimiento, fondo) no está en ningún dataset público; añadir otro dataset estático mejora el test académico pero no necesariamente el robot. Sin test propio, cualquier mejora es invisible.

### 6.2 Etiquetado asistido: SAM 2 + Grounding DINO + Roboflow Annotate

- **Evidencia cuantitativa:** en un experimento con 14 expertos agrícolas, el tiempo de anotación por máscara bajó de **9,7 s con polígono** a **2,1 s con SAM 1** y **1,6 s con SAM 2** en secuencias; el 94 % de las máscaras de la segunda imagen se propagaron desde la primera. La calidad zero-shot de SAM 2 mejoró de F2 0,05 a 0,74 tras optimizar los parámetros del generador automático de máscaras; **SAM 1 siguió siendo mejor en calidad zero-shot (F2 0,87→0,93)**, así que SAM 2 aporta velocidad, no necesariamente precisión, en imágenes agrícolas no vistas. — [Frontiers in Artificial Intelligence, 2026](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1748468/full) (consultado 2026-11-20).
- **Implicación:** SAM 2 es útil sobre todo **en vídeo/secuencia** (propagación), que es exactamente el caso del Go2. Grounding DINO sirve para pre-cajas zero-shot, pero en tomate verde sobre fondo verde su recall puede ser bajo; usarlo como propuesta y corregir a mano.
- **Flujo recomendado:** (1) extraer frames cada 0,5-1 s; (2) pre-cajas con el detector actual + Grounding DINO; (3) SAM 2 para máscaras; (4) convertir máscara→caja; (5) revisión humana en Roboflow Annotate/CVAT; (6) control de calidad por muestreo (10-20 %).
- **Riesgo:** las pseudo-etiquetas del propio detector refuerzan sus errores (sesgo de confirmación). Mezclar siempre una fracción anotada desde cero y revisar los falsos negativos (frutos verdes que el modelo no ve).

### 6.3 Datos sintéticos (Blender/Unity, Stable Diffusion)

- **Evidencia 1:** un estudio de 2026 generó un dataset sintético de tomate en invernadero con optimización evolutiva y entrenó YOLOv5m; reporta que el detector pasó de "rendimiento nulo" a "rendimiento aceptable" en escenarios reales, sin dar mAP en el resumen. — [IEEE Latin America Transactions, 2026](https://latamt.ieeer9.org/index.php/transactions/article/view/10390) (consultado 2026-11-20).
- **Evidencia 2:** para grietas en tomate cherry se usaron 1.800 muestras sintéticas por clase (frutos recortados compuestos sobre 15 fondos de huerto, con rotación y saturación aleatorias) para **pre-entrenar** un detector YOLO y luego hacer fine-tuning con datos reales; el trabajo describe la estrategia como útil para reducir anotación, pero no aísla la ganancia en mAP. — [Journal of Robotics and Mechatronics 38(3), 2026](https://www.jstage.jst.go.jp/article/jrobomech/38/3/38_938/_pdf/-char/en) (consultado 2026-11-20).
- **Conclusión:** los sintéticos sirven para **pre-entrenamiento** y para cubrir condiciones que no se pueden capturar (luz extrema, oclusiones raras), no como sustituto del dato real. Antes de invertir en Blender/Unity, hacer una ablación pequeña: ¿mejora el test Go2 con 20-30 % de sintéticos mezclados? Si no, descartar.
- **Stable Diffusion:** no encontré evidencia revisada por pares de que imágenes generativas mejoren detección de frutos con cajas precisas; el riesgo de deriva geométrica y de licencia del modelo base es alto. Tratar como experimento, no como plan.

### 6.4 Aumento agresivo

- **Qué usar:** HSV/tono-saturación, brillo y contraste, gamma, desenfoque de movimiento, ruido, JPEG, recorte/escala, mosaic, mixup, copy-paste de frutos, simulación de sombra/contraluz.
- **Evidencia:** el estudio PSO-YOLOv8 (2025) usa saturación y brillo ±25 % y reporta mAP@.5:.95 0,89 en un dataset mixto de 3.797 imágenes, pero **no aísla** la contribución del aumento. — [Journal of Big Data, 2025](https://link.springer.com/article/10.1186/s40537-025-01206-6) (consultado 2026-11-20).
- **Recomendación:** aumentar solo en train, con probabilidades moderadas; validar en el test Go2. El aumento agresivo puede mejorar la robustez a luz pero **no** corrige un cambio de perspectiva ni de escala; para eso hace falta captura propia.
- **No verificado:** no encontré una ablación pública de "aumento agresivo" específica para tomate verde/maduro en invernadero con Faster R-CNN MobileNetV3-FPN. Es un hueco; medirlo internamente.

### 6.5 Cómo mezclar y evaluar (propuesta)

- **Remapeo único de clases:** `verde` = Green/Unriped/immature; `maduro` = Breakers+Turning+Pink+Light Red+Red (y Breaking+Reddish+Riped en AgRob; semi-ripe+fully-ripe en tomatOD). Documentar la regla y aplicarla igual en train/val/test.
- **Confirmar el mapeo actual antes de mezclar:** el pipeline local ya agrupó las 6 etapas de AerialYield en 2 clases; hay que leer ese código y aplicar **exactamente** el mismo criterio a los demás datasets. Si en el pipeline `Breakers` cuenta como verde, en AgRobTomato `Breaking Stage` también debe contar como verde; si no, se introducen etiquetas contradictorias entre fuentes.
- **Pesos de muestreo iniciales (a ajustar):** AerialYield 1,0; AgRobTomato 1,0; Go2 propio 2,0 (oversample); Laboro 0,7; tomatOD 0,3; Kaggle/Roboflow 0,2. El objetivo es que el dominio Go2 no quede diluido por 10k cajas de otros invernaderos.
- **Validación:** (a) test oficial AerialYield para comparabilidad; (b) test Go2 congelado; (c) leave-one-dataset-out (entrenar sin un dataset y evaluar en él) para medir transferencia; (d) métricas por clase y por tamaño de caja (pequeño/mediano/grande).
- **Criterio de aceptación:** mejorar mAP@.5 en Go2 sin caer >2-3 puntos en AerialYield test; si solo sube AerialYield, no sirve para el robot.
- **No entrenar con el test Go2 ni ajustar hiperparámetros contra él**; usarlo una vez al final de cada experimento.

---

## 7. Riesgos de licencia y filtración

### Licencias

| Licencia | Datasets | Riesgo |
|---|---|---|
| **CC BY 4.0** | AerialYield, AgRobTomato, BUTom21/ST21, PlantDoc (≈) | Bajo: uso comercial permitido con atribución |
| **CC BY-NC-SA 4.0** | Laboro, tomatOD | Alto para producto: NC prohíbe uso comercial; SA obliga a compartir derivados. Para TFG/investigación, aceptable |
| **CC BY-SA 4.0** | PhenoBench | Share-alike; además no es tomate |
| **ODbL 1.0** | GROUNDBASED_WEED | Share-alike sobre la base de datos; no es fruto |
| **CC0** | Rob2Pheno | Bajo |
| **Sin declarar / variable** | Kaggle 895, Roboflow | Alto: procedencia y permiso inciertos; no usar en producto sin revisar |

- **Modelo derivado:** entrenar con datos NC no es "usar" la base de datos, pero el peso del modelo puede considerarse obra derivada en algunas jurisdicciones. Para un proyecto académico es defendible; para comercializar el Go2, **no mezclar Laboro/tomatOD** o obtener permiso.
- **Atribución:** conservar un `NOTICE`/README con dataset, versión, DOI, licencia y fecha de descarga; Zenodo y bonndata exigen citar el DOI.
- **Roboflow:** cada proyecto tiene su licencia; muchos son "CC BY 4.0" pero otros "Public Domain" o sin licencia. Verificar proyecto por proyecto y guardar captura de la ficha.

### Filtración y duplicados

- **AerialYield:** frames muestreados de vídeo; el split es "block-grouped", pero sigue siendo un solo invernadero. No usar frames adyacentes en train y test.
- **BUTom21 vs BUTom-ST21:** mismas imágenes de origen. No cruzar train/test entre ambos.
- **Laboro:** `tomato_mixed` contiene `tomato_big` y `tomato_little`; sumar los tres triplica artificialmente el conteo.
- **AgRobTomato:** la mitad del 8 de agosto está también en INESC TEC; deduplicar.
- **Kaggle/Roboflow:** la misma colección de 895 imágenes aparece en múltiples proyectos; usar hash perceptual (pHash) y revisar duplicados antes de contar "miles de instancias".
- **Test contaminado:** si se añaden datasets y se evalúa en AerialYield test, el modelo puede mejorar por ver más tomates, no por el Go2. Mantener siempre el test Go2 como criterio principal.

---

## 8. Vacíos y cosas no verificadas

- **AerialYield:** **archivos restringidos** en la página de Zenodo el 2026-11-20 ("Restricted", API de archivos 403). No se pudo verificar la descarga desde cero; el equipo conserva copia local. Confirmar si es embargo temporal hasta la publicación del Data Descriptor.
- **BUTom21:** total de instancias no publicado; haría falta descargar el COCO JSON (dentro de un ZIP de varios GB) y contarlas.
- **Rob2Pheno:** número de imágenes no verificado; el "7.675" es estadística de uso, no conteo.
- **TomatoMAP:** licencia del depósito de datos no verificada (solo la del artículo); además las cajas son de regiones, no de frutos.
- **TomatoweedDet:** enlace de descarga y licencia del dataset no verificados; el artículo es CC BY 4.0, pero el depósito no está claro.
- **Laboro:** descarga S3 verificada por HEAD (200, 1,65 GB), pero no se descargó el ZIP completo ni se comprobó la integridad; el enlace puede cambiar.
- **tomatOD:** las URLs S3 del README devuelven 403; no se pudo descargar. Buscar espejo o contactar con up2metric.
- **Sintéticos:** no hay evidencia cuantitativa fuerte (mAP) de sim2real en tomate de invernadero; los dos estudios encontrados son cualitativos o no aíslan la contribución.
- **Aumento agresivo:** no hay ablación pública específica para este modelo/clases; hay que medirla internamente.
- **No se encontró** un dataset público 2024-2026 de tomate con >5.000 cajas, cámara frontal de robot a 0,5-1 m, movimiento y luz artificial. El más cercano es AgRobTomato (robot, pero 449 imágenes y solo 30 "riped").

---

## 9. Fuentes

Todas consultadas el **2026-11-20**.

1. AerialYield-T2M, Zenodo record 22071809 — https://doi.org/10.5281/zenodo.22071809 (ficha y API: https://zenodo.org/api/records/22071809).
2. AgRobTomato, Zenodo record 5596799 — https://zenodo.org/records/5596799 (API: https://zenodo.org/api/records/5596799).
3. AgRobTomato, estadísticas de terceros — https://datasetninja.com/ag-rob-tomato.
4. Laboro Tomato, GitHub — https://github.com/laboroai/LaboroTomato.
5. tomatOD, GitHub — https://github.com/up2metric/tomatOD.
6. BUTom21, bonndata — https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/DHTEH1/; estructura — https://bonndata.uni-bonn.de/catalog/downloads/54969/BUTom21_structure.md.
7. BUTom-ST21, bonndata — https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/TTPCNV/.
8. Halstead et al., "Still image and spatial-temporal tomato data…", arXiv 2607.14934 — https://arxiv.org/html/2607.14934.
9. TomatoMAP, Scientific Data — https://www.nature.com/articles/s41597-026-06926-9; sitio — https://0yj.github.io/tomato_map/; GitHub — https://github.com/0YJ/TomatoMAP.
10. TomatoweedDet, Frontiers in Plant Science — https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2026.1861020/full.
11. GROUNDBASED_WEED, DIGITAL.CSIC — https://doi.org/10.20350/digitalCSIC/17475; README — https://digital.csic.es/bitstream/10261/396144/9/README.txt.
12. PhenoBench — https://www.phenobench.org/dataset.html; GitHub — https://github.com/PRBonn/phenobench.
13. PlantDoc, GitHub — https://github.com/pratikkayal/PlantDoc-Dataset; ficha de terceros — https://datasetninja.com/plantdoc.
14. Kaggle Tomato Detection — https://www.kaggle.com/datasets/andrewmvd/tomato-detection; espejo Hugging Face — https://huggingface.co/datasets/Project-AgML/tomato_detection_kaggle.
15. Roboflow Universe, Tomato Detection — https://universe.roboflow.com/tomato-dataset/tomato-detection-mvx2i; Fresh/Rotten — https://universe.roboflow.com/tomat-pilnd/tomato-detection-fresh-or-rotten.
16. Rob2Pheno, 4TU — https://data.4tu.nl/articles/dataset/Rob2Pheno_Annotated_Tomato_Image_Dataset/13173422.
17. NeSTCount, Zenodo — https://zenodo.org/records/21636487.
18. ARAMSAM / SAM 2 annotation, Frontiers in Artificial Intelligence — https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1748468/full.
19. Synthetic tomato dataset, IEEE Latin America Transactions — https://latamt.ieeer9.org/index.php/transactions/article/view/10390.
20. Synthetic cherry tomato pretraining, J. Robotics and Mechatronics 38(3) — https://www.jstage.jst.go.jp/article/jrobomech/38/3/38_938/_pdf/-char/en.
21. PSO-YOLOv8 / augmentation, Journal of Big Data — https://link.springer.com/article/10.1186/s40537-025-01206-6.

# Datos chilenos y alternativas para detección de tomate (Sabueso / Go2)

**Fecha de consulta:** 2026-11-22. **Alcance:** datasets públicos y fuentes de datos para detección de frutos de tomate en Chile, con foco en Arica y Parinacota (Azapa, Lluta, Pampa Concordia), Tarapacá y Coquimbo; alternativas latinoamericanas/españolas; variedades locales; contactos institucionales; protocolo de captura/etiquetado y combinación con AerialYield-T2M/AgRobTomato sin fuga de frames. **Método:** búsqueda y lectura con Exa, API de DataCite, API de Hugging Face, repositorios institucionales y páginas oficiales; prensa local solo para datos operativos de la cooperativa. **Leyenda:** **s.d.** = sin dato publicado; **≈** = reportado por tercero, no verificado en la ficha oficial. **Acceso:** **[DESCARGABLE]** verificado o ficha con descarga directa; **[RESTRINGIDO]** registro público pero archivos cerrados; **[POR SOLICITUD]** requiere contactar al autor; **[SOLO REFERENCIA]** artículo/documento sin datos públicos. Cuando un dato solo aparece en un agregador (Dataset Ninja, Roboflow, Kaggle) se marca como “reportado por terceros”; las recomendaciones de captura y mezcla son inferencias de ingeniería, no resultados experimentales de Sabueso.

**Hallazgo principal:** no se encontró ningún dataset público chileno de imágenes de tomate con cajas o máscaras. Chile sí tiene datasets anotados de otros cultivos (pimiento, cereza, arándano) y capacidad para producir datos, pero no cubren el fruto del tomate ni la cámara del Go2. La conclusión práctica es que Sabueso debe capturar y etiquetar su propio dominio; los datasets chilenos de otros cultivos sirven para luz/escena y negativos duros, no para aprender tomate.

---

## 1. ¿Existe un dataset público chileno de tomate con anotaciones (cajas o máscaras)?

### Takeaway
No existe, en los canales revisados, un dataset chileno de tomate con anotaciones descargable y con licencia explícita. Lo que hay son tesis y documentos agronómicos sin datos, y datasets chilenos de otros cultivos. La ausencia es consistente entre Zenodo/DataCite, Hugging Face, Kaggle, Roboflow y los repositorios universitarios, aunque no prueba que INIA o las universidades no tengan colecciones internas sin publicar.

### Cited Findings

**Canales revisados (sin registro chileno de tomate anotado):**
- **Zenodo/DataCite/Mendeley:** búsquedas `tomato Chile`, `tomate Chile` y `tomato detection`; aparecen AerialYield, TomatoCluster-P, Unicamp y otros, pero ningún registro chileno de tomate con imágenes anotadas — [Zenodo](https://zenodo.org/search?q=tomato%20Chile), [API DataCite](https://api.datacite.org/dois?query=tomato%20detection), [Mendeley Data](https://data.mendeley.com/research-data/?search=tomato%20chile) (consultado 2026-11-22).
- **Hugging Face:** espejos de AgRobTomato y del Kaggle de 895 imágenes; ningún dataset chileno — [HF datasets](https://huggingface.co/datasets?search=tomato), [Project-AgML/Greenhouse_Tomato_AgRob_object_detection](https://huggingface.co/datasets/Project-AgML/Greenhouse_Tomato_AgRob_object_detection) (consultado 2026-11-22).
- **Kaggle:** tomatOD, el dataset mexicano de Zempoala y el de 895 imágenes; ningún proyecto chileno de tomate — [Kaggle](https://www.kaggle.com/search?q=tomato+chile), [tomatOD](https://www.kaggle.com/datasets/nexuswho/tomatod) (consultado 2026-11-22).
- **Roboflow Universe:** proyectos genéricos de tomate, con licencias variables; no se encontró un proyecto chileno — [Roboflow](https://universe.roboflow.com/search?q=tomato), [Greenhouse Thesis Project](https://universe.roboflow.com/greenhouse-thesis-project/greenhouse-tomato/dataset/1) (consultado 2026-11-22).
- **Repositorios universitarios y ANID:** [UChile](https://repositorio.uchile.cl/), [UDEC](https://repositorio.udec.cl/), [UTA](https://sb.uta.cl/), [PUC](https://www.uc.cl/), [UNAP](https://www.unap.cl/), [ANID](https://www.anid.cl/) — tesis y documentos, no datasets de tomate con anotaciones (consultado 2026-11-22).
- **Instituciones:** [INIA](https://www.inia.cl/), [ODEPA](https://www.odepa.gob.cl/), [CIREN](https://www.ciren.cl/), [CEAF](https://ceaf.cl/) — fichas técnicas, estadísticas, manuales y líneas de investigación; no se encontró un catálogo de imágenes anotadas de tomate (consultado 2026-11-22).

**Lo que sí existe en Chile (pero no es tomate):**
- **Dataset chileno de pimiento para cosecha:** 1,004 imágenes RGB, 4,445 cajas, 5 clases (`human`, `pepper`, `pepper group`, `box`, `pushcart`), CC BY 4.0; una ficha declara 704 imágenes de campo en Chile y 300 de fuentes públicas, otra declara 350 + 654 (discrepancia a verificar) — [Zenodo 23041747](https://doi.org/10.5281/zenodo.23041747), [Zenodo 23548989](https://doi.org/10.5281/zenodo.23548989) (consultado 2026-11-22). Es el dataset chileno anotado más directamente útil para dominio/negativos, pero no contiene tomate.
- **Cherry CO:** 3,006 imágenes, más de 15,000 cerezas anotadas, 3 semanas, madurez y posición; uso de investigación — [Cherry CO](https://rodrigo.verschae.org/cherryCO/), [IEEE RA-L](https://doi.org/10.1109/lra.2024.3393214) (consultado 2026-11-22). Es un buen modelo de protocolo de anotación y de clases de madurez, no un dataset de tomate.
- **Deepblueberry:** 84 imágenes y 293 frames de arándano en Los Ángeles, Chile, con 10,161 cajas; disponible bajo solicitud — [IEEE Access](https://doi.org/10.1109/access.2019.2933062) (consultado 2026-11-22).
- **Tesis UDEC 2015:** seleccionador de tomate “Bobcat” por color RGB, a 50 cm y 100 lux, con Matlab; solo PDF, sin dataset — [UDEC](https://repositorio.udec.cl/items/d1f5b42f-4c25-4089-be88-a19d3c65c05d/full) (consultado 2026-11-22).
- **Tesis UChile 2023:** revisión de detección de fruta; construyó Cherry CO, no un dataset de tomate — [UChile](https://repositorio.uchile.cl/handle/2250/198528) (consultado 2026-11-22).
- **UTA/INIA:** trabajos agronómicos sobre Poncho Negro, Tunka Payani y tomate injertado; no publican imágenes anotadas — [Manual UTA](https://sb.uta.cl/libros/31858%20MANUAL%20tomate%20web.pdf), [IDESIA](https://revistas.uta.cl/pdf/578/9-angel.pdf), [Boletín INIA 304](https://bibliotecadigital.fia.cl/server/api/core/bitstreams/2a258832-dc77-42bc-9b73-47fd47249eb8/content) (consultado 2026-11-22).
- **Espejos internacionales que suelen confundirse con datos chilenos:** AgRobTomato es portugués y el Kaggle de 895 imágenes es chino; ninguno es chileno — [AgRobTomato](https://zenodo.org/records/5596799), [Kaggle Tomato Detection](https://www.kaggle.com/datasets/andrewmvd/tomato-detection) (consultado 2026-11-22).

### Inferences
- La ausencia es consistente en todos los canales públicos; la probabilidad de que exista un dataset chileno de tomate anotado y no indexado es baja, pero no nula: INIA, UTA o la cooperativa pueden tener colecciones internas.
- Chile tiene capacidad técnica para producir datasets anotados (pimiento, cereza, arándano); el cuello de botella es la publicación y la licencia, no la captura.
- Para Sabueso, esperar un dataset chileno “listo” no es una estrategia viable: la captura propia es el camino crítico.

### Gaps
- No se contactó formalmente a INIA, UTA, UNAP, PUC ni a la cooperativa; pueden existir datos internos no publicados.
- La búsqueda en repositorios no fue exhaustiva a nivel de cada tesis; se revisaron los resultados indexados y las páginas de las facultades.
- No se encontró un dataset chileno de tomate con máscaras; tampoco se puede demostrar su inexistencia.
- Roboflow y Kaggle tienen licencias heterogéneas y muchos proyectos sin licencia clara; no se auditó cada proyecto chileno potencial.
- No se encontró un dataset de tomate de Tarapacá ni de Coquimbo: en Tarapacá, la UNAP investiga estrés abiótico/salinidad en tomate, y en Coquimbo, INIA Intihuasi trabaja hidroponía de cherry, pero sin dataset público de imágenes — [ANID](https://investigadores.anid.cl/en/public_search/researcher?id=22980), [SUBDERE](https://www.subdere.gov.cl/sala-de-prensa/agricultores-de-coquimbo-son-capacitados-en-uso-de-fibra-de-coco-para-cultivos) (consultado 2026-11-22).

---

## 2. ¿Hay datasets de otros cultivos del norte chileno o de España/Latinoamérica con licencia clara?

### Takeaway
Sí, pero ninguno es tomate chileno. El más útil localmente es el dataset chileno de pimiento (1,004 imágenes, 4,445 cajas, CC BY 4.0), que aporta luz/escena chilena y clases `persona`, `caja` y `carrito` como negativos duros. Para tomate, las alternativas con licencia clara son AgRobTomato (Portugal, CC BY 4.0), el dataset INESC TEC (Portugal, CC BY 4.0), el mexicano de Zempoala (4,391 imágenes, 1 clase, CDLA-Sharing) y el brasileño de Unicamp (618 imágenes con máscaras, CC BY-NC 4.0). No se encontró un dataset público de Almería/Murcia; los grupos españoles tienen imágenes propias bajo solicitud.

### Cited Findings

| Dataset | País/región | Imágenes | Cajas/instancias | Clases | Licencia | Acceso | Uso para Sabueso |
|---|---|---|---|---|---|---|---|
| **AgRobTomato** | Portugal (Barroselas) | 449 | 6,084 ≈ | 4 madurez | **CC BY 4.0** | **[DESCARGABLE]** 137 MB | Mejor dominio robot/invernadero; añadir a train |
| **INESC TEC tomato** | Portugal (Barroselas) | s.d. (ZIP 548 MB) | Pascal VOC | 1 (`tomato`) | **CC BY 4.0** | **[DESCARGABLE]** | Test externo; solapa con AgRob del 8-ago |
| **RpiTomato** | Portugal (Amorosa) | 258 | s.d. | 1 (`tomato`) | **CC BY 4.0** | **[RESTRINGIDO]** | No utilizable sin acceso |
| **Zempoala** | México (Hidalgo) | 4,391 | 1 clase | 1 (`tomato`) | **CDLA-Sharing 1.0** | **[DESCARGABLE]** con login Kaggle | Volumen/pre-entreno; no tiene madurez |
| **Unicamp** | Brasil (Campinas) | 618 | máscaras | hoja, fruto verde, fruto maduro | **CC BY-NC 4.0** | **[DESCARGABLE]** (open access) | Segmentación/madurez; NC |
| **IFES TomateSeg** | Brasil | s.d. (42.41 MB) | máscaras YOLO | madurez/tamaño/defectos | IEEE DataPort | **[POR SOLICITUD]** / suscripción | No verificado; baja prioridad |
| **Chile pepper** | Chile | 1,004 | 4,445 | humano, pimiento, grupo, caja, carrito | **CC BY 4.0** | **[DESCARGABLE]** | Dominio local y negativos duros |
| **Cherry CO** | Chile | 3,006 | >15,000 | cereza, madurez, posición | Uso de investigación | **[POR SOLICITUD]** / descarga | Protocolo y clases; no tomate |
| **Olive Tacna** | Perú (Tacna) | 503 → 12,072 recortes | 10,728 etiquetadas | aceituna (Sevillana) | Por solicitud | **[POR SOLICITUD]** / Kaggle | Desierto costero; no tomate |
| **ACFR multifruit** | Australia | 1,964 mango; 1,120 apple; 620 almond | cajas/círculos | mango, manzana, almendra | Pública | **[DESCARGABLE]** | Pre-entreno entre cultivos; valor bajo |
| **Mango figshare** | Australia | 542 tiled | polígonos | mango | **CC BY 4.0** | **[DESCARGABLE]** | Cross-crop; valor bajo |
| **TomatoCluster-P** | China (Jiangsu) | 2,699 | 1,483 cajas de racimo | racimo + punto de corte | **CC BY 4.0** | **[DESCARGABLE]** | Racimo, no fruto individual |
| **OpenField-BD** | Bangladesh | 600 | cajas | verde, medio, maduro | **CC BY 4.0** | **[DESCARGABLE]** | Campo abierto; no invernadero |
| **AerialYield-T2M** | EAU (Silal IO) | 677 | 14,303 | 6 etapas | **CC BY 4.0** | **[RESTRINGIDO]** desde 2026-11-20 | Base actual; conservar copia local |

**Detalles y conflictos que importan:**
- **AgRobTomato** es el único con volumen (>5,000 cajas) a la vez que perspectiva de robot móvil y licencia que permite uso comercial: 449 imágenes de 1280×720, cámara ZED, robot AgRob v16, 4 clases (`Unriped`, `Breaking Stage`, `Reddish`, `Riped`); el tercero Dataset Ninja reporta 6,084 cajas, con un desbalance extremo (5,594 `unriped`, 276 `breaking`, 184 `reddish`, 30 `riped`) — [Zenodo](https://zenodo.org/records/5596799), [Dataset Ninja](https://datasetninja.com/ag-rob-tomato) (consultado 2026-11-22). El número de cajas no está en la ficha oficial: tratarlo como “reportado por terceros”.
- **INESC TEC** publica el mismo invernadero de Barroselas en Pascal VOC, con imágenes de 1280×720 o recortes de 300×300 al 20% de solape; las imágenes del 8-ago-2020 también están en AgRobTomato, así que **no deben sumarse sin deduplicar** — [INESC TEC](https://rdm.inesctec.pt/dataset/ii-2021-001), [AgRobTomato](https://zenodo.org/records/5596799) (consultado 2026-11-22).
- **RpiTomato** es del mismo grupo y está bajo CC BY 4.0, pero los archivos están restringidos; no es una fuente utilizable hoy — [Zenodo](https://zenodo.org/records/5596363) (consultado 2026-11-22).
- **Zempoala (México)** aporta volumen y variabilidad de invernadero comercial: 4,391 imágenes de 1080×1920, dos variedades (`Prunaxx`, `Paipai`), una sola clase, con un test limpio de 101 imágenes; el train/val tiene errores de etiquetado deliberados porque el paper estudia corrección de ruido — [Kaggle](https://www.kaggle.com/datasets/gerardoantony/tomate-detection-with-errors), [Agriculture 2025](https://www.mdpi.com/2077-0472/15/12/1291) (consultado 2026-11-22). Útil para pre-entrenar el detector de “tomate” y para aprender a tolerar ruido, **no** para madurez.
- **Unicamp (Brasil)** tiene 618 fotos anotadas a nivel de píxel con máscaras de hoja, fruto verde y fruto maduro, en tres ciclos de cultivo, con cámara de smartphone en vista superior y lateral; licencia **CC BY-NC 4.0**, por tanto no sirve para un producto comercial sin permiso — [DataCite/Unicamp](https://doi.org/10.25824/redu/EP4NGO), [SciELO Preprints](https://doi.org/10.1590/SciELOPreprints.7667) (consultado 2026-11-22). Es una de las pocas fuentes latinoamericanas con máscaras de fruto verde/maduro.
- **Chile pepper** es el dataset chileno más valioso para Sabueso aunque no sea tomate: 1,004 imágenes y 4,445 cajas de cinco clases, con un split fijo 803/100/101 y una auditoría dHash que no encontró duplicados exactos ni casi-duplicados entre splits — [Zenodo 23041747](https://doi.org/10.5281/zenodo.23041747), [Agriculture 2026](https://doi.org/10.3390/agriculture16202243) (consultado 2026-11-22). **Ojo:** la ficha 23548989 declara 350 imágenes chilenas + 654 públicas, mientras la 23041747 declara 704 chilenas + 300 públicas; verificar la composición antes de usarlo.
- **Olive Tacna (Perú)** es el dataset de otro cultivo geográficamente más cercano a Arica: 503 imágenes de 6000×4000, 12,072 recortes de 1000×1000, 10,728 etiquetados con cajas, variedad Sevillana, en La Yarada-Los Palos (Tacna, 18°15′S), con luz de mañana/tarde y ocho ángulos por árbol — [AI 2025](https://www.mdpi.com/2673-2688/6/2/25) (consultado 2026-11-22). Los datos están disponibles “upon request” y hay un enlace Kaggle en el paper; no se verificó que el Kaggle esté completo. Sirve para estudiar luz/oclución de desierto costero, no para aprender tomate.
- **ACFR multifruit** y **Mango figshare** son públicos y de licencia clara, pero su valor para tomate es bajo: frutos grandes, otra especie, otra geometría de cultivo; solo tendrían sentido como pre-entreno de backbone o test de estrés entre cultivos — [ACFR](http://data.acfr.usyd.edu.au/ag/treecrops/2016-multifruit/), [Figshare](https://figshare.com/articles/dataset/On-tree_mango_instance_segmentation_dataset/21655628) (consultado 2026-11-22).
- **TomatoCluster-P** anota racimos, no frutos individuales: 2,699 imágenes RGB (2,363 con profundidad), 999 imágenes con 1,483 cajas de racimo y 690 puntos de corte; CC BY 4.0 — [Zenodo](https://doi.org/10.5281/zenodo.23456135) (consultado 2026-11-22). Útil si Sabueso necesita “racimo” o punto de corte, no para conteo de frutos.
- **OpenField-BD** aporta 600 imágenes de campo abierto con tres clases de madurez y CC BY 4.0; es útil para robustez de color/luz, pero no para invernadero — [Zenodo](https://zenodo.org/records/20176021) (consultado 2026-11-22).

**España y otros países:**
- **No se encontró un dataset público de tomate de Almería/Murcia.** El grupo de la Universidad de Almería (UAL) y la Estación Experimental Cajamar han publicado métodos con imágenes propias de invernadero tipo parral, pero no un dataset descargable; no se encontró un enlace de datos en el paper — [UAL](http://repositorio.ual.es/jspui/bitstream/10835/8431/1/applsci-10-05887-v2.pdf) (consultado 2026-11-22).
- Un trabajo español de 2025 compiló 2,363 imágenes y 24,906 cajas a partir de Laboro Tomato, el Kaggle de 895 y el Hibikino Image Dataset, pero es una **compilación derivada**, no un dataset nuevo necesariamente publicado — [CEA 2025](https://doi.org/10.64117/simposioscea.v1i1.62) (consultado 2026-11-22).
- **No se encontró un dataset público peruano de tomate**: la tesis peruana de 2025 usa AgRobTomato y RpiTomato y fotos de mercado, sin publicar un dataset propio — [UPN](https://repositorio.upn.edu.pe/backend/api/core/bitstreams/f551ecb2-bd5a-40d1-913d-691dd931be2a/content) (consultado 2026-11-22).
- **Brasil** tiene el dataset IFES de segmentación (42.41 MB, YOLO) en IEEE DataPort, pero la licencia y el acceso no están claros; no se verificó la descarga — [IEEE DataPort](https://ieee-dataport.org/documents/dataset-de-tomates-segmentados-para-classificacao-por-estagio-de-maturacao-estimar-o) (consultado 2026-11-22).

### Inferences
- El dataset chileno de pimiento es el mejor “dominio local” disponible: misma luz dura, polvo y presencia de personas/cajas; el subconjunto chileno proviene de un predio de pimiento, no necesariamente de un invernadero. Sirve para negativos duros y para medir si el detector confunde frutos con personas o cajas, no para aprender tomate.
- AgRobTomato sigue siendo la incorporación más rentable después de AerialYield: perspectiva de robot, 1280×720, invernadero comercial y licencia limpia; su debilidad es el desbalance de madurez (solo 30 `riped`).
- México aporta volumen y variedad de invernadero, pero una sola clase; úsalo para pre-entrenar el “objeto tomate” y luego afinar madurez con AerialYield + datos propios.
- Brasil (Unicamp) es la mejor fuente latinoamericana con máscaras de fruto verde/maduro, pero la cláusula NC la descarta para un producto comercial; para un TFG/investigación es aceptable.
- El valor de olivo/mango/uva para pre-entrenar tomate es bajo; mejor invertir ese tiempo en capturar el dominio del Go2.

### Gaps
- No se encontró un dataset público español de tomate de Almería/Murcia; solo grupos con datos privados.
- No se encontró un dataset chileno de olivo, mango, uva de mesa o palto con anotaciones; la tesis UDEC de uva de mesa es solo PDF — [UDEC](https://repositorio.udec.cl/items/e8acfc3c-f1db-47e2-9006-f0eb34e014ef) (consultado 2026-11-22).
- La licencia y la descarga del dataset IFES/Brasil no están verificadas.
- La discrepancia 704 vs 350 imágenes chilenas del dataset de pimiento no está resuelta.
- No se probó la descarga completa de Unicamp, Olive Tacna ni del dataset de pimiento; las fichas y metadatos sí están verificados.

---

## 3. ¿Qué variedades se cultivan en Azapa/Lluta/Pampa Concordia y cómo se diferencian visualmente?

### Takeaway
Azapa domina con híbridos comerciales de tomate redondo tipo larga vida, en buena parte injertados (Naomi sobre Maxifort/Emperador/Arazi/Armstrong, según el Boletín INIA 304), calibres GG–MM, fruto suelto y pocos racimos. Lluta conserva el Poncho Negro (fruto grande, acostillado, hombros oscuros) y su versión mejorada Tunka Payani. Pampa Concordia produce tomate cherry, pomarola y tomate (incluido injertado), con invernadero de plástico y malla antiáfido, y algunos cultivos hidropónicos. Visualmente, el detector debe cubrir desde cherry de 12–30 mm hasta beefsteak de más de 82 mm, con y sin racimo, y con hombros verdes/oscuros.

### Cited Findings

| Tipo/variedad | Zona | Fruto | Color | Racimo | Calibre/peso | Implicación para el detector |
|---|---|---|---|---|---|---|
| **Híbridos redondos larga vida** (materiales tipo Naomi, según Boletín INIA 304) | Azapa | Redondo, firme, uniforme; fruto suelto | Verde con hombros verdes → rojo profundo | Pocos en rama; mayoría suelto | GG 82–102 mm; G 67–82; M 57–67; MM 45–57 | Cajas grandes y medianas; clase verde/maduro bien separada |
| **Cherry** | Pampa Concordia; también Azapa en menor escala | Redondo, brillante, pequeño | Verde → rojo | Racimos de 12–14 frutos (tipo Naomi) | 12–30 mm; 12–17 mm típico (diámetro) | Cajas pequeñas, alta oclusión; necesidad de P3 y aumento de escala |
| **Pomarola** | Pampa Concordia | Tipo comercial pomarola; forma/calibre a confirmar en terreno | Verde → rojo | Variable | s.d. | No confundir con cherry |
| **Poncho Negro** | Lluta | Acostillado/beefsteak, plurilocular, piel delgada | Hombros oscuros marcados; rojo | Racimos ramificados, >5 flores; se ralea | Extra >82 mm; 136.7 g | Cajas grandes, forma irregular; “verde” incluye hombros oscuros |
| **Tunka Payani** | Lluta | Similar a Poncho Negro, mejor postcosecha | Rojo, alto licopeno | Similar | Extra; gourmet | Similar a Poncho Negro; vida útil 14 días |
| **Limachino** (referencia centro-sur) | Limache/Quillota | Aplanado, acostillado, hombros verdes, piel rosada | Rosado/rojo | Variable | 145–310 g; 7–8.5 cm | No es del norte; útil para entender “hombros verdes” |
| **Trovattore** (referencia Coquimbo) | Coquimbo | Tomate de consumo fresco; tecnología media | s.d. | s.d. | s.d. | Coquimbo es secundario; no confundir con Arica |

**Evidencia y matices:**
- **Azapa** tenía 685 ha de tomate para consumo fresco en 2014, sobre ~3,000 ha de hortalizas regionales; es el principal abastecedor invernal de hortalizas de la zona central de Chile y concentra la cosecha de tomate entre julio y septiembre; Pampa Concordia, en cambio, declara producir todo el año — [Boletín INIA 304](https://bibliotecadigital.fia.cl/server/api/core/bitstreams/2a258832-dc77-42bc-9b73-47fd47249eb8/content), [Agroconcordia](https://agroconcordia.cl/) (consultado 2026-11-22).
- **Arica y Parinacota** tenía 835.5 ha de tomate para consumo fresco en 2018, el 15.8% de la superficie nacional de tomate fresco, sobre 3,310.4 ha hortícolas regionales — [ODEPA Arica 2019](https://www.odepa.gob.cl/wp-content/uploads/2019/06/Arica-y-Parinacota.pdf) (consultado 2026-11-22).
- **Azapa** cultiva híbridos tipo suelto, larga vida, redondos, con calibres GG (82–102 mm), G (67–82 mm), M (57–67 mm) y MM (45–57 mm); en menor escala hay cocktail/cherry y unos pocos productores de tomate en rama — [Manual UTA](https://sb.uta.cl/libros/31858%20MANUAL%20tomate%20web.pdf) (consultado 2026-11-22).
- **Injertos en Azapa:** las variedades más empleadas son Naomi franca y Naomi injertada sobre Maxifort, Emperador, Arazi o Armstrong; 2–4 ejes, 1.5×0.4 m, 1.6 plantas/m², 200–250 t/ha — [Boletín INIA 304](https://bibliotecadigital.fia.cl/server/api/core/bitstreams/2a258832-dc77-42bc-9b73-47fd47249eb8/content) (consultado 2026-11-22).
- **Ciclo largo:** en Arica se buscan 14–30 racimos por eje, con 4 frutos por racimo, sobre emparronados de 2.6–3 m; esto produce plantas altas y densas, con frutos en varios estratos — [Libro Componente Tomate, MMA/INIA](https://ozono.mma.gob.cl/wp-content/uploads/2018/04/Libro-Componente-Tomate-Proyecto-BrMe-Chile-2014.pdf) (consultado 2026-11-22).
- **Poncho Negro (Lluta):** fruto plurilocular, forma arriñonada, hombros oscuros marcados, piel delgada, 136.7 g, calibre “extra” >82 mm; racimos con más de 5 flores y raleo manual; se cultiva desde hace más de 50 años en Lluta y se asemeja a tipos RAF/Margariteño/Heirloom — [IDESIA](https://revistas.uta.cl/pdf/578/9-angel.pdf), [Libro UTA](https://sb.uta.cl/libros/TOMATE_PONCHO_NEGRO.pdf) (consultado 2026-11-22).
- **Tunka Payani:** variedad obtenida de Poncho Negro, con 14 días de vida postcosecha (vs 7), color rojo, sabor intenso y el doble de licopeno que un híbrido comercial; orientada a mercado gourmet — [UTA](https://www.uta.cl/index.php/2015/09/04/lanzan-tunka-payani-la-nueva-variedad-de-tomate-que-investigadores-de/) (consultado 2026-11-22).
- **Pampa Concordia:** 27 pequeños agricultores, ~100 ha productivas, tomate, tomate cherry, pimiento, pepino, berenjena, hierbas y frutas tropicales; packing y sala de procesos; invernaderos de plástico, malla antiáfido y algunos cultivos sin suelo/hidroponía — [INDAP 2021](https://www.indap.gob.cl/noticias/la-asociatividad-permite-cooperativa-pampa-concordia-consolidar-la-agricultura-en-pleno), [INDAP 2022](https://www.indap.gob.cl/noticias/pampa-concordia-y-oro-verde-cooperativas-del-extremo-norte-que-crecen-junto-indap), [CNR 2020](https://www.cnr.gob.cl/agricultura-en-el-desierto-presidente-pinera-junto-al-ministro-walker-visitan-pampa-concordia-para-conocer-los-avances-del-emblematico-proyecto-de-produccion-agricola/) (consultado 2026-11-22).
- **Pampa Concordia, especialidades:** la cooperativa se dedica “especialmente a los tomates de especialidades (cherry y sus variedades, pomarola)” y frutas tropicales; también se menciona “tomate injertado” en la producción — [INDAP 2020](https://www.indap.gob.cl/noticias/empresas-asociativas-campesinas-proyectaron-exportaciones-en-rueda-de-negocios-de), [CNR 2020](https://www.cnr.gob.cl/agricultura-en-el-desierto-presidente-pinera-junto-al-ministro-walker-visitan-pampa-concordia-para-conocer-los-avances-del-emblematico-proyecto-de-produccion-agricola/) (consultado 2026-11-22).
- **Pampa Concordia, cherry:** en 2023 la cooperativa incorporó una seleccionadora de tomate cherry a granel y equipamiento de packing; el cherry es un producto comercial relevante, no un cultivo marginal — [Vilas Radio](https://vilasradio.cl/pampa-concordia-cuenta-con-nueva-maquinaria-para-el-cultivo-de-tomate-cherry/) (consultado 2026-11-22).
- **Agroconcordia** declara producir tomate cherry, pimiento, cebolla, zapallo italiano y frutas tropicales; su dirección comercial es Santa María 2010, oficina 51, Arica — [Agroconcordia](https://agroconcordia.cl/) (consultado 2026-11-22).
- **Coquimbo:** la ficha de costo 2024 usa la variedad Trovattore con tecnología media y riego por goteo; INIA Intihuasi ha trabajado tomate cherry en hidroponía con fibra de coco en Limarí–Choapa — [ODEPA Coquimbo](https://www.odepa.gob.cl/contenidos-rubro/fichas-de-costo-contenidos-rubro/ficha-costo-tomate-region-coquimbo), [SUBDERE](https://www.subdere.gov.cl/sala-de-prensa/agricultores-de-coquimbo-son-capacitados-en-uso-de-fibra-de-coco-para-cultivos) (consultado 2026-11-22).
- **“Naomi” es ambiguo:** el nombre comercial se usa para un cherry de 12–17 mm de diámetro y también para un redondo de 120–150 g, según el obtentor; no debe asignarse un fenotipo único sin confirmar con el productor o INIA — [Gowan](https://gowanseed.com/products/tomato-cherry-red-hybrid-naomi), [Gavrish](https://www.gavrish.com.tr/urun/naomi-f1), [Agrinter](https://semillasagrinter.com/product/tomate-cherry-naomi/) (consultado 2026-11-22).
- **Limachino** (centro-sur, no norte) es un tomate aplanado, acostillado, de 145–310 g, con hombros verdes y piel rosada; se incluye solo como referencia de la variabilidad chilena, no como variedad de Arica — [Biodiversidad Alimentaria](https://www.biodiversidadalimentaria.cl/tomate/), [Frontiers](https://www.frontiersin.org/journals/conservation-science/articles/10.3389/fcosc.2023.1156786/full) (consultado 2026-11-22).

### Inferences
- El modelo debe manejar un rango de tamaño de ~10× (cherry de 12 mm a beefsteak de >102 mm). A 1280×720, un cherry a 1 m puede ocupar 20–30 px; sin P3, cae en una celda de 32 px y se pierde. Es la misma conclusión del informe interno sobre el FPN actual.
- La clase “verde” debe incluir hombros verdes y frutos inmaduros; la clase “maduro” debe incluir rojo/pink. “Breaking” es una clase pequeña y confusa; para Sabueso conviene mapearla a verde, salvo que el robot coseche en el primer cambio de color.
- El racimo cambia la geometría: cherry en racimo tiene frutos que se tocan; NMS y tracker deben tolerar cajas solapadas y asociaciones por racimo.
- Pampa Concordia no es un solo dominio: plástico, malla antiáfido e hidroponía producen luz, condensación y fondo distintos. Si el Go2 operará en un solo tipo, capturar ese tipo; si no, estratificar.
- El injerto produce plantas más vigorosas y densas, con más oclusión; capturar plantas injertadas y francas si ambas existen.

### Gaps
- No hay una lista oficial de variedades por productor en Pampa Concordia; la información pública es agregada (cherry, pomarola y tomate).
- La identidad exacta de “Naomi” en Arica no está confirmada; el nombre se usa para materiales distintos.
- No hay imágenes públicas anotadas de Poncho Negro ni Tunka Payani.
- No hay datos de superficie por variedad en Pampa Concordia ni en Coquimbo.
- No se encontró información sobre si el invernadero de Sabueso es plástico, malla o hidropónico; eso debe confirmarse en terreno.

---

## 4. ¿Qué instituciones o programas podrían compartir imágenes?

### Takeaway
Las mejores entradas son **INIA Ururi** (Arica, con un centro anunciado en Pampa Concordia), la **Cooperativa Agro Concordia** (Pampa Concordia) y la **Facultad de Ciencias Agronómicas de la UTA** (Campus Azapa). INIA La Platina/La Cruz y UNAP aportan genética/fisiología de tomate, pero no datasets de imágenes. UChile/UOH y UNAB tienen datasets anotados de otros cultivos y pueden asesorar en anotación/splits. ODEPA y CIREN aportan estadísticas y geodatos, no imágenes. CEAF trabaja en frutales en Rengo, no en tomate.

### Cited Findings

| Institución | Rol relevante | Contacto verificado | Qué pedir | Prioridad |
|---|---|---|---|---|
| **INIA Ururi** | Centro regional para Arica/Parinacota/Tarapacá/Antofagasta; centro anunciado en Pampa Concordia | Magallanes 1865, Arica; +56 58 2313676; `mallende@inia.cl`; Directora Marjorie Allende | Acceso a módulos, imágenes históricas, variedades y contactos de productores | **Alta** |
| **Cooperativa Agro Concordia** | Produce y comercializa tomate cherry, pomarola y hortalizas en Pampa Concordia; packing propio | Santa María 2010, oficina 51, Arica; +56 9 8450 4808; [agroconcordia.cl](https://agroconcordia.cl/) | Autorización de ingreso, grabación y publicación; imágenes de packing/campo | **Alta** |
| **UTA – Facultad de Ciencias Agronómicas** | Poncho Negro, Tunka Payani, horticultura de Azapa/Lluta; Campus Azapa Km 12 | `deprodag@gestion.uta.cl`; +56 58 2386115; Elizabeth Bastías `ebastias@academicos.uta.cl`; +56 58 2386105 | Imágenes de variedades locales, tesis, estudiantes para anotar | **Alta** |
| **INIA La Platina** | Banco de Germoplasma, tomate Limachino, mejoramiento | Santa Rosa 11610, La Pintana; (56-2) 2577 9102; `oficinadeparteslaplatina@inia.cl` | Accesiones, imágenes de frutos, contactos de mejoramiento | Media |
| **INIA La Cruz** | Fisiología/biología molecular de tomate; Poncho Negro y Limachino; proyecto PASSA | Chorrillos 86, La Cruz; (56-33) 232 1780; `oficinadeparteslacruz@inia.cl`; Juan Pablo Martínez `jpmartinez@inia.cl` | Protocolos, imágenes de frutos, vínculo con UNAP/UChile | Media |
| **UNAP** | Estrés abiótico/salinidad en tomate; proyecto PASSA | Karina Ruiz, investigadora; [perfil ANID](https://investigadores.anid.cl/en/public_search/researcher?id=22980) | Contacto científico, no imágenes; acceso a ensayos | Baja/Media |
| **UChile / UOH** | Cherry CO, detección/segmentación de fruta, anotación y splits | Javier Ruiz-del-Solar (UChile), Rodrigo Verschae `rodrigo.verschae@uoh.cl`; [lab UOH](https://sites.google.com/uoh.cl/uoh-ris-lab/datasets) | Asesoría metodológica, no imágenes de tomate | Media |
| **UNAB** | Dataset chileno de pimiento, 4,445 cajas, auditoría dHash | Juan Pablo Vásconez / Piero Vilcapoma; [Zenodo](https://doi.org/10.5281/zenodo.23041747) | Protocolo de anotación/splits, contactos con productores de pimiento | Media |
| **CEAF** | Frutales (no tomate), Rengo | `ralmada@ceaf.cl`; [CEAF](https://ceaf.cl/equipo/ruben-almada/) | No prioritario; solo si se trabaja frutales | Baja |
| **ODEPA / CIREN** | Estadísticas, fichas de costo, geodatos; no imágenes | [ODEPA](https://www.odepa.gob.cl/estadisticas-del-sector/estadisticas-productivas), [CIREN](https://www.ciren.cl/) | Contexto de superficie/precios, no dataset | Baja |

**Evidencia adicional:**
- **INIA Ururi** atiende Arica y Parinacota, Tarapacá y Antofagasta; su sede actual está en Magallanes 1865, Arica, y se anuncia un Centro Regional en terrenos de INIA en Pampa Concordia, con laboratorios y módulos demostrativos — [INIA Ururi](https://www.inia.cl/ururi/) (consultado 2026-11-22). Es el socio institucional más natural para un invernadero en Pampa Concordia.
- **UTA** tiene el Departamento de Producción Agrícola con líneas de olivicultura, fruticultura tropical/subtropical, horticultura sustentable, biotecnología y nuevas tecnologías; su Campus Azapa está en el valle — [UTA investigadores](https://investigadores.uta.cl/es/organisations/departamento-de-producci%C3%B3n-agr%C3%ADcola/), [UTA departamentos](https://www.uta.cl/index.php/departamentos-facultad-de-ciencias-agronomicas/) (consultado 2026-11-22).
- **Agroconcordia** es la cara comercial de la cooperativa; su web lista tomate cherry, pimiento, cebolla, zapallo italiano y frutas tropicales, y da dirección/teléfono, pero no email — [Agroconcordia](https://agroconcordia.cl/) (consultado 2026-11-22). El teléfono es el canal más directo.
- **INIA La Platina** tiene el Banco de Germoplasma y trabaja Limachino; es útil para obtener imágenes de frutos de variedades chilenas, no para el invernadero de Arica — [INIA La Platina](https://laplatina.inia.cl/contacto/), [Frontiers Limachino](https://www.frontiersin.org/journals/conservation-science/articles/10.3389/fcosc.2023.1156786/full) (consultado 2026-11-22).
- **INIA La Cruz** y **UNAP** participan en el proyecto PASSA (tomate tolerante a sequía/salinidad), con Poncho Negro como portainjerto; es una vía para contactos científicos, no para imágenes — [Portal Agro Chile](https://www.portalagrochile.cl/2020/03/26/investigador-de-inia-la-cruz-participa-en-proyecto-que-generara-nuevas-plantas-tolerantes-a-la-sequia/), [ANPROS](https://www.anproschile.cl/expertos-chilenos-buscan-aumentar-la-tolerancia-de-los-tomates-a-la-sequia-y-salinidad/) (consultado 2026-11-22).
- **UChile/UOH** publicaron Cherry CO con 3,006 imágenes y más de 15,000 cerezas; su web incluye software de evaluación y contactos — [Cherry CO](https://rodrigo.verschae.org/cherryCO/), [UOH lab](https://sites.google.com/uoh.cl/uoh-ris-lab/datasets) (consultado 2026-11-22).
- **UNAB** publicó el dataset chileno de pimiento con 4,445 cajas y una auditoría de duplicados; es el mejor ejemplo local de publicación de datos agrícolas — [Zenodo](https://doi.org/10.5281/zenodo.23041747), [Agriculture 2026](https://doi.org/10.3390/agriculture16202243) (consultado 2026-11-22).
- **CEAF** es un centro de fruticultura en Rengo, con líneas de genómica, fisiología del estrés y bioproductos; no tiene línea de tomate — [CEAF](https://ceaf.cl/equipo/ruben-almada/) (consultado 2026-11-22).
- **ODEPA** publica estadísticas productivas y fichas de costo; **CIREN** aloja manuales y geodatos, no imágenes anotadas — [ODEPA](https://www.odepa.gob.cl/estadisticas-del-sector/estadisticas-productivas), [CIREN](https://bibliotecadigital.ciren.cl/server/api/core/bitstreams/eee1b9ed-6c9b-47fa-9a50-d8d6b2fa48bc/content) (consultado 2026-11-22).

### Inferences
- La secuencia más eficiente es: **INIA Ururi** (legitimidad técnica y acceso a Pampa Concordia) → **Cooperativa Agro Concordia** (invernadero real y permiso) → **UTA** (variedades locales y estudiantes que anoten).
- Pedir “imágenes” sin más no funciona; conviene proponer un convenio de 1 página: objetivo, acceso, confidencialidad, plazo, publicación, licencia, eliminación y copia de los datos etiquetados para la institución.
- Ofrecer algo a cambio: informe técnico, modelo entrenado, demo, charla o coautoría. Las instituciones públicas valoran la transferencia y la visibilidad.
- UChile/UOH y UNAB son buenos asesores metodológicos, no fuentes de imágenes de tomate; pueden ayudar a diseñar el split y la auditoría de duplicados.
- CEAF no es prioritario; su foco son frutales y está en Rengo, lejos de Arica.

### Gaps
- No se contactó formalmente a ninguna institución; la disposición a compartir imágenes es desconocida.
- El estado del Centro INIA Pampa Concordia no está confirmado a 2026-11-22; el anuncio puede haberse retrasado.
- La cooperativa no publica email; el teléfono puede cambiar.
- No se identificó un contacto directo de PUC para tomate/imágenes.
- No se sabe si INIA/UTA tienen archivos de imágenes históricas o solo fotos de publicaciones.

---

## 5. Recomendación práctica para capturar y etiquetar datos propios en un invernadero chileno con el Go2

### Takeaway
Capturar **2,000–3,000 imágenes** en **6–10 sesiones**, en al menos **2 sectores/filas**, **2 variedades** (redondo y cherry), **3 etapas fenológicas**, **3 condiciones de luz**, **3 distancias** y **3 ángulos**, más **15–20% de negativos duros**. Reservar **300–400 imágenes** de sesiones/filas no usadas como test congelado. Etiquetar **2 clases** (verde/maduro) con cajas de la parte visible; usar CVAT + SAM2 para pre-etiquetar y **10–20% de doble anotación**. Obtener autorización escrita del propietario/cooperativa y cumplir la Ley 21.719 para las personas que aparezcan.

### Cited Findings
- **AerialYield-T2M** demuestra que 677 imágenes y 14,303 instancias bastan para entrenar un detector de tomate en invernadero, pero su dominio es teléfono/dron en EAU, no el Go2; su test comparte sesiones con train, así que el 0.731 es optimista — [Zenodo](https://doi.org/10.5281/zenodo.22071809), [informe interno](documentacion/investigacion/reports/Mejora%20del%20modelo%20y%20tracker.md) (consultado 2026-11-22).
- **AgRobTomato** usa 449 imágenes de 1280×720, robot ZED, frames cada 3 s con ~60% de solape; es el mejor ejemplo de captura con robot en invernadero y muestra que 449 imágenes ya dan un dominio útil — [Zenodo](https://zenodo.org/records/5596799) (consultado 2026-11-22).
- **Zempoala (México)** usa 4,391 imágenes de 1080×1920, 1 clase, en invernadero, con 3,538 train/752 val/101 test; demuestra que un dataset de invernadero de varios miles de imágenes es viable y que el test limpio puede ser pequeño — [Kaggle](https://www.kaggle.com/datasets/gerardoantony/tomate-detection-with-errors), [Agriculture 2025](https://www.mdpi.com/2077-0472/15/12/1291) (consultado 2026-11-22).
- **Chile pepper** usa 1,004 imágenes, 4,445 cajas y un split fijo 803/100/101, con auditoría dHash; es un buen modelo de tamaño y control de duplicados para un dataset chileno — [Zenodo](https://doi.org/10.5281/zenodo.23041747) (consultado 2026-11-22).
- **SAM2** reduce el tiempo por máscara de 9.7 s (polígono) a 1.6–2.1 s, con 94% de máscaras propagadas, aunque su calidad zero-shot en imágenes agrícolas no vistas es inferior a SAM 1 (F2 0.74 vs 0.93); sirve para acelerar, no para sustituir la revisión — [Frontiers in AI 2026](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2025.1748468/full) (consultado 2026-11-22).
- **Ley 21.719** entra en vigencia el 2026-12-01: define dato personal como información de persona identificable, incluye datos biométricos como sensibles y exige consentimiento, finalidad, proporcionalidad y seguridad — [BCN](https://www.bcn.cl/leychile/N?i=1209272), [Diario Oficial](https://www.diariooficial.interior.gob.cl/publicaciones/2024/12/13/44023/01/2583630.pdf) (consultado 2026-11-22).
- **Arica** cosecha tomate entre julio y septiembre y usa ciclos largos de 14–30 racimos; Pampa Concordia declara producción todo el año. Para capturar variabilidad fenológica hay que muestrear al menos dos momentos del ciclo, no solo el día de cosecha — [Boletín INIA 304](https://bibliotecadigital.fia.cl/server/api/core/bitstreams/2a258832-dc77-42bc-9b73-47fd47249eb8/content), [Libro MMA/INIA](https://ozono.mma.gob.cl/wp-content/uploads/2018/04/Libro-Componente-Tomate-Proyecto-BrMe-Chile-2014.pdf), [Agroconcordia](https://agroconcordia.cl/) (consultado 2026-11-22).
- **Pampa Concordia** combina plástico, malla antiáfido e hidroponía; la luz, la condensación y el fondo cambian entre esos tipos, así que hay que estratificar o limitar el dominio — [CNR 2020](https://www.cnr.gob.cl/agricultura-en-el-desierto-presidente-pinera-junto-al-ministro-walker-visitan-pampa-concordia-para-conocer-los-avances-del-emblematico-proyecto-de-produccion-agricola/), [INDAP 2021](https://www.indap.gob.cl/noticias/la-asociatividad-permite-cooperativa-pampa-concordia-consolidar-la-agricultura-en-pleno) (consultado 2026-11-22).

**Protocolo recomendado (síntesis operativa):**

| Fase | Volumen | Estratificación | Notas |
|---|---|---|---|
| **0. Piloto** | 300 imágenes, 1 día, 2 filas | 1 variedad, 3 luces, 3 distancias | Medir mAP del detector actual y tiempo de etiquetado; ajustar protocolo |
| **1. Captura principal** | 2,000–3,000 imágenes, 6–10 sesiones | 2 sectores/filas, 2 variedades (redondo + cherry), 3 etapas (cuaje, verde, cosecha), 3 luces (8–10, 12–14, 16–18; sol/nublado; día/noche si hay luz artificial), 3 distancias (0.4/0.7/1.0 m), 3 ángulos (−20/0/+20°), estático + movimiento (0.2–0.5 m/s) | 3 pasadas por fila (izquierda/centro/derecha); incluir plantas injertadas y francas si existen |
| **2. Negativos duros** | 15–20% del total | Hojas, tallos, flores, cálices, frutos ocultos, personas, cajas, carritos, reflejos, polvo, condensación, malla | Evita falsos positivos y enseña al modelo lo que no es tomate |
| **3. Test congelado** | 300–400 imágenes | Sesiones/filas no usadas en train; ambas variedades; todas las luces; ambas etapas | Nunca entrenar con él; congelar antes de experimentar |
| **4. Etiquetado** | 2 clases + `breaking` opcional | Verde = inmaduro + hombros verdes + breaking; maduro = rojo/pink | Caja de la parte visible; ignorar frutos <5% del área o <20 px; marcar racimo si aplica |
| **5. Control de calidad** | 10–20% doble anotación | Muestreo estratificado por sesión/luz/variedad | CVAT + SAM2; revisar IoU y clase; adjudicar discrepancias |

**Configuración de captura y metadatos:**
- Resolución 1280×720 o 1920×1080, 30 fps; en movimiento, velocidad de obturación ≥1/500 s para evitar desenfoque; exposición y balance de blancos fijos; evitar contraluz directo y reflejos especulares en frutos rojos.
- Registrar por imagen/sesión: fecha, hora, invernadero, sector, fila, planta, variedad, tipo de cubierta (plástico/malla), altura/ángulo de cámara, distancia, iluminación, velocidad, exposición, WB, versión del robot.
- Guardar video original + frames extraídos + manifiesto CSV/JSON + checksums; respaldar en dos medios.
- Limpiar lente y proteger la cámara del polvo/condensación; en malla antiáfido, evitar sombras de la malla sobre el fruto.

**Legal y permisos:**
- **Autorización escrita** del propietario/cooperativa para ingresar, grabar y publicar; si el invernadero está en un módulo de INIA o en terrenos fiscales concesionados, agregar la autorización de INIA/Cooperativa.
- **Personas:** evitar rostros y patentes; si aparecen, consentimiento informado y anonimización (desenfoque) antes de publicar. La Ley 21.719 trata los datos biométricos como sensibles y exige consentimiento expreso; no usar reconocimiento facial.
- **Licencia:** publicar imágenes y anotaciones bajo CC BY 4.0 si los permisos lo permitan; conservar un `NOTICE` con autores, institución, fecha y licencia. Si hay restricciones del productor, usar CC BY-NC o acceso bajo solicitud.
- **Ética:** si se capturan personas como sujetos de estudio (no solo transeúntes), someter el protocolo al comité de ética institucional; si solo se capturan plantas, dejar constancia de la revisión.
- **Robot:** protocolo de seguridad (parada de emergencia, velocidad reducida, personas acompañantes), seguro y coordinación con los trabajadores; no operar cerca de cosecha/empaque sin autorización.

### Inferences
- **2,000–3,000 imágenes** es una recomendación de ingeniería, no un óptimo publicado: AerialYield funciona con 677, AgRob con 449 y México con 4,391; para cubrir dos variedades, tres luces y dos etapas, 2,000–3,000 es un compromiso razonable. Si el foco es cherry, subir a 3,000–5,000 por el tamaño pequeño y la oclusión.
- **300–400 imágenes de test** permiten estimar mAP con intervalos útiles y cubrir las celdas de estratificación; menos de 200 deja celdas vacías.
- Etiquetar 2 clases es suficiente para el estado actual de Sabueso; `breaking` solo si el robot necesita cosechar antes del rojo pleno. La clase “verde” debe incluir hombros verdes para no partir la misma fruta en dos clases.
- El pre-etiquetado con el detector actual + SAM2 + CVAT reduce el costo; la revisión humana del 10–20% es obligatoria para evitar sesgos del detector.
- Iterar con aprendizaje activo: entrenar con lo etiquetado, correr sobre video nuevo, seleccionar frames con baja confianza o mucha oclusión, etiquetar y repetir. Suele ser más rentable que capturar más de lo mismo.
- La captura debe hacerse en al menos dos momentos del ciclo (cuaje/verde y cosecha) y, si se puede, en dos temporadas; un solo día de cosecha produce un modelo que falla en el resto del ciclo.

### Gaps
- No hay un número óptimo publicado para el dominio Go2/tomate; el rango es una inferencia.
- No se conoce el costo real de anotación en Chile ni la disponibilidad de anotadores; el piloto debe medirlo.
- No se confirmó si el invernadero de Sabueso tiene luz artificial, plástico o malla; el protocolo debe adaptarse.
- La interpretación legal es técnica, no asesoría jurídica; validar con el comité de ética/legal de la institución.
- No se sabe si la cooperativa permitirá publicar imágenes; puede exigir licencia restrictiva o revisión previa.

---

## 6. Cómo combinar con AerialYield/AgRobTomato sin fugar frames

### Takeaway
Tratar cada sesión/pasada como una unidad atómica: dividir por **fecha + invernadero + fila + pasada**, nunca por frame. Usar AerialYield train/val y AgRobTomato train para entrenar; mantener AerialYield test y un día de AgRob (o el test propio) para evaluar; congelar un test Go2 de sesiones/filas completas. Deduplicar con pHash/dHash antes de dividir. Reportar métricas por dominio y no meter frames propios en el test de AerialYield.

### Cited Findings
- **AerialYield** usa splits deterministas por bloques de captura: 477/105/95 imágenes y 10,042/1,936/2,202 cajas tras 1280 px; el test comparte sesiones con train, por eso el 0.731 no mide generalización entre sesiones — [Zenodo](https://doi.org/10.5281/zenodo.22071809), [informe interno](documentacion/investigacion/reports/Mejora%20del%20modelo%20y%20tracker.md) (consultado 2026-11-22).
- **AgRobTomato** tiene 449 imágenes de dos días (6 y 8 de agosto de 2020), muestreadas cada 3 s con ~60% de solape; las del 8-ago también están en INESC TEC, así que **no se deben sumar las dos copias** — [Zenodo](https://zenodo.org/records/5596799), [INESC TEC](https://rdm.inesctec.pt/dataset/ii-2021-001) (consultado 2026-11-22).
- **BUTom-ST21** usa 217 secuencias y 13,671 imágenes con splits por secuencia; train/valid son pseudo-etiquetas y solo eval tiene GT manual — [bonndata](https://bonndata.uni-bonn.de/catalog/datasets/10.60507/FK2/TTPCNV/) (consultado 2026-11-22). Es el mejor ejemplo público de split por secuencia para tracking.
- **Chile pepper** hizo una auditoría dHash y no encontró duplicados exactos ni casi-duplicados entre splits; es un buen estándar para el dataset propio — [Zenodo](https://doi.org/10.5281/zenodo.23041747) (consultado 2026-11-22).
- **AerialYield** tiene 6 etapas (`Green`, `Breakers`, `Turning`, `Pink`, `Light Red`, `Red`); **AgRob** tiene 4 (`Unriped`, `Breaking Stage`, `Reddish`, `Riped`). El mapeo de Sabueso a 2 clases requiere una decisión explícita: `Breakers`/`Breaking` → verde, `Turning`/`Pink`/`Light Red`/`Red` → maduro — [AerialYield](https://doi.org/10.5281/zenodo.22071809), [AgRob](https://zenodo.org/records/5596799) (consultado 2026-11-22).
- El baseline del equipo reporta mAP@.5 0.724 val / 0.731 test, con 0.815 en móvil y 0.639 en dron; la brecha muestra que el dominio importa más que el volumen — [informe interno](documentacion/investigacion/reports/Mejora%20del%20modelo%20y%20tracker.md) (consultado 2026-11-22).
- No se encontró un dataset público del Go2; el test propio es el único que mide el dominio real — [informe interno](documentacion/investigacion/reports/Mejora%20del%20modelo%20y%20tracker.md) (consultado 2026-11-22).

**Protocolo anti-fuga (síntesis):**

| Riesgo | Control |
|---|---|
| Frames consecutivos del mismo video en train y test | Unidad de split = sesión/pasada (fecha + invernadero + fila + pasada); nunca frames sueltos |
| Misma planta o fruto en train y test | Asignar filas/sectores completos a un solo split; si hay pose/ID, agrupar por planta |
| AgRob e INESC TEC duplicados | Elegir una copia; si se usan ambas, deduplicar por hash y por fecha (8-ago) |
| AerialYield train/test comparten sesiones | Respetar el split oficial; para un test entre sesiones, crear un conjunto reservado por bloque de video |
| Casi-duplicados por movimiento lento | pHash/dHash (Hamming ≤6) + revisión visual; eliminar el duplicado, no el grupo entero |
| Fuga de clase por augmentación | No augmentar antes de dividir; aumentar solo train; no mezclar recortes de test |
| Test contaminado por selección | Congelar el test antes de experimentar; una sola evaluación por arquitectura; dos semillas |
| Métrica engañosa | Reportar mAP@.5, AP small, por clase y por dominio (Go2, AerialYield, AgRob); no solo el agregado |

**Mezcla de entrenamiento recomendada:**
- **Train:** AerialYield train + AgRobTomato train + Go2 train (70–80% de las sesiones propias). Mantener AerialYield val para parada temprana y una porción de Go2 val por sesión.
- **Test primario:** Go2 test congelado (300–400 imágenes, sesiones/filas no usadas).
- **Test de regresión:** AerialYield test oficial, sin tocar; sirve para detectar olvido catastrófico.
- **Test externo opcional:** un día de AgRob/INESC TEC no usado en train, solo si se deduplica; si no, no usarlo.
- **Muestreo:** equilibrar dominios por lote (p. ej., 1/3 AerialYield, 1/3 AgRob, 1/3 Go2), con límite a las imágenes de dron de AerialYield (su mAP es 0.639 vs 0.815 móvil). Sobremuestrear cherry y frutos pequeños.
- **Ajuste fino:** partir del checkpoint actual; congelar el backbone las primeras épocas; luego descongelarlo con LR bajo; EMA; cosine; augmentación de brillo/contraste/ruido/desenfoque; evitar cambios de color que borren la diferencia verde/rojo.
- **Evaluación:** AP small y por clase; cortes por luz, variedad, distancia y tipo de cubierta; comparar “misma sesión” vs “entre sesiones” para exponer la fuga. La decisión de aceptar un modelo debe basarse en el test Go2, no en AerialYield.

### Inferences
- El split por sesión es la única forma defendible con video: AgRob muestrea cada 3 s con 60% de solape, así que un split aleatorio de frames deja casi el mismo fruto en train y test.
- AerialYield y AgRob son útiles para pre-entrenar y regularizar, pero no pueden sustituir el test Go2; la brecha móvil/dron (0.815 vs 0.639) ya anticipa que el dominio manda.
- El mapeo `Breakers`/`Breaking` → verde es una decisión de producto: si el robot debe cosechar en el primer cambio de color, conviene una clase `breaking`; si solo cuenta verdes/maduros, se colapsa.
- La auditoría dHash del dataset de pimiento es un buen estándar local; aplicarla antes de dividir evita discusiones posteriores.
- El test debe ser pequeño pero intocable; 300–400 imágenes bien estratificadas valen más que 1,000 aleatorias.

### Gaps
- No hay un test público del Go2; no se puede estimar la caída entre sesiones sin capturar datos propios.
- El solape AgRob/INESC TEC no está cuantificado; hay que hashear las imágenes para saber cuántas se repiten.
- AerialYield está restringido desde 2026-11-20; el equipo conserva copia local, pero no se puede volver a descargar.
- No hay un umbral universal de “casi-duplicado” para video agrícola; pHash ≤6 es una práctica, no una norma.
- El mapeo de clases de AerialYield/AgRob a Sabueso es una decisión del proyecto, no una convención de los datasets.

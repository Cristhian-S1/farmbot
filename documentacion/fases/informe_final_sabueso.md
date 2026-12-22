# Sistema de monitoreo terrestre preventivo del cultivo de tomate: Sabueso

Informe final (Parte 3)

Autores: Cristian Huanca y Cristhian Sanchez · Profesor: Diego Aracena Pizarro · Asignatura: Proyecto IV · Universidad de Tarapacá · 29 de noviembre de 2026

# I. INTRODUCCIÓN

En Pampa Concordia, el seguimiento del tomate bajo invernadero depende de recorridos manuales y de anotaciones que no se pueden comparar entre visitas. La Parte 1 definió el problema, los requisitos RF1 a RF6 y RFN1 a RFN7 y los casos de uso CU1 a CU4. La Parte 2 seleccionó las herramientas, modeló los datos y dejó una base ejecutable sin entrenamiento real del detector, sin mapa, ficha ni historial en la web y sin pruebas con el robot.

Sabueso usa el robot cuadrúpedo Unitree Go2 EDU. El dock Jetson del robot detecta frutos verdes y maduros en la cámara frontal, cuenta cada fruto una sola vez y registra las capturas en una API que el agricultor consulta desde una web con mapa, ficha e historial por hilera y zona.

La rúbrica de la Parte 3 pide implementar el sistema, mostrar pruebas y análisis de resultados, escribir un informe final y preparar un póster para la feria. La sección III describe el sistema implementado, la IV las pruebas, la V el análisis de los resultados frente a los requisitos y la VI la conclusión. El póster es un archivo aparte, en `documentacion/fases/poster/`, y el anexo A reúne los comandos que reproducen cada prueba.

Todas las cifras de este informe se obtuvieron del repositorio https://github.com/Cristhian-S1/farmbot y de pruebas ejecutadas entre el 15 y el 29 de noviembre de 2026. Cuando una cifra proviene de un conjunto de datos externo, de datos sintéticos o de un equipo distinto del dock, se indica junto a ella.

# II. PROBLEMA, OBJETIVOS Y ALCANCE

## 2.1. Problema

El problema central es la falta de información visual organizada para localizar y seguir los hallazgos del cultivo: los signos visibles de deterioro se detectan tarde, no hay conteos de frutos por madurez y se pierden los antecedentes entre visitas. Sabueso apoya la decisión del agricultor con evidencia registrada por hilera y zona; no diagnostica enfermedades ni reemplaza la inspección.

## 2.2. Objetivos y estado al cierre

El objetivo general es desarrollar un prototipo integrado de monitoreo terrestre del cultivo de tomate con el Unitree Go2 que genere evidencia visual, conteos por madurez y registros consultables por hilera y zona. La tabla 1 indica el estado de cada objetivo específico.

###### Tabla 1. Objetivos específicos y estado al 29 de noviembre de 2026

| ID | Objetivo específico | Estado | Evidencia |
| --- | --- | --- | --- |
| OE1 | Patrullaje entre hileras y captura HD con identificación de zona | Parcial | Captura, detección y registro en el dock, iniciados desde la web. El robot se desplaza con el control remoto y la hilera y la zona las indica el operario. |
| OE2 | Detección, clasificación por madurez y conteo de frutos visibles | Implementado; validado con un conjunto externo | Detector entrenado (4.3), seguimiento (3.4) y conteo por imagen frente a anotaciones (4.4). El conteo con seguimiento sobre video real no se ha medido. |
| OE3 | Detección de maleza y de signos visibles de deterioro del follaje | Pendiente | La API y la web aceptan estas clases, pero no hay un modelo entrenado. |
| OE4 | Plataforma para registrar y consultar el mapa, la ficha y el historial por zona | Implementado | API y web (3.5 y 3.6), integración (4.5) y tiempos de consulta (4.6). |
| OE5 | Validar y documentar un despliegue reproducible | Parcial | Scripts y guías de despliegue y red, CI y 54 pruebas. Falta la prueba cronometrada de RFN7 y la validación con el cliente. |

## 2.3. Alcance final

El alcance implementado comprende la captura con la cámara frontal del Go2, la detección de frutos verdes y maduros en el dock, el seguimiento de cada fruto entre cuadros, el registro por recorrido, hilera y zona con una cola local, y la consulta web del resumen, el mapa, la ficha y el historial. El recorrido se inicia y se detiene desde la web; el desplazamiento lo hace el operario con el control remoto del robot.

La unidad de trazabilidad se mantuvo en hilera–zona. Quedaron fuera de esta entrega la navegación autónoma, la detección de maleza y de deterioro del follaje, y cualquier diagnóstico de enfermedades por especie.

## 2.4. Cambios respecto de la Parte 2

Con la implementación cambiaron varias afirmaciones del informe de la Parte 2; la de la integración continua, además, estaba equivocada (tabla 2).

###### Tabla 2. Cambios respecto del informe de la Parte 2

| Tema | Parte 2 | Parte 3 y motivo |
| --- | --- | --- |
| Conteo | Detecciones por cuadro | Se agregó el seguimiento de frutos, porque contar por cuadro cuenta varias veces el mismo fruto. |
| Ubicación de la API | Equipo del cliente, que podía ser el dock | La API y la web corren en el dock; el agricultor se conecta por una red Wi-Fi de campo. |
| Identificador único | UUID por detección | UUID por captura, generado en el robot; las detecciones tienen un identificador interno. La captura es lo que se reenvía desde la cola, así que es ahí donde se evita el duplicado. |
| Foto | Se guardaba el cuadro anotado y el original se perdía | Se guarda la foto original y la web dibuja las cajas a partir de las detecciones. |
| Zona e hilera | Una zona agrupa varias hileras | Cada hilera se divide en zonas numeradas (`zonas.hilera_id`), que es lo que el robot recorre. La equivalencia con las zonas de Centinela debe acordarse con ese equipo. |
| Modelo de datos | Seis entidades propuestas | Nueve tablas implementadas (tabla 4): se agregaron sector, clases y modelos. |
| Medición de RFN4 | 0,04 ms: llamada directa a la función, 40.000 capturas en memoria | 4,0 ms de mediana: petición HTTP completa a la API, 200.000 capturas en disco (4.6). La diferencia viene del cambio de método y no indica una regresión. |
| Integración continua | «No ejecuta pytest ni compila la web» | Era incorrecto: desde el 4 de noviembre (commit febf51a) la CI ejecuta las pruebas de la API y el build de la web. La CI ejecuta hoy también las pruebas de `tests/` (4.2). |

# III. SISTEMA IMPLEMENTADO

## 3.1. Arquitectura y despliegue

La figura 1 muestra la arquitectura implementada. Los scripts de despliegue instalan en el dock Jetson Orin del Go2 todo el flujo del recorrido y también la API y la web. En el robot se verificaron el despliegue, la conexión y la inferencia (4.7); el flujo completo de captura a consulta se verificó en el PC con el mismo código (4.5). El navegador del agricultor se conecta por una red Wi-Fi de campo sin Internet. Un PC con GPU entrena y exporta el modelo, y el PC del operador compila la web y despliega el software por SSH. El control de movimiento del robot permanece en el control remoto físico y no hay código de navegación en el dock.

![Arquitectura implementada: el dock ejecuta captura, detección, seguimiento, registro, API y transmisión; la web se consulta por la red Wi-Fi de campo](figuras_informe_final/arquitectura_final.png)

##### Figura 1. Arquitectura implementada de Sabueso

###### Tabla 3. Nodos de despliegue y software

| Nodo | Software | Comunicación |
| --- | --- | --- |
| Go2 EDU | Cámara frontal y control de locomoción de fábrica | Video H264 por RTP multicast en la red interna 192.168.123.0/24 |
| Dock Jetson Orin (JetPack 5.1.1, Python 3.8) | `src/` (camara, deteccion, seguimiento, recorrido, registro, transmision), API Flask 3.0, SQLite y web compilada | Puertos 5000 (API y web) y 8080 (video MJPEG); Wi-Fi en modo cliente por `wlan0` |
| Navegador del agricultor | Web React 19 con TypeScript, compilada con Vite | HTTP por la red de campo |
| PC con GPU | `ml/`: PyTorch y torchvision para entrenar; exportación a ONNX | Entrega `sabueso.onnx` y su ficha de clases |
| PC del operador (Linux, WSL o VM) | `scripts/`: preparar el dock, subir, iniciar, evaluar y configurar la red | SSH al dock |

## 3.2. Captura y control del recorrido

El módulo `camara` lee el video H264 de la cámara frontal con OpenCV y GStreamer, y reconecta si cae la señal. El operario elige la hilera y la zona en la sección «Recorrido» de la web y pulsa «Iniciar recorrido». La API lanza entonces el proceso `python -m recorrido` en el dock y muestra su estado y sus últimas líneas de salida. Al detenerlo, el recorrido avisa su fin a la API, que lo marca como completado; si el proceso termina sin aviso, la API lo marca como incompleto.

Cada captura es la foto original, sin cajas dibujadas, junto con todas sus detecciones; la web dibuja las cajas a partir de los datos. Se envía una captura cuando aparece un fruto nuevo y, aunque no aparezca ninguno, una cada 10 s, para que una zona observada no figure como «Sin datos».

## 3.3. Detector de frutos

El detector es un Faster R-CNN con MobileNetV3-Large FPN de torchvision [8], preentrenado en COCO y ajustado con AerialYield-T2M [7], un conjunto de 677 imágenes de un invernadero de tomate con licencia CC BY 4.0. Las seis etapas de madurez del conjunto se agrupan en dos clases: `tomate_verde` (menos de 40 % de color) y `tomate_maduro` (40 % o más). Se usan las particiones oficiales de 477, 105 y 95 imágenes porque la exportación YOLO del conjunto repite imágenes entre particiones, como se documentó en la Parte 2.

El modelo final se entrenó el 15 y 16 de noviembre en una RTX 5070 Laptop: 80 épocas, lote 8, SGD con tasa 0,01 y coseno, precisión mixta y semilla 42, con lado largo 1280 px. Tardó 2 h 13 min y se eligió la época 19 por su mAP@0,5 en validación; el conjunto de prueba no se usó para elegir. El modelo se exportó a ONNX (73 MB, md5 `1c17533a00214f95b8be347d37d5e921`), de modo que el dock infiere con ONNX Runtime sin instalar PyTorch. El código también admite un nivel P3 en el FPN y la media móvil de los pesos (EMA), pero esas variantes no se han entrenado ni medido.

## 3.4. Seguimiento de frutos

El rastreador de `src/seguimiento` da a cada fruto un número que se mantiene entre cuadros, para que se cuente una sola vez. Es una versión propia y sin dependencias de las ideas de SORT [12] y ByteTrack [11], que corre en Python 3.8:

- Predice cada pista con su última caja y una velocidad suavizada, y la compara con las detecciones por IoU o, sin solape, por la distancia entre centros.
- Asigna pistas y detecciones con el método húngaro [13] en lugar de una asignación voraz, para que en un racimo una pista no se lleve la detección de otra.
- Asocia en dos etapas: las detecciones de confianza alta (≥ 0,5) pueden crear pistas; las de confianza baja (0,3 a 0,5) solo actualizan pistas existentes.
- Rechaza asociaciones con cajas de tamaño muy distinto (cociente fuera de 0,5 a 2).
- Compensa el movimiento global de la cámara con correlación de fase entre cuadros (CMC).
- Confirma un fruto a los 2 avistamientos, lo olvida tras 5 análisis sin verlo y fija su clase por votación.

La API cuenta frutos distintos por recorrido, zona y día a partir del número de seguimiento. El video en vivo puede mostrar cada fruto encuadrado con su número (`/video?seguimiento=1`).

## 3.5. Registro y almacenamiento

La API Flask recibe las capturas en `POST /api/capturas` y guarda los datos en SQLite y las fotos en una carpeta. El modelo implementado amplía el de la Parte 2 a nueve tablas (tabla 4). Sector, hilera y zona se cargan de `estructura.json`, que hoy describe 3 hileras con 4 zonas cada una. Las claves foráneas se activan en cada conexión y hay índices de captura por recorrido y zona y de detección por captura.

###### Tabla 4. Tablas del modelo de datos implementado

| Tabla | Contenido | Decisión |
| --- | --- | --- |
| sectores, hileras, zonas | Estructura del invernadero | Numeración única por sector e hilera; cada zona pertenece a una hilera |
| clases | Catálogo de clases y su grupo (fruto, maleza, follaje) | El grupo decide el estado de la zona en el mapa |
| modelos | Nombre y versión del detector | Cada recorrido conserva qué modelo produjo sus resultados |
| recorridos | Inicio, fin, estado y quién lo inició | Estados en curso, completado, incompleto o cancelado |
| capturas | Recorrido, zona, fecha, foto y estado del análisis | El identificador es un UUID del robot; la zona puede quedar vacía y nunca se inventa |
| detecciones | Clase, confianza, caja y número de seguimiento | Con el número de seguimiento se cuenta cada fruto una vez |
| incidencias | Tipo, detalle y zona de un problema del recorrido | Deja constancia de los recorridos interrumpidos |

Si la API no responde, el robot guarda la captura en una cola de archivos JSON y la reenvía antes del siguiente envío. Como el identificador de la captura es clave primaria, un reenvío no duplica filas. La API también expone el mapa, la ficha, el historial, los recorridos, los días con recorridos y el control del recorrido.

## 3.6. Plataforma web

La web tiene cuatro secciones y sigue el estilo de Centinela, para que ambas plataformas se vean como una misma familia. Cada consulta distingue entre resultado, sin datos, análisis pendiente y error, y una zona no observada nunca aparece como sana. El selector «Mostrar» permite ver un recorrido o todos los recorridos de un día. Las figuras 2 a 5 se obtuvieron con los datos de la prueba de integración de 4.5, que usa imágenes de AerialYield-T2M y no del Go2.

![Resumen del día con capturas, zonas observadas, zonas por revisar y frutos contados](figuras_informe_final/web_inicio.png)

##### Figura 2. Inicio: resumen del día con los datos de la prueba de integración

![Mapa de tres hileras y doce zonas con la ficha de la zona H2–Z1](figuras_informe_final/web_zonas_5.png)

##### Figura 3. Zonas: mapa de hileras y ficha de la zona seleccionada

![Historial con el gráfico de zonas por revisar y la tabla por día](figuras_informe_final/web_historial.png)

##### Figura 4. Historial por recorrido y por día

![Control del recorrido con el video en vivo sin señal y la elección de hilera y zona](figuras_informe_final/web_recorrido.png)

##### Figura 5. Recorrido: video en vivo y control (sin robot conectado)

La ficha de zona (figura 3) muestra la última captura con sus detecciones, los frutos verdes y maduros contados una vez, la maleza, los signos del follaje, el número de capturas y el modelo que las analizó. El aviso de la sección «Recorrido» recuerda al operario que el robot no se mueve solo.

## 3.7. Despliegue y operación en campo

El despliegue se hace desde cualquier PC con Linux, WSL o la máquina virtual de la guía. `preparar_dock.sh` crea en el dock un entorno de Python 3.8 con ONNX Runtime, NumPy y Flask a partir de paquetes descargados en la PC, sin Internet en el robot. `subir_al_robot.sh` compila la web y copia `src/`, la API, la web y el modelo, e `iniciar_en_robot.sh` arranca la API y la transmisión en modo CPU o CUDA. `evaluar_robot.sh` registra el inventario del dock y mide la inferencia.

El 19 de noviembre se conectó el dock a una red Wi-Fi existente en modo cliente, con el adaptador RTL8188EUS, y se accedió por SSH tanto por Ethernet como por Wi-Fi. Ese adaptador solo opera en 2,4 GHz y no puede emitir su propia red, por lo que la guía de operación en campo propone un router portátil de 2,4 GHz con DHCP y sin WAN, al que se conectan el dock y el notebook. La guía de GPU documenta cómo calificar un paquete de ONNX Runtime con CUDA para JetPack 5.1.1; la ejecución en la GPU del dock todavía no se ha medido.

## 3.8. Incrementos de la Parte 3

Al 22 de noviembre de 2026, el repositorio sumaba 40 commits desde el 21 de octubre, y 19 de ellos eran posteriores al informe de la Parte 2. El trabajo de campo y de evaluación de los días siguientes entró en el commit ad06842 del 30 de noviembre. La tabla 5 agrupa los incrementos de esta etapa.

###### Tabla 5. Incrementos implementados en la Parte 3

| Fecha | Incremento | Commits |
| --- | --- | --- |
| 11 nov. | Gráfico de zonas por revisar, resumen filtrado por recorrido y modelo de datos del informe alineado con la API | 516c941, f57982b, c798936 |
| 15 al 18 nov. | Entrenamiento real del detector a 1280 px y modelo ONNX versionado | e5ac72e |
| 19 nov. | Despliegue reproducible al dock, modelo incluido en la subida, arranque remoto y conexión Wi-Fi del dock | bc3fc3f, 5b99d30, a642259, 7dea4a2 |
| 20 nov. | Entrenamiento reanudable, métricas por fuente, clases configurables, seguimiento de frutos y vista por día | 0a406ac, c7bd35d |
| 22 nov. | FPN con P3 opcional y EMA; rastreador con método húngaro, dos etapas y compensación de cámara | 9308bf2, 97924b2 |
| 22 al 30 nov. | Evaluación del detector, guías de GPU y de operación en campo, evaluación de inferencia en el dock y verificación de la red de campo | ad06842 (30 nov.) |

# IV. PRUEBAS

## 4.1. Estrategia y ambiente

Las pruebas se organizaron en cinco niveles: pruebas automatizadas sin hardware, evaluación del detector, prueba de conteo frente a anotaciones, prueba de integración de punta a punta sin robot y mediciones de rendimiento. Las pruebas con el robot se limitaron a la red y a la inferencia en el dock (4.7). La tabla 6 resume los equipos usados.

###### Tabla 6. Ambientes de prueba

| Ambiente | Uso |
| --- | --- |
| PC de desarrollo con RTX 5070 Laptop (8 GB), WSL2 | Entrenamiento y evaluación del detector (torch 2.15, torchvision 0.29, onnxruntime 1.32) |
| PC de desarrollo, Windows 11 y WSL2 Ubuntu, Python 3.12 | Pruebas automatizadas, conteo, integración y tiempos de la API |
| GitHub Actions, Ubuntu y Windows, Python 3.8 y 3.11, y Node 20 | Integración continua: espacios en blanco, shellcheck, compilación, pruebas de la API y de `tests/`, lint y build de la web |
| Dock Jetson Orin del Go2, JetPack 5.1.1, Python 3.8, onnxruntime 1.18.1 en CPU | Latencia de inferencia y conexión de red |

## 4.2. Pruebas automatizadas

Hay 54 pruebas automatizadas que no necesitan hardware (tabla 7). La integración continua de GitHub Actions ejecuta las 17 pruebas de la API con Python 3.8, compila `src/` y la API, revisa los scripts de red con shellcheck y hace el lint y el build de la web; su última ejecución, del 23 de noviembre, terminó sin errores. El 29 de noviembre se volvieron a ejecutar localmente en dos sistemas. En Linux (WSL2) pasaron 40 pruebas: las 17 de la API y las 23 de `tests/` que no requieren PyTorch. En Windows pasaron las 37 de `tests/`, incluidas las 14 de `test_ml.py`. Juntas cubren las 54 pruebas. En Windows, 13 de las 17 pruebas de la API fallan al borrar el directorio temporal porque la base SQLite sigue abierta. La causa está en la API: `Almacenamiento._conectar` abre una conexión por consulta y el bloque `with` de `sqlite3` confirma la transacción pero no la cierra. En Linux el archivo se puede borrar igual, por eso la CI no lo detecta. No afecta los resultados de las consultas, pero deja conexiones abiertas hasta que el recolector de basura las libera; la corrección es cerrar cada conexión de forma explícita. El lint y el build de la web también terminaron sin errores (264,7 kB de JavaScript, 81,2 kB comprimido).

###### Tabla 7. Pruebas automatizadas por módulo

| Archivo | Pruebas | Qué verifica |
| --- | --- | --- |
| `ui/api/test_api.py` | 17 | Registro de capturas, reenvío sin duplicados, formato antiguo, estructura, estados de zona, mapa, ficha, historial, vista por día, conteo por seguimiento, inicio y detención del recorrido, recorrido incompleto |
| `tests/test_ml.py` | 14 | Preparación de datos, particiones, métricas del detector, emparejamiento de cajas y datos de maleza |
| `tests/test_seguimiento.py` | 10 | Asignación húngara, dos etapas, compensación de cámara, confirmación, olvido y votación de clase |
| `tests/test_detector_ui.py` | 7 | Detector ONNX, escena sin propuestas y flujo de captura hacia la API |
| `tests/test_modelo_datos.py` | 6 | Restricciones y consultas del modelo de datos |

## 4.3. Evaluación del detector

La tabla 8 presenta las métricas del modelo entregado en validación y prueba. La precisión, la exhaustividad (recall) y F1 se calculan con confianza 0,5 e IoU 0,5; mAP@0,5:0,95 promedia diez umbrales de IoU, como en COCO [10].

###### Tabla 8. Métricas del detector en AerialYield-T2M

| Medida | Validación (105 imágenes) | Prueba (95 imágenes) |
| --- | --- | --- |
| mAP@0,5 | 0,724 | 0,731 |
| mAP@0,5:0,95 | 0,471 | 0,460 |
| AP@0,5 tomate verde | 0,694 | 0,614 |
| AP@0,5 tomate maduro | 0,754 | 0,849 |
| Precisión / recall / F1, verde | 0,749 / 0,673 / 0,709 | 0,629 / 0,607 / 0,618 |
| Precisión / recall / F1, maduro | 0,709 / 0,717 / 0,713 | 0,803 / 0,799 / 0,801 |

El conjunto mezcla fotos de teléfono y de dron, y el rendimiento cambia mucho entre ambas fuentes (tabla 9). La resolución de entrada fue la decisión con más efecto (tabla 10).

###### Tabla 9. mAP@0,5 por fuente de imagen

| Partición | Fuente | Imágenes | mAP@0,5 | F1 verde | F1 maduro |
| --- | --- | --- | --- | --- | --- |
| Validación | Teléfono | 90 | 0,772 | 0,795 | 0,724 |
| Validación | Dron | 15 | 0,448 | 0,546 | 0,182 |
| Prueba | Teléfono | 60 | 0,815 | 0,777 | 0,811 |
| Prueba | Dron | 35 | 0,639 | 0,510 | 0,731 |

###### Tabla 10. Efecto de la resolución y de las épocas (validación)

| Experimento | Mejor época | mAP@0,5 | mAP@0,5:0,95 |
| --- | --- | --- | --- |
| 960 px, 40 épocas | 29 | 0,654 | 0,403 |
| 960 px, 80 épocas (cortado en la 53) | 30 | 0,658 | 0,401 |
| 1280 px, 80 épocas (entregado) | 19 | 0,724 | 0,471 |

Las cifras de maduro por dron son poco estables: hay solo 3 cajas maduras de dron en validación y 22 en prueba.

La exportación a ONNX produjo las mismas 31 detecciones que PyTorch en una imagen de prueba, con una diferencia máxima de 0,000 px en las cajas. La comparación se hizo con una sola imagen.

## 4.4. Conteo frente a las anotaciones

Para estimar el error de conteo antes de tener datos propios, se ejecutó el modelo ONNX entregado, con umbral 0,5, sobre las 95 imágenes de prueba preparadas a 960 px, y se comparó el número de detecciones de cada clase con el número de cajas anotadas. Cada imagen se cuenta por separado y sin seguimiento. Las imágenes a 1280 px que se usaron en la tabla 8 no se pudieron regenerar, porque el conjunto original quedó restringido en Zenodo desde el 20 de noviembre. El modelo reescala la entrada a 1280 px de todas formas, pero las imágenes de 960 px tienen menos detalle y 2 cajas menos (2.200 frente a 2.202), así que este conteo no es directamente comparable con el mAP de la tabla 8. La tabla 11 muestra el resultado.

###### Tabla 11. Conteo del detector frente a las cajas anotadas (95 imágenes de prueba)

| Grupo | Clase | Anotados | Contados | Error total | Error absoluto medio por imagen | Error relativo mediano por imagen |
| --- | --- | --- | --- | --- | --- | --- |
| Todas | Verde | 1.996 | 1.900 | −4,8 % | 3,56 | 12,5 % |
| Todas | Maduro | 204 | 202 | −1,0 % | 0,40 | 0,0 % |
| Todas | Total | 2.200 | 2.102 | −4,5 % | 3,68 | 11,4 % |
| Teléfono (60) | Total | 1.012 | 904 | −10,7 % | 2,60 | 11,8 % |
| Dron (35) | Total | 1.188 | 1.198 | +0,8 % | 5,54 | 11,4 % |
| Dron (35) | Maduro | 22 | 32 | +45,5 % | 0,29 | 0,0 % |

## 4.5. Prueba de integración sin robot

La prueba recorre el análisis, el registro y la consulta (subsistemas S2, S3 y S4) con el código del robot y la API reales, en el PC de desarrollo. Se tomaron 48 imágenes de teléfono del conjunto de prueba y se repartieron en dos recorridos (27 y 28 de noviembre) de 12 zonas, con dos capturas por zona. Cada imagen pasó por el detector ONNX, se convirtió en captura con la misma función que usa `recorrido` y se envió con el cliente de registro del robot. Las tres primeras capturas se enviaron con la API apagada; luego se inició la API y se enviaron las demás. Al final se reenvió a propósito una captura ya registrada.

###### Tabla 12. Resultados de la prueba de integración

| Verificación | Esperado | Obtenido |
| --- | --- | --- |
| Capturas enviadas con la API apagada | Quedan en la cola local | 3 de 3 en la cola |
| Cola tras iniciar la API | Se vacía en el siguiente envío | 0 archivos pendientes |
| Capturas registradas | 48 | 48, con 48 identificadores distintos |
| Reenvío de una captura existente | Se acepta sin crear otra fila | Aceptado; siguen 48 capturas |
| Detecciones enviadas frente a frutos en la web | Iguales | 735 enviadas; 386 + 349 frutos en los dos recorridos |
| Zonas observadas por recorrido | 12 de 12 | 12 de 12, sin capturas sin zona |
| Tiempo de envío de una captura con foto | Sin umbral | Mediana 29,1 ms; máximo 97,6 ms |

## 4.6. Rendimiento

La tabla 13 reúne las latencias medidas. Para RFN4 se cargó en la API una base sintética de 200 zonas (8 hileras de 25), 50 recorridos, 200.000 capturas y 200.000 detecciones. La API se levantó con su servidor HTTP y se pidieron por HTTP la ficha y el historial de 100 zonas y el mapa 30 veces. La tabla muestra la primera ejecución; una segunda dio p95 de 6,3 ms en la ficha, 8,0 ms en el historial y 18,4 ms en el mapa.

###### Tabla 13. Mediciones de latencia

| Medición | Equipo | Mediana | p95 | Máximo |
| --- | --- | --- | --- | --- |
| Inferencia por cuadro de la cámara (1280 × 720) | Dock, CPU | 460 ms | — | — |
| Inferencia con una imagen de 31 tomates | Dock, CPU | 810 ms | — | — |
| Carga del modelo | Dock, CPU | 0,7 s | — | — |
| Inferencia ONNX (720 × 1280) | PC, CPU | 212 ms | — | — |
| Inferencia PyTorch | PC, GPU | 25,2 ms (media) | — | — |
| Ficha de zona por HTTP, 200 zonas | PC, WSL2 | 4,0 ms | 14,9 ms | 67,2 ms |
| Historial de zona por HTTP | PC, WSL2 | 5,9 ms | 7,2 ms | 10,3 ms |
| Mapa por HTTP | PC, WSL2 | 17,8 ms | 22,4 ms | 24,2 ms |

## 4.7. Pruebas con el robot y la red

Con el Go2 se verificaron la conexión del PC con el dock por la red interna, el acceso por SSH por Ethernet y por Wi-Fi en modo cliente, el despliegue con los scripts y la inferencia del detector sobre cuadros de la cámara frontal (tabla 13). No se ejecutó un recorrido por hileras con conteo manual de referencia, no se midió la inferencia con CUDA y no se probó la red de campo sin Internet. Estas pruebas están descritas en la guía de operación en campo, con criterios de aceptación, y siguen pendientes.

# V. ANÁLISIS DE RESULTADOS

## 5.1. Detector y conteo

El mAP@0,5 de 0,731 sirve como línea base, pero es optimista para Pampa Concordia. Las imágenes de AerialYield-T2M vienen de otro invernadero, se tomaron con teléfono y dron y no con la cámara del Go2, y las sesiones de prueba también aparecen en entrenamiento. El fruto verde rinde peor que el maduro (F1 de 0,618 frente a 0,801) porque se confunde con el follaje. Las cajas pequeñas también bajan el resultado: subir la resolución de 960 a 1280 px llevó el mAP@0,5 de validación de 0,658 a 0,724.

El error total de conteo, de −4,5 %, cumpliría el umbral de RFN2 (menos de 10 %), pero esconde errores que se compensan entre imágenes. Por imagen, el error mediano es de 11,4 %, por encima del umbral. Además, el conteo se midió sin seguimiento y contra anotaciones de un conjunto externo. Otros trabajos que combinan detección y seguimiento en su propio cultivo obtuvieron errores de 4,1 % [4] y 6,6 % [6], así que RFN2 debe medirse en recorridos del Go2 con conteo manual por zona.

## 5.2. Rendimiento y registro

Con 0,46 s por cuadro en la CPU del dock, el detector analiza unos 2 cuadros por segundo. Como el rastreador confirma un fruto a los 2 avistamientos, a 0,3 m/s basta con que la cámara cubra unos 0,3 m de hilera; ese campo visual todavía no se ha medido. La ficha de zona respondió en 14,9 ms (p95) con 200 zonas y 200.000 capturas, unas 130 veces por debajo del límite de 2 s de RFN4, aunque la medición se hizo en el PC de desarrollo y no en el dock. La prueba de integración confirmó que la cola local no pierde capturas cuando la API cae, que el reenvío no duplica filas y que el mapa muestra lo mismo que se envió.

## 5.3. Estado de los requisitos

La tabla 14 compara el estado de cada requisito con el de la Parte 2.

###### Tabla 14. Estado de los requisitos al 29 de noviembre de 2026

| Requisito | Parte 2 | Parte 3 | Evidencia y lo que falta |
| --- | --- | --- | --- |
| RF1 Patrullaje autónomo | Pendiente | Pendiente | El operario mueve el robot con el control remoto. No hay navegación ni localización. |
| RF2 Captura HD | Parcial | Parcial | Captura de la cámara frontal en el dock, iniciada desde la web. La hilera y la zona las indica el operario. |
| RF3 Conteo de frutos | Parcial | Implementado, sin validar en campo | Detector entrenado, seguimiento y conteo por zona, recorrido y día (4.3 a 4.5). |
| RF4 Maleza | Pendiente | Pendiente | El conjunto GROUNDBASED_WEED (ODbL 1.0) y su preparación están listos, pero no se pudo descargar. La API y la web ya aceptan la clase. |
| RF5 Deterioro visual | Pendiente | Pendiente | La API y la web aceptan tres clases de follaje; no hay modelo. |
| RF6 Trazabilidad | Parcial | Implementado | UUID por captura, nueve tablas con hilera–zona, capturas sin zona marcadas y reenvío sin duplicados (4.5). |
| RFN1 Precisión y recall de maleza y deterioro | Sin medición | No medible | No hay modelo de maleza ni de follaje. |
| RFN2 Error de conteo < 10 % | Sin medición | Medición indirecta | −4,5 % en total y 11,4 % mediano por imagen en el conjunto externo (4.4). Falta el conteo manual en el predio. |
| RFN3 Falsos positivos < 15 % | Sin medición | Sin medición | Requiere alertas de maleza y follaje en pruebas de campo. |
| RFN4 Ficha < 2 s con 200 zonas | Sin medición en el piloto | Cumple en el PC; falta el dock | p95 de 14,9 ms por HTTP con 200 zonas (4.6). |
| RFN5 Velocidad < 1 m/s y detención < 0,5 m | Pendiente | Pendiente | El software no envía órdenes de movimiento. |
| RFN6 Usabilidad | Sin medición | Sin medición | La web está implementada; falta la prueba con agricultores. |
| RFN7 Despliegue en < 4 h | Parcial | Parcial | Scripts y guías probados por el equipo; falta la instalación cronometrada por un tercero. |

En los casos de uso, CU2, CU3 y CU4 están implementados con sus rutas alternativas. CU1 es parcial: el operario inicia y detiene el recorrido desde la web, pero el robot no se mueve solo ni verifica condiciones seguras.

## 5.4. Limitaciones

- El detector y el conteo se midieron en un conjunto externo que comparte sesiones entre entrenamiento y prueba; el conteo, además, sin seguimiento y a 960 px.
- Los tiempos de RFN4 se midieron con datos sintéticos en el PC de desarrollo.
- El rastreador solo se probó con secuencias sintéticas, y la paridad entre ONNX y PyTorch, con una imagen.
- Las capturas de pantalla y la prueba de integración usan imágenes del conjunto externo.

# VI. CONCLUSIÓN

Sabueso pasó de una base ejecutable a un sistema desplegado en el dock del Go2 que captura, cuenta los frutos, registra cada captura y la muestra en la web por hilera y zona. RF3 y RF6 están implementados, RFN4 queda muy por debajo de su límite y las 54 pruebas automatizadas pasan. En el robot se verificaron el despliegue, la red y la inferencia; el flujo completo se verificó en el PC con el mismo código.

Para cumplir la línea base faltan el patrullaje autónomo con su módulo de seguridad (RF1 y RFN5), la detección de maleza y de deterioro del follaje (RF4, RF5, RFN1 y RFN3) y la validación del conteo con imágenes del Go2 en el invernadero (RFN2). Los siguientes pasos son capturar y etiquetar cuadros del Go2 en Pampa Concordia para medir RFN2 con conteo manual por zona, medir la inferencia con CUDA en el dock, implementar el movimiento con su módulo de seguridad, y evaluar la usabilidad con la escala SUS [17], [18] y cronometrar una instalación hecha por un tercero (RFN7).

# VII. REFERENCIAS

[1] Unitree Robotics. Go2. Especificaciones. https://www.unitree.com/go2

[2] Unitree Robotics. Go2 SDK Development Guide. https://support.unitree.com/home/en/developer/Quick_start

[3] Afonso, M., et al. (2020). Tomato fruit detection and counting in greenhouses using deep learning. Frontiers in Plant Science, 11, 571299. https://doi.org/10.3389/fpls.2020.571299

[4] Halstead, M., McCool, C., Denman, S., Perez, T., & Fookes, C. (2018). Fruit quantity and ripeness estimation using a robotic vision system. IEEE Robotics and Automation Letters, 3(4), 2995–3002. https://doi.org/10.1109/LRA.2018.2849514

[5] Rong, J., Zhou, H., Zhang, F., Yuan, T., & Wang, P. (2023). Tomato cluster detection and counting using improved YOLOv5 based on RGB-D fusion. Computers and Electronics in Agriculture, 207, 107741. https://doi.org/10.1016/j.compag.2023.107741

[6] Wang, A., Xu, Y., Hu, D., Zhang, L., Li, A., Zhu, Q., & Liu, J. (2025). Tomato yield estimation using an improved lightweight YOLO11n network and an optimized region tracking-counting method. Agriculture, 15(13), 1353. https://doi.org/10.3390/agriculture15131353

[7] Azam, A. (2026). AerialYield-T2M: A dual-modality greenhouse tomato dataset with six-stage ripeness masks and fruit counts (versión 1.0.0) [conjunto de datos]. Zenodo. https://doi.org/10.5281/zenodo.22071809

[8] PyTorch. fasterrcnn_mobilenet_v3_large_fpn. TorchVision Documentation. https://docs.pytorch.org/vision/main/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html

[9] ONNX Runtime. Get started with ONNX Runtime in Python. https://onnxruntime.ai/docs/get-started/with-python.html

[10] Lin, T.-Y., et al. (2014). Microsoft COCO: Common objects in context. En ECCV 2014 (pp. 740–755). Springer. https://doi.org/10.1007/978-3-319-10602-1_48

[11] Zhang, Y., et al. (2022). ByteTrack: Multi-object tracking by associating every detection box. En ECCV 2022 (pp. 1–21). Springer. https://doi.org/10.1007/978-3-031-20047-2_1

[12] Bewley, A., Ge, Z., Ott, L., Ramos, F., & Upcroft, B. (2016). Simple online and realtime tracking. En IEEE ICIP 2016 (pp. 3464–3468). https://doi.org/10.1109/ICIP.2016.7533003

[13] Kuhn, H. W. (1955). The Hungarian method for the assignment problem. Naval Research Logistics Quarterly, 2(1–2), 83–97. https://doi.org/10.1002/nav.3800020109

[14] SQLite. SQLite Foreign Key Support y The ON CONFLICT Clause. https://www.sqlite.org/foreignkeys.html ; https://www.sqlite.org/lang_conflict.html

[15] Pallets. Flask Documentation. https://flask.palletsprojects.com/en/stable/

[16] NVIDIA. JetPack 5.1.1 Release Notes. https://docs.nvidia.com/jetson/archives/jetpack-archived/jetpack-511/release-notes/index.html

[17] Brooke, J. (1996). SUS: A «quick and dirty» usability scale. En P. W. Jordan, B. Thomas, B. A. Weerdmeester e I. L. McClelland (Eds.), Usability Evaluation in Industry (pp. 189–194). Taylor & Francis.

[18] Bangor, A., Kortum, P., & Miller, J. (2009). Determining what individual SUS scores mean: Adding an adjective rating scale. Journal of Usability Studies, 4(3), 114–123.

[19] Bac, C. W., van Henten, E. J., Hemming, J., & Edan, Y. (2014). Harvesting robots for high-value crops: State-of-the-art review and challenges ahead. Journal of Field Robotics, 31(6), 888–911. https://doi.org/10.1002/rob.21525

Fuentes del proyecto: rúbrica de etapas e informes de Proyecto IV (31 de agosto de 2026); informes de la Parte 1 y de la Parte 2; repositorio del proyecto, `ml/README.md`, `documentacion/investigacion/reports/evaluacion_detector.md` y guías de `documentacion/guias/`.

# ANEXO A. REPRODUCCIÓN DE LAS PRUEBAS

Desde la raíz del repositorio, en Linux o WSL:

```
python -m pytest tests ui/api                 # 54 pruebas; tests/test_ml.py requiere PyTorch
python -m compileall -q src ui/api            # sintaxis
cd ui/web && npm ci && npm run lint && npm run build
shellcheck scripts/red/*.sh
python ml/evaluar.py ...                      # métricas del detector (ver ml/README.md)
python scripts/medir_modelo_datos.py          # consultas del modelo de datos con 200 zonas
python scripts/medir_api_http.py              # 4.6: ficha, historial y mapa por HTTP
python scripts/prueba_integracion.py          # 4.4 y 4.5: conteo e integración
bash scripts/evaluar_robot.sh unitree@<ip> cpu   # inferencia en el dock
```

`prueba_integracion.py` requiere el conjunto preparado en `datos/aerialyield/prep` y guarda `resultado.json` y `conteo_por_imagen.json` en `datos/prueba_integracion/`. Los resultados de la ejecución del 29 de noviembre están en `documentacion/investigacion/reports/resultados_informe_final.json`. Deja la API de prueba en el puerto 5077 para revisar la web, como en las figuras 2 a 5.

# Evaluación del detector de Sabueso

El modelo entregado es una **línea base para un piloto supervisado con el Go2**. Detecta frutos verdes y maduros en el dataset original. La decisión de usarlo para conteos operativos requiere un test del predio con una cámara y recorridos representativos.

## Resultados y alcance

| Medida publicada | Resultado | Lectura para Sabueso |
| --- | --- | --- |
| mAP@0,5, validación / test | 0,724 / 0,731 | Rendimiento con IoU de 0,5. El test tiene 95 imágenes del mismo invernadero de origen. |
| mAP@0,5:0,95, validación / test | 0,471 / 0,460 | Rendimiento al exigir localizaciones progresivamente más precisas. Informe ambos valores. |
| Test verde, AP@0,5 / precisión / recall / F1 | 0,614 / 0,629 / 0,607 / 0,618 | A confianza 0,5, cerca del 39 % de las cajas verdes reales quedaron sin detectar correctamente en el cálculo histórico. |
| Test maduro, AP@0,5 / precisión / recall / F1 | 0,849 / 0,803 / 0,799 / 0,801 | La clase madura rinde mejor en este test. Solo hay 22 cajas maduras en el subconjunto de dron. |
| mAP@0,5 test de móvil / dron | 0,815 / 0,639 | Brecha absoluta de 0,176. Cámara, distancia, tamaño, composición y clase cambian al mismo tiempo. |
| Latencia histórica en el dock, CPU | mediana 0,46 s / cuadro de cámara | Aproximadamente 2,2 inferencias/s en esa medición, antes de sumar el costo del flujo completo y la concurrencia. |

Fuente de las métricas y configuración. [Historial de ML](../../../ml/README.md#resultados-del-entrenamiento-real-frutos), [ficha y hashes del ONNX entregado](../../../ml/modelos/README.md).

- La revisión de los splits locales preparados a 960 px confirmó 477, 105 y 95 imágenes. Las 5 sesiones de validación y las 2 de test aparecen también en entrenamiento. El reparto por bloques limita el solapamiento directo de cuadros y permite que ambos conjuntos compartan la escena y el entorno. En ese test local 1.114 de 2.200 cajas son COCO *small*. Las de dron aportan 911 de esas 1.114 cajas. Reporte el tamaño en la resolución de evaluación, porque el reescalado cambia la categoría. [Evaluación COCO](https://cocodataset.org/#detection-eval), [AerialYield-T2M](https://zenodo.org/records/22071809).
- Al pasar de 960 a 1280 px, el mejor mAP@0,5 de validación subió de 0,658 a 0,724 entre los ensayos largos. Apoya conservar 1280 px como referencia y estudiar tamaño/velocidad. La validación alcanza el máximo en la época 19 y queda en 0,709 en las épocas 40 y 80 mientras baja la pérdida de entrenamiento. La curva no muestra una degradación grande y sostenida de AP y tampoco permite descartar sobreajuste al entorno. Repita con varias semillas y use parada temprana por mAP o por una métrica de interés en validación.
- `ml/evaluar.py` ahora escoge la predicción libre de mayor IoU en la matriz de confusión. Antes podía omitir una caja real si su primera opción ya se había usado. Cambia la matriz y puede cambiar precisión, recall y F1 al reevaluar. El mAP de COCO usa un cálculo aparte. En esta revisión se comprobó el caso con datos sintéticos y se conservan las métricas históricas. El checkpoint final a 1280 y su split preparado no estaban en este checkout.
- La prueba del ONNX original con una foto y la inspección de proveedores comprueban inferencia y despliegue. La comparación ONNX frente a PyTorch documentada antes se hizo con una sola foto. Para aprobar otra exportación, compare clases, cajas emparejadas por IoU y puntajes en varias condiciones, incluidos cuadros sin frutos. El detector ahora devuelve una lista vacía para el error específico de reshape cuando la RPN produce cero propuestas. Conviene corregir esa forma ambigua al reexportar y agregar la escena vacía a las pruebas de paridad.

## Qué comparar

| Candidato | Hipótesis | Criterio para mantenerlo |
| --- | --- | --- |
| Faster R-CNN MobileNetV3-Large FPN, 1280 px | Línea base con pesos y resultados disponibles | Sin degradación por dominio que perjudique el objetivo de conteo. |
| Faster R-CNN con P3/P4/P5/P6, mismas imágenes y resolución | La característica de mayor resolución y anclas pequeñas ayudan con frutos lejanos | Sube AP small y recall verde. Mida latencia y memoria extra por propuestas y mapas. **Medido el 2026-12-02, no se entrega:** en test sube a mAP@.5 0,820 (verde 0,775, dron 0,824), pero con la cámara del Go2 en una oficina marca muebles de madera como `tomate_maduro` con hasta 100 % de confianza: 4,1 falsos positivos por cuadro frente a 0,8 de la línea base (8 cuadros). El entrenamiento no tiene imágenes sin frutos. Antes de reintentarlo, agregue cuadros negativos del Go2 y mida falsos positivos por cuadro sin frutos. En la CPU del dock tarda 1,13 s frente a 0,80 s por foto de test. |
| Detector de una etapa liviano, por ejemplo YOLOX-Nano, con salida adaptada a Sabueso | Reduce latencia y permite evaluar más cuadros. Su resolución debe preservar frutos pequeños. | Iguala criterios de conteo y recall acordados con mejor p95 y consumo. Califique a la resolución candidata, no a partir de las cifras COCO de otro equipo. |
| Recorte de región útil o teselas con solapamiento | Aumenta píxeles por fruto donde importa | Conserva cobertura y controla duplicados al unir detecciones. Mida el costo extra antes de incorporarlo. |

La arquitectura actual conserva una referencia reproducible. No hay resultados comparables para declarar un ganador. Empiece por recolectar datos del Go2, comparar P3 y medir un detector de una etapa. Entrene y evalúe con el mismo split y la misma taxonomía, ajuste resolución y umbral en validación y abra test al final. [Torchvision Faster R-CNN MobileNetV3](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html), [YOLOX y exportación ONNX](https://github.com/Megvii-BaseDetection/YOLOX), [análisis previo de P3 y tracker](<Mejora del modelo y tracker.md>).

## Plan de validación priorizado

1. **Capturar y etiquetar con el Go2.** Incluya varias hileras, días, ángulos, iluminación, fondos, frutos pequeños, oclusiones y cuadros negativos. Agrupe por recorrido/sesión y reserve hileras o fechas completas antes de entrenar. Considere un segundo predio para medir transferencia. Si hay pocos grupos, use validación agrupada y conserve un test ciego. Defina con el equipo el punto de corte verde/maduro para casos intermedios. [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html).
2. **Medir utilidad por fruto y por recorrido.** Reporte AP, AP50, AP75, AP small, precisión y recall por clase. Para contar mida error absoluto por zona, falsos conteos, duplicados e identidades perdidas. Use umbrales de confianza calibrados por clase en val. Informe cuántas cajas y sesiones sustentan cada resultado y use intervalos por remuestreo de sesiones cuando haya suficientes grupos.
3. **Perfilar el flujo desplegado.** Compare CPU, CUDA y TensorRT si está disponible con mismo modelo, fotos y forma de entrada. Registre p50/p95, memoria, temperatura, cuadros reales procesados, efectos del MJPEG concurrente y consumo. Compare el tiempo que un fruto queda en cuadro a la velocidad de recorrido con la frecuencia real de detección. Si la concurrencia penaliza, estudie compartir detector y cuadros entre transmisión y recorrido. [Guía de CUDA y evaluación del dock](../../guias/gpu_dock.md).
4. **Completar los requisitos de campo.** Valide que las capturas queden en la zona correcta, que se recuperen tras fallos de API y que se pueda exportar o respaldar SQLite con fotos. Antes de ampliar las clases, consiga datos etiquetados de maleza y follaje. Con anotaciones parciales, separe detectores o marque explícitamente las clases sin etiqueta. La cobertura de frutos por sí sola no permite evaluar alertas de maleza, follaje ni autonomía.

Como primer criterio de comparación, el equipo puede fijar un recall mínimo para verde y un error de conteo máximo por zona con los operadores, documentar la velocidad de marcha y derivar de ella un p95 de inferencia. Estos criterios deben acordarse antes de mirar el test del Go2.

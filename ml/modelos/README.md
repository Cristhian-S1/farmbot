# Modelo de frutos entregado

Modelo Faster R-CNN con MobileNetV3-Large FPN **con el nivel P3** (mapa de mayor resolución y
anclas pequeñas para frutos lejanos), entrenado con `SABUESO_P3=1 ml/entrenar.py` sobre AerialYield-T2M
y exportado con `ml/exportar.py`. Sustituye a la línea base sin P3 del 2026-11-19
(md5 `1c17533a00214f95b8be347d37d5e921`, recuperable desde el historial de Git).

| Archivo | Qué es |
| --- | --- |
| `sabueso.onnx` | Modelo para el dock. Entrada RGB float32 0-1 en CHW y tamaño libre; reescala a lado largo 1280 (lado corto mínimo 853). Salidas: cajas, etiquetas base 1 y puntajes |
| `sabueso.onnx.json` | Clases (`tomate_verde`, `tomate_maduro`) y forma de entrada. **Debe copiarse junto al `.onnx`** |

| Medida | Línea base (sin P3) | **P3 (entregado)** |
| --- | --- | --- |
| Test (95 imágenes), mAP@.5 / mAP@[.5:.95] | 0,731 / 0,460 | **0,820 / 0,536** |
| Test, AP@.5 verde / maduro | 0,614 / 0,849 | **0,775 / 0,865** |
| Test, mAP@.5 móvil / dron | 0,815 / 0,639 | **0,834 / 0,824** |
| Val (105 imágenes), mAP@.5 / mAP | 0,724 / 0,471 | **0,815 / 0,542** |
| Dock, CPU, foto de test 1280 px (mediana) | 0,80 s | 1,13 s |

- La ganancia está en los frutos verdes y pequeños (imágenes de dron). Test AP small del P3: AP@.5 0,522.
- Precisión, recall y F1 del P3 (verde 0,798 / 0,743 / 0,770; maduro 0,813 / 0,809 / 0,811) usan el
  emparejamiento corregido de `ml/evaluar.py` y no se comparan directamente con los de la línea base.
  El mAP sí es comparable.
- Entrenamiento: 80 épocas, batch 4, semilla 42, EMA 0,999 por paso, GPU RTX 5070 Laptop (2026-11-26).
  Mejor época: 58, con los pesos EMA.
- Latencia medida el 2026-12-02 en el dock (Jetson Orin, onnxruntime 1.18.1, CPU) con
  `deteccion.evaluar_dock` sobre 3 fotos de test: el P3 tarda un 41 % más que la línea base.
- md5 de `sabueso.onnx`: `61568a1f099c313bb9d291d29339bcf9` (versión registrada: `63a74dfe`)
- md5 de `sabueso.onnx.json`: `c10bb2f41ae90e79c1d3690b85e69e68`

Los detalles, la curva y los límites están en [`../README.md`](../README.md). Los `.pt` no se
versionan: sirven para reevaluar o reexportar y se guardan en la entrega local (`datos/ml_p3/`).

Para probarlo sin PyTorch:

```bash
python ml/probar_onnx.py --modelo ml/modelos/sabueso.onnx --imagen foto.jpg --salida dibujada.jpg
```

En el dock: `scripts/subir_al_robot.sh` copia `sabueso.onnx` y `sabueso.onnx.json` a `~/Workspace/farmbot/datos/modelo/`.

# Modelo de frutos entregado

Modelo Faster R-CNN con MobileNetV3-Large FPN, entrenado con `ml/entrenar.py` sobre
AerialYield-T2M y exportado con `ml/exportar.py`. Sustituye al de la prueba de humo.

| Archivo | Qué es |
| --- | --- |
| `sabueso.onnx` | Modelo para el dock. Entrada RGB float32 0-1 en CHW y tamaño libre; reescala a lado largo 1280 (lado corto mínimo 853). Salidas: cajas, etiquetas base 1 y puntajes |
| `sabueso.onnx.json` | Clases (`tomate_verde`, `tomate_maduro`). **Debe copiarse junto al `.onnx`** |

- **Test (95 imágenes):** mAP@.5 0,731; mAP@[.5:.95] 0,460; AP@.5 0,614 verde y 0,849 maduro; F1 0,618 y 0,801.
- **Val (105 imágenes):** mAP@.5 0,724; mAP 0,471.
- Por fuente (test): móvil mAP@.5 0,815; dron 0,639.
- Entrenamiento: 80 épocas, batch 8, semilla 42, GPU RTX 5070 Laptop. Mejor época: 19.
- md5 de `sabueso.onnx`: `1c17533a00214f95b8be347d37d5e921`
- md5 de `sabueso.onnx.json`: `6b05d467c3287e13b6699cd3fdff5dbf`

Los detalles, la curva y los límites están en [`../README.md`](../README.md). El `.pt` (73 MB)
no se versiona: sirve para reevaluar o reexportar y se guarda en la entrega local.

Para probarlo sin PyTorch:

```bash
python ml/probar_onnx.py --modelo ml/modelos/sabueso.onnx --imagen foto.jpg --salida dibujada.jpg
```

En el dock: copiar `sabueso.onnx` y `sabueso.onnx.json` a `~/Workspace/farmbot/datos/modelo/`.

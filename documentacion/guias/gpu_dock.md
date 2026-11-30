# Configuración y evaluación de CUDA en el dock

El Go2 usa ONNX Runtime para inferir. El registro del 19/11/2026 indica **Jetson Orin, JetPack 5.1.1 y Python 3.8**. Confirme la variante del módulo y la versión de L4T antes de seleccionar el wheel. JetPack 5.1.1 incluye Jetson Linux 35.3.1, CUDA 11.4, cuDNN 8.6 y TensorRT 8.5.2. [Notas oficiales de JetPack 5.1.1](https://docs.nvidia.com/jetson/archives/jetpack-archived/jetpack-511/release-notes/index.html).

## Preparar

```bash
DOCK=unitree@10.42.10.110
bash scripts/evaluar_robot.sh "$DOCK" inventario
bash scripts/subir_al_robot.sh "$DOCK"

# Proporcione un wheel Jetson verificado para la combinación del inventario.
SABUESO_ORT_GPU_WHEEL='/ruta/onnxruntime_gpu-<version>-cp38-cp38-linux_aarch64.whl' \
  SABUESO_ORT_GPU_SHA256='<sha256-publicado-o-registrado-por-la-compilacion>' \
  bash scripts/preparar_dock.sh "$DOCK"
```

Sustituya los valores entre ángulos antes de ejecutar. Obtenga el wheel desde el canal de Jetson que indique la documentación de ORT o constrúyalo desde el tag de ORT que el equipo pruebe contra la imagen Unitree. Para una compilación propia registre el commit, los flags, la cadena L4T, el Python y el SHA-256. Verifique que exponga `CUDAExecutionProvider` y que sus bibliotecas compartidas coincidan con el JetPack del inventario. Un wheel para escritorio/cuDNN 9 o CUDA 12 no corresponde a la imagen 5.1.1. La versión 1.18.1 del entorno CPU ya se usa en el proyecto, pero eso solo acredita su wheel aarch64 de CPU. Esta entrega no fija un wheel CUDA ni cambia JetPack, firmware, modo de potencia o paquetes del sistema. [Paquetes de ONNX Runtime](https://onnxruntime.ai/docs/install/), [compilación por proveedor](https://onnxruntime.ai/docs/build/eps.html), [matriz de compatibilidad CUDA y cuDNN](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html).

El script descarga en la PC las dependencias fijadas por hash y copia todo por SSH. Para CUDA comprueba el SHA-256 antes y después de la transferencia, instala en un entorno candidato que conserva el OpenCV del sistema, e infiere y perfila el modelo en `cuda-mixto` antes de publicar el enlace `.venv-gpu`. Si el candidato falla conserva el entorno previo. `.venv` se prepara aparte con el comando habitual para el modo CPU.

## Seleccionar el modo y obtener evidencia

| Modo | Uso | Criterio de arranque |
| --- | --- | --- |
| `cuda` (predeterminado de `iniciar_en_robot.sh`) | Operación con ejecución de nodos ONNX en CUDA | La sesión debe activar CUDA, se deshabilita la asignación de nodos a CPU y el perfil debe mostrar eventos CUDA y cero eventos CPU. |
| `cuda-mixto` | Prueba o funcionamiento acordado cuando el modelo tiene operadores de CPU | CUDA debe registrar eventos de ejecución. El perfil muestra también la parte de CPU. |
| `cpu` | Referencia y respaldo explícito | Usa el entorno `.venv` y `CPUExecutionProvider`. |

```bash
bash scripts/evaluar_robot.sh "$DOCK" cpu
bash scripts/evaluar_robot.sh "$DOCK" cuda
bash scripts/evaluar_robot.sh "$DOCK" cuda-mixto
bash scripts/iniciar_en_robot.sh "$DOCK" iniciar cuda
bash scripts/iniciar_en_robot.sh "$DOCK" estado
```

Si la comprobación CUDA falla durante un reinicio, los servicios que estaban en funcionamiento siguen arriba. Revise el inventario y el error. Un grafo dinámico puede asignar operaciones de forma o posprocesamiento a CPU incluso con CUDA disponible. La activación de CUDA se comprueba por ejecución en el perfil, además del nombre del proveedor, y se deshabilita la recuperación automática de la sesión. Use `cuda-mixto` como decisión explícita o califique otro export para cumplir el modo estricto. Captura de cámara, preprocesamiento, seguimiento, codificación JPEG y SQLite todavía pueden usar CPU en cualquiera de los modos. [API de ORT y orden de proveedores](https://onnxruntime.ai/docs/api/python/api_summary), [perfilado de ONNX Runtime](https://onnxruntime.ai/docs/performance/tune-performance/profiling-tools.html).

Para comparar con una foto **local al dock**, use el mismo cuadro para CPU y GPU. Repita con una escena vacía y varias con frutos, oclusión y sol. El script reporta carga, p50, p95, cantidad de detecciones, hash corto del modelo y eventos por proveedor. La medición incluye el preprocesamiento de `Detector.detectar` y separa la sesión instrumentada de la latencia.

```bash
cd ~/Workspace/farmbot/src
../.venv/bin/python -m deteccion.evaluar_dock --backend cpu --imagen /ruta/foto.jpg --repeticiones 30
../.venv-gpu/bin/python -m deteccion.evaluar_dock --backend cuda --imagen /ruta/foto.jpg --repeticiones 30
tegrastats --interval 1000  # en otra terminal durante la prueba, Ctrl+C para terminar
```

Para validar el uso real, abra el video con seguimiento, compruebe `/estado` y revise `ui/datos/recorrido.log` del dock durante un recorrido estático. Mida también la coexistencia de recorrido y video anotado y anote temperatura y consumo. Las dos rutas crean sesiones distintas, así que un buen p95 aislado no garantiza rendimiento concurrente. Como punto de partida, exija resultados equivalentes a CPU para las escenas acordadas y una latencia p95 que permita seguir frutos durante el tiempo que permanecen visibles. La prueba en la Jetson y las cifras CUDA quedan por medir.

Si ORT CUDA resulta incompatible con el grafo, la alternativa a medir es TensorRT en la misma Jetson, primero FP32 y luego FP16, con el mismo contrato de salidas y validación de cajas/clases. El export actual incluye *shapes* dinámicos, ROIAlign y NMS, así que la compilación debe comprobarse en lugar de asumir que todo el grafo está soportado. INT8 requiere datos de calibración representativos y una prueba por clase, en especial para frutos pequeños. [Proveedor TensorRT de ORT](https://onnxruntime.ai/docs/execution-providers/TensorRT-ExecutionProvider.html), [NVIDIA Jetson Linux, tegrastats](https://docs.nvidia.com/jetson/archives/r35.3.1/DeveloperGuide/text/AT/JetsonLinuxDevelopmentTools/TegrastatsUtility.html).

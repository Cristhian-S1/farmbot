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

Sustituya los valores entre ángulos antes de ejecutar. Obtenga el wheel desde el canal de Jetson que indique la documentación de ORT o constrúyalo desde el tag de ORT que el equipo pruebe contra la imagen Unitree. Para una compilación propia registre el commit, los flags, la cadena L4T, el Python y el SHA-256. Verifique que exponga `CUDAExecutionProvider` y que sus bibliotecas compartidas coincidan con el JetPack del inventario. Un wheel para escritorio/cuDNN 9 o CUDA 12 no corresponde a la imagen 5.1.1. La versión 1.18.1 del entorno CPU ya se usa en el proyecto, pero eso solo acredita su wheel aarch64 de CPU. [Paquetes de ONNX Runtime](https://onnxruntime.ai/docs/install/), [compilación por proveedor](https://onnxruntime.ai/docs/build/eps.html), [matriz de compatibilidad CUDA y cuDNN](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html).

Para el robot se usó `onnxruntime_gpu-1.18.0-cp38-cp38-linux_aarch64.whl` (SHA-256 `e60139347af7698706cb5a5dbdaffe53f4b50eb0d523744449f3c17650475ea1`). Ese wheel requiere `GLIBCXX_3.4.29` y JetPack 5.1.1 trae hasta `3.4.28`: se actualizaron `libstdc++6` (`16-20260315-1ubuntu1~20~ppa1`) y `gcc-16-base` desde `ppa:ubuntu-toolchain-r/test` (focal/arm64), con respaldo en `~/Workspace/farmbot/respaldos_gpu/libstdc++_anterior`. En el entorno GPU no debe quedar el paquete CPU `onnxruntime`: su extensión `onnxruntime_pybind11_state.cpython-38-aarch64-linux-gnu.so` tapa la del wheel GPU y deja solo `CPUExecutionProvider`.

El script descarga en la PC las dependencias fijadas por hash y copia todo por SSH. Para CUDA comprueba el SHA-256 antes y después de la transferencia, instala en un entorno candidato que conserva el OpenCV del sistema, e infiere y perfila el modelo en `cuda-mixto` antes de publicar el enlace `.venv-gpu`. Si el candidato falla conserva el entorno previo. `.venv` se prepara aparte con el comando habitual para el modo CPU.

## Seleccionar el modo y obtener evidencia

| Modo | Uso | Criterio de arranque |
| --- | --- | --- |
| `cuda` | Prueba de ejecución 100 % en CUDA; el modelo actual no lo admite porque tiene nodos asignados a CPU (`RoiAlign` y operadores de forma/indexado) | La sesión debe activar CUDA, se deshabilita la asignación de nodos a CPU y el perfil debe mostrar eventos CUDA y cero eventos CPU. |
| `cuda-mixto` (predeterminado de `iniciar_en_robot.sh` y modo validado en el robot) | Operación con CUDA para convoluciones y el resto del trabajo pesado; CPU solo para los nodos sin soporte CUDA del grafo | CUDA debe registrar eventos de ejecución. El perfil muestra también la parte de CPU (619 eventos CUDA y 259 CPU en el modelo `b0317d04`). |
| `cpu` | Referencia y respaldo explícito | Usa el entorno `.venv` y `CPUExecutionProvider`. |

```bash
bash scripts/evaluar_robot.sh "$DOCK" cpu
bash scripts/evaluar_robot.sh "$DOCK" cuda
bash scripts/evaluar_robot.sh "$DOCK" cuda-mixto
bash scripts/iniciar_en_robot.sh "$DOCK" iniciar cuda-mixto
bash scripts/iniciar_en_robot.sh "$DOCK" estado
```

Si la comprobación CUDA falla durante un reinicio, los servicios que estaban en funcionamiento siguen arriba. Revise el inventario y el error. Un grafo dinámico puede asignar operaciones de forma o posprocesamiento a CPU incluso con CUDA disponible. La activación de CUDA se comprueba por ejecución en el perfil, además del nombre del proveedor, y se deshabilita la recuperación automática de la sesión. Use `cuda-mixto` como decisión explícita o califique otro export para cumplir el modo estricto. Captura de cámara, preprocesamiento, seguimiento, codificación JPEG y SQLite todavía pueden usar CPU en cualquiera de los modos. [API de ORT y orden de proveedores](https://onnxruntime.ai/docs/api/python/api_summary), [perfilado de ONNX Runtime](https://onnxruntime.ai/docs/performance/tune-performance/profiling-tools.html).

Para comparar con una foto **local al dock**, use el mismo cuadro para CPU y GPU. Repita con una escena vacía y varias con frutos, oclusión y sol. El script reporta carga, p50, p95, cantidad de detecciones, hash corto del modelo y eventos por proveedor. La medición incluye el preprocesamiento de `Detector.detectar` y separa la sesión instrumentada de la latencia.

```bash
cd ~/Workspace/farmbot/src
../.venv/bin/python -m deteccion.evaluar_dock --backend cpu --imagen /ruta/foto.jpg --repeticiones 30
../.venv-gpu/bin/python -m deteccion.evaluar_dock --backend cuda-mixto --imagen /ruta/foto.jpg --repeticiones 30
tegrastats --interval 1000  # en otra terminal durante la prueba, Ctrl+C para terminar
```

Para validar el uso real, abra el video con seguimiento, compruebe `/estado` y revise `ui/datos/recorrido.log` del dock durante un recorrido estático. Mida también la coexistencia de recorrido y video anotado y anote temperatura y consumo. Las dos rutas crean sesiones distintas, así que un buen p95 aislado no garantiza rendimiento concurrente. Como punto de partida, exija resultados equivalentes a CPU para las escenas acordadas y una latencia p95 que permita seguir frutos durante el tiempo que permanecen visibles. En el robot (entrada sintética 720p, 5 repeticiones) se midió CPU p50 298,66 ms / p95 306,63 ms y `cuda-mixto` p50 78,91 ms / p95 86,96 ms (3,8×); en vivo con `/video?seguimiento=1` el análisis marcó ~10 fps, `GR3D_FREQ` 92–99 % y la cámara se mantuvo en ~14 fps.

Si ORT CUDA resulta incompatible con el grafo, la alternativa a medir es TensorRT en la misma Jetson, primero FP32 y luego FP16, con el mismo contrato de salidas y validación de cajas/clases. El export actual incluye *shapes* dinámicos, ROIAlign y NMS, así que la compilación debe comprobarse en lugar de asumir que todo el grafo está soportado. INT8 requiere datos de calibración representativos y una prueba por clase, en especial para frutos pequeños. [Proveedor TensorRT de ORT](https://onnxruntime.ai/docs/execution-providers/TensorRT-ExecutionProvider.html), [NVIDIA Jetson Linux, tegrastats](https://docs.nvidia.com/jetson/archives/r35.3.1/DeveloperGuide/text/AT/JetsonLinuxDevelopmentTools/TegrastatsUtility.html).

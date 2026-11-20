# Prompt para opencode: entrenar el detector de Sabueso en una PC con GPU

Pega todo lo que sigue a la línea `---` en opencode, en la PC con tarjeta gráfica NVIDIA y Windows. Antes, en la otra PC, hay que clonar o actualizar el repositorio con estos cambios (el prompt asume que `ml/entrenar.py` ya trae `--workers`, `--reanudar` y `SABUESO_CLASES`).

---

Eres el agente que va a entrenar los detectores de frutos de tomate y de maleza del proyecto **Sabueso** en esta PC, que tiene una GPU NVIDIA y Windows. Trabaja en español. Sé honesto: si un paso falla o un número sale raro, dilo tal cual y no lo maquilles.

## Contexto del proyecto

- Sabueso es un sistema de monitoreo de cultivos de tomate con un robot Unitree Go2. El repositorio es público: `https://github.com/Cristhian-S1/farmbot.git` (rama `main`).
- La carpeta `ml/` tiene el pipeline en PyTorch: `preparar_datos.py`, `entrenar.py`, `evaluar.py`, `exportar.py` y `comun.py`. Lee `ml/README.md` completo antes de empezar: ahí están la formulación, la licencia del dataset y los límites conocidos.
- Modelo: Faster R-CNN con MobileNetV3-Large FPN de torchvision, preentrenado en COCO, con dos clases: `tomate_verde` y `tomate_maduro`.
- Dataset: AerialYield-T2M (Zenodo 22071809, CC BY 4.0), 677 imágenes, usando las anotaciones COCO y los splits oficiales (477 train, 105 val y 95 test).
- El entrenamiento ocurre aquí, pero el modelo final lo ejecuta otro equipo (el dock del robot) con **ONNX Runtime**, así que el entregable es `sabueso.onnx`.
- Hasta ahora solo se hizo una prueba de humo en CPU (12 imágenes, 2 épocas). **No existe ningún entrenamiento real ni métricas válidas**: tu trabajo es producirlos.
- **Objetivo final:** dejar en una carpeta de Windows los modelos entrenados, listos para probarlos en el Go2. Son dos: el de **frutos** (Fases 0 a 7, obligatorio) y el de **maleza** (Fase 8, después de tener el primero). Los dos son modelos separados porque ningún dataset anota las dos cosas.

## Reglas

1. **No hagas `git commit`, `git push` ni cambies el remoto.** Deja los cambios sin confirmar para que la persona los revise.
2. No uses Ultralytics/YOLO (licencia AGPL) ni la exportación YOLO del registro de Zenodo (repite imágenes entre train, val y test y filtraría datos). No cambies los splits ni la agrupación de clases de los frutos en `ml/comun.py` (el modelo de maleza se obtiene con `SABUESO_CLASES`, sin tocar esos valores).
3. No instales nada fuera de lo que pide este prompt. Cuando necesites la contraseña de `sudo`, reiniciar Windows o abrir una terminal como administrador, **detente y pídeselo a la persona**.
4. No hagas trampa con las métricas: no evalúes en `train`, no elijas el modelo mirando `test` y no cambies el umbral para que los números se vean mejor.
5. Si algo de este prompt no coincide con lo que ves (versiones, rutas, nombres), avisa y adapta; no inventes.

## Fase 0. Detectar dónde estás

Averigua si estás en Windows (PowerShell) o ya dentro de WSL (`uname -a`, `$env:OS`). Si ya estás dentro de una distro WSL con `nvidia-smi` funcionando, salta a la Fase 2.

## Fase 1. Windows: GPU y WSL2 (solo si hace falta)

1. En PowerShell: `nvidia-smi`. Debe mostrar la GPU y la versión del driver. Si no existe, la persona debe instalar el driver NVIDIA para Windows (el normal, de nvidia.com; WSL usa ese mismo driver). **No instales ningún driver NVIDIA dentro de Linux.** Anota el modelo de GPU, su VRAM y la versión del driver.
2. Revisa `wsl --status` y `wsl -l -v`. Si WSL no está instalado, pide a la persona abrir PowerShell como administrador y ejecutar `wsl --install -d Ubuntu-24.04`, reiniciar y completar el primer arranque de Ubuntu (crear usuario y contraseña). Si falla por virtualización, indica que hay que activarla en la BIOS (Intel VT-x o AMD-V / SVM). Si ya existe, confirma que la columna VERSION es 2 y ejecuta `wsl --update`.
3. Entra a Ubuntu (`wsl -d Ubuntu-24.04`) y ejecuta `nvidia-smi` dentro. Debe ver la misma GPU. Si no la ve, ejecuta `wsl --update`, `wsl --shutdown`, vuelve a abrir y reintenta. No sigas hasta que funcione.

## Fase 2. Dentro de WSL: entorno de Python y PyTorch

Trabaja siempre en el sistema de archivos de Linux (`~/`), **no** en `/mnt/c/...` (es mucho más lento).

```bash
sudo apt update && sudo apt install -y git curl unzip python3-venv python3-pip build-essential libglib2.0-0
df -h ~            # hacen falta unos 12 GB libres
git clone https://github.com/Cristhian-S1/farmbot.git ~/sabueso && cd ~/sabueso
git log --oneline -3
python3 --version  # debe ser 3.10 o más reciente
python3 -m venv .venv && source .venv/bin/activate
pip install -U pip
```

Instala **primero** PyTorch con ruedas CUDA y **después** el resto:

1. Abre `https://pytorch.org/get-started/locally/` y elige Linux, Pip y CUDA para ver el índice vigente. Si no puedes consultarla, usa como punto de partida:
   `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`
   (las ruedas traen su propio runtime de CUDA, basta el driver de Windows; las GPU RTX serie 50 necesitan CUDA 12.8 o superior).
2. `pip install -r ml/requirements.txt` (como `torch` ya está instalado, no lo reinstala).
3. Verifica la GPU de verdad, no solo `is_available()`:

```bash
python - <<'PY'
import torch, torchvision
print(torch.__version__, torchvision.__version__, torch.version.cuda)
print(torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0))
print(torch.cuda.get_arch_list())
x = torch.randn(2048, 2048, device="cuda"); print((x @ x).sum().item())
PY
```

Si aparece un error del tipo "no kernel image" o la capacidad de la GPU no está en `get_arch_list()`, prueba otro índice de CUDA más reciente antes de seguir.

Versiones con las que el pipeline se probó (en CPU): Python 3.12, torch 2.15.0, torchvision 0.29.2, onnx 1.23.2, onnxruntime 1.31.1, numpy 2.5.4, OpenCV 5.0.0. Si las tuyas difieren y algo falla (en especial `torch.onnx.export(..., dynamo=False)` en `exportar.py`), arréglalo con el cambio mínimo y cuéntalo.

Comprueba que el código funciona antes de gastar horas: `python -m pytest tests -q`. Deben pasar **16** pruebas. Guarda en `datos/ml/ENTORNO.txt` (crea la carpeta) la salida de `nvidia-smi`, `pip freeze`, `python --version` y `git rev-parse HEAD`.

## Fase 3. Datos

Sigue los pasos 1 y 2 de "Reproducir" de `ml/README.md`:

```bash
mkdir -p datos/aerialyield && cd datos/aerialyield
B=https://zenodo.org/api/records/22071809/files
for f in dataset_images.zip dataset_detection_coco.zip splits.zip LICENSE; do curl -L -C - -o $f $B/$f/content; done
md5sum dataset_images.zip      # debe ser ae1681d872276fa178c54f4d5740d9d9
python -c "import zipfile; zipfile.ZipFile('dataset_detection_coco.zip').extractall('coco'); zipfile.ZipFile('splits.zip').extractall('splits')"
cd ../..
python ml/preparar_datos.py --origen datos/aerialyield
```

Los 3,2 GB pueden tardar; `curl -C -` reanuda si se corta. Si el md5 no coincide, vuelve a descargar.

Esperado de `preparar_datos.py`: 477 / 105 / 95 imágenes. Anota cuántas cajas salen por split y **cuántas imágenes se omiten** (`omitidas`); si no es cero, repórtalo. El README documenta, tras agrupar las clases, 8.475 cajas verdes y 1.543 maduras en train (algunas pueden desaparecer por el filtro de cajas de menos de 4 px).

## Fase 4. Prueba de humo en GPU

```bash
python ml/entrenar.py --maximo 12 --epocas 2 --batch 2 --workers 2 --salida datos/ml_humo
```

La primera línea debe decir `dispositivo: cuda NVIDIA ...`. Si dice `cpu`, **detente**: la GPU no se está usando. Anota el tiempo de cada época y la memoria de la GPU (`nvidia-smi`).

## Fase 5. Entrenamiento real

Lánzalo en segundo plano para que sobreviva si se cierra la terminal, con registro a archivo:

```bash
mkdir -p datos/ml
setsid nohup python -u ml/entrenar.py --datos datos/aerialyield/prep --salida datos/ml \
  --epocas 40 --batch 8 --workers 4 --lr 0.01 > datos/ml/entrenar.log 2>&1 &
```

- Vigila `datos/ml/entrenar.log` y `nvidia-smi`. Cada época imprime la pérdida y el mAP50 en val. Tras la primera época, calcula el tiempo total estimado y avísaselo a la persona.
- Si hay `CUDA out of memory`, baja a `--batch 4`. Si la pérdida deja de ser finita (el script se detiene con un mensaje), vuelve a empezar con `--lr 0.005`. Si la GPU está ociosa y la CPU saturada, sube `--workers`.
- Si el proceso se corta, repite **el mismo comando con los mismos argumentos (incluida `--epocas`)** y añade `--reanudar`; continúa desde `datos/ml/ultimo.pt`. Cambiar `--epocas` al reanudar rompe la curva del scheduler.
- El script guarda `mejor.pt` según el mAP@.5 en **val** y escribe `metricas_val.json` e `historial.json`. Selecciona siempre por val, nunca por test.
- Señales de alarma que debes reportar: mAP50 en val casi 0 tras 5 épocas, una clase con AP50 igual a 0 (en especial `tomate_maduro`), o val que sube y luego cae mucho (sobreajuste). No cambies hiperparámetros al azar para esconderlo: describe lo que ves.

## Fase 6. Evaluar en test y exportar

Cuando termine:

```bash
python ml/evaluar.py --pesos datos/ml/mejor.pt --split test --salida datos/ml/test.json
python ml/exportar.py --pesos datos/ml/mejor.pt --salida datos/ml/sabueso.onnx \
  --imagen datos/aerialyield/prep/test/20260416_123459_000309.jpg
```

`test.json` trae mAP, mAP@.5, AP@.5 por clase, precisión/recall/F1 por clase, matriz de confusión, latencia y la sección `por_fuente` (mobile y drone por separado; en test hay 60 y 35 imágenes). El export debe imprimir el mismo número de detecciones con puntaje 0,5 o más en torch y en ONNX, y una diferencia máxima de cajas cercana a 0 px; si no coincide, repórtalo como fallo.

## Fase 7. Entregables

1. Copia a una carpeta de Windows, por ejemplo `/mnt/c/Users/<usuario>/Desktop/sabueso_modelo/` (pregunta a la persona si prefiere otra): en una subcarpeta `frutos/`: `mejor.pt`, `sabueso.onnx`, `sabueso.onnx.json`, `metricas_val.json`, `test.json`, `historial.json` y `entrenar.log`; y `ENTORNO.txt` en la carpeta principal. Genera `md5sum` de cada archivo. Si luego haces la Fase 8, deja el modelo de maleza en una subcarpeta `maleza/` con los mismos archivos (el `.onnx` se llama `sabueso_maleza.onnx`).
2. Actualiza `ml/README.md`: cambia en "Estado" la fila de entrenamiento real y añade una sección con los resultados reales (val y test, por clase y por fuente, con las condiciones: épocas, batch, GPU, tiempo de entrenamiento). Conserva la advertencia de que la prueba de humo no es una métrica. **No hagas commit**; muestra `git status` y `git diff --stat`.
3. Los archivos `*.pt`, `*.onnx` y la carpeta `datos/` están ignorados por Git a propósito: no los versiones.

## Fase 8. Segundo modelo: maleza (GROUNDBASED_WEED)

Hazla **solo después** de dejar completa la Fase 7 del modelo de frutos, para que ese modelo ya esté a salvo. Si algo de esta fase falla o no cabe, repórtalo y termina: el modelo de frutos vale por sí solo.

**Por qué es un modelo aparte:** cada dataset anota solo lo suyo. AerialYield no tiene malezas y GROUNDBASED_WEED no tiene frutos; mezclarlos le enseñaría al modelo que una maleza (o un fruto) sin caja es fondo. Por eso se entrena otro modelo con una sola clase, `maleza`. El código ya lo permite con la variable `SABUESO_CLASES` (en `ml/comun.py`); **debes exportarla con el mismo valor en `entrenar`, `evaluar` y `exportar`**, o el modelo no cargará.

**Fuente (licencia ODbL 1.0, ya verificada):** página `https://digital.csic.es/handle/10261/396144` (Digital.CSIC). 1.216 imágenes de campo abierto de tomate en España, vista cenital a 1-1,5 m, 20.991 instancias en 7 clases (tomate, 5 especies de maleza y "no reconocida"), con anotaciones en VOC, COCO y YOLO, en dos zips de unos 8,1 GB en total. Su artículo (CC BY) está en `https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12670878/`. **No sé los nombres exactos de los archivos ni su estructura**: descúbrelos tú desde la página (enlaces de descarga, `curl -sL`) y revisa el contenido antes de escribir código. Si la descarga exige un navegador, pídele ayuda a la persona. Necesitas unos 25 GB libres (`df -h ~`). Verifica el tamaño o el checksum si la página lo da.

**Qué construir:** un script nuevo `ml/preparar_maleza.py` que lea el origen (usa las anotaciones COCO o VOC, la que resulte más limpia) y produzca **el mismo formato** que `ml/preparar_datos.py`: carpetas `prep/train`, `prep/val`, `prep/test` y un `<split>.json` con, por imagen, `archivo`, `ancho`, `alto`, `fuente` (`"groundbased"`), `cajas` en `[x1, y1, x2, y2]` y `etiquetas`. Reescala con lado largo 960 conservando la proporción y descarta cajas de menos de 4 px, igual que ese script. Reglas:

1. Las 5 especies de maleza se agrupan en la clase 1 (`maleza`). Las plantas de **tomate no llevan caja**: son fondo, y esas imágenes se conservan como ejemplos negativos si no tienen malezas. Revisa que `torch` entrene bien con imágenes sin cajas; si falla, repórtalo y arréglalo con el cambio mínimo.
2. La clase "no reconocida" no se puede mapear con seguridad: **descarta las imágenes que la contengan** y reporta cuántas fueron. Si son más del 20 % de las imágenes, detente y repórtalo antes de seguir.
3. **Splits:** si el dataset trae partición oficial, úsala. Si no, haz 70 / 15 / 15 por **bloques**, con semilla 42, nunca al azar por foto: fotos vecinas del mismo lugar o sesión se parecen y filtrarían datos entre train y test. Deduce los bloques de los nombres, carpetas, fechas o metadatos; si no hay forma de agrupar, usa bloques contiguos por orden de nombre y dilo claramente. Imprime imágenes y cajas por split y por especie.
4. Añade una prueba mínima en `tests/test_ml.py` que no necesite datos (por ejemplo, el mapeo de clases y el filtro de cajas con datos sintéticos) y confirma que toda la suite pasa.

**Entrenar, evaluar y exportar** (lo mismo que los frutos, otras carpetas y la variable de clases). Haz primero una prueba de humo (`--maximo 12 --epocas 2`):

```bash
export SABUESO_CLASES=maleza
python ml/entrenar.py --datos datos/groundbased/prep --salida datos/ml_maleza --maximo 12 --epocas 2 --batch 2 --workers 2
mkdir -p datos/ml_maleza && setsid nohup python -u ml/entrenar.py --datos datos/groundbased/prep --salida datos/ml_maleza \
  --epocas 40 --batch 8 --workers 4 --lr 0.01 > datos/ml_maleza/entrenar.log 2>&1 &
# al terminar:
python ml/evaluar.py --datos datos/groundbased/prep --pesos datos/ml_maleza/mejor.pt --split test --salida datos/ml_maleza/test.json
python ml/exportar.py --pesos datos/ml_maleza/mejor.pt --salida datos/ml_maleza/sabueso_maleza.onnx --imagen <una imagen de datos/groundbased/prep/test>
```

Aplican las mismas reglas de la Fase 5 (OOM, `--lr`, `--reanudar`, selección por val, nunca por test). Ten en cuenta que las imágenes son de campo abierto y no de un invernadero, así que el modelo es **un punto de partida**: puede fallar sobre el suelo y la luz de la zona real y más aún con la cámara del Go2. Dilo así en el informe. Anota las especies con pocas muestras y el AP@.5 de `maleza`.

Si hay tiempo, deja constancia en `ml/README.md` de este segundo modelo (fuente, licencia ODbL con su atribución, resultados, límites y la variable `SABUESO_CLASES`). Sin commit.

## Informe final (en español, breve)

1. Qué hardware y versiones usaste, y si todo funcionó a la primera o qué tuviste que corregir.
2. Tabla con mAP, mAP@.5, AP@.5 por clase, precisión/recall/F1 y matriz de confusión en val y test, más lo mismo por fuente.
3. Tiempo de entrenamiento, época elegida como mejor y curva (¿converge?, ¿hay sobreajuste?).
4. Resultado de la comparación torch contra ONNX y la latencia de ONNX en esta máquina (**no es la latencia del dock del robot**; eso sigue sin medirse).
5. Advertencias honestas: las métricas son optimistas respecto a un invernadero nuevo (splits por bloques, un solo invernadero, teléfono y dron en lugar de la cámara del Go2); en test hay solo 204 cajas maduras, así que el AP de esa clase es ruidoso.
6. Dónde quedaron los archivos y qué debe hacer la persona después: copiar `sabueso.onnx` y `sabueso.onnx.json` al dock en `~/Workspace/farmbot/datos/modelo/` y medir la latencia allí. El detector del dock carga **un solo** modelo a la vez: para probar el de maleza hay que apuntar `SABUESO_MODELO` a `sabueso_maleza.onnx` (con su `.json` al lado) en otra corrida; usar los dos a la vez requiere cambiar `src/deteccion/detector.py` y no forma parte de este trabajo.
7. Si hiciste la Fase 8: resultados del modelo de maleza (AP@.5, especies débiles) y su advertencia de dominio (campo abierto, no invernadero ni Go2). Si no la hiciste, di por qué.

# Prompt para opencode: entrenar el detector P3 de Sabueso en una PC con GPU

Pega todo lo que sigue a la línea `---` en opencode, en la PC con GPU NVIDIA (Windows o WSL). El repositorio ya debe estar actualizado a `main`; este prompt asume que existen `SABUESO_P3`, `--ema` y las métricas `AP_por_tamano`/`por_sesion`.

---

Eres el agente que va a entrenar el detector de frutos de tomate del proyecto **Sabueso** en esta PC con GPU NVIDIA. Trabaja en español. Sé honesto: si un paso falla o un número sale raro, dilo tal cual y no lo maquilles.

## Contexto

- Repositorio: `https://github.com/Cristhian-S1/farmbot.git`, rama `main`. El pipeline está en `ml/` (PyTorch) y el modelo se ejecuta en el dock del robot Unitree Go2 con **ONNX Runtime**.
- Ya existe un modelo base de 2 clases (`tomate_verde`, `tomate_maduro`) entrenado a 1280 px: **mAP@.5 0,724 en val y 0,731 en test**; móvil 0,815 y dron 0,639 en test. El 50,6 % de las cajas de test son “small” (<32² px).
- El FPN por defecto de torchvision entrega mapas de stride 32/64 y no ve bien esos frutos. La variante nueva, `SABUESO_P3=1`, añade P3/P4/P5/P6 (strides 8/16/32/64) y anclas de 16–128 px. En CPU local costó +38 % de latencia; hay que medirla en el Orin.
- Dataset: AerialYield-T2M (Zenodo 22071809, CC BY 4.0), 677 imágenes, splits 477/105/95. **El registro pasó a acceso restringido el 2026-11-20**: no supongas que la descarga pública funciona. La copia de la PC principal tiene 3,66 GB en `datos/aerialyield`.
- El objetivo de esta corrida es **entrenar el modelo P3 con EMA, evaluarlo por tamaño/fuente/sesión y compararlo contra el baseline documentado**. No entrenes maleza: su dataset está bloqueado.

## Reglas

1. **No hagas `git commit`, `git push` ni cambies el remoto.** Deja los cambios sin confirmar y muestra `git status` al final.
2. No uses Ultralytics/YOLO (AGPL), ni la exportación YOLO de Zenodo (repite imágenes entre splits), ni cambies los splits o la agrupación de clases de `ml/comun.py`.
3. No evalúes en `train`, no elijas el modelo mirando `test` y no ajustes el umbral para maquillar métricas. El modelo se elige por `val`.
4. No instales nada fuera de lo indicado. Si necesitas `sudo`, reiniciar Windows o instalar un driver, **detente y pídelo a la persona**.
5. Si algo no coincide con lo que ves (rutas, versiones, nombres), avisa y adapta; no inventes.

## Fase 0. Entorno

Comprueba si estás en Windows o en WSL (`uname -a`, `$env:OS`). En WSL, trabaja en `~/`, no en `/mnt/c/...`.

```bash
nvidia-smi
git clone https://github.com/Cristhian-S1/farmbot.git ~/sabueso  # si no existe
cd ~/sabueso && git pull origin main
git log --oneline -3
python3 --version   # 3.10 o más
python3 -m venv .venv && source .venv/bin/activate
pip install -U pip
```

Instala PyTorch con CUDA **antes** del resto. Consulta el índice vigente en `https://pytorch.org/get-started/locally/`; si no puedes, usa `cu128` para RTX 50:

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r ml/requirements.txt
python - <<'PY'
import torch, torchvision
print(torch.__version__, torchvision.__version__, torch.version.cuda)
print(torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0))
print(torch.cuda.get_arch_list())
x = torch.randn(2048, 2048, device="cuda"); print((x @ x).sum().item())
PY
```

Si `torch.cuda.is_available()` es falso o hay “no kernel image”, no sigas: prueba otro índice CUDA y repórtalo.

Verifica el código antes de gastar horas:

```bash
python -m pytest tests -q    # deben pasar 34 pruebas
```

Guarda en `datos/ml_p3/ENTORNO.txt` (crea la carpeta) la salida de `nvidia-smi`, `pip freeze`, `python --version` y `git rev-parse HEAD`.

## Fase 1. Datos

La descarga pública está restringida. Elige una opción y dime cuál usaste:

**A. Copiar desde la PC que ya los tiene (recomendada).** Copia la carpeta `datos/aerialyield` completa (3,66 GB) por USB, red local o `scp`. Debe contener `coco/`, `splits/`, `prep/` y los ZIP; si no está `prep1280/`, genéralo:

```bash
python ml/preparar_datos.py --origen datos/aerialyield --lado 1280 --salida datos/aerialyield/prep1280
```

**B. Solicitar acceso** en <https://zenodo.org/records/22071809>, descargar los ZIP y ejecutar el mismo comando.

Esperado: **477 / 105 / 95** imágenes y **10.042 / 1.936 / 2.202** cajas. Si `preparar_datos.py` omite imágenes o los números no coinciden, repórtalo antes de entrenar.

Comprueba si ya existe el baseline de la corrida anterior:

```bash
ls -lh datos/ml/mejor.pt datos/ml/test.json 2>/dev/null || true
```

Si existe `datos/ml/mejor.pt`, evalúalo con el modelo de dos niveles para tener una comparación pareja en esta máquina:

```bash
SABUESO_MIN=853 SABUESO_MAX=1280 python ml/evaluar.py \
  --datos datos/aerialyield/prep1280 --pesos datos/ml/mejor.pt \
  --split test --salida datos/ml/test_base.json
```

Si no existe, usa como referencia los números del README (0,731 test; 0,639 dron) y dilo.

## Fase 2. Prueba de humo P3

```bash
SABUESO_P3=1 SABUESO_MIN=853 SABUESO_MAX=1280 \
python ml/entrenar.py --datos datos/aerialyield/prep1280 \
  --salida datos/ml_p3_humo --maximo 12 --epocas 2 --batch 2 --workers 2 --ema 0.999
```

La primera línea debe decir `dispositivo: cuda NVIDIA ...`. Si dice `cpu`, **detente**. Anota tiempo por época y memoria (`nvidia-smi`). Si hay OOM, baja `--batch 1` y repórtalo.

## Fase 3. Entrenamiento real

```bash
mkdir -p datos/ml_p3
SABUESO_P3=1 SABUESO_MIN=853 SABUESO_MAX=1280 \
setsid nohup python -u ml/entrenar.py --datos datos/aerialyield/prep1280 \
  --salida datos/ml_p3 --epocas 80 --batch 4 --workers 4 --lr 0.01 --ema 0.999 \
  > datos/ml_p3/entrenar.log 2>&1 &
```

- **P3 usa más memoria que el modelo anterior**: empieza con `--batch 4`. Si la GPU va sobrada (revisa `nvidia-smi`), puedes probar `--batch 6` en una corrida nueva; no cambies el batch a mitad.
- Vigila el log: cada época imprime pérdida, `mAP50_val` y `mAP50_val_ema`. Estima el tiempo total tras la primera época y avísale a la persona.
- Si hay OOM: baja a `--batch 2` o `--batch 1`. Si la pérdida deja de ser finita, reinicia con `--lr 0.005`.
- Si se corta, repite **el mismo comando con los mismos argumentos** y añade `--reanudar`; continúa desde `datos/ml_p3/ultimo.pt`. No cambies `--epocas` al reanudar.
- El script guarda `mejor.pt` con la mejor variante (cruda o EMA) según **val**, y escribe `metricas_val.json` e `historial.json`.

## Fase 4. Evaluar P3 en test

```bash
SABUESO_P3=1 SABUESO_MIN=853 SABUESO_MAX=1280 python ml/evaluar.py \
  --datos datos/aerialyield/prep1280 --pesos datos/ml_p3/mejor.pt \
  --split test --salida datos/ml_p3/test.json
```

Compara explícitamente, contra el baseline:

- `mAP50` y `mAP` globales;
- `AP_por_tamano.small.AP50` (la métrica que debe subir);
- `por_fuente.drone.mAP50` y `por_fuente.mobile.mAP50`;
- `por_sesion` (detecta si el test es optimista);
- latencia (`latencia_ms`) y, después, la del ONNX.

No afirmes que P3 es mejor si solo sube el agregado: el criterio es **AP small y dron sin caer más de 2–3 puntos en el global**.

## Fase 5. Exportar a ONNX

```bash
SABUESO_P3=1 SABUESO_MIN=853 SABUESO_MAX=1280 python ml/exportar.py \
  --pesos datos/ml_p3/mejor.pt --salida datos/ml_p3/sabueso_p3.onnx \
  --imagen datos/aerialyield/prep1280/test/20260416_123459_000309.jpg
```

Debe imprimir el mismo número de detecciones (≥0,5) en PyTorch y ONNX y una diferencia máxima de cajas cercana a 0 px. El `.json` junto al ONNX debe incluir `"p3": true`; el detector del dock solo lee `clases`, así que no necesitas cambiar `src/`.

## Fase 6. Entregables

Copia a una carpeta de Windows, por ejemplo `/mnt/c/Users/<usuario>/Desktop/sabueso_p3/`:

- `mejor.pt`, `sabueso_p3.onnx`, `sabueso_p3.onnx.json`
- `metricas_val.json`, `test.json`, `historial.json`, `entrenar.log`, `ENTORNO.txt`
- `md5sum` de cada archivo y una nota con la comparación baseline vs P3.

No versiones `*.pt`, `*.onnx` ni `datos/` (están ignorados por Git).

## Informe final (breve, en español)

1. GPU, versiones, batch y tiempo real; qué falló y cómo lo resolviste.
2. Tabla baseline vs P3: mAP, mAP@.5, AP small/medium/large, AP por clase, móvil vs dron, val y test.
3. Época elegida, curva de val (¿converge?, ¿sobreajuste?) y si EMA ganó a los pesos crudos.
4. Comparación PyTorch vs ONNX y latencia ONNX en esta PC (**no es la del dock**).
5. Veredicto honesto: ¿P3 justifica el +38 % de latencia? Si no, dilo.
6. Rutas de los archivos y qué debe hacer la persona para probarlos en el Go2 (`SABUESO_MODELO` apuntando al `.onnx` nuevo y medir latencia en el Orin).

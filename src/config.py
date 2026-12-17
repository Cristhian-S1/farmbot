"""Configuración del software que corre en el dock del Go2. Sin secretos."""
import os

# Cámara frontal: H264 por RTP multicast en la red interna del robot.
CAMARA_INTERFAZ = "eth0"
CAMARA_GRUPO = "230.1.1.1"
CAMARA_PUERTO = 1720

# Web del cliente (ui/) que recibe los registros. Cambiar cuando se defina dónde corre.
UI_URL = os.environ.get("SABUESO_UI_URL", "http://127.0.0.1:5000")

# Datos locales del robot, fuera de src/ porque scripts/subir_al_robot.sh reemplaza src/.
DATOS_DIR = os.path.expanduser(os.environ.get("SABUESO_DATOS", "~/Workspace/farmbot/datos"))
PENDIENTES_DIR = os.path.join(DATOS_DIR, "pendientes")

CALIDAD_JPEG = 80

# Cada cuántos segundos se envía una captura aunque no haya detecciones (zona observada).
CAPTURA_ZONA_S = 10

# Modelo de detección ONNX (ml/exportar.py) y puntaje mínimo para registrar un hallazgo.
MODELO_RUTA = os.path.expanduser(os.environ.get("SABUESO_MODELO", os.path.join(DATOS_DIR, "modelo", "sabueso.onnx")))
UMBRAL_DETECCION = float(os.environ.get("SABUESO_UMBRAL", "0.5"))
BACKEND_DETECCION = os.environ.get("SABUESO_BACKEND", "cpu")

# Seguimiento de frutos entre cuadros (src/seguimiento): detecciones para confirmar un
# fruto y análisis seguidos sin verlo antes de olvidarlo. Con ~2 análisis por segundo en el
# dock, 5 análisis son unos 2,5 s. En la evaluación previa (conclusiones.txt), 3 golpes
# redujo la fragmentación de IDs frente a 2.
SEGUIMIENTO_MIN_GOLPES = int(os.environ.get("SABUESO_SEGUIMIENTO_MIN_GOLPES", "3"))
SEGUIMIENTO_MAX_PERDIDOS = int(os.environ.get("SABUESO_SEGUIMIENTO_MAX_PERDIDOS", "5"))
# Segunda etapa tipo ByteTrack: el detector entrega también detecciones dudosas (>= 0.3),
# pero solo actualizan pistas existentes; crear una pista nueva exige umbral alto (0.5).
UMBRAL_SEGUIMIENTO = float(os.environ.get("SABUESO_UMBRAL_TRACKER", "0.3"))
SEGUIMIENTO_UMBRAL_ALTA = float(os.environ.get("SABUESO_UMBRAL_TRACKER_ALTO", str(UMBRAL_DETECCION)))
# Compensar el movimiento global de la cámara entre análisis (correlación de fase).
# Desactivado por defecto: en la evaluación previa sobre imágenes de teléfono empeoró los IDs.
# Activar con SABUESO_SEGUIMIENTO_CMC=1 cuando se valide con video del Go2.
SEGUIMIENTO_CMC = os.environ.get("SABUESO_SEGUIMIENTO_CMC", "0") != "0"

# Espera máxima del primer cuadro al iniciar un recorrido (evita quedar "en curso" sin cámara).
ESPERA_CAMARA_S = float(os.environ.get("SABUESO_ESPERA_CAMARA_S", "12"))

# Transmisión en vivo de la cámara (python3 -m transmision).
TRANSMISION_PUERTO = 8080

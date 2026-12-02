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
# fruto y análisis seguidos sin verlo antes de olvidarlo. Con el modelo P3 en la CPU del dock
# hay de 1 a 2 análisis por segundo, así que 5 análisis son de 2,5 a 5 s.
SEGUIMIENTO_MIN_GOLPES = int(os.environ.get("SABUESO_SEGUIMIENTO_MIN_GOLPES", "2"))
SEGUIMIENTO_MAX_PERDIDOS = int(os.environ.get("SABUESO_SEGUIMIENTO_MAX_PERDIDOS", "5"))
# Las detecciones entre este puntaje y UMBRAL_DETECCION no crean frutos nuevos, pero mantienen
# el número de uno que ya se sigue (asociación en dos etapas). Sin ellas, un tomate que baja
# un momento de UMBRAL_DETECCION (hoja, desenfoque) pierde su número y se cuenta otra vez.
UMBRAL_SEGUIMIENTO = min(float(os.environ.get("SABUESO_SEGUIMIENTO_UMBRAL", "0.3")), UMBRAL_DETECCION)
# Compensar el movimiento global de la cámara entre análisis (correlación de fase).
SEGUIMIENTO_CMC = os.environ.get("SABUESO_SEGUIMIENTO_CMC", "1") != "0"

# Transmisión en vivo de la cámara (python3 -m transmision).
TRANSMISION_PUERTO = 8080

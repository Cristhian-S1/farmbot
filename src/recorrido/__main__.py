"""Inicia un recorrido: lee la cámara, detecta y envía cada captura a la web.

Uso en el dock, desde src/:
    python3 -m recorrido [--id ID] [--hilera H] [--zona Z]
Modo demo/offline (sin robot):
    python3 -m recorrido --imagen foto.jpg --hilera 1 --zona 1 --duracion 30
    python3 -m recorrido --video clip.mp4 --duracion 30

Ctrl+C termina el recorrido. La web lo inicia y lo detiene con el mismo comando.

Cada captura es una foto con todas sus detecciones. Las detecciones pasan por
el rastreador (src/seguimiento): cada fruto recibe un número que se mantiene
mientras sigue a la vista, y solo se envía una captura cuando aparece un fruto
(u otro hallazgo) nuevo. Así un mismo tomate no se registra en cada cuadro y la
web puede contar frutos distintos. Además, cada CAPTURA_ZONA_S segundos se envía
una captura aunque no haya nada nuevo: así el mapa distingue una zona observada
sin alertas de una zona sin datos.

La zona activa se puede cambiar en caliente desde la web: la API escribe
`recorrido_zona.json` y este proceso lo relee si recibe SABUESO_ZONA_ACTIVA.

Pendiente:
- Movimiento del robot por las hileras, solo a través del módulo de seguridad.
- Hilera y zona reales según la posición; mientras tanto se usan las indicadas
  al iniciar o la captura queda "sin zona" (no se inventa una zona).
- El seguimiento es por recorrido: si el robot vuelve a pasar por la misma
  planta, sus frutos reciben números nuevos.
"""
import argparse
import base64
import json
import os
import sys
import time
import uuid
from datetime import datetime

import cv2

import config
from camara import CamaraArchivo, CamaraFrontal
from deteccion import Detector
from registro import ClienteRegistro
from seguimiento import Rastreador, estimar_desplazamiento


def crear_captura(recorrido_id, detector, detecciones, cuadro, hilera, zona):
    ok, jpg = cv2.imencode(".jpg", cuadro, [cv2.IMWRITE_JPEG_QUALITY, config.CALIDAD_JPEG])
    return {
        "id": uuid.uuid4().hex,
        "recorrido": recorrido_id,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "hilera": hilera,
        "zona": zona,
        "modelo": {"nombre": detector.nombre, "version": detector.version},
        "detecciones": [
            {"clase": d.clase, "confianza": round(float(d.confianza), 3), "caja": [int(v) for v in d.caja],
             "seguimiento": getattr(d, "id", None)}
            for d in detecciones
        ],
        "foto_jpeg": base64.b64encode(jpg.tobytes()).decode() if ok else None,
    }


def leer_zona_activa(ruta):
    """Lee {"hilera", "zona"} del archivo de zona activa; None si no existe o está incompleto."""
    if not ruta:
        return None
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(datos, dict) or datos.get("hilera") in (None, "") or datos.get("zona") in (None, ""):
        return None
    return str(datos["hilera"]), str(datos["zona"])


def crear_rastreador():
    """Rastreador con la segunda etapa activa (umbral alto para crear, bajo para mantener)."""
    return Rastreador(config.SEGUIMIENTO_MIN_GOLPES, config.SEGUIMIENTO_MAX_PERDIDOS,
                      umbral_alta=config.SEGUIMIENTO_UMBRAL_ALTA,
                      umbral_baja=config.UMBRAL_SEGUIMIENTO)


def debe_enviar_captura(nuevos, ahora, ultima, intervalo):
    """Envía si apareció un hallazgo nuevo o si ya pasó el intervalo de captura de zona."""
    return bool(nuevos) or (ahora - ultima >= intervalo)


def abrir_camara(args):
    if args.imagen or args.video:
        return CamaraArchivo(imagen=args.imagen, video=args.video).iniciar()
    return CamaraFrontal(config.CAMARA_INTERFAZ, config.CAMARA_GRUPO, config.CAMARA_PUERTO).iniciar()


def esperar_primer_cuadro(camara, timeout):
    """Espera hasta `timeout` segundos a que la cámara entregue el primer cuadro."""
    limite = time.monotonic() + max(float(timeout), 0.0)
    while time.monotonic() < limite:
        cuadro, marca = camara.ultimo_cuadro()
        if cuadro is not None:
            return cuadro, marca
        time.sleep(0.05)
    return camara.ultimo_cuadro()


def main():
    parser = argparse.ArgumentParser(description="Recorrido de monitoreo con la cámara frontal")
    parser.add_argument("--id", default=None, help="id del recorrido; por defecto, la fecha y hora")
    parser.add_argument("--hilera", default=None)
    parser.add_argument("--zona", default=None)
    parser.add_argument("--imagen", default=None, help="modo demo: usar una imagen fija como cámara")
    parser.add_argument("--video", default=None, help="modo demo: usar un video en bucle como cámara")
    parser.add_argument("--duracion", type=float, default=0.0,
                        help="segundos tras los cuales termina solo (0 = sin límite)")
    args = parser.parse_args()

    recorrido_id = args.id or datetime.now().strftime("%Y%m%d-%H%M%S")
    ruta_zona = os.environ.get("SABUESO_ZONA_ACTIVA")
    zona_activa = leer_zona_activa(ruta_zona)
    if zona_activa:
        args.hilera, args.zona = zona_activa
    detector = Detector()
    camara = abrir_camara(args)
    rastreador = crear_rastreador()
    cliente = ClienteRegistro(config.UI_URL, config.PENDIENTES_DIR)
    print("recorrido %s iniciado, registrando en %s" % (recorrido_id, config.UI_URL), flush=True)
    print("detector %s (%s): %s" % (detector.nombre, detector.backend, detector.proveedores), flush=True)
    if args.imagen or args.video:
        print("cámara simulada: %s" % (args.imagen or args.video), flush=True)

    estado = "incompleto"
    inicio = time.monotonic()
    ultima_marca = 0.0
    ultima_captura = None
    ultima_lectura_zona = time.monotonic()
    anterior = None
    try:
        primer_cuadro, _ = esperar_primer_cuadro(camara, config.ESPERA_CAMARA_S)
        if primer_cuadro is None:
            print("recorrido: la cámara no entregó video en %.0f s; se cierra incompleto" % config.ESPERA_CAMARA_S,
                  file=sys.stderr, flush=True)
            return
        while True:
            if args.duracion > 0 and time.monotonic() - inicio >= args.duracion:
                estado = "completado"
                print("recorrido: duración de demo cumplida (%.0f s)" % args.duracion, flush=True)
                break
            if ruta_zona and time.monotonic() - ultima_lectura_zona >= 0.5:
                ultima_lectura_zona = time.monotonic()
                nueva_zona = leer_zona_activa(ruta_zona)
                if nueva_zona and nueva_zona != (str(args.hilera), str(args.zona)):
                    args.hilera, args.zona = nueva_zona
                    print("recorrido: zona activa cambiada a hilera %s, zona %s" % nueva_zona, flush=True)
            cuadro, marca = camara.ultimo_cuadro()
            if cuadro is None or marca == ultima_marca:
                time.sleep(0.01)
                continue
            ultima_marca = marca
            desplazamiento = (0.0, 0.0)
            if config.SEGUIMIENTO_CMC and anterior is not None:
                desplazamiento, _ = estimar_desplazamiento(anterior, cuadro)
            anterior = cuadro.copy()
            detecciones = detector.detectar(cuadro, umbral=min(config.UMBRAL_DETECCION, config.UMBRAL_SEGUIMIENTO))
            seguidos = rastreador.actualizar(detecciones, desplazamiento)
            nuevos = [s for s in seguidos if s.nuevo]
            ahora = time.monotonic()
            # El primer análisis arranca el reloj de la captura periódica (evita una captura vacía inicial).
            if ultima_captura is None:
                ultima_captura = ahora
            if not debe_enviar_captura(nuevos, ahora, ultima_captura, config.CAPTURA_ZONA_S):
                continue
            ultima_captura = ahora
            # La foto va sin cajas: la web las dibuja a partir de las detecciones.
            captura = crear_captura(recorrido_id, detector, seguidos, cuadro, args.hilera, args.zona)
            enviado = cliente.registrar(captura)
            hallazgos = ", ".join("#%d %s %.0f%%" % (s.id, s.clase, s.confianza * 100) for s in nuevos) or "sin nuevos"
            print("captura: %s · %d en total · %s" % (hallazgos, rastreador.total, "enviada" if enviado else "en cola"),
                  flush=True)
    except KeyboardInterrupt:
        estado = "completado"
    finally:
        camara.detener()
        cliente.finalizar(recorrido_id, estado)
        print("recorrido %s terminado (%s)" % (recorrido_id, estado), flush=True)


if __name__ == "__main__":
    main()

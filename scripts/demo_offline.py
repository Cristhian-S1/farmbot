"""Levanta la demo completa de Sabueso sin robot: datos de ejemplo + web + cámara simulada.

Uso (desde cualquier carpeta, con el Python que tenga Flask/OpenCV/onnxruntime):
    python scripts/demo_offline.py [--puerto 5000] [--camara-puerto 8080] [--sin-video] [--abrir]

- Carga un escenario reproducible en `datos/demo_web` (no toca `ui/datos` real).
- Inicia la API/web en http://127.0.0.1:<puerto> con `SABUESO_DEMO_IMAGEN`, de modo que
  "Iniciar recorrido" graba 30 s desde una imagen fija con el detector real.
- Inicia `python -m transmision --imagen ...` para que la sección Recorrido muestre video.
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.request
import webbrowser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

from cargar_demo import cargar_demo, imagen_demo  # noqa: E402


def _esperar(url, segundos=20):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return True
        except OSError:
            time.sleep(0.3)
    return False


def _terminar(proceso):
    if proceso is None or proceso.poll() is not None:
        return
    if os.name == "nt":
        # En Windows el python del venv es un lanzador: hay que cerrar también su hijo.
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proceso.kill()
        return
    proceso.terminate()
    try:
        proceso.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--puerto", type=int, default=5000)
    parser.add_argument("--camara-puerto", type=int, default=8080,
                        help="puerto de la cámara simulada (la web compilada busca 8080 salvo VITE_CAMARA_URL)")
    parser.add_argument("--sin-video", action="store_true", help="no inicia la transmisión simulada")
    parser.add_argument("--sin-modelo", action="store_true", help="usa cajas sintéticas al cargar el demo")
    parser.add_argument("--abrir", action="store_true", help="abre la web en el navegador")
    args = parser.parse_args()

    imagen = imagen_demo()
    if not imagen:
        raise SystemExit("no hay imagen de demo: revisa datos/aerialyield/prep/test o el asset del póster")
    datos_demo = os.path.join(RAIZ, "datos", "demo_web")
    if args.camara_puerto != 8080 and not args.sin_video:
        print("aviso: la web compilada busca la cámara en el puerto 8080; para otro puerto recompila con VITE_CAMARA_URL",
              file=sys.stderr, flush=True)
    print("demo: cargando escenario en %s" % datos_demo, flush=True)
    resumen = cargar_demo(datos_demo, escenario_completo=True, usar_modelo=not args.sin_modelo, limpiar=True)
    print("demo: %d capturas, %d detecciones (modelo: %s)" %
          (sum(r["capturas"] for r in resumen["recorridos"]), resumen["detecciones"], resumen["modelo"]), flush=True)

    base = "http://127.0.0.1:%d" % args.puerto
    camara = "http://127.0.0.1:%d" % args.camara_puerto
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    env.update({
        "SABUESO_UI_DATOS": datos_demo,
        "SABUESO_UI_HOST": "127.0.0.1",
        "SABUESO_UI_PUERTO": str(args.puerto),
        "SABUESO_PYTHON_ROBOT": sys.executable,
        "SABUESO_DATOS": os.path.join(RAIZ, "datos", "demo_robot"),
        "SABUESO_BACKEND": "cpu",
        "SABUESO_UI_URL": base,
        "SABUESO_DEMO_IMAGEN": imagen,
        "SABUESO_DEMO_DURACION": "30",
    })
    modelo = os.path.join(RAIZ, "ml", "modelos", "sabueso.onnx")
    if os.path.isfile(modelo):
        env["SABUESO_MODELO"] = modelo

    api = video = None
    try:
        api = subprocess.Popen([sys.executable, os.path.join(RAIZ, "ui", "api", "app.py")],
                               cwd=os.path.join(RAIZ, "ui", "api"), env=env)
        if not _esperar(base + "/api/estructura"):
            print("error: la API no respondió en %s" % base, file=sys.stderr)
            return 1
        if not args.sin_video:
            video = subprocess.Popen([sys.executable, "-m", "transmision", "--imagen", imagen,
                                      "--puerto", str(args.camara_puerto)],
                                     cwd=os.path.join(RAIZ, "src"), env=env)
            if not _esperar(camara + "/estado", 15):
                print("aviso: la transmisión simulada no respondió; la web abrirá igual sin video", file=sys.stderr)

        print("", flush=True)
        print("Sabueso demo offline listo:", flush=True)
        print("  Web:    %s" % base, flush=True)
        if not args.sin_video:
            print("  Video:  %s/video?seguimiento=1" % camara, flush=True)
        print("  Datos:  %s (no se toca ui/datos)" % datos_demo, flush=True)
        print("  'Iniciar recorrido' graba 30 s desde la imagen simulada (%s)." % os.path.basename(imagen), flush=True)
        print("Ctrl+C para detener la demo.", flush=True)
        if args.abrir:
            webbrowser.open(base)
        while api.poll() is None:
            time.sleep(0.5)
        print("la API terminó; cerrando la demo", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ndemo: deteniendo...", flush=True)
        return 0
    finally:
        _terminar(video)
        _terminar(api)


if __name__ == "__main__":
    sys.exit(main())

"""API de la web del cliente: recibe las capturas del robot y las entrega a la web React.

Uso, desde ui/api:
    python3 app.py
API en http://<equipo>:5000/api. Si existe ui/web/dist (npm run build), también
sirve la web React en http://<equipo>:5000.
"""
import io
import json
import os
import tempfile
import time
from datetime import datetime

from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory

from almacenamiento import ESTADOS_RECORRIDO, Almacenamiento
from control import ControlRecorrido, RecorridoEnCurso, RecorridoNoEnCurso, python_robot

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS_DIR = os.environ.get("SABUESO_UI_DATOS", os.path.join(AQUI, "..", "datos"))
WEB_DIR = os.path.join(AQUI, "..", "web", "dist")
SRC_DIR = os.environ.get("SABUESO_SRC", os.path.join(AQUI, "..", "..", "src"))
ESTRUCTURA = os.environ.get("SABUESO_ESTRUCTURA", os.path.join(AQUI, "estructura.json"))
HOST = os.environ.get("SABUESO_UI_HOST", "0.0.0.0")
PUERTO = int(os.environ.get("SABUESO_UI_PUERTO", "5000"))


def _json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        abort(400, "se esperaba un JSON")
    return datos


OBSTACULO_VIGENTE_S = 2.0
MAX_CUERPO_BYTES = int(os.environ.get("SABUESO_MAX_CUERPO_BYTES", str(8 * 1024 * 1024)))


def crear_app(almacenamiento, control, web_dir=WEB_DIR, datos_dir=DATOS_DIR):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = MAX_CUERPO_BYTES

    @app.route("/api/estructura")
    def estructura():
        return jsonify(almacenamiento.estructura())

    # Robot

    @app.route("/api/capturas", methods=["POST"])
    @app.route("/api/registros", methods=["POST"])
    def recibir_captura():
        captura = _json()
        try:
            nueva = almacenamiento.guardar_captura(captura)
        except (ValueError, TypeError, KeyError) as e:
            abort(400, str(e))
        return jsonify(ok=True, id=captura["id"], nueva=nueva), 201

    @app.route("/api/recorridos/<recorrido_id>/fin", methods=["POST"])
    def fin_recorrido(recorrido_id):
        estado = _json().get("estado", "completado")
        if estado not in ESTADOS_RECORRIDO:
            abort(400, "estado no válido")
        almacenamiento.cerrar_recorrido(recorrido_id, estado)
        return jsonify(ok=True)

    @app.route("/api/recorridos/<recorrido_id>/incidencias", methods=["POST"])
    def nueva_incidencia(recorrido_id):
        datos = _json()
        if not datos.get("tipo"):
            abort(400, "falta el tipo de incidencia")
        almacenamiento.registrar_incidencia(recorrido_id, datos["tipo"], datos.get("detalle"),
                                            datos.get("hilera"), datos.get("zona"))
        return jsonify(ok=True), 201

    # Web: control del recorrido

    @app.route("/api/recorridos")
    def listar_recorridos():
        return jsonify(almacenamiento.listar_recorridos())

    @app.route("/api/recorridos", methods=["POST"])
    def iniciar_recorrido():
        datos = request.get_json(silent=True)
        if datos is None:
            datos = {}
        if not isinstance(datos, dict):
            abort(400, "se esperaba un objeto JSON")
        hilera, zona = datos.get("hilera"), datos.get("zona")
        if zona is not None and hilera is None:
            abort(400, "indica la hilera junto con la zona")
        if hilera is not None:
            if almacenamiento.hilera_id(hilera) is None:
                abort(400, "la hilera no existe")
            if zona is not None and almacenamiento.zona_id(hilera, zona) is None:
                abort(400, "la zona no existe en esa hilera")
        try:
            recorrido_id = control.iniciar(hilera, zona)
        except RecorridoEnCurso as e:
            abort(409, "ya hay un recorrido en curso: %s" % e)
        except OSError as e:
            abort(500, "no se pudo iniciar el recorrido: %s" % e)
        return jsonify(ok=True, recorrido=recorrido_id), 201

    @app.route("/api/recorridos/actual")
    def recorrido_actual():
        return jsonify(control.estado())

    @app.route("/api/obstaculo")
    def obstaculo():
        """Nivel de obstáculo al frente que publica src/obstaculo; «sin_datos» si no se actualiza."""
        try:
            with open(os.path.join(datos_dir, "obstaculo.json")) as f:
                estado = json.load(f)
            if time.time() - float(estado["t"]) < OBSTACULO_VIGENTE_S:
                return jsonify(nivel=estado["nivel"], distancia_m=estado.get("distancia_m"))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return jsonify(nivel="sin_datos", distancia_m=None)

    @app.route("/api/recorridos/actual/detener", methods=["POST"])
    def detener_recorrido():
        return jsonify(ok=True, recorrido=control.detener())

    @app.route("/api/recorridos/actual/zona", methods=["POST"])
    def cambiar_zona_activa():
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            abort(400, "se esperaba un objeto JSON")
        hilera, zona = datos.get("hilera"), datos.get("zona")
        if hilera in (None, "") or zona in (None, ""):
            abort(400, "indica hilera y zona")
        if almacenamiento.hilera_id(hilera) is None:
            abort(400, "la hilera no existe")
        if almacenamiento.zona_id(hilera, zona) is None:
            abort(400, "la zona no existe en esa hilera")
        try:
            nueva = control.cambiar_zona(hilera, zona)
        except RecorridoNoEnCurso:
            abort(409, "no hay un recorrido en curso")
        return jsonify(ok=True, **nueva)

    @app.route("/api/recorridos/<recorrido_id>/incidencias")
    def listar_incidencias(recorrido_id):
        return jsonify(almacenamiento.listar_incidencias(recorrido_id))

    # Web: consulta

    @app.route("/api/dias")
    def dias():
        return jsonify(almacenamiento.dias())

    @app.route("/api/mapa")
    def mapa():
        return jsonify(almacenamiento.mapa(request.args.get("recorrido"), request.args.get("dia")))

    @app.route("/api/zonas/<int:zona_id>")
    def ficha(zona_id):
        ficha = almacenamiento.ficha(zona_id, request.args.get("recorrido"), request.args.get("dia"))
        if ficha is None:
            abort(404, "la zona no existe")
        return jsonify(ficha)

    @app.route("/api/zonas/<int:zona_id>/historial")
    def historial(zona_id):
        return jsonify(almacenamiento.historial(zona_id))

    @app.route("/api/capturas")
    def listar_capturas():
        limite = max(1, min(int(request.args.get("limite", 50)), 200))
        return jsonify(almacenamiento.listar_capturas(
            request.args.get("recorrido"),
            solo_con_hallazgos=request.args.get("hallazgos") == "1",
            limite=limite,
            dia=request.args.get("dia"),
        ))

    @app.route("/fotos/<nombre>")
    def foto(nombre):
        return send_from_directory(almacenamiento.fotos_dir, nombre)

    @app.route("/api/exportar.csv")
    def exportar_csv():
        dia, recorrido_id = request.args.get("dia"), request.args.get("recorrido")
        texto = almacenamiento.exportar_csv(recorrido_id=recorrido_id, dia=dia)
        nombre = "sabueso_%s.csv" % (dia or recorrido_id or "todo")
        return Response("\ufeff" + texto, mimetype="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="%s"' % nombre})

    @app.route("/api/zonas/<int:zona_id>/exportar.csv")
    def exportar_zona_csv(zona_id):
        if not almacenamiento.existe_zona(zona_id):
            abort(404, "la zona no existe")
        dia, recorrido_id = request.args.get("dia"), request.args.get("recorrido")
        texto = almacenamiento.exportar_csv(recorrido_id=recorrido_id, zona_id=zona_id, dia=dia)
        nombre = "sabueso_zona_%d_%s.csv" % (zona_id, dia or recorrido_id or "todo")
        return Response("\ufeff" + texto, mimetype="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="%s"' % nombre})

    @app.route("/api/respaldo")
    def respaldo():
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "sabueso.db")
            almacenamiento.respaldo(ruta)
            with open(ruta, "rb") as f:
                datos = io.BytesIO(f.read())
        nombre = "sabueso_%s.db" % datetime.now().strftime("%Y%m%d-%H%M%S")
        return send_file(datos, mimetype="application/vnd.sqlite3", as_attachment=True, download_name=nombre)

    @app.errorhandler(413)
    def cuerpo_demasiado_grande(e):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error="el cuerpo supera el tamaño máximo permitido"), 413
        return e

    @app.errorhandler(ValueError)
    def valor_no_valido(e):
        return jsonify(ok=False, error=str(e)), 400

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(409)
    @app.errorhandler(500)
    def error_json(e):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error=e.description), e.code
        return e

    @app.route("/", defaults={"ruta": ""})
    @app.route("/<path:ruta>")
    def web(ruta):
        if not os.path.isdir(web_dir):
            return "Web no compilada: ejecutar npm run build en ui/web", 404
        if ruta and os.path.isfile(os.path.join(web_dir, ruta)):
            return send_from_directory(web_dir, ruta)
        return send_from_directory(web_dir, "index.html")

    return app


def main():
    with open(ESTRUCTURA) as f:
        almacenamiento = Almacenamiento(DATOS_DIR, json.load(f))
    recuperados = almacenamiento.recuperar_en_curso()
    if recuperados:
        print("aviso: %d recorrido(s) en curso de una ejecución anterior quedaron como incompletos" % recuperados, flush=True)
    control = ControlRecorrido(almacenamiento, os.path.abspath(SRC_DIR), python_robot(SRC_DIR),
                               "http://127.0.0.1:%d" % PUERTO, DATOS_DIR)
    app = crear_app(almacenamiento, control)
    try:
        from waitress import serve
    except ImportError:
        print("aviso: waitress no está instalado; usando el servidor de desarrollo de Flask", flush=True)
        app.run(host=HOST, port=PUERTO, threaded=True)
    else:
        # Waitress 2.1.x es compatible con Python 3.8 (dock); 3.x con Python 3.9+.
        serve(app, host=HOST, port=PUERTO, threads=8)


if __name__ == "__main__":
    main()

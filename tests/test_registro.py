"""Cola local del robot (src/registro): no bloquearse con errores permanentes ni archivos corruptos."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from registro import ClienteRegistro


class _Manejador(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        largo = int(self.headers.get("Content-Length", "0"))
        cuerpo = json.loads(self.rfile.read(largo) or b"{}")
        estado = self.server.responder(self.path, cuerpo)
        self.send_response(estado)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")


@pytest.fixture()
def servidor():
    http = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
    http.responder = lambda ruta, cuerpo: 201
    hilo = threading.Thread(target=http.serve_forever, daemon=True)
    hilo.start()
    try:
        yield http
    finally:
        http.shutdown()
        http.server_close()


def _cliente(servidor, tmp_path):
    return ClienteRegistro("http://127.0.0.1:%d" % servidor.server_port, str(tmp_path / "pendientes"), timeout=2)


def _captura(id_="c1"):
    return {"id": id_, "recorrido": "R", "fecha": "2026-01-01T10:00:00", "detecciones": []}


def test_error_permanente_se_cuarentena_y_no_queda_en_cola(servidor, tmp_path):
    servidor.responder = lambda ruta, cuerpo: 400
    cliente = _cliente(servidor, tmp_path)
    assert cliente.registrar(_captura()) is False
    assert os.listdir(tmp_path / "pendientes") == []
    assert os.listdir(tmp_path / "cuarentena") == ["c1.json"]


def test_error_temporal_queda_en_cola_y_se_reenvia(servidor, tmp_path):
    respuestas = [503]

    def responder(ruta, cuerpo):
        return respuestas.pop(0) if respuestas else 201

    servidor.responder = responder
    cliente = _cliente(servidor, tmp_path)
    assert cliente.registrar(_captura()) is False
    assert os.listdir(tmp_path / "pendientes") == ["c1.json"]
    # La escritura es atómica: no deben quedar temporales junto al pendiente.
    assert not [n for n in os.listdir(tmp_path / "pendientes") if n.endswith(".tmp")]
    assert json.load(open(tmp_path / "pendientes" / "c1.json"))["id"] == "c1"
    cliente.reintentar_pendientes()
    assert os.listdir(tmp_path / "pendientes") == []


def test_pendiente_corrupto_no_bloquea_a_los_demas(servidor, tmp_path):
    pendientes = tmp_path / "pendientes"
    pendientes.mkdir()
    (pendientes / "roto.json").write_text("{no es json")
    (pendientes / "bueno.json").write_text(json.dumps(_captura("bueno")))
    cliente = _cliente(servidor, tmp_path)
    cliente.reintentar_pendientes()
    assert os.listdir(pendientes) == []
    assert os.listdir(tmp_path / "cuarentena") == ["roto.json"]


def test_pendiente_rechazado_con_400_no_bloquea_al_siguiente(servidor, tmp_path):
    servidor.responder = lambda ruta, cuerpo: 400 if cuerpo.get("id") == "malo" else 201
    pendientes = tmp_path / "pendientes"
    pendientes.mkdir()
    (pendientes / "1-malo.json").write_text(json.dumps(_captura("malo")))
    (pendientes / "2-bueno.json").write_text(json.dumps(_captura("bueno")))
    cliente = _cliente(servidor, tmp_path)
    cliente.reintentar_pendientes()
    assert os.listdir(pendientes) == []
    assert os.listdir(tmp_path / "cuarentena") == ["1-malo.json"]

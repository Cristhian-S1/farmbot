"""Detector -> registro -> API de ui/, sin cámara ni modelo real."""
import numpy as np
import pytest

from almacenamiento import Almacenamiento
from app import crear_app
from deteccion import Deteccion, Detector
from control import ControlRecorrido
from recorrido.__main__ import crear_captura

CLASES = ["tomate_verde", "tomate_maduro"]


class SesionFalsa:
    """Imita onnxruntime: devuelve cajas (en píxeles), etiquetas base 1 y puntajes."""

    def __init__(self, cajas, etiquetas, puntajes):
        self.salida = [np.array(cajas, dtype=np.float32).reshape(-1, 4), np.array(etiquetas), np.array(puntajes, dtype=np.float32)]
        self.entrada = None

    def run(self, _, alimentacion):
        self.entrada = alimentacion["imagen"]
        return self.salida


def cuadro():
    return np.full((60, 100, 3), (10, 20, 200), np.uint8)  # BGR: rojo


def test_filtra_por_umbral_recorta_y_traduce_clases():
    sesion = SesionFalsa([[10, 10, 50, 40], [-5, -5, 130, 90], [0, 0, 5, 5]], [2, 1, 1], [0.9, 0.7, 0.2])
    dets = Detector(sesion=sesion, clases=CLASES, umbral=0.5).detectar(cuadro())
    assert dets == [Deteccion("tomate_maduro", pytest.approx(0.9), (10, 10, 50, 40)),
                    Deteccion("tomate_verde", pytest.approx(0.7), (0, 0, 100, 60))]
    assert sesion.entrada.shape == (3, 60, 100) and sesion.entrada.dtype == np.float32
    assert sesion.entrada[0, 0, 0] == pytest.approx(200 / 255)  # el canal 0 es R: se convirtió de BGR a RGB


def test_sin_modelo_devuelve_vacio(monkeypatch, tmp_path):
    monkeypatch.delenv("SABUESO_MODELO", raising=False)
    monkeypatch.setattr("config.MODELO_RUTA", str(tmp_path / "no_existe.onnx"))
    assert Detector().detectar(cuadro()) == []


def test_modelo_pedido_que_no_existe_falla(tmp_path):
    with pytest.raises(FileNotFoundError):
        Detector(modelo=str(tmp_path / "no_existe.onnx"))


def test_captura_llega_a_la_api_con_el_contrato(tmp_path):
    detector = Detector(sesion=SesionFalsa([[10, 10, 50, 40]], [2], [0.93]), clases=CLASES)
    captura = crear_captura("rec1", detector, detector.detectar(cuadro()), cuadro(), 1, None)
    almacenamiento = Almacenamiento(str(tmp_path), {"sector": "A", "predio": "P", "hileras": 1, "zonas_por_hilera": 1})
    control = ControlRecorrido(almacenamiento, str(tmp_path), "python3", "http://127.0.0.1:1", str(tmp_path))
    cliente = crear_app(almacenamiento, control, web_dir=str(tmp_path)).test_client()
    assert cliente.post("/api/capturas", json=captura).status_code == 201
    [fila] = cliente.get("/api/capturas").get_json()
    [det] = fila["detecciones"]
    assert (det["clase"], det["confianza"], det["caja"]) == ("tomate_maduro", 0.93, [10, 10, 50, 40])
    assert (fila["recorrido_id"], fila["hilera"], fila["zona"]) == ("rec1", None, None)  # sin zona: no se inventa
    assert fila["foto"].endswith(".jpg")


def test_modelo_cargado_se_identifica_por_archivo(tmp_path):
    from deteccion.detector import identificar_modelo

    ruta = tmp_path / "sabueso.onnx"
    ruta.write_bytes(b"modelo")
    nombre, version = identificar_modelo(str(ruta))
    assert nombre == "sabueso" and len(version) == 8
    assert (Detector.nombre, Detector.version) == ("sin_modelo", "0")


def test_cuda_estricto_no_acepta_una_sesion_de_cpu(monkeypatch, tmp_path):
    import sys
    from types import SimpleNamespace

    class Opciones:
        def add_session_config_entry(self, clave, valor):
            assert (clave, valor) == ("session.disable_cpu_ep_fallback", "1")

    def crear_sesion(ruta, providers, sess_options):
        assert providers == ["CUDAExecutionProvider"]
        return SimpleNamespace(get_providers=lambda: ["CPUExecutionProvider"])

    monkeypatch.setitem(sys.modules, "onnxruntime", SimpleNamespace(
        SessionOptions=Opciones,
        get_available_providers=lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"],
        InferenceSession=crear_sesion,
    ))
    ruta = tmp_path / "modelo.onnx"
    ruta.write_bytes(b"modelo")
    ruta.with_suffix(".onnx.json").write_text('{"clases": ["tomate_verde"]}')
    with pytest.raises(RuntimeError, match="CUDAExecutionProvider"):
        Detector(modelo=str(ruta), backend="cuda")


def test_detector_acepta_umbral_mas_bajo_para_la_segunda_etapa():
    sesion = SesionFalsa([[10, 10, 50, 40]], [1], [0.4])
    detector = Detector(sesion=sesion, clases=CLASES, umbral=0.7)
    assert detector.detectar(cuadro()) == []
    dets = detector.detectar(cuadro(), umbral=0.3)
    assert [d.clase for d in dets] == ["tomate_verde"]
    assert detector.umbral == 0.7  # el umbral por defecto no se modifica


def test_opciones_de_rendimiento_de_ort_se_configuran_por_entorno(monkeypatch):
    from deteccion.detector import aplicar_opciones_rendimiento

    class Opciones:
        def __init__(self):
            self.entradas = {}

        def add_session_config_entry(self, clave, valor):
            self.entradas[clave] = valor

    monkeypatch.setenv("SABUESO_ORT_INTRA_HILOS", "2")
    monkeypatch.setenv("SABUESO_ORT_INTER_HILOS", "1")
    monkeypatch.setenv("SABUESO_ORT_SPINNING", "0")
    op = Opciones()
    aplicar_opciones_rendimiento(op)
    assert (op.intra_op_num_threads, op.inter_op_num_threads) == (2, 1)
    assert op.entradas == {"session.intra_op.allow_spinning": "0"}

    for clave in ("SABUESO_ORT_INTRA_HILOS", "SABUESO_ORT_INTER_HILOS", "SABUESO_ORT_SPINNING"):
        monkeypatch.delenv(clave, raising=False)
    op2 = Opciones()
    aplicar_opciones_rendimiento(op2)
    assert not hasattr(op2, "intra_op_num_threads")
    assert op2.entradas == {}


def test_detector_sin_propuestas_no_oculta_otros_errores():
    class SesionConError:
        mensaje = (
            "Name:'/modelo/roi_heads/Reshape' Status Message: "
            "Input shape:{0,12}, requested shape:{0,-1}"
        )

        def run(self, *args):
            raise RuntimeError(self.mensaje)

    sesion = SesionConError()
    detector = Detector(sesion=sesion, clases=CLASES)
    assert detector.detectar(cuadro()) == []
    sesion.mensaje = sesion.mensaje.replace("{0,12}", "{1,12}")
    with pytest.raises(RuntimeError, match="Input shape"):
        detector.detectar(cuadro())

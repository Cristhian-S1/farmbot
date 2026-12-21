"""Lectura de la zona activa durante un recorrido (permite cambiarla desde la web sin reiniciar)."""
import json

from recorrido.__main__ import debe_enviar_captura, leer_zona_activa


def test_leer_zona_activa_desde_archivo(tmp_path):
    ruta = tmp_path / "zona.json"
    ruta.write_text(json.dumps({"hilera": 2, "zona": 3}), encoding="utf-8")
    assert leer_zona_activa(str(ruta)) == ("2", "3")


def test_leer_zona_activa_tolera_archivo_ausente_o_invalido(tmp_path):
    assert leer_zona_activa(str(tmp_path / "no_existe.json")) is None
    ruta = tmp_path / "roto.json"
    ruta.write_text("{mal json", encoding="utf-8")
    assert leer_zona_activa(str(ruta)) is None
    ruta.write_text(json.dumps({"hilera": 1}), encoding="utf-8")
    assert leer_zona_activa(str(ruta)) is None


def test_no_envia_captura_vacia_apenas_empieza_el_recorrido():
    # Al arrancar sin frutos nuevos no se manda una captura vacía inmediata; sí tras el intervalo.
    assert debe_enviar_captura([], ahora=100.0, ultima=100.0, intervalo=10.0) is False
    assert debe_enviar_captura([], ahora=109.9, ultima=100.0, intervalo=10.0) is False
    assert debe_enviar_captura([], ahora=110.0, ultima=100.0, intervalo=10.0) is True
    assert debe_enviar_captura(["fruto"], ahora=100.1, ultima=100.0, intervalo=10.0) is True

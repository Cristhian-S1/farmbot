"""Escenario de demostración reproducible (scripts/cargar_demo.py)."""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

from cargar_demo import cargar_demo  # noqa: E402
from almacenamiento import Almacenamiento  # noqa: E402


def _estructura():
    with open(os.path.join(RAIZ, "ui", "api", "estructura.json"), encoding="utf-8") as f:
        return json.load(f)


def _zona(mapa, hilera, numero):
    return next(z for z in mapa["zonas"] if z["hilera"] == hilera and z["numero"] == numero)


def test_demo_genera_recorridos_completos_solo_de_frutos(tmp_path):
    datos = str(tmp_path / "demo")
    estructura = _estructura()
    total_zonas = estructura["hileras"] * estructura["zonas_por_hilera"]
    resumen = cargar_demo(datos, usar_modelo=False)
    assert [r["capturas"] for r in resumen["recorridos"]] == [total_zonas, total_zonas]
    assert resumen["detecciones"] == total_zonas * 2 * 4
    alm = Almacenamiento(datos, estructura)
    dias = alm.dias()
    assert len(dias) == 2
    assert all(r["estado"] == "completado" for r in alm.listar_recorridos())
    for dia in dias:
        mapa = alm.mapa(dia=dia["dia"])
        assert len(mapa["zonas"]) == total_zonas
        assert all(z["estado"] == "sin_alertas" for z in mapa["zonas"])
        assert all(z["maleza"] == 0 and z["follaje"] == 0 for z in mapa["zonas"])
    # Todas las capturas tienen foto, las fotos existen y solo hay detecciones de frutos.
    capturas = alm.listar_capturas(limite=total_zonas * 2)
    assert len(capturas) == total_zonas * 2
    assert all(c["foto"] for c in capturas)
    assert len(os.listdir(alm.fotos_dir)) == total_zonas * 2
    clases = {d["clase"] for c in capturas for d in c["detecciones"]}
    assert clases == {"tomate_verde", "tomate_maduro"}
    # Las dos rutas son distintas y la ficha de una zona combina ambos días.
    recorridos = alm.listar_recorridos()
    assert len(recorridos) == 2 and len({r["id"] for r in recorridos}) == 2
    assert _zona(alm.mapa(dia=dias[0]["dia"]), 30, 4)["capturas"] == 1

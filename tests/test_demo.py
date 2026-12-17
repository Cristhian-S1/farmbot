"""Escenario de demostración reproducible (scripts/cargar_demo.py)."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

from cargar_demo import cargar_demo  # noqa: E402
from almacenamiento import Almacenamiento  # noqa: E402


def _zona(mapa, hilera, numero):
    return next(z for z in mapa["zonas"] if z["hilera"] == hilera and z["numero"] == numero)


def test_demo_genera_dos_dias_con_todos_los_estados_del_mapa(tmp_path):
    datos = str(tmp_path / "demo")
    resumen = cargar_demo(datos, escenario_completo=True, usar_modelo=False)
    assert [r["capturas"] for r in resumen["recorridos"]] == [24, 22]
    assert resumen["detecciones"] > 0
    alm = Almacenamiento(datos, __import__("json").load(open(os.path.join(RAIZ, "ui", "api", "estructura.json"))))
    dias = alm.dias()
    assert len(dias) == 2
    assert all(r["estado"] == "completado" for r in alm.listar_recorridos())
    hoy = dias[0]
    assert hoy["recorridos"] == 1
    mapa = alm.mapa(dia=hoy["dia"])
    assert [z["estado"] for z in mapa["zonas"]].count("sin_datos") == 1
    assert _zona(mapa, 3, 4)["estado"] == "sin_datos"
    assert _zona(mapa, 1, 2)["estado"] == "revisar_maleza"
    assert _zona(mapa, 2, 3)["estado"] == "revisar_follaje"
    assert _zona(mapa, 2, 4)["estado"] == "pendiente"
    assert _zona(mapa, 1, 1)["estado"] == "sin_alertas"
    ayer = alm.mapa(dia=dias[1]["dia"])
    assert all(z["estado"] == "sin_alertas" for z in ayer["zonas"])
    # Todas las capturas con foto y las fotos existen en disco.
    assert all(c["foto"] for c in alm.listar_capturas(limite=200))
    assert len(os.listdir(alm.fotos_dir)) == 46


def test_demo_sin_alertas_deja_todo_en_sin_alertas_salvo_la_zona_omitida(tmp_path):
    datos = str(tmp_path / "demo")
    cargar_demo(datos, escenario_completo=False, usar_modelo=False)
    alm = Almacenamiento(datos, __import__("json").load(open(os.path.join(RAIZ, "ui", "api", "estructura.json"))))
    hoy = alm.dias()[0]
    mapa = alm.mapa(dia=hoy["dia"])
    estados = sorted(z["estado"] for z in mapa["zonas"])
    assert estados.count("sin_alertas") == 11
    assert estados.count("sin_datos") == 1

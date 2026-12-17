"""Rastreador de frutos (src/seguimiento): números estables, sin falsos positivos de un cuadro."""
from deteccion.detector import Deteccion
from seguimiento import Rastreador
from seguimiento.movimiento import estimar_desplazamiento
from seguimiento.rastreador import asignar


def tomate(x, y, clase="tomate_verde", lado=40, confianza=0.9):
    return Deteccion(clase, confianza, (x, y, x + lado, y + lado))


def test_un_fruto_que_se_mueve_conserva_su_numero():
    r = Rastreador(min_golpes=2)
    assert r.actualizar([tomate(100, 100)]) == []  # sin confirmar todavía
    primero = r.actualizar([tomate(110, 102)])
    assert [(s.id, s.nuevo) for s in primero] == [(1, True)]
    # El robot avanza: la caja se desplaza más que su tamaño entre análisis, sin solaparse.
    for paso in range(2, 6):
        seguidos = r.actualizar([tomate(110 + 30 * (paso - 1), 100)])
        assert [(s.id, s.nuevo) for s in seguidos] == [(1, False)]
    assert r.total == 1


def test_dos_frutos_reciben_numeros_distintos_y_cuentan_por_clase():
    r = Rastreador(min_golpes=1)
    r.actualizar([tomate(0, 0), tomate(300, 0, "tomate_maduro")])
    r.actualizar([tomate(5, 0), tomate(305, 0, "tomate_maduro")])
    assert r.total == 2
    assert r.conteo() == {"tomate_verde": 1, "tomate_maduro": 1}


def test_falso_positivo_de_un_cuadro_no_cuenta():
    r = Rastreador(min_golpes=2, max_perdidos=1)
    r.actualizar([tomate(0, 0)])
    for _ in range(3):
        r.actualizar([])
    assert r.total == 0


def test_fruto_que_sale_de_cuadro_y_vuelve_tarde_es_otro():
    r = Rastreador(min_golpes=1, max_perdidos=2)
    r.actualizar([tomate(0, 0)])
    for _ in range(3):
        r.actualizar([])
    assert r.actualizar([tomate(0, 0)])[0].id == 2


def test_no_mezcla_grupos_y_la_clase_es_la_mas_votada():
    r = Rastreador(min_golpes=1)
    r.actualizar([tomate(0, 0)])
    assert r.actualizar([Deteccion("maleza", 0.9, (0, 0, 40, 40))])[0].id == 2
    r = Rastreador(min_golpes=1)
    r.actualizar([tomate(0, 0, "tomate_verde", confianza=0.6)])
    r.actualizar([tomate(0, 0, "tomate_maduro", confianza=0.9)])
    s = r.actualizar([tomate(0, 0, "tomate_maduro", confianza=0.9)])
    assert (s[0].id, s[0].clase) == (1, "tomate_maduro")


def test_asignacion_hungara_maximiza_el_total_y_no_solo_el_mejor_par():
    # El voraz tomaría (1,0) por 0.95 y dejaría (0,1) por 0.1; el óptimo es (0,0)+(1,1).
    assert asignar([[0.9, 0.1], [0.95, 0.8]]) == [(0, 0), (1, 1)]


def test_gate_de_tamano_evita_asociar_un_fruto_con_una_caja_muy_distinta():
    r = Rastreador(min_golpes=1)
    r.actualizar([tomate(0, 0, lado=40)])
    s = r.actualizar([tomate(0, 0, lado=200)])
    assert s[0].id == 2


def test_desplazamiento_de_camara_mantiene_el_numero():
    r = Rastreador(min_golpes=1)
    r.actualizar([tomate(0, 0)])
    s = r.actualizar([tomate(60, 0)], desplazamiento=(50, 0))
    assert s[0].id == 1


def test_una_deteccion_de_baja_confianza_no_crea_un_numero_nuevo():
    r = Rastreador(min_golpes=1, umbral_alta=0.5, umbral_baja=0.3)
    assert r.actualizar([tomate(0, 0, confianza=0.4)]) == []
    assert r.total == 0


def test_estimar_desplazamiento_recupera_el_movimiento_de_la_camara():
    import numpy as np
    rng = np.random.default_rng(7)
    cuadro = rng.integers(0, 255, (240, 320, 3), dtype=np.uint8)
    movido = np.roll(np.roll(cuadro, 12, axis=1), 5, axis=0)
    (dx, dy), respuesta = estimar_desplazamiento(cuadro, movido)
    assert abs(dx - 12) <= 1.5 and abs(dy - 5) <= 1.5
    assert respuesta > 0.2


def test_config_activa_la_segunda_etapa_y_desactiva_cmc_por_defecto():
    import config
    import pytest

    assert config.UMBRAL_SEGUIMIENTO == pytest.approx(0.3)
    assert config.SEGUIMIENTO_UMBRAL_ALTA == pytest.approx(config.UMBRAL_DETECCION)
    assert config.SEGUIMIENTO_MIN_GOLPES == 3
    assert config.SEGUIMIENTO_CMC is False


def test_segunda_etapa_con_umbral_alto_mantiene_el_numero_con_deteccion_dudosa():
    r = Rastreador(min_golpes=1, umbral_alta=0.7, umbral_baja=0.3)
    assert r.actualizar([tomate(0, 0, confianza=0.8)])[0].id == 1
    seguido = r.actualizar([tomate(2, 0, confianza=0.4)])
    assert [(s.id, s.clase) for s in seguido] == [(1, "tomate_verde")]
    assert seguido[0].confianza == 0.4
    # Una detección dudosa sin pista previa sigue sin crear un número nuevo.
    r2 = Rastreador(min_golpes=1, umbral_alta=0.7, umbral_baja=0.3)
    assert r2.actualizar([tomate(0, 0, confianza=0.4)]) == []

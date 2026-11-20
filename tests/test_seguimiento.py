"""Rastreador de frutos (src/seguimiento): números estables, sin falsos positivos de un cuadro."""
from deteccion.detector import Deteccion
from seguimiento import Rastreador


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

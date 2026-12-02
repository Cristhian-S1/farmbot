"""Rastreador de frutos (src/seguimiento): números estables, sin falsos positivos de un cuadro."""
import numpy as np

import config
from deteccion.detector import Deteccion, Detector
from seguimiento import Rastreador, Seguido, crear_rastreador, desplazar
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


def test_desplazar_mueve_recorta_y_descarta_las_cajas_fuera_del_cuadro():
    seguidos = [Seguido(1, "tomate_verde", 0.9, (10, 10, 50, 50), False),
                Seguido(2, "tomate_maduro", 0.8, (80, 0, 100, 20), False)]
    movidos = desplazar(seguidos, 30.4, -5, 100, 60)
    assert [(s.id, s.caja) for s in movidos] == [(1, (40, 5, 80, 45))]  # el #2 quedó fuera
    assert movidos[0].clase == "tomate_verde" and seguidos[0].caja == (10, 10, 50, 50)


def test_tomate_que_baja_del_umbral_un_rato_no_se_cuenta_otra_vez():
    """Una hoja tapa a medias un tomate ya contado durante más de max_perdidos análisis."""
    puntajes = [0.9, 0.9] + [0.4] * 7 + [0.9, 0.9]

    def contar(umbral_detector):
        sesion = SesionFija()
        detector = Detector(sesion=sesion, clases=["tomate_verde", "tomate_maduro"], umbral=umbral_detector)
        rastreador = crear_rastreador()
        cuadro = np.zeros((240, 320, 3), np.uint8)
        numeros = []
        for p in puntajes:
            sesion.puntaje = p
            numeros += [s.id for s in rastreador.actualizar(detector.detectar(cuadro))]
        return rastreador.total, numeros

    # Antes el detector descartaba lo menor a 0,5 y la segunda etapa nunca recibía nada.
    assert contar(config.UMBRAL_DETECCION)[0] == 2
    total, numeros = contar(config.UMBRAL_SEGUIMIENTO)
    assert total == 1 and set(numeros) == {1}


def test_crear_rastreador_usa_los_umbrales_de_config():
    r = crear_rastreador()
    assert (r.umbral_alta, r.umbral_baja) == (config.UMBRAL_DETECCION, config.UMBRAL_SEGUIMIENTO)
    assert config.UMBRAL_SEGUIMIENTO <= config.UMBRAL_DETECCION


class SesionFija:
    """Imita onnxruntime con un solo tomate verde fijo y el puntaje que se le indique."""
    puntaje = 0.9

    def run(self, _, alimentacion):
        return [np.array([[100, 100, 140, 140]], np.float32), np.array([1]), np.array([self.puntaje], np.float32)]

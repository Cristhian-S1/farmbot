"""Paridad PyTorch/ONNX: emparejamiento de cajas por IoU (sin depender del orden de salida)."""
import numpy as np

from verificar_paridad import comparar_salidas, emparejar_por_iou


def test_emparejar_por_iou_ignora_el_orden_de_las_cajas():
    cajas_a = np.array([[10, 10, 50, 50], [100, 100, 140, 140]], dtype=float)
    cajas_b = np.array([[101, 100, 141, 140], [11, 10, 51, 50]], dtype=float)
    pares, solo_a, solo_b = emparejar_por_iou(cajas_a, [1, 2], cajas_b, [2, 1], iou_min=0.5)
    assert sorted(pares) == [(0, 1), (1, 0)]
    assert solo_a == [] and solo_b == []


def test_no_empareja_clases_distintas_ni_cajas_sin_solape():
    cajas_a = np.array([[10, 10, 50, 50]], dtype=float)
    cajas_b = np.array([[10, 10, 50, 50], [200, 200, 240, 240]], dtype=float)
    pares, solo_a, solo_b = emparejar_por_iou(cajas_a, [1], cajas_b, [2, 1], iou_min=0.5)
    assert pares == [] and solo_a == [0] and solo_b == [0, 1]


def test_comparar_salidas_filtra_por_umbral_y_reporta_diferencias():
    cajas_a = np.array([[10, 10, 50, 50], [100, 100, 140, 140]], dtype=float)
    cajas_b = np.array([[10, 10, 50, 50], [100, 100, 140, 140], [200, 200, 240, 240]], dtype=float)
    ref = (cajas_a, np.array([1, 2]), np.array([0.9, 0.8]))
    onnx = (cajas_b, np.array([1, 2, 1]), np.array([0.9, 0.79, 0.99]))
    r = comparar_salidas(ref, onnx, umbral=0.5, iou_min=0.5)
    assert (r["n_ref"], r["n_onnx"], r["emparejadas"]) == (2, 3, 2)
    assert r["solo_ref"] == 0 and r["solo_onnx"] == 1
    assert r["dif_max_caja"] == 0.0
    assert r["dif_max_puntaje"] == 0.01

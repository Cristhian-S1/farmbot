"""Métricas y conversión de datos del pipeline de ml/, con datos sintéticos."""
import json
import os

import cv2
import numpy as np
import pytest
import torch

from comun import CLASES, EMA, MAPA_AERIALYIELD, Conjunto, crear_modelo
from evaluar import cajas_por_tamano, confusion, mapa, por_fuente, por_sesion, prf
from preparar_maleza import clase_sabueso, filtrar_cajas, mapear_objetos


def conjunto(tmp_path, items):
    os.makedirs(tmp_path / "val")
    for it in items:
        cv2.imwrite(str(tmp_path / "val" / it["archivo"]), np.zeros((it["alto"], it["ancho"], 3), np.uint8))
    (tmp_path / "val.json").write_text(json.dumps(items))
    return Conjunto(str(tmp_path), "val")


def pred(cajas, etiquetas, puntajes):
    return {"boxes": torch.tensor(cajas, dtype=torch.float32).reshape(-1, 4), "labels": torch.tensor(etiquetas), "scores": torch.tensor(puntajes)}


def test_mapa_semantico_cubre_las_6_etapas():
    assert sorted(MAPA_AERIALYIELD) == [1, 2, 3, 4, 5, 6]
    assert {MAPA_AERIALYIELD[k] for k in MAPA_AERIALYIELD} == {1, 2} and len(CLASES) == 2


def test_confusion_y_prf_con_aciertos_confusiones_omisiones_y_falsos_positivos(tmp_path):
    items = [{"archivo": "a.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20], [30, 30, 50, 50], [60, 60, 80, 80]], "etiquetas": [1, 1, 2]}]
    c = conjunto(tmp_path, items)
    # acierta la 1.ª, confunde la 2.ª (verde -> maduro), omite la 3.ª y añade un falso positivo verde
    p = [pred([[0, 0, 20, 20], [30, 30, 50, 50], [85, 0, 99, 14]], [1, 2, 1], [0.9, 0.8, 0.7])]
    m = confusion(c, p)
    assert m.tolist() == [[1, 1, 0], [0, 0, 1], [1, 0, 0]]
    assert prf(m)["tomate_verde"] == {"precision": 0.5, "recall": 0.5, "f1": 0.5}


def test_mapa_es_perfecto_con_predicciones_exactas(tmp_path):
    items = [{"archivo": "a.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20], [60, 60, 80, 80]], "etiquetas": [1, 2]}]
    c = conjunto(tmp_path, items)
    r = mapa(c, [pred([[0, 0, 20, 20], [60, 60, 80, 80]], [1, 2], [0.99, 0.99])])
    assert r["mAP50"] == pytest.approx(1.0) and r["AP50_por_clase"] == pytest.approx({"tomate_verde": 1.0, "tomate_maduro": 1.0})
    assert mapa(c, [pred([], [], [])])["mAP50"] == 0.0


def test_confusion_busca_la_mejor_prediccion_que_sigue_libre(tmp_path):
    items = [{"archivo": "a.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20], [3, 0, 23, 20]], "etiquetas": [1, 1]}]
    c = conjunto(tmp_path, items)
    p = [pred([[0, 0, 20, 20], [7, 0, 27, 20]], [1, 1], [0.9, 0.8])]
    assert confusion(c, p).tolist() == [[2, 0, 0], [0, 0, 0], [0, 0, 0]]


def test_conjunto_voltea_y_entrega_cajas_validas(tmp_path):
    items = [{"archivo": "a.jpg", "ancho": 100, "alto": 60, "fuente": "mobile", "cajas": [[10, 10, 30, 40]], "etiquetas": [1]}]
    c = conjunto(tmp_path, items)
    c.entrenamiento = True
    for _ in range(10):
        img, obj, _ = c[0]
        x1, y1, x2, y2 = obj["boxes"][0].tolist()
        assert img.shape == (3, 60, 100) and 0 <= x1 < x2 <= 100 and (y1, y2) == (10, 40)


def test_por_fuente_evalua_mobile_y_drone_por_separado(tmp_path):
    items = [{"archivo": "a.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20]], "etiquetas": [1]},
             {"archivo": "b.jpg", "ancho": 100, "alto": 100, "fuente": "drone",
              "cajas": [[60, 60, 80, 80]], "etiquetas": [2]}]
    c = conjunto(tmp_path, items)
    # acierta el teléfono y no detecta nada en el dron
    p = [pred([[0, 0, 20, 20]], [1], [0.9]), pred([], [], [])]
    r = por_fuente(c, p)
    assert sorted(r) == ["drone", "mobile"]
    assert r["mobile"]["imagenes"] == 1 and r["mobile"]["mAP50"] == pytest.approx(1.0)
    assert r["mobile"]["AP50_por_clase"]["tomate_verde"] == pytest.approx(1.0)
    assert r["drone"]["imagenes"] == 1 and r["drone"]["mAP50"] == 0.0
    assert r["drone"]["AP50_por_clase"]["tomate_verde"] == pytest.approx(0.0)
    assert r["drone"]["por_clase"]["tomate_maduro"]["recall"] == 0.0
    assert r["drone"]["confusion"]["matriz"][1][2] == 1
    # con una sola fuente la evaluación sigue funcionando, sin dividir el conjunto
    una = conjunto(tmp_path / "otro", items[:1])
    assert por_fuente(una, p[:1])["mobile"]["imagenes"] == 1


def test_maleza_mapea_las_5_especies_y_separa_tomate_y_no_reconocida():
    for nombre in ("SOLNI", "POROL", "SETVE", "ECHCG", "CYPRO"):
        assert clase_sabueso(nombre) == 1
    assert clase_sabueso("LYPES") == 0
    assert clase_sabueso("NR") is None
    with pytest.raises(ValueError):
        clase_sabueso("OTRA")


def test_maleza_conserva_la_imagen_sin_malezas_y_descarta_si_aparece_nr():
    cajas, etiquetas, especies, descartar = mapear_objetos([("LYPES", 0, 0, 100, 100)])
    assert cajas == [] and etiquetas == [] and not descartar and especies["LYPES"] == 1
    _, _, _, descartar = mapear_objetos([("LYPES", 0, 0, 10, 10), ("NR", 5, 5, 20, 20)])
    assert descartar


def test_maleza_descarta_cajas_menores_de_4_px_tras_reescalar():
    cajas, etiquetas = filtrar_cajas([[0, 0, 100, 100], [0, 0, 18, 100]], [1, 1], 0.2)  # 20 px y 3,6 px
    assert cajas == [[0.0, 0.0, 20.0, 20.0]] and etiquetas == [1]


def test_mapa_separa_ap_por_tamano_y_cuenta_las_cajas(tmp_path):
    items = [{"archivo": "s1_0001.jpg", "ancho": 400, "alto": 400, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20], [100, 100, 300, 300]], "etiquetas": [1, 1]}]
    c = conjunto(tmp_path, items)
    p = [pred([[0, 0, 20, 20], [100, 100, 300, 300]], [1, 1], [0.99, 0.99])]
    r = mapa(c, p)
    assert r["AP_por_tamano"]["small"]["AP50"] == pytest.approx(1.0)
    assert r["AP_por_tamano"]["large"]["AP50"] == pytest.approx(1.0)
    assert r["AP_por_tamano"]["medium"]["AP50"] is None
    assert cajas_por_tamano(c) == {"total": 2, "small": 1, "medium": 0, "large": 1}


def test_por_sesion_agrupa_por_el_prefijo_del_archivo(tmp_path):
    items = [{"archivo": "s1_0001.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[0, 0, 20, 20]], "etiquetas": [1]},
             {"archivo": "s1_0002.jpg", "ancho": 100, "alto": 100, "fuente": "mobile",
              "cajas": [[60, 60, 80, 80]], "etiquetas": [2]},
             {"archivo": "s2_0001.jpg", "ancho": 100, "alto": 100, "fuente": "drone",
              "cajas": [[0, 0, 20, 20]], "etiquetas": [1]}]
    c = conjunto(tmp_path, items)
    p = [pred([[0, 0, 20, 20]], [1], [0.9]), pred([[60, 60, 80, 80]], [2], [0.9]),
         pred([[0, 0, 20, 20]], [1], [0.9])]
    r = por_sesion(c, p)
    assert sorted(r) == ["s1", "s2"]
    assert r["s1"]["imagenes"] == 2 and r["s2"]["imagenes"] == 1
    assert r["s1"]["mAP50"] == pytest.approx(1.0)


def test_modelo_p3_usa_cuatro_niveles_y_conserva_la_cabeza():
    m = crear_modelo(preentrenado=False, p3=True)
    assert len(m.rpn.anchor_generator.sizes) == 4
    assert m.backbone.body.return_layers == {"4": "0", "7": "1", "13": "2"}
    assert m.roi_heads.box_predictor.cls_score.out_features == len(CLASES) + 1
    assert m.backbone.out_channels == 256


def test_modelo_por_defecto_conserva_los_dos_niveles_actuales():
    m = crear_modelo(preentrenado=False, p3=False)
    assert len(m.rpn.anchor_generator.sizes) == 3
    assert m.backbone.body.return_layers == {"13": "0", "16": "1"}


def test_ema_promedia_pesos_y_copia_contadores_enteros():
    modelo = torch.nn.Sequential(torch.nn.Linear(2, 1), torch.nn.BatchNorm1d(1))
    with torch.no_grad():
        modelo[0].weight.zero_()
        modelo[0].bias.zero_()
    ema = EMA(modelo, decaimiento=0.5)
    with torch.no_grad():
        modelo[0].weight.fill_(2.0)
        modelo[0].bias.fill_(2.0)
    ema.actualizar(modelo)
    assert torch.allclose(ema.modelo[0].weight, torch.full((1, 2), 1.0))
    assert torch.allclose(ema.modelo[0].bias, torch.ones(1))
    assert ema.modelo[1].num_batches_tracked.item() == modelo[1].num_batches_tracked.item()

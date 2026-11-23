"""Movimiento global de la imagen entre dos cuadros (cámara que gira o avanza).

El rastreador asocia cajas entre análisis; a ~2 FPS el robot puede desplazar la escena más
que el tamaño de un fruto. Estimar una traslación global y aplicarla a las cajas predichas
evita perder el número aunque el IoU entre cuadros sea nulo.
"""
import cv2
import numpy as np

# El análisis se hace a baja resolución: sobra para una traslación global y cuesta pocos ms.
ANCHO_ANALISIS, ALTO_ANALISIS = 160, 120
RESPUESTA_MIN = 0.2


def estimar_desplazamiento(anterior, actual, respuesta_min=RESPUESTA_MIN):
    """Devuelve ((dx, dy), respuesta) en píxeles del cuadro original.

    `respuesta` es la confianza de la correlación de fase (0-1). Si es baja (follaje que se
    mueve, cambio de escena), devuelve (0, 0) para no arrastrar las pistas con una estimación
    dudosa.
    """
    if anterior is None or actual is None or anterior.shape[:2] != actual.shape[:2]:
        return (0.0, 0.0), 0.0
    a = cv2.resize(anterior, (ANCHO_ANALISIS, ALTO_ANALISIS), interpolation=cv2.INTER_AREA)
    b = cv2.resize(actual, (ANCHO_ANALISIS, ALTO_ANALISIS), interpolation=cv2.INTER_AREA)
    a = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    b = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(np.float32)
    (dx, dy), respuesta = cv2.phaseCorrelate(a, b)
    respuesta = float(respuesta)
    if not np.isfinite(respuesta) or respuesta < respuesta_min:
        return (0.0, 0.0), respuesta
    escala_x = actual.shape[1] / float(ANCHO_ANALISIS)
    escala_y = actual.shape[0] / float(ALTO_ANALISIS)
    return (float(dx) * escala_x, float(dy) * escala_y), respuesta

"""Seguimiento de frutos entre cuadros: da a cada tomate un número que se mantiene mientras se ve."""
import config

from .movimiento import estimar_desplazamiento
from .rastreador import Rastreador, Seguido, desplazar

__all__ = ["Rastreador", "Seguido", "crear_rastreador", "desplazar", "estimar_desplazamiento"]


def crear_rastreador():
    """Rastreador con los parámetros de config.py, el mismo en el video y en el recorrido.

    Las detecciones desde UMBRAL_DETECCION pueden crear frutos; las que están entre
    UMBRAL_SEGUIMIENTO y UMBRAL_DETECCION solo mantienen el número de uno que ya se sigue.
    El detector que lo alimenta debe filtrar con UMBRAL_SEGUIMIENTO, no con UMBRAL_DETECCION.
    """
    return Rastreador(config.SEGUIMIENTO_MIN_GOLPES, config.SEGUIMIENTO_MAX_PERDIDOS,
                      umbral_alta=config.UMBRAL_DETECCION, umbral_baja=config.UMBRAL_SEGUIMIENTO)

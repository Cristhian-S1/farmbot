"""Seguimiento de frutos entre cuadros: da a cada tomate un número que se mantiene mientras se ve."""
from .movimiento import estimar_desplazamiento
from .rastreador import Rastreador, Seguido

__all__ = ["Rastreador", "Seguido", "estimar_desplazamiento"]

"""Propuesta de transporte, no conectada a la API ni al solver.

Un paso solo representa una actualización realmente observada; None indica
información no disponible, nunca un cero inferido de una instantánea.
"""
from typing import Literal, TypedDict


class VecinoUsado(TypedDict):
    nodo: int  # 0-based
    coeficiente_S: float
    voltaje_usado_V: float
    origen: Literal["actual", "anterior"]


class PasoSOR(TypedDict):
    iteracion: int  # 1-based
    nodo: int  # 0-based, también identifica la ecuación
    omega: float  # suministrado/efectivo, no optimizado
    voltaje_antes_V: float
    voltaje_despues_V: float
    gauss_seidel_V: float  # punto sin relajación
    diagonal_S: float
    b_A: float
    vecinos: list[VecinoUsado] | None  # None: detalle no observado

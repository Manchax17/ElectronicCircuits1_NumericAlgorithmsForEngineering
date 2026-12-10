"""Capa 4: métodos iterativos y tipos compartidos."""

from .analizador import generar_conclusion, trabajo_equivalente
from .comparador import ComparacionMetodos, FilaComparacion, comparar_metodos
from .equivalentes import EquivalenteRed, equivalente_norton, equivalente_thevenin
from .gauss_seidel import gauss_seidel
from .jacobi import jacobi
from .omega import omega_optimo, radio_espectral_jacobi
from .modificaciones import EstimacionRama, VerificacionRama, estimar_rama, verificar_rama
from .seleccion_omega import (
    HipotesisYoung,
    SeleccionOmega,
    comprobar_hipotesis_young,
    seleccionar_omega_sor,
    seleccionar_omega_ssor,
)
from .sor import sor
from .ssor import ssor
from .tipos import MatrizDispersa, ResultadoSolucion

__all__ = [
    "MatrizDispersa",
    "ResultadoSolucion",
    "FilaComparacion",
    "ComparacionMetodos",
    "comparar_metodos",
    "EquivalenteRed",
    "equivalente_thevenin",
    "equivalente_norton",
    "EstimacionRama",
    "VerificacionRama",
    "estimar_rama",
    "verificar_rama",
    "HipotesisYoung",
    "SeleccionOmega",
    "comprobar_hipotesis_young",
    "seleccionar_omega_sor",
    "seleccionar_omega_ssor",
    "gauss_seidel",
    "generar_conclusion",
    "trabajo_equivalente",
    "jacobi",
    "omega_optimo",
    "radio_espectral_jacobi",
    "sor",
    "ssor",
]

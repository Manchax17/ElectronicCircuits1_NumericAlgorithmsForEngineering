"""Capa 3 — Traducción: netlist ↔ sistema disperso ``G·V = b`` y vector solución ↔ formato interpretable."""

from .constructor_sistema import construir_sistema, sistema_a_densa
from .conversion_resultados import (
    grilla_a_potenciales,
    potenciales_a_grilla,
    potenciales_por_nodo,
)
from .estructura import (
    a_indice,
    describir_netlist,
    ecuaciones_nodales,
    huella_netlist,
    nodo_de_falla,
)
from .generador_mallas import (
    FUENTE_V,
    R_ENLACE_OHM,
    R_FUGA_OHM,
    R_SERIE_OHM,
    TAMANO_MAXIMO,
    generar_malla,
    generar_malla_unificada,
)
from .mediciones import ErrorMediciones, Medicion, Mediciones, leer_mediciones_csv
from .netlist_reader import (
    ErrorNetlist,
    FuenteCorriente,
    FuenteTension,
    GeometriaMalla,
    Netlist,
    Resistencia,
    leer_netlist,
)

__all__ = [
    "FUENTE_V",
    "R_ENLACE_OHM",
    "R_FUGA_OHM",
    "R_SERIE_OHM",
    "TAMANO_MAXIMO",
    "ErrorMediciones",
    "ErrorNetlist",
    "FuenteCorriente",
    "FuenteTension",
    "GeometriaMalla",
    "Medicion",
    "Mediciones",
    "Netlist",
    "Resistencia",
    "a_indice",
    "construir_sistema",
    "describir_netlist",
    "ecuaciones_nodales",
    "generar_malla",
    "generar_malla_unificada",
    "huella_netlist",
    "nodo_de_falla",
    "grilla_a_potenciales",
    "leer_mediciones_csv",
    "leer_netlist",
    "potenciales_a_grilla",
    "potenciales_por_nodo",
    "sistema_a_densa",
]

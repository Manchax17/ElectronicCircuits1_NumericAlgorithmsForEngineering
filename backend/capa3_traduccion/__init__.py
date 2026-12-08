"""Capa 3 — Traducción: netlist ↔ sistema disperso ``G·V = b`` y vector solución ↔ formato interpretable."""

from .candidatas import (
    TIPO_DRENAJE,
    TIPO_INTERCONEXION,
    Cambio,
    Candidata,
    candidata_rama,
    candidatas_drenaje,
    siguiente_nombre_resistencia,
)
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
    "TIPO_DRENAJE",
    "TIPO_INTERCONEXION",
    "Cambio",
    "Candidata",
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
    "candidata_rama",
    "candidatas_drenaje",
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
    "siguiente_nombre_resistencia",
    "sistema_a_densa",
]

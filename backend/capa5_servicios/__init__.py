"""Capa 5 — Servicios: semáforo, exportación CSV, series de convergencia y evaluación de soluciones."""

from .exportador import COLUMNAS, exportar_csv
from .solucion import (
    RESULTADO_ENCONTRADA,
    RESULTADO_SIN_SOLUCION,
    UMBRAL_RESIDUAL,
    advertencias,
    corriente_fuente,
    corriente_rama,
    diferencias_vecinos,
    evaluar_candidata,
    max_diferencia_vecinos,
    nodos_criticos,
    resumen_simulacion,
    seleccionar,
    sugerir_valores_drenaje,
)
from .semaforo import (
    COLORES,
    UMBRAL_ALERTA,
    UMBRAL_PELIGRO,
    clasificar_nodos,
    estado_semaforo,
    porcentaje_limite,
    veredicto,
)
from .series import PISO_LOG, serie_logaritmica, series_convergencia

__all__ = [
    "COLORES",
    "COLUMNAS",
    "PISO_LOG",
    "RESULTADO_ENCONTRADA",
    "RESULTADO_SIN_SOLUCION",
    "UMBRAL_ALERTA",
    "UMBRAL_PELIGRO",
    "UMBRAL_RESIDUAL",
    "advertencias",
    "clasificar_nodos",
    "corriente_fuente",
    "corriente_rama",
    "diferencias_vecinos",
    "estado_semaforo",
    "evaluar_candidata",
    "exportar_csv",
    "max_diferencia_vecinos",
    "nodos_criticos",
    "porcentaje_limite",
    "resumen_simulacion",
    "seleccionar",
    "serie_logaritmica",
    "series_convergencia",
    "sugerir_valores_drenaje",
    "veredicto",
]

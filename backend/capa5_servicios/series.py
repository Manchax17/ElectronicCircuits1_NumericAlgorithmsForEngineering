"""
Capa 5 — Servicios: series de convergencia para la gráfica logarítmica.

El ``historial`` de cada método es la variación ``max|V^(k+1) - V^k|`` por
iteración. En escala logarítmica un 0 (o un valor negativo) no se puede
dibujar: rompe la curva o hace fallar la librería de gráficas. Aquí se
reemplaza por un piso positivo, de modo que las 4 curvas se superponen sin
huecos.

Rol responsable: especialista de datos y servicios.
"""

from __future__ import annotations

import math

PISO_LOG = 1e-16
MAX_PUNTOS = 600


def serie_logaritmica(historial: list[float], piso: float = PISO_LOG, max_puntos: int = MAX_PUNTOS) -> dict:
    """Convierte un historial en ``{"x": [iteraciones], "y": [valores > 0]}``.

    - ``x`` empieza en 1 (la primera iteración).
    - Valores ≤ 0 o no finitos se sustituyen por ``piso``.
    - Si hay más de ``max_puntos`` iteraciones se submuestrea de forma
      uniforme, conservando siempre la primera y la última.
    """
    if piso <= 0:
        raise ValueError("El piso de la escala logarítmica debe ser positivo.")
    total = len(historial)
    if total > max_puntos > 1:
        paso = (total - 1) / (max_puntos - 1)
        indices = sorted({round(k * paso) for k in range(max_puntos)})
    else:
        indices = list(range(total))

    x, y = [], []
    for i in indices:
        valor = historial[i]
        if not (isinstance(valor, (int, float)) and math.isfinite(valor)) or valor <= 0:
            valor = piso
        x.append(i + 1)
        y.append(max(float(valor), piso))
    return {"x": x, "y": y}


def series_convergencia(historiales: dict[str, list[float]], piso: float = PISO_LOG) -> dict[str, dict]:
    """Aplica :func:`serie_logaritmica` a cada método: ``{metodo: {"x", "y"}}``."""
    return {metodo: serie_logaritmica(h, piso) for metodo, h in historiales.items()}

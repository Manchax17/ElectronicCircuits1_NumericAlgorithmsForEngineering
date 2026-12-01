"""Validación y operaciones comunes para los métodos iterativos."""

from .tipos import MatrizDispersa


def validar_sistema(
    matriz: MatrizDispersa,
    tolerancia: float,
    max_iteraciones: int,
) -> None:
    """Valida dimensiones, tolerancia, iteraciones y diagonal del sistema."""
    n = matriz.n
    if len(matriz.diagonal) != n or len(matriz.vecinos) != n or len(matriz.b) != n:
        raise ValueError("Las longitudes de diagonal, vecinos y b deben coincidir con n")
    if tolerancia <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero")
    if max_iteraciones < 1:
        raise ValueError("max_iteraciones debe ser al menos 1")
    if any(valor == 0 for valor in matriz.diagonal):
        raise ValueError("Ningún elemento de la diagonal puede ser cero")


def residual_max(matriz: MatrizDispersa, v: list[float]) -> float:
    """Calcula ``||b - G·V||∞`` recorriendo la diagonal y sus vecinos."""
    return max(
        (
            abs(
                matriz.b[i]
                - matriz.diagonal[i] * v[i]
                - sum(valor * v[j] for j, valor in matriz.vecinos[i])
            )
            for i in range(matriz.n)
        ),
        default=0.0,
    )

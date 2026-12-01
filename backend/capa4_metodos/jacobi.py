"""Método iterativo de Jacobi para sistemas dispersos."""

from time import perf_counter

from .tipos import MatrizDispersa, ResultadoSolucion
from .utilidades import residual_max, validar_sistema


def jacobi(
    matriz: MatrizDispersa,
    tolerancia: float,
    omega: float,
    max_iteraciones: int,
) -> ResultadoSolucion:
    """Resuelve ``G·V=b`` mediante Jacobi.

    Actualiza ``V_i^(k+1) = (b_i - Σ[j≠i] G_ij V_j^k) / G_ii`` usando solo
    los potenciales anteriores. Se detiene cuando
    ``max_i |V_i^(k+1) - V_i^k| < tolerancia`` o al alcanzar
    ``max_iteraciones``. ``omega`` se recibe y se ignora.
    """
    validar_sistema(matriz, tolerancia, max_iteraciones)
    inicio = perf_counter()
    potenciales = [0.0] * matriz.n
    historial: list[float] = []
    convergio = False

    for _ in range(max_iteraciones):
        nuevos = [
            (
                matriz.b[i]
                - sum(valor * potenciales[j] for j, valor in matriz.vecinos[i])
            )
            / matriz.diagonal[i]
            for i in range(matriz.n)
        ]
        variacion = max(
            (abs(nuevos[i] - potenciales[i]) for i in range(matriz.n)),
            default=0.0,
        )
        historial.append(variacion)
        potenciales = nuevos
        if variacion < tolerancia:
            convergio = True
            break

    residual = residual_max(matriz, potenciales)
    tiempo_s = perf_counter() - inicio
    return ResultadoSolucion(
        potenciales=potenciales,
        iteraciones=len(historial),
        tiempo_s=tiempo_s,
        convergio=convergio,
        residual_max=residual,
        historial=historial,
    )

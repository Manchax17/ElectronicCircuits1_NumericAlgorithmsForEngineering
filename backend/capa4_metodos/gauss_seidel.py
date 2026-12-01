"""Método iterativo de Gauss-Seidel para sistemas dispersos."""

from time import perf_counter

from .tipos import MatrizDispersa, ResultadoSolucion
from .utilidades import residual_max, validar_sistema


def gauss_seidel(
    matriz: MatrizDispersa,
    tolerancia: float,
    omega: float,
    max_iteraciones: int,
) -> ResultadoSolucion:
    """Resuelve ``G·V=b`` mediante Gauss-Seidel.

    Actualiza ``V_i^(k+1) = (b_i - Σ[j<i] G_ij V_j^(k+1)
    - Σ[j>i] G_ij V_j^k) / G_ii`` en el sitio, usando los potenciales nuevos
    para ``j < i``. Se detiene cuando
    ``max_i |V_i^(k+1) - V_i^k| < tolerancia`` o al alcanzar
    ``max_iteraciones``. ``omega`` se recibe y se ignora.
    """
    validar_sistema(matriz, tolerancia, max_iteraciones)
    inicio = perf_counter()
    potenciales = [0.0] * matriz.n
    historial: list[float] = []
    convergio = False

    for _ in range(max_iteraciones):
        anteriores = potenciales.copy()
        for i in range(matriz.n):
            suma_vecinos = sum(
                valor * potenciales[j] for j, valor in matriz.vecinos[i]
            )
            potenciales[i] = (matriz.b[i] - suma_vecinos) / matriz.diagonal[i]

        variacion = max(
            (abs(potenciales[i] - anteriores[i]) for i in range(matriz.n)),
            default=0.0,
        )
        historial.append(variacion)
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

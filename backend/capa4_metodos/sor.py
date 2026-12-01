"""Método SOR para sistemas dispersos."""

from time import perf_counter

from .tipos import MatrizDispersa, ResultadoSolucion
from .utilidades import residual_max, validar_omega, validar_sistema


def sor(
    matriz: MatrizDispersa,
    tolerancia: float,
    omega: float,
    max_iteraciones: int,
) -> ResultadoSolucion:
    """Resuelve ``G·V=b`` mediante sobrerrelajación sucesiva (SOR).

    La actualización en el sitio es ``V_i ← (1-omega)V_i + omega
    (b_i - Σ[j≠i] G_ij V_j) / G_ii``; los vecinos con ``j < i`` ya contienen
    el potencial nuevo. Se detiene cuando
    ``max_i |V_i^(k+1) - V_i^k| < tolerancia`` o al alcanzar
    ``max_iteraciones``. Se exige ``0 < omega < 2``.
    """
    validar_sistema(matriz, tolerancia, max_iteraciones)
    validar_omega(omega)
    inicio = perf_counter()
    potenciales = [0.0] * matriz.n
    historial: list[float] = []
    convergio = False

    for _ in range(max_iteraciones):
        variacion = 0.0
        for i in range(matriz.n):
            viejo = potenciales[i]
            suma_vecinos = sum(
                valor * potenciales[j] for j, valor in matriz.vecinos[i]
            )
            gauss_seidel = (matriz.b[i] - suma_vecinos) / matriz.diagonal[i]
            potenciales[i] = (1.0 - omega) * viejo + omega * gauss_seidel
            variacion = max(variacion, abs(potenciales[i] - viejo))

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

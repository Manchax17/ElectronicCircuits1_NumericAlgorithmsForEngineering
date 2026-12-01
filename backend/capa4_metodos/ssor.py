"""Método SSOR para sistemas dispersos."""

from time import perf_counter

from .tipos import MatrizDispersa, ResultadoSolucion
from .utilidades import residual_max, validar_omega, validar_sistema


def ssor(
    matriz: MatrizDispersa,
    tolerancia: float,
    omega: float,
    max_iteraciones: int,
) -> ResultadoSolucion:
    """Resuelve ``G·V=b`` con barridas SOR simétricas.

    Cada iteración completa aplica en el sitio una barrida hacia adelante
    (``i=0..n-1``) y una hacia atrás (``i=n-1..0``), ambas con
    ``V_i ← (1-omega)V_i + omega (b_i - Σ[j≠i] G_ij V_j) / G_ii``. Se detiene
    cuando ``max_i |V_i^(k+1)-V_i^k| < tolerancia`` o al alcanzar
    ``max_iteraciones``. Se exige ``0 < omega < 2``.

    El trabajo equivalente es ``2*iteraciones``, pues cada iteración completa
    contiene dos barridas; el analizador calculará esa métrica más adelante.
    """
    validar_sistema(matriz, tolerancia, max_iteraciones)
    validar_omega(omega)
    inicio = perf_counter()
    potenciales = [0.0] * matriz.n
    historial: list[float] = []
    convergio = False

    for _ in range(max_iteraciones):
        iniciales = potenciales.copy()
        for indices in (range(matriz.n), range(matriz.n - 1, -1, -1)):
            for i in indices:
                viejo = potenciales[i]
                suma_vecinos = sum(
                    valor * potenciales[j] for j, valor in matriz.vecinos[i]
                )
                gauss_seidel = (matriz.b[i] - suma_vecinos) / matriz.diagonal[i]
                potenciales[i] = (1.0 - omega) * viejo + omega * gauss_seidel

        variacion = max(
            (abs(potenciales[i] - iniciales[i]) for i in range(matriz.n)),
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

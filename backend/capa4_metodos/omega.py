"""Estimación espectral y selección automática de omega para SOR y SSOR."""

from math import sqrt


def radio_espectral_jacobi(
    matriz,
    max_iteraciones: int = 1000,
    tolerancia: float = 1e-10,
) -> float:
    """Estima el radio espectral de la matriz de iteración de Jacobi.

    Usa iteración de potencias sobre ``B_J²`` y devuelve la raíz cuadrada
    del autovalor dominante estimado. Aplicar dos veces
    ``B_J v = -D⁻¹(L+U)v`` evita la oscilación entre autovalores dominantes
    de igual magnitud y signo opuesto.

    Raises:
        ValueError: si la matriz tiene una diagonal nula, o los controles de
            iteración no son positivos.
    """
    if max_iteraciones < 1:
        raise ValueError("max_iteraciones debe ser al menos 1")
    if tolerancia <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero")

    n = matriz.n
    if n == 0:
        return 0.0
    if any(valor == 0 for valor in matriz.diagonal):
        raise ValueError("Ningún elemento de la diagonal puede ser cero")
    if not any(matriz.vecinos):
        return 0.0

    vector = [1.0 + 0.01 * i for i in range(n)]
    norma = sqrt(sum(valor * valor for valor in vector))
    vector = [valor / norma for valor in vector]

    def aplicar_b_j(v: list[float]) -> list[float]:
        return [
            -sum(coeficiente * v[j] for j, coeficiente in fila)
            / matriz.diagonal[i]
            for i, fila in enumerate(matriz.vecinos)
        ]

    estimacion_previa = None
    for _ in range(max_iteraciones):
        transformado = aplicar_b_j(aplicar_b_j(vector))
        estimacion = sqrt(sum(valor * valor for valor in transformado))
        if estimacion == 0.0:
            return 0.0

        vector = [valor / estimacion for valor in transformado]
        if (
            estimacion_previa is not None
            and abs(estimacion - estimacion_previa) < tolerancia
        ):
            return sqrt(estimacion)
        estimacion_previa = estimacion

    return sqrt(estimacion_previa)


def omega_optimo(matriz) -> float:
    """Calcula omega por la fórmula de Young para SOR y SSOR.

    La fórmula de Young, ``2 / (1 + sqrt(1-rho²))``, se aplica bajo la
    hipótesis de ordenamiento consistente. Se usa el mismo omega para SOR y
    SSOR. En las mallas 3x3, 10x10 y 20x20 medidas, mantenerlo sin amortiguar
    para SSOR dio menor trabajo equivalente que reducirlo con un factor
    empírico. El radio se limita a 0.999999 para proteger la raíz y el
    resultado se recorta al intervalo [1.0, 1.95].
    """
    rho = min(radio_espectral_jacobi(matriz), 0.999999)
    if rho == 0.0:
        return 1.0
    omega = 2.0 / (1.0 + sqrt(1.0 - rho * rho))
    return min(1.95, max(1.0, omega))

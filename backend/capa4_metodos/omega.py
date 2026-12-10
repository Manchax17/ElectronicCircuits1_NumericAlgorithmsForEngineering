"""Estimación espectral y selección automática de omega para SOR y SSOR.

Optimización de rendimiento (caché de ρ): no altera el resultado matemático.
Ver ``odd/tasks/optimizar-omega-conclusiones.md``. El radio espectral depende
sólo de la matriz y de los parámetros de la iteración de potencias, así que se
memoriza por huella; las llamadas repetidas (SOR y SSOR anidada, equivalentes,
modificaciones) devuelven el mismo valor sin recalcular.
"""

import hashlib
import threading
from math import sqrt

# Cota de entradas memorizadas. Cada petición HTTP arma matrices nuevas, así que
# la caché no puede crecer sin techo. Guardamos sólo el resumen, no la matriz.
_MAX_CACHE = 16
_cache: dict[bytes, float] = {}
_cache_lock = threading.Lock()


def limpiar_cache_espectral() -> None:
    """Vacía la caché de radios espectrales (para pruebas y diagnósticos)."""
    with _cache_lock:
        _cache.clear()


def _huella_espectral(matriz, max_iteraciones: int, tolerancia: float) -> bytes:
    """Resumen estable de lo que determina el radio espectral.

    Incluye la diagonal, los acoplamientos y los parámetros de la iteración:
    dos matrices distintas nunca comparten entrada, así que no hay resultados
    obsoletos cuando ``modificaciones`` o ``equivalentes`` arman matrices nuevas.
    """
    crudo = repr(
        (
            matriz.n,
            tuple(matriz.diagonal),
            tuple(tuple(fila) for fila in matriz.vecinos),
            max_iteraciones,
            float(tolerancia),
        )
    )
    return hashlib.blake2b(crudo.encode("utf-8"), digest_size=16).digest()


def _estimar_rho(matriz, max_iteraciones: int, tolerancia: float) -> float:
    """Iteración de potencias sobre B_J² sobre la estructura dispersa."""
    n = matriz.n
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

    huella = _huella_espectral(matriz, max_iteraciones, tolerancia)
    with _cache_lock:
        memorizado = _cache.get(huella)
    if memorizado is not None:
        return memorizado

    rho = _estimar_rho(matriz, max_iteraciones, tolerancia)

    with _cache_lock:
        _cache[huella] = rho
        while len(_cache) > _MAX_CACHE:
            _cache.pop(next(iter(_cache)))
    return rho


def omega_optimo(matriz, rho: float | None = None) -> float:
    """Calcula omega por la fórmula de Young para SOR y SSOR.

    La fórmula de Young, ``2 / (1 + sqrt(1-rho²))``, se aplica bajo la
    hipótesis de ordenamiento consistente. Se usa el mismo omega para SOR y
    SSOR. En las mallas 3x3, 10x10 y 20x20 medidas, mantenerlo sin amortiguar
    para SSOR dio menor trabajo equivalente que reducirlo con un factor
    empírico. El radio se limita a 0.999999 para proteger la raíz y el
    resultado se recorta al intervalo [1.0, 1.95].

    ``rho`` permite reutilizar un radio ya calculado por
    ``comprobar_hipotesis_young`` y evitar una segunda estimación idéntica.

    Nota: el valor devuelto es una sugerencia bajo las hipótesis de Young, no
    un óptimo global; si la matriz no las cumple, la selección cae al barrido.
    """
    if rho is None:
        rho = radio_espectral_jacobi(matriz)
    rho = min(rho, 0.999999)
    if rho == 0.0:
        return 1.0
    omega = 2.0 / (1.0 + sqrt(1.0 - rho * rho))
    return min(1.95, max(1.0, omega))

"""Equivalentes de Thévenin y Norton para sistemas nodales dispersos."""

from dataclasses import dataclass
from math import isfinite

from .omega import omega_optimo
from .sor import sor
from .tipos import MatrizDispersa


@dataclass
class EquivalenteRed:
    """Equivalentes entre dos terminales, con el segundo opcionalmente a GND.

    Las unidades de salida son las de G y b: con G en S y b en A, ``vth``
    está en V, ``rth`` y ``r_norton`` en ohmios e ``i_norton`` en A.
    """

    terminal_a: int
    terminal_b: int | None
    vth: float
    rth: float
    i_norton: float
    r_norton: float
    convergio: bool
    residual_max: float


def equivalente_thevenin(
    matriz: MatrizDispersa,
    terminal_a: int,
    terminal_b: int | None = None,
    tolerancia: float = 1e-10,
    max_iteraciones: int = 100000,
) -> EquivalenteRed:
    """Calcula Thévenin resolviendo dos sistemas con SOR.

    ``terminal_a`` y ``terminal_b`` usan índices desde cero; ``None`` indica
    GND. Para desactivar las fuentes se pone ``b`` a cero y se conserva el
    mismo ``G``, porque la resistencia serie de las fuentes ya está en su
    diagonal. La resistencia se obtiene inyectando una unidad de corriente en
    ``terminal_a`` y retirándola por ``terminal_b`` cuando existe.

    Las unidades de salida son las de G y b: con G en S y b en A, ``vth``
    está en V, ``rth`` y ``r_norton`` en ohmios e ``i_norton`` en A.

    Raises:
        ValueError: si los terminales son inválidos, ``rth`` no es positiva y
            finita, o alguna de las dos resoluciones no converge.
    """
    n = matriz.n
    if terminal_a < 0 or terminal_a >= n:
        raise ValueError("terminal_a está fuera de rango")
    if terminal_b is not None:
        if terminal_b < 0 or terminal_b >= n:
            raise ValueError("terminal_b está fuera de rango")
        if terminal_a == terminal_b:
            raise ValueError("terminal_a y terminal_b no pueden ser iguales")

    omega = omega_optimo(matriz)
    resultado_tension = sor(matriz, tolerancia, omega, max_iteraciones)
    if not resultado_tension.convergio:
        raise ValueError("La resolución para vth no convergió")

    def tension_entre(potenciales: list[float]) -> float:
        if terminal_b is None:
            return potenciales[terminal_a]
        return potenciales[terminal_a] - potenciales[terminal_b]

    vth = tension_entre(resultado_tension.potenciales)

    corriente_prueba = [0.0] * n
    corriente_prueba[terminal_a] = 1.0
    if terminal_b is not None:
        corriente_prueba[terminal_b] = -1.0
    matriz_prueba = MatrizDispersa(
        n=matriz.n,
        diagonal=matriz.diagonal,
        vecinos=matriz.vecinos,
        b=corriente_prueba,
    )
    resultado_resistencia = sor(
        matriz_prueba, tolerancia, omega, max_iteraciones
    )
    if not resultado_resistencia.convergio:
        raise ValueError("La resolución para rth no convergió")

    rth = tension_entre(resultado_resistencia.potenciales)
    if not isfinite(rth) or rth <= 0.0:
        raise ValueError("rth debe ser un valor finito mayor que cero")

    i_norton = vth / rth
    return EquivalenteRed(
        terminal_a=terminal_a,
        terminal_b=terminal_b,
        vth=vth,
        rth=rth,
        i_norton=i_norton,
        r_norton=rth,
        convergio=True,
        residual_max=max(
            resultado_tension.residual_max,
            resultado_resistencia.residual_max,
        ),
    )


def equivalente_norton(equivalente: EquivalenteRed) -> tuple[float, float]:
    """Devuelve ``(i_norton, r_norton)`` del equivalente calculado."""
    return equivalente.i_norton, equivalente.r_norton

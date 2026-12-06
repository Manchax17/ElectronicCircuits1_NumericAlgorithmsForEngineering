"""Estimación y verificación de ramas resistivas añadidas a una red."""

from dataclasses import dataclass
from math import isfinite

from .omega import omega_optimo
from .sor import sor
from .tipos import MatrizDispersa
from .equivalentes import EquivalenteRed


@dataclass
class EstimacionRama:
    """Estimación local de tensión, corriente, potencia y reducción de una rama."""

    rd: float
    vnuevo: float
    corriente_rd: float
    potencia_rd: float
    reduccion_porcentual: float | None


@dataclass
class VerificacionRama:
    """Resultado de resolver la red completa después de añadir una rama."""

    vnuevo_real: float
    error_estimacion: float | None
    potenciales: list[float]
    max_potencial: float
    max_diferencia_vecinos: float
    convergio: bool
    iteraciones: int
    omega_efectivo: float
    residual_max: float


def _validar_rd(rd: float) -> None:
    """Exige una resistencia de rama finita y positiva."""
    if not isfinite(rd) or rd <= 0.0:
        raise ValueError("rd debe ser un valor finito mayor que cero")


def estimar_rama(equivalente: EquivalenteRed, rd: float) -> EstimacionRama:
    """Estima localmente una resistencia conectada entre terminales equivalentes.

    ``rd`` usa las mismas unidades de resistencia que ``1/G``; por ejemplo,
    con ``G`` en S, ``rd`` está en ohmios. Esta estimación local es exacta para
    el voltaje de los terminales, pero no determina los potenciales de los
    demás nodos; para verificarlos existe :func:`verificar_rama`.

    Raises:
        ValueError: si ``rd`` no es finita o no es mayor que cero.
    """
    _validar_rd(rd)
    vnuevo = equivalente.vth * rd / (equivalente.rth + rd)
    corriente_rd = vnuevo / rd
    potencia_rd = vnuevo**2 / rd
    reduccion_porcentual = (
        None
        if equivalente.vth == 0.0
        else 100.0 * (abs(equivalente.vth) - abs(vnuevo)) / abs(equivalente.vth)
    )
    return EstimacionRama(
        rd=rd,
        vnuevo=vnuevo,
        corriente_rd=corriente_rd,
        potencia_rd=potencia_rd,
        reduccion_porcentual=reduccion_porcentual,
    )


def verificar_rama(
    matriz: MatrizDispersa,
    terminal_a: int,
    terminal_b: int | None = None,
    rd: float | None = None,
    tolerancia: float = 1e-10,
    max_iteraciones: int = 100000,
    vnuevo_estimado: float | None = None,
) -> VerificacionRama:
    """Resuelve la red completa tras estampar una rama resistiva.

    ``rd`` usa las mismas unidades de resistencia que ``1/G``; por ejemplo,
    con ``G`` en S, ``rd`` está en ohmios. Se copia la diagonal, los vecinos y
    ``b`` antes de modificar la matriz. Si se proporciona ``vnuevo_estimado``,
    se informa el error absoluto frente al voltaje calculado en la red completa.

    Raises:
        ValueError: si los terminales o ``rd`` son inválidos, falta ``rd`` o
            SOR no converge dentro del máximo de iteraciones.
    """
    n = matriz.n
    if terminal_a < 0 or terminal_a >= n:
        raise ValueError("terminal_a está fuera de rango")
    if terminal_b is not None:
        if terminal_b < 0 or terminal_b >= n:
            raise ValueError("terminal_b está fuera de rango")
        if terminal_a == terminal_b:
            raise ValueError("terminal_a y terminal_b no pueden ser iguales")
    if rd is None:
        raise ValueError("rd es obligatoria")
    _validar_rd(rd)

    conductancia_rama = 1.0 / rd
    diagonal = matriz.diagonal.copy()
    vecinos = [list(fila) for fila in matriz.vecinos]
    diagonal[terminal_a] += conductancia_rama

    if terminal_b is not None:
        diagonal[terminal_b] += conductancia_rama
        for origen, destino in (
            (terminal_a, terminal_b),
            (terminal_b, terminal_a),
        ):
            for indice, par in enumerate(vecinos[origen]):
                vecino, valor = par
                if vecino == destino:
                    vecinos[origen][indice] = (vecino, valor - conductancia_rama)
                    break
            else:
                vecinos[origen].append((destino, -conductancia_rama))

    matriz_modificada = MatrizDispersa(
        n=n,
        diagonal=diagonal,
        vecinos=vecinos,
        b=matriz.b.copy(),
    )
    omega = omega_optimo(matriz_modificada)
    resultado = sor(matriz_modificada, tolerancia, omega, max_iteraciones)
    if not resultado.convergio:
        raise ValueError("La resolución de la red modificada no convergió")

    potenciales = resultado.potenciales
    vnuevo_real = (
        potenciales[terminal_a]
        if terminal_b is None
        else potenciales[terminal_a] - potenciales[terminal_b]
    )
    error_estimacion = (
        None
        if vnuevo_estimado is None
        else abs(vnuevo_real - vnuevo_estimado)
    )
    max_diferencia_vecinos = max(
        (
            abs(potenciales[i] - potenciales[j])
            for i, fila in enumerate(vecinos)
            for j, _ in fila
        ),
        default=0.0,
    )

    return VerificacionRama(
        vnuevo_real=vnuevo_real,
        error_estimacion=error_estimacion,
        potenciales=potenciales,
        max_potencial=max(potenciales, default=0.0),
        max_diferencia_vecinos=max_diferencia_vecinos,
        convergio=resultado.convergio,
        iteraciones=resultado.iteraciones,
        omega_efectivo=omega,
        residual_max=resultado.residual_max,
    )

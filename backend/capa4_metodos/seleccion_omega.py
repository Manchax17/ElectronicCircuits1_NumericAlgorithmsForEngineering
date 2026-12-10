"""Comprobación de Young y selección experimental de omega para SOR y SSOR."""

from dataclasses import dataclass
from time import perf_counter
from typing import Literal

from .omega import omega_optimo, radio_espectral_jacobi
from .sor import sor
from .ssor import ssor
from .tipos import MatrizDispersa
from .utilidades import validar_omega


@dataclass
class HipotesisYoung:
    """Estado de las hipótesis necesarias para justificar la fórmula de Young."""

    simetrica: bool
    diagonal_positiva: bool
    ordenacion_consistente: bool
    rho: float
    rho_menor_que_uno: bool
    justificada: bool
    motivo: str


@dataclass
class SeleccionOmega:
    """Omega sugerido y efectivo junto con el costo de su selección."""

    metodo: Literal["sor", "ssor"]
    omega_sugerido: float
    omega_efectivo: float
    estrategia: Literal["young", "barrido", "semilla_ssor"]
    hipotesis: HipotesisYoung
    evaluaciones: list[tuple[float, int | None]]
    tiempo_seleccion_s: float


def comprobar_hipotesis_young(matriz: MatrizDispersa) -> HipotesisYoung:
    """Comprueba simetría, diagonal positiva, ordenación consistente y ``rho < 1``.

    La ordenación se comprueba por componentes conexas mediante un recorrido
    iterativo, asignando niveles enteros conforme al orden de los índices.
    """
    n = matriz.n
    simetrica = True
    for i, fila in enumerate(matriz.vecinos):
        for j, g in fila:
            if not any(
                i == vecino
                and abs(g - g2) <= 1e-12 * max(1.0, abs(g))
                for vecino, g2 in matriz.vecinos[j]
            ):
                simetrica = False
                break
        if not simetrica:
            break

    diagonal_positiva = all(valor > 0.0 for valor in matriz.diagonal)

    niveles: list[int | None] = [None] * n
    ordenacion_consistente = True
    for inicio in range(n):
        if niveles[inicio] is not None:
            continue
        niveles[inicio] = 0
        pendientes = [inicio]
        while pendientes and ordenacion_consistente:
            i = pendientes.pop()
            nivel_i = niveles[i]
            for j, _ in matriz.vecinos[i]:
                nivel_esperado = nivel_i + 1 if j > i else nivel_i - 1
                if niveles[j] is None:
                    niveles[j] = nivel_esperado
                    pendientes.append(j)
                elif niveles[j] != nivel_esperado:
                    ordenacion_consistente = False
                    break
        if not ordenacion_consistente:
            break

    try:
        rho = radio_espectral_jacobi(matriz)
    except ValueError:
        if not any(valor == 0.0 for valor in matriz.diagonal):
            raise
        # Con diagonal nula el radio no está definido; infinito deja explícita
        # la hipótesis fallida y permite devolver el informe completo.
        rho = float("inf")
    rho_menor_que_uno = rho < 1.0
    justificada = (
        simetrica
        and diagonal_positiva
        and ordenacion_consistente
        and rho_menor_que_uno
    )
    if not simetrica:
        motivo = "La matriz no es simétrica."
    elif not diagonal_positiva:
        motivo = "La diagonal no es estrictamente positiva."
    elif not ordenacion_consistente:
        motivo = "El orden de los nodos no es consistente."
    elif not rho_menor_que_uno:
        motivo = "El radio espectral de Jacobi no es menor que uno."
    else:
        motivo = "Se cumplen las cuatro hipótesis de Young."

    return HipotesisYoung(
        simetrica=simetrica,
        diagonal_positiva=diagonal_positiva,
        ordenacion_consistente=ordenacion_consistente,
        rho=rho,
        rho_menor_que_uno=rho_menor_que_uno,
        justificada=justificada,
        motivo=motivo,
    )


def _rejilla_inicial() -> list[float]:
    """Devuelve la rejilla común de omega desde 1.0 hasta 1.9."""
    return [round(1.0 + 0.1 * indice, 10) for indice in range(10)]


def _elegir_mejor(
    evaluaciones: list[tuple[float, int | None]],
) -> tuple[float, int] | None:
    """Elige el menor costo convergente y desempata por omega menor."""
    convergentes = [
        (omega, barridos)
        for omega, barridos in evaluaciones
        if barridos is not None
    ]
    if not convergentes:
        return None
    return min(convergentes, key=lambda resultado: (resultado[1], resultado[0]))


def _evaluar_omega(
    solver,
    matriz: MatrizDispersa,
    omega: float,
    tolerancia_barrido: float,
    max_iteraciones_barrido: int,
    barridos_por_iteracion: int,
) -> tuple[float, int | None]:
    """Ejecuta un solver y registra barridos o ``None`` si no converge."""
    resultado = solver(
        matriz, tolerancia_barrido, omega, max_iteraciones_barrido
    )
    costo = (
        barridos_por_iteracion * resultado.iteraciones
        if resultado.convergio
        else None
    )
    return omega, costo


def _refinar_barrido(
    solver,
    matriz: MatrizDispersa,
    evaluaciones: list[tuple[float, int | None]],
    tolerancia_barrido: float,
    max_iteraciones_barrido: int,
    refinamientos: int,
    barridos_por_iteracion: int,
) -> float:
    """Refina alrededor del mejor omega convergente y devuelve su valor."""
    mejor = _elegir_mejor(evaluaciones)
    if mejor is None:
        raise ValueError("Ningún valor de omega convergió durante el barrido")

    paso = 0.05
    for _ in range(refinamientos):
        centro = mejor[0]
        for candidato in (centro - paso, centro + paso):
            if 0.05 <= candidato <= 1.95:
                evaluaciones.append(
                    _evaluar_omega(
                        solver,
                        matriz,
                        candidato,
                        tolerancia_barrido,
                        max_iteraciones_barrido,
                        barridos_por_iteracion,
                    )
                )
        mejor = _elegir_mejor(evaluaciones)
        if mejor is None:
            raise ValueError("Ningún valor de omega convergió durante el barrido")
        paso /= 2.0
    return mejor[0]


def seleccionar_omega_sor(
    matriz: MatrizDispersa,
    omega_manual: float | None = None,
    tolerancia_barrido: float = 1e-6,
    max_iteraciones_barrido: int = 5000,
    refinamientos: int = 3,
) -> SeleccionOmega:
    """Sugiere omega para SOR mediante Young o un barrido medido.

    Si se entrega ``omega_manual``, se valida y se conserva como valor
    efectivo, mientras que ``omega_sugerido`` se calcula independientemente.
    El tiempo medido incluye la comprobación de hipótesis y toda la selección.
    """
    inicio = perf_counter()
    if omega_manual is not None:
        validar_omega(omega_manual)
    hipotesis = comprobar_hipotesis_young(matriz)
    evaluaciones: list[tuple[float, int | None]] = []

    if hipotesis.justificada:
        # Se reutiliza el ρ ya estimado por la comprobación de hipótesis: evita
        # una segunda iteración de potencias idéntica (optimización de
        # rendimiento, sin cambio de resultado).
        sugerido = omega_optimo(matriz, rho=hipotesis.rho)
        estrategia = "young"
    else:
        evaluaciones.extend(
            _evaluar_omega(
                sor,
                matriz,
                omega,
                tolerancia_barrido,
                max_iteraciones_barrido,
                1,
            )
            for omega in _rejilla_inicial()
        )
        sugerido = _refinar_barrido(
            sor,
            matriz,
            evaluaciones,
            tolerancia_barrido,
            max_iteraciones_barrido,
            refinamientos,
            1,
        )
        estrategia = "barrido"

    return SeleccionOmega(
        metodo="sor",
        omega_sugerido=sugerido,
        omega_efectivo=sugerido if omega_manual is None else omega_manual,
        estrategia=estrategia,
        hipotesis=hipotesis,
        evaluaciones=evaluaciones,
        tiempo_seleccion_s=perf_counter() - inicio,
    )


def seleccionar_omega_ssor(
    matriz: MatrizDispersa,
    omega_manual: float | None = None,
    tolerancia_barrido: float = 1e-6,
    max_iteraciones_barrido: int = 5000,
    refinamientos: int = 3,
) -> SeleccionOmega:
    """Selecciona omega para SSOR con rejilla, semilla SOR y refinamientos.

    La semilla se calcula como ``1 + 0.5*(omega_sugerido_sor - 1)`` y no es
    un óptimo demostrado. El tiempo informado incluye su selección SOR y todo
    el barrido SSOR. Un omega manual afecta solo al valor efectivo.
    """
    inicio = perf_counter()
    if omega_manual is not None:
        validar_omega(omega_manual)

    seleccion_sor = seleccionar_omega_sor(
        matriz,
        tolerancia_barrido=tolerancia_barrido,
        max_iteraciones_barrido=max_iteraciones_barrido,
        refinamientos=refinamientos,
    )
    hipotesis = seleccion_sor.hipotesis
    semilla = 1.0 + 0.5 * (seleccion_sor.omega_sugerido - 1.0)
    candidatos = _rejilla_inicial() + [semilla]
    if hipotesis.justificada:
        candidatos.append(omega_optimo(matriz))
    # Evita repetir evaluaciones cuando la semilla coincide con la rejilla.
    candidatos = list(dict.fromkeys(candidatos))

    evaluaciones = [
        _evaluar_omega(
            ssor,
            matriz,
            omega,
            tolerancia_barrido,
            max_iteraciones_barrido,
            2,
        )
        for omega in candidatos
    ]
    sugerido = _refinar_barrido(
        ssor,
        matriz,
        evaluaciones,
        tolerancia_barrido,
        max_iteraciones_barrido,
        refinamientos,
        2,
    )

    return SeleccionOmega(
        metodo="ssor",
        omega_sugerido=sugerido,
        omega_efectivo=sugerido if omega_manual is None else omega_manual,
        estrategia="semilla_ssor",
        hipotesis=hipotesis,
        evaluaciones=evaluaciones,
        tiempo_seleccion_s=perf_counter() - inicio,
    )

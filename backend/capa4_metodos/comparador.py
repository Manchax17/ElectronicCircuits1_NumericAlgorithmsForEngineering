"""Comparación reproducible de los cuatro métodos iterativos."""

from dataclasses import dataclass
from statistics import median
from typing import Literal

from .gauss_seidel import gauss_seidel
from .jacobi import jacobi
from .seleccion_omega import seleccionar_omega_sor, seleccionar_omega_ssor
from .sor import sor
from .ssor import ssor
from .tipos import MatrizDispersa

MetodoComparacion = Literal["jacobi", "gauss_seidel", "sor", "ssor"]


@dataclass
class FilaComparacion:
    """Métricas de una ejecución comparada de un método."""

    metodo: MetodoComparacion
    convergio: bool
    iteraciones: int
    barridos: int
    error_final: float
    residual_max: float
    tiempo_mediano_s: float
    tiempos_s: list[float]
    repeticiones: int
    omega_sugerido: float | None
    omega_efectivo: float | None
    estrategia_omega: str | None
    tiempo_seleccion_omega_s: float | None
    historial: list[float]


@dataclass
class ComparacionMetodos:
    """Filas comparables, ganador válido y parámetros de la comparación."""

    filas: list[FilaComparacion]
    mejor: str | None
    razon: str
    tolerancia: float
    max_iteraciones: int
    repeticiones: int
    residual_admisible: float


_ORDEN_METODOS: tuple[MetodoComparacion, ...] = (
    "jacobi",
    "gauss_seidel",
    "sor",
    "ssor",
)
_NOMBRES = {
    "jacobi": "Jacobi",
    "gauss_seidel": "Gauss-Seidel",
    "sor": "SOR",
    "ssor": "SSOR",
}


def comparar_metodos(
    matriz: MatrizDispersa,
    tolerancia: float = 1e-8,
    max_iteraciones: int = 100000,
    repeticiones: int = 5,
    omega_sor: float | None = None,
    omega_ssor: float | None = None,
    residual_admisible: float | None = None,
    max_iteraciones_barrido: int = 5000,
    refinamientos: int = 3,
) -> ComparacionMetodos:
    """Ejecuta y compara Jacobi, Gauss-Seidel, SOR y SSOR.

    Cada metodo recibe la misma matriz, tolerancia y maximo, y se ejecuta
    desde el vector inicial cero. SOR y SSOR seleccionan omega una sola vez;
    el costo de esa selección se informa aparte y no se suma a los tiempos de
    resolución. SSOR se compara por barridos equivalentes, no por iteraciones.

    El ``historial`` de cada fila es el de la **última** repetición: acumular
    los de todas las repeticiones multiplicaría la memoria sin agregar
    información, porque el método es determinista.

    ``max_iteraciones_barrido`` y ``refinamientos`` se pasan tal cual a la
    selección de omega (ver ``seleccionar_omega_sor``). Sus valores por
    defecto son los de la biblioteca; un llamador interactivo puede reducirlos
    para pagar menos latencia a cambio de un barrido menos refinado.

    Raises:
        ValueError: si ``repeticiones`` es menor que uno.
    """
    if repeticiones < 1:
        raise ValueError("repeticiones debe ser al menos 1")

    seleccion_sor = seleccionar_omega_sor(
        matriz, omega_manual=omega_sor, max_iteraciones_barrido=max_iteraciones_barrido, refinamientos=refinamientos
    )
    seleccion_ssor = seleccionar_omega_ssor(
        matriz, omega_manual=omega_ssor, max_iteraciones_barrido=max_iteraciones_barrido, refinamientos=refinamientos
    )

    if residual_admisible is None:
        magnitud_b = max((abs(valor) for valor in matriz.b), default=0.0)
        residual_admisible = 1e-6 * magnitud_b if magnitud_b else 1e-6

    solvers = {
        "jacobi": (jacobi, 1.0, None),
        "gauss_seidel": (gauss_seidel, 1.0, None),
        "sor": (sor, seleccion_sor.omega_efectivo, seleccion_sor),
        "ssor": (ssor, seleccion_ssor.omega_efectivo, seleccion_ssor),
    }
    filas: list[FilaComparacion] = []

    for metodo in _ORDEN_METODOS:
        solver, omega_efectivo, seleccion = solvers[metodo]
        resultados = [
            solver(matriz, tolerancia, omega_efectivo, max_iteraciones)
            for _ in range(repeticiones)
        ]
        ultimo = resultados[-1]
        tiempos = [resultado.tiempo_s for resultado in resultados]
        iteraciones = ultimo.iteraciones
        filas.append(
            FilaComparacion(
                metodo=metodo,
                convergio=ultimo.convergio,
                iteraciones=iteraciones,
                barridos=iteraciones * (2 if metodo == "ssor" else 1),
                error_final=ultimo.historial[-1] if ultimo.historial else 0.0,
                residual_max=ultimo.residual_max,
                tiempo_mediano_s=median(tiempos),
                tiempos_s=tiempos,
                repeticiones=repeticiones,
                omega_sugerido=(
                    seleccion.omega_sugerido if seleccion is not None else None
                ),
                omega_efectivo=(
                    seleccion.omega_efectivo if seleccion is not None else None
                ),
                estrategia_omega=(
                    seleccion.estrategia if seleccion is not None else None
                ),
                tiempo_seleccion_omega_s=(
                    seleccion.tiempo_seleccion_s if seleccion is not None else None
                ),
                historial=ultimo.historial,
            )
        )

    elegibles = [
        fila
        for fila in filas
        if fila.convergio and fila.residual_max <= residual_admisible
    ]
    if not elegibles:
        mejor = None
        razon = (
            "Ningún método convergió y cumplió el residual admisible; "
            "no se seleccionó una ejecución válida."
        )
    else:
        ordenados = sorted(
            elegibles,
            key=lambda fila: (fila.barridos, fila.tiempo_mediano_s),
        )
        ganador = ordenados[0]
        mejor = ganador.metodo
        empatados_en_barridos = [
            fila for fila in elegibles if fila.barridos == ganador.barridos
        ]
        if len(empatados_en_barridos) > 1:
            segundo = ordenados[1]
            if ganador.tiempo_mediano_s < segundo.tiempo_mediano_s:
                razon = (
                    f"{_NOMBRES[mejor]} ganó el desempate con {ganador.barridos} "
                    f"barridos por menor tiempo mediano ({ganador.tiempo_mediano_s:.6g} s "
                    f"frente a {_NOMBRES[segundo.metodo]} con "
                    f"{segundo.tiempo_mediano_s:.6g} s)."
                )
            else:
                razon = (
                    f"{_NOMBRES[mejor]} comparte el menor número de barridos "
                    f"({ganador.barridos}) y el menor tiempo mediano "
                    f"({ganador.tiempo_mediano_s:.6g} s)."
                )
        elif len(elegibles) == 1:
            razon = (
                f"{_NOMBRES[mejor]} fue el único método convergente con residual "
                f"admisible, con {ganador.barridos} barridos."
            )
        else:
            siguiente = ordenados[1]
            razon = (
                f"{_NOMBRES[mejor]} fue el mejor con {ganador.barridos} barridos, "
                f"menos que {_NOMBRES[siguiente.metodo]} ({siguiente.barridos})."
            )

    return ComparacionMetodos(
        filas=filas,
        mejor=mejor,
        razon=razon,
        tolerancia=tolerancia,
        max_iteraciones=max_iteraciones,
        repeticiones=repeticiones,
        residual_admisible=residual_admisible,
    )

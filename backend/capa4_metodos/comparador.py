"""Comparación reproducible de los cuatro métodos iterativos."""

from dataclasses import dataclass, field
from statistics import median
from typing import Iterable, Literal

from .gauss_seidel import gauss_seidel
from .jacobi import jacobi
from .seleccion_omega import seleccionar_omega_sor, seleccionar_omega_ssor
from .sor import sor
from .ssor import ssor
from .tipos import MatrizDispersa

MetodoComparacion = Literal["jacobi", "gauss_seidel", "sor", "ssor"]
CriterioLectura = Literal["iteraciones", "barridos", "tiempo_resolucion", "tiempo_total"]

# Criterio que decide ``mejor``: es el único que selecciona el método recomendado.
CRITERIO_PRINCIPAL = (
    "Convergencia con residual máximo admisible; entre los métodos que cumplen, "
    "menor número de barridos equivalentes y, en empate, menor tiempo mediano de "
    "resolución. Es el criterio que decide el mejor método. Los cuatro criterios de "
    "lectura (iteraciones, barridos, tiempo de resolución y tiempo total) pueden "
    "elegir ganadores distintos y son de lectura académica: no reemplazan al principal."
)

# Clave del criterio, atributo que lo decide y etiqueta en español, en el orden
# en que se informan.
_CRITERIOS_DE_LECTURA: tuple[tuple[CriterioLectura, str, str], ...] = (
    ("iteraciones", "iteraciones", "menos iteraciones"),
    ("barridos", "barridos", "menos barridos equivalentes"),
    ("tiempo_resolucion", "tiempo_mediano_s", "menor tiempo de resolución (mediano)"),
    (
        "tiempo_total",
        "tiempo_total_s",
        "menor tiempo total (resolución + selección de ω)",
    ),
)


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
    tiempo_total_s: float
    tiempos_s: list[float]
    repeticiones: int
    omega_sugerido: float | None
    omega_efectivo: float | None
    estrategia_omega: str | None
    tiempo_seleccion_omega_s: float | None
    historial: list[float]


@dataclass
class FilaCriterio:
    """Métricas mínimas que deciden los cuatro criterios de lectura.

    Permite calcular los criterios tanto desde una :class:`FilaComparacion` como
    desde las filas del dataset del Modo Demo, sin duplicar la elección.
    """

    metodo: str
    iteraciones: int
    barridos: int
    tiempo_mediano_s: float
    tiempo_total_s: float

    @classmethod
    def de_fila(cls, fila: FilaComparacion) -> "FilaCriterio":
        """Resume una fila comparada sin arrastrar tiempos ni historial."""
        return cls(
            metodo=fila.metodo,
            iteraciones=fila.iteraciones,
            barridos=fila.barridos,
            tiempo_mediano_s=fila.tiempo_mediano_s,
            tiempo_total_s=fila.tiempo_total_s,
        )


@dataclass
class CriterioComparacion:
    """Ganador de un criterio de lectura y el valor que lo decide."""

    criterio: CriterioLectura
    etiqueta: str
    metodo: str | None
    valor: float | None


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
    criterios: list[CriterioComparacion] = field(default_factory=list)
    criterio_principal: str = CRITERIO_PRINCIPAL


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


def _orden_de_metodo(metodo: str) -> int:
    """Desempate estable por el orden en que se informan los métodos."""
    return _ORDEN_METODOS.index(metodo) if metodo in _ORDEN_METODOS else len(_ORDEN_METODOS)


def criterios_de_lectura(filas: Iterable[FilaCriterio]) -> list[CriterioComparacion]:
    """Ganador de cada criterio de lectura entre las filas ya elegibles.

    Recibe solo los métodos que convergieron con residual admisible y devuelve,
    en el orden de ``_CRITERIOS_DE_LECTURA``, el método y el valor que lo ganan.
    Los empates se resuelven por el orden de los métodos, sin mezclar criterios.
    """
    candidatas = list(filas)
    criterios: list[CriterioComparacion] = []
    for clave, atributo, etiqueta in _CRITERIOS_DE_LECTURA:
        if not candidatas:
            criterios.append(CriterioComparacion(clave, etiqueta, None, None))
            continue
        ganadora = min(
            candidatas,
            key=lambda fila: (getattr(fila, atributo), _orden_de_metodo(fila.metodo)),
        )
        criterios.append(
            CriterioComparacion(clave, etiqueta, ganadora.metodo, getattr(ganadora, atributo))
        )
    return criterios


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
    resolución: ``tiempo_total_s = tiempo_mediano_s + tiempo_seleccion_omega_s``.
    SSOR se compara por barridos equivalentes, no por iteraciones.

    El ``historial`` de cada fila es el de la **última** repetición: acumular
    los de todas las repeticiones multiplicaría la memoria sin agregar
    información, porque el método es determinista.

    ``max_iteraciones_barrido`` y ``refinamientos`` se pasan tal cual a la
    selección de omega (ver ``seleccionar_omega_sor``). Sus valores por
    defecto son los de la biblioteca; un llamador interactivo puede reducirlos
    para pagar menos latencia a cambio de un barrido menos refinado.

    ``mejor`` y ``razon`` salen del criterio principal (:data:`CRITERIO_PRINCIPAL`):
    convergencia con residual admisible, menor número de barridos equivalentes y,
    en empate, menor tiempo mediano. ``criterios`` informa además los cuatro
    ganadores de lectura (menos iteraciones, menos barridos, menor tiempo de
    resolución y menor tiempo total) con su valor decisivo; pueden diferir entre
    sí y del principal, y no cambian a ``mejor``.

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
        tiempo_mediano = median(tiempos)
        tiempo_seleccion = seleccion.tiempo_seleccion_s if seleccion is not None else None
        filas.append(
            FilaComparacion(
                metodo=metodo,
                convergio=ultimo.convergio,
                iteraciones=iteraciones,
                barridos=iteraciones * (2 if metodo == "ssor" else 1),
                error_final=ultimo.historial[-1] if ultimo.historial else 0.0,
                residual_max=ultimo.residual_max,
                tiempo_mediano_s=tiempo_mediano,
                tiempo_total_s=tiempo_mediano + (tiempo_seleccion or 0.0),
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
                tiempo_seleccion_omega_s=tiempo_seleccion,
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
        criterios=criterios_de_lectura(FilaCriterio.de_fila(fila) for fila in elegibles),
    )

"""
Capa 2 — Control: orquestación Netlist → Capa 3 → Capa 4 → Capa 5.

Es la única capa que conoce a las demás. Valida los parámetros, pide a la
Capa 3 el sistema disperso y la estructura de la netlist, resuelve con la
Capa 4 y deja a la Capa 5 el semáforo, las series y el CSV. Todos los índices
que devuelve son 0-based.

Rol responsable: líder / Capa 2.
"""

from __future__ import annotations

from capa3_traduccion import (
    FUENTE_V,
    R_ENLACE_OHM,
    R_FUGA_OHM,
    R_SERIE_OHM,
    construir_sistema,
    describir_netlist,
    generar_malla_unificada,
    leer_netlist,
)
from capa4_metodos import (
    MatrizDispersa,
    ResultadoSolucion,
    gauss_seidel,
    generar_conclusion,
    jacobi,
    sor,
    ssor,
    trabajo_equivalente,
)
from capa5_servicios import (
    COLORES,
    UMBRAL_ALERTA,
    UMBRAL_PELIGRO,
    clasificar_nodos,
    exportar_csv,
    series_convergencia,
    veredicto,
)

from . import demo
from .validadores import (
    METODOS,
    validar_dimensiones,
    validar_netlist_no_vacia,
    validar_nodo_falla,
    validar_parametros,
)

SOLVERS = {"jacobi": jacobi, "gauss_seidel": gauss_seidel, "sor": sor, "ssor": ssor}
NOMBRES = {"jacobi": "Jacobi", "gauss_seidel": "Gauss-Seidel", "sor": "SOR", "ssor": "SSOR"}
USAN_OMEGA = ("sor", "ssor")

TOLERANCIA_POR_DEFECTO = 1e-8
OMEGA_POR_DEFECTO = 1.6
MAX_ITERACIONES_POR_DEFECTO = 10_000
LIMITE_V_POR_DEFECTO = 4.0

# "Paso a paso": se guardan potenciales intermedios solo en mallas pequeñas.
MAX_NODOS_TRAYECTORIA = 100
MAX_PUNTOS_TRAYECTORIA = 60


def parametros_por_defecto() -> dict:
    """Valores iniciales de la interfaz y parámetros físicos unificados."""
    return {
        "metodos": [{"clave": m, "nombre": NOMBRES[m], "usa_omega": m in USAN_OMEGA} for m in METODOS],
        "metodo": "sor",
        "tolerancia": TOLERANCIA_POR_DEFECTO,
        "omega": OMEGA_POR_DEFECTO,
        "max_iteraciones": MAX_ITERACIONES_POR_DEFECTO,
        "limite_v": LIMITE_V_POR_DEFECTO,
        "semaforo": {"umbral_alerta": UMBRAL_ALERTA, "umbral_peligro": UMBRAL_PELIGRO, "colores": COLORES},
        "fisicos": {
            "r_enlace_ohm": R_ENLACE_OHM,
            "r_fuga_ohm": R_FUGA_OHM,
            "fuente_v": FUENTE_V,
            "r_serie_ohm": R_SERIE_OHM,
        },
        "mallas": [
            {"filas": 3, "columnas": 3, "etiqueta": "3×3 (montaje físico)"},
            {"filas": 10, "columnas": 10, "etiqueta": "10×10"},
            {"filas": 20, "columnas": 20, "etiqueta": "20×20"},
            {"filas": 50, "columnas": 50, "etiqueta": "50×50 (Modo Demo)"},
        ],
    }


def cargar_malla(filas: int, columnas: int, nodo_falla: int | None = None) -> dict:
    """Genera la netlist de una malla con los parámetros unificados.

    ``nodo_falla`` es 0-based; si no se indica, se usa el nodo central.
    """
    validar_dimensiones(filas, columnas)
    n = filas * columnas
    if nodo_falla is None:
        nodo_falla = (filas // 2) * columnas + columnas // 2
    validar_nodo_falla(nodo_falla, n)
    netlist = generar_malla_unificada(filas, columnas, nodo_falla)
    return {"netlist": netlist, "estructura": describir_netlist(netlist)}


def analizar_netlist(netlist: str) -> dict:
    """Estructura de una netlist escrita por el usuario (lanza ``ErrorNetlist``)."""
    validar_netlist_no_vacia(netlist)
    return describir_netlist(netlist)


def _matriz(sistema: dict) -> MatrizDispersa:
    return MatrizDispersa(sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"])


def _resolver(metodo: str, sistema: dict, tolerancia: float, omega: float, max_iteraciones: int) -> ResultadoSolucion:
    return SOLVERS[metodo](_matriz(sistema), tolerancia, omega if metodo in USAN_OMEGA else 1.0, max_iteraciones)


def _metricas(metodo: str, r: ResultadoSolucion, omega: float) -> dict:
    return {
        "metodo": metodo,
        "nombre": NOMBRES[metodo],
        "omega": omega if metodo in USAN_OMEGA else None,
        "convergio": r.convergio,
        "iteraciones": r.iteraciones,
        "trabajo_equivalente": trabajo_equivalente(metodo, r.iteraciones),
        "residual_max": r.residual_max,
        "tiempo_s": r.tiempo_s,
        "historial": r.historial,
    }


def _trayectoria(metodo: str, sistema: dict, tolerancia: float, omega: float, iteraciones: int) -> list[dict] | None:
    """Potenciales tras ``k`` iteraciones, para el control "paso a paso".

    Cada método parte de V = 0, así que resolver con ``max_iteraciones = k``
    reproduce exactamente el estado de la iteración ``k``. Se muestrean hasta
    ``MAX_PUNTOS_TRAYECTORIA`` valores de ``k`` (siempre el 1 y el último).
    """
    if sistema["n"] > MAX_NODOS_TRAYECTORIA or iteraciones < 1:
        return None
    if iteraciones <= MAX_PUNTOS_TRAYECTORIA:
        pasos = list(range(1, iteraciones + 1))
    else:
        salto = (iteraciones - 1) / (MAX_PUNTOS_TRAYECTORIA - 1)
        pasos = sorted({1 + round(k * salto) for k in range(MAX_PUNTOS_TRAYECTORIA)})
    return [
        {"iteracion": k, "potenciales": _resolver(metodo, sistema, tolerancia, omega, k).potenciales}
        for k in pasos
    ]


def simular(
    netlist: str,
    metodo: str = "sor",
    omega: float = OMEGA_POR_DEFECTO,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
    limite_v: float = LIMITE_V_POR_DEFECTO,
) -> dict:
    """Resuelve la malla con un método y prepara todo lo que pinta la vista Simulación."""
    validar_netlist_no_vacia(netlist)
    validar_parametros(
        metodo=metodo, tolerancia=tolerancia, omega=omega, max_iteraciones=max_iteraciones, limite_v=limite_v
    )
    leida = leer_netlist(netlist)
    estructura = describir_netlist(leida)

    precalculado = demo.buscar(netlist, tolerancia, omega, max_iteraciones)
    if precalculado is not None:
        datos = precalculado["resultados"][metodo]
        resultado = ResultadoSolucion(
            potenciales=datos["potenciales"],
            iteraciones=datos["iteraciones"],
            tiempo_s=datos["tiempo_s"],
            convergio=datos["convergio"],
            residual_max=datos["residual_max"],
            historial=datos["historial"],
        )
        trayectoria = None
    else:
        sistema = construir_sistema(leida)
        resultado = _resolver(metodo, sistema, tolerancia, omega, max_iteraciones)
        trayectoria = _trayectoria(metodo, sistema, tolerancia, omega, resultado.iteraciones)

    nodos = clasificar_nodos(resultado.potenciales, limite_v)
    return {
        **_metricas(metodo, resultado, omega),
        "tolerancia": tolerancia,
        "max_iteraciones": max_iteraciones,
        "limite_v": limite_v,
        "potenciales": resultado.potenciales,
        "nodos": nodos,
        "veredicto": veredicto(nodos),
        "estructura": estructura,
        "trayectoria": trayectoria,
        "modo_demo": precalculado is not None,
    }


def comparar(
    netlist: str,
    omega: float = OMEGA_POR_DEFECTO,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
) -> dict:
    """Ejecuta los 4 métodos sobre la misma malla y redacta la conclusión.

    Si la malla es la 50×50 precalculada con los mismos parámetros, responde
    desde el dataset del Modo Demo (``modo_demo = True``).
    """
    validar_netlist_no_vacia(netlist)
    validar_parametros(tolerancia=tolerancia, omega=omega, max_iteraciones=max_iteraciones)

    precalculado = demo.buscar(netlist, tolerancia, omega, max_iteraciones)
    if precalculado is not None:
        resultados = {
            m: ResultadoSolucion(
                potenciales=[],
                iteraciones=d["iteraciones"],
                tiempo_s=d["tiempo_s"],
                convergio=d["convergio"],
                residual_max=d["residual_max"],
                historial=d["historial"],
            )
            for m, d in precalculado["resultados"].items()
        }
        n = precalculado["n"]
    else:
        sistema = construir_sistema(netlist)
        resultados = {m: _resolver(m, sistema, tolerancia, omega, max_iteraciones) for m in METODOS}
        n = sistema["n"]

    filas = [_metricas(m, resultados[m], omega) for m in METODOS]
    convergentes = [f for f in filas if f["convergio"]]
    mejor = min(convergentes, key=lambda f: (f["trabajo_equivalente"], f["tiempo_s"]))["metodo"] if convergentes else None
    return {
        "n": n,
        "omega": omega,
        "tolerancia": tolerancia,
        "max_iteraciones": max_iteraciones,
        "resultados": filas,
        "series": series_convergencia({f["metodo"]: f["historial"] for f in filas}),
        "mejor": mejor,
        "conclusion": generar_conclusion(resultados, omega),
        "modo_demo": precalculado is not None,
    }


def exportar(potenciales: list[float], limite_v: float, metricas: dict) -> str:
    """CSV de la simulación (Capa 5)."""
    validar_parametros(limite_v=limite_v)
    return exportar_csv(potenciales, limite_v, metricas)

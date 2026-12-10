"""
Capa 2 — Control: orquestación Netlist → Capa 3 → Capa 4 → Capa 5.

Es la única capa que conoce a las demás. Valida los parámetros, pide a la
Capa 3 el sistema disperso y la estructura de la netlist, resuelve con la
Capa 4 y deja a la Capa 5 el semáforo, las series y el CSV. Todos los índices
que devuelve son 0-based.

Rol responsable: líder / Capa 2.
"""

from __future__ import annotations

import math
from dataclasses import asdict

from capa3_traduccion import (
    FUENTE_V,
    R_ENLACE_OHM,
    R_FUGA_OHM,
    R_SERIE_OHM,
    TIPO_DRENAJE,
    Candidata,
    candidatas_drenaje,
    construir_sistema,
    describir_netlist,
    generar_malla_unificada,
    leer_mediciones_csv,
    leer_netlist,
)
from capa4_metodos import (
    EquivalenteRed,
    FilaComparacion,
    MatrizDispersa,
    ResultadoSolucion,
    comparar_metodos,
    equivalente_norton,
    equivalente_thevenin,
    estimar_rama,
    gauss_seidel,
    generar_conclusion,
    jacobi,
    seleccionar_omega_sor,
    seleccionar_omega_ssor,
    sor,
    ssor,
    trabajo_equivalente,
)
from capa4_metodos.comparador import (
    CRITERIO_PRINCIPAL,
    CriterioComparacion,
    FilaCriterio,
    criterios_de_lectura,
)
from capa5_servicios import (
    COLORES,
    UMBRAL_ALERTA,
    UMBRAL_PELIGRO,
    UMBRAL_RESIDUAL,
    advertencias,
    clasificar_nodos,
    comparar_mediciones,
    evaluar_candidata,
    exportar_csv,
    nodos_criticos,
    resumen_simulacion,
    seleccionar,
    series_convergencia,
    sugerir_valores_drenaje,
    veredicto,
)

from . import demo
from .validadores import (
    METODOS,
    ErrorValidacion,
    validar_dimensiones,
    validar_netlist_no_vacia,
    validar_nodo_falla,
    validar_parametros,
)

SOLVERS = {"jacobi": jacobi, "gauss_seidel": gauss_seidel, "sor": sor, "ssor": ssor}
NOMBRES = {"jacobi": "Jacobi", "gauss_seidel": "Gauss-Seidel", "sor": "SOR", "ssor": "SSOR"}
USAN_OMEGA = ("sor", "ssor")

ALTERNATIVAS = ("drenaje", "interconexion", "topologia")
ALTERNATIVAS_IMPLEMENTADAS = (TIPO_DRENAJE,)
LIMITES_FISICOS = ("corriente_max_A", "potencia_max_W", "delta_v_max_V")
ORIENTACION_TERMINALES = "V_a − V_b; b = null es GND"

TOLERANCIA_POR_DEFECTO = 1e-8
OMEGA_POR_DEFECTO = 1.6
MAX_ITERACIONES_POR_DEFECTO = 10_000
LIMITE_V_POR_DEFECTO = 4.0

# Estrategia de ω que no sale de la heurística: valor manual o dataset del Modo Demo.
ESTRATEGIA_MANUAL = "manual"
ESTRATEGIA_DEMO = "demo"

# Presupuesto reducido del barrido de ω para el camino interactivo (/simular y
# /comparar). La biblioteca conserva 5 000 iteraciones y 3 refinamientos; aquí
# se acepta un barrido con menos holgura para no sumar segundos a la respuesta.
# El costo dominante de la heurística es la estimación de ρ en
# ``comprobar_hipotesis_young``, que no depende de este presupuesto.
PRESUPUESTO_BARRIDO_INTERACTIVO = {"max_iteraciones_barrido": 1500, "refinamientos": 1}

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
            {"filas": 3, "columnas": 3, "etiqueta": "3×3 (validada en Tinkercad)"},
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


def _resolver(
    metodo: str, sistema: dict, tolerancia: float, omega: float | None, max_iteraciones: int
) -> ResultadoSolucion:
    return SOLVERS[metodo](_matriz(sistema), tolerancia, omega if metodo in USAN_OMEGA else 1.0, max_iteraciones)


def _metricas(metodo: str, r: ResultadoSolucion, omega: float | None) -> dict:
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


def _omega_buscado(omega: float | None) -> float:
    """ω con el que se consulta el dataset del Modo Demo.

    El dataset se precalculó con ``OMEGA_POR_DEFECTO``. En modo automático
    (``omega = None``) no hay heurística que ejecutar: se consulta con ese ω y
    el ω del dataset se informa como efectivo con estrategia ``demo``.
    """
    return OMEGA_POR_DEFECTO if omega is None else omega


def _omega_seleccionado(
    metodo: str, matriz: MatrizDispersa, omega_manual: float | None
) -> tuple[float | None, float | None, str | None]:
    """ω sugerido, efectivo y estrategia de ``/simular``.

    Con ``omega_manual`` numérico no se ejecuta la heurística: el valor de la
    petición se usa tal cual y cuesta lo mismo que antes. Con ``None`` decide
    la Capa 4 con el presupuesto interactivo. Jacobi y Gauss-Seidel no usan ω.
    """
    if metodo not in USAN_OMEGA:
        return None, None, None
    if omega_manual is not None:
        return None, omega_manual, ESTRATEGIA_MANUAL
    if metodo == "sor":
        seleccion = seleccionar_omega_sor(matriz, None, **PRESUPUESTO_BARRIDO_INTERACTIVO)
    else:
        seleccion = seleccionar_omega_ssor(matriz, None, **PRESUPUESTO_BARRIDO_INTERACTIVO)
    return seleccion.omega_sugerido, seleccion.omega_efectivo, seleccion.estrategia


def _omega_precalculado(metodo: str, precalculado: dict) -> tuple[float | None, float | None, str | None]:
    """ω del Modo Demo: sale del dataset, no de la heurística."""
    if metodo not in USAN_OMEGA:
        return None, None, None
    return None, precalculado["parametros"]["omega"], ESTRATEGIA_DEMO


def _resultado_de_fila(fila: FilaComparacion) -> ResultadoSolucion:
    """Resultado con la forma de la Capa 4 a partir de una fila comparada.

    ``/comparar`` no devuelve potenciales, así que el vector queda vacío; la
    conclusión sólo necesita convergencia, iteraciones, residual y tiempo.
    """
    return ResultadoSolucion(
        potenciales=[],
        iteraciones=fila.iteraciones,
        tiempo_s=fila.tiempo_mediano_s,
        convergio=fila.convergio,
        residual_max=fila.residual_max,
        historial=fila.historial,
    )


def _fila_comparacion(fila: FilaComparacion) -> dict:
    """Fila HTTP de ``/comparar`` a partir de la fila de la Capa 4.

    ``tiempo_s`` es la mediana de las repeticiones y ``historial`` el de la
    última, igual que en la biblioteca del comparador. ``barridos``,
    ``tiempo_mediano_s`` y ``tiempo_seleccion_omega_s`` se informan con el
    mismo nombre que en la Capa 4; los dos primeros repiten
    ``trabajo_equivalente`` y ``tiempo_s`` para que el frontend no tenga que
    deducirlos y el tercero mantiene separado el costo de elegir ω del de
    resolver.
    """
    return {
        **_metricas(fila.metodo, _resultado_de_fila(fila), fila.omega_efectivo),
        "omega_sugerido": fila.omega_sugerido,
        "omega_efectivo": fila.omega_efectivo,
        "estrategia_omega": fila.estrategia_omega,
        "barridos": fila.barridos,
        "tiempo_mediano_s": fila.tiempo_mediano_s,
        "tiempo_total_s": fila.tiempo_total_s,
        "tiempo_seleccion_omega_s": fila.tiempo_seleccion_omega_s,
    }


def _razon_del_dataset(filas: list[dict], mejor: str | None) -> str:
    """Justificación del mejor método cuando la respuesta sale del Modo Demo.

    El dataset no guarda la razón del comparador, así que se redacta con los
    números que sí trae (barridos equivalentes y tiempo precalculado).
    """
    if mejor is None:
        return (
            "Ningún método convergió y cumplió el residual admisible; "
            "no se seleccionó una ejecución válida."
        )
    ganadora = next(fila for fila in filas if fila["metodo"] == mejor)
    return (
        f"{ganadora['nombre']} fue el mejor con {ganadora['barridos']} barridos "
        f"equivalentes y {ganadora['tiempo_mediano_s']:.6g} s de tiempo mediano."
    )


def _detalle_omega(filas: list[dict]) -> dict:
    """ω y costo de selección de cada método, como los pide la conclusión.

    La Capa 4 recibe el ω efectivo de SOR y el de SSOR por separado: en modo
    automático los elige la heurística y pueden diferir; en modo manual ambos
    son el número de la petición.
    """
    por_metodo = {fila["metodo"]: fila for fila in filas}

    def campo(metodo: str, clave: str):
        return por_metodo.get(metodo, {}).get(clave)

    return {
        "omega_efectivo_sor": campo("sor", "omega_efectivo"),
        "omega_efectivo_ssor": campo("ssor", "omega_efectivo"),
        "omega_sugerido_sor": campo("sor", "omega_sugerido"),
        "omega_sugerido_ssor": campo("ssor", "omega_sugerido"),
        "estrategia_sor": campo("sor", "estrategia_omega"),
        "estrategia_ssor": campo("ssor", "estrategia_omega"),
        "tiempo_seleccion_sor": campo("sor", "tiempo_seleccion_omega_s"),
        "tiempo_seleccion_ssor": campo("ssor", "tiempo_seleccion_omega_s"),
    }


def _fila_de_criterio(fila: dict) -> FilaCriterio:
    """Métricas mínimas de una fila HTTP para los criterios de lectura."""
    return FilaCriterio(
        metodo=fila["metodo"],
        iteraciones=fila["iteraciones"],
        barridos=fila["barridos"],
        tiempo_mediano_s=fila["tiempo_mediano_s"],
        tiempo_total_s=fila["tiempo_total_s"],
    )


def _criterios_http(criterios: list[CriterioComparacion]) -> dict:
    """Los cuatro criterios de lectura con el valor que decide cada uno."""
    return {
        criterio.criterio: {
            "etiqueta": criterio.etiqueta,
            "metodo": criterio.metodo,
            "valor": criterio.valor,
        }
        for criterio in criterios
    }


def _trayectoria(
    metodo: str, sistema: dict, tolerancia: float, omega: float | None, iteraciones: int
) -> list[dict] | None:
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
    omega: float | None = None,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
    limite_v: float = LIMITE_V_POR_DEFECTO,
) -> dict:
    """Resuelve la malla con un método y prepara todo lo que pinta la vista Simulación.

    ``omega = None`` pide la heurística de la Capa 4 para SOR y SSOR con el
    presupuesto interactivo del barrido; un número se usa tal cual, sin gastar
    la heurística, igual que antes. La respuesta informa ``omega_sugerido``,
    ``omega_efectivo`` y ``estrategia_omega`` (``None`` en Jacobi y
    Gauss-Seidel, que no usan ω).
    """
    validar_netlist_no_vacia(netlist)
    validar_parametros(
        metodo=metodo, tolerancia=tolerancia, omega=omega, max_iteraciones=max_iteraciones, limite_v=limite_v
    )
    leida = leer_netlist(netlist)
    estructura = describir_netlist(leida)

    precalculado = demo.buscar(netlist, tolerancia, _omega_buscado(omega), max_iteraciones)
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
        omega_sugerido, omega_efectivo, estrategia_omega = _omega_precalculado(metodo, precalculado)
        trayectoria = None
    else:
        sistema = construir_sistema(leida)
        omega_sugerido, omega_efectivo, estrategia_omega = _omega_seleccionado(metodo, _matriz(sistema), omega)
        omega_resolucion = _omega_de_resolucion(omega_efectivo)
        resultado = _resolver(metodo, sistema, tolerancia, omega_resolucion, max_iteraciones)
        trayectoria = _trayectoria(metodo, sistema, tolerancia, omega_resolucion, resultado.iteraciones)

    nodos = clasificar_nodos(resultado.potenciales, limite_v)
    return {
        **_metricas(metodo, resultado, omega_efectivo),
        "omega_sugerido": omega_sugerido,
        "omega_efectivo": omega_efectivo,
        "estrategia_omega": estrategia_omega,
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
    omega: float | None = None,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
) -> dict:
    """Ejecuta los 4 métodos sobre la misma malla y redacta la conclusión.

    Delega en ``comparar_metodos`` (Capa 4): ω propio para SOR y SSOR, barridos
    equivalentes, residual máximo, mediana de tiempos, tiempo de selección de ω
    e ``historial`` por método. La razón del mejor método y el residual admisible
    también salen del comparador. El mejor método es el del comparador (criterio
    principal): converge, cumple el residual admisible ``1e-6 · max|b|`` y suma
    menos barridos; en empate, menor tiempo mediano. ``criterios`` informa además
    los cuatro ganadores de lectura (menos iteraciones, menos barridos, menor
    tiempo de resolución y menor tiempo total incluida la selección de ω), que
    pueden ser métodos distintos del principal. ``max_iteraciones_barrido`` y
    ``refinamientos`` se reducen para el camino interactivo (ver
    ``PRESUPUESTO_BARRIDO_INTERACTIVO``).

    La conclusión recibe el ω efectivo, el sugerido, la estrategia y el tiempo de
    selección de SOR y de SSOR por separado, así que rotula a cada uno con el
    suyo. En Modo Demo no se inventa el costo de selección de ω: el texto dice
    que el dataset no lo registra.

    Si la malla es la 50×50 precalculada con los mismos parámetros, responde
    desde el dataset del Modo Demo (``modo_demo = True``) sin ejecutar la
    heurística; el atajo va **antes** del comparador porque recalcular ω en
    2 500 nodos cuesta segundos.
    """
    validar_netlist_no_vacia(netlist)
    validar_parametros(tolerancia=tolerancia, omega=omega, max_iteraciones=max_iteraciones)

    precalculado = demo.buscar(netlist, tolerancia, _omega_buscado(omega), max_iteraciones)
    if precalculado is not None:
        # El dataset no trae max|b| y sus residuales precalculados (~1e-11) están
        # muy por debajo de cualquier umbral relativo, así que ordenar por
        # barridos y tiempo elige el mismo ganador que el criterio del comparador.
        sistema = construir_sistema(netlist)
        residual_admisible = _umbral_residual(_matriz(sistema))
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
        filas = []
        for metodo in METODOS:
            omega_sugerido, omega_efectivo, estrategia_omega = _omega_precalculado(metodo, precalculado)
            filas.append(
                {
                    **_metricas(metodo, resultados[metodo], omega_efectivo),
                    "omega_sugerido": omega_sugerido,
                    "omega_efectivo": omega_efectivo,
                    "estrategia_omega": estrategia_omega,
                    "barridos": trabajo_equivalente(metodo, resultados[metodo].iteraciones),
                    "tiempo_mediano_s": resultados[metodo].tiempo_s,
                    # El dataset se generó con una sola corrida por método y no
                    # mide la heurística: no se inventa un costo de selección ni
                    # se suma al tiempo total.
                    "tiempo_seleccion_omega_s": None,
                    "tiempo_total_s": resultados[metodo].tiempo_s,
                }
            )
        n = sistema["n"]
        elegibles = [f for f in filas if f["convergio"] and f["residual_max"] <= residual_admisible]
        mejor = (
            min(elegibles, key=lambda f: (f["barridos"], f["tiempo_mediano_s"]))["metodo"]
            if elegibles
            else None
        )
        razon = _razon_del_dataset(filas, mejor)
        criterios = criterios_de_lectura(_fila_de_criterio(fila) for fila in elegibles)
    else:
        sistema = construir_sistema(netlist)
        comparacion = comparar_metodos(
            _matriz(sistema),
            tolerancia=tolerancia,
            max_iteraciones=max_iteraciones,
            omega_sor=omega,
            omega_ssor=omega,
            **PRESUPUESTO_BARRIDO_INTERACTIVO,
        )
        resultados = {fila.metodo: _resultado_de_fila(fila) for fila in comparacion.filas}
        filas = [_fila_comparacion(fila) for fila in comparacion.filas]
        n = sistema["n"]
        mejor = comparacion.mejor
        razon = comparacion.razon
        residual_admisible = comparacion.residual_admisible
        criterios = comparacion.criterios

    return {
        "n": n,
        "omega": omega,
        "tolerancia": tolerancia,
        "max_iteraciones": max_iteraciones,
        "residual_admisible": residual_admisible,
        "resultados": filas,
        "series": series_convergencia({f["metodo"]: f["historial"] for f in filas}),
        "mejor": mejor,
        "razon": razon,
        "criterio_principal": CRITERIO_PRINCIPAL,
        "criterios": _criterios_http(criterios),
        "conclusion": generar_conclusion(
            resultados,
            modo_demo=precalculado is not None,
            **_detalle_omega(filas),
        ),
        "modo_demo": precalculado is not None,
    }


def validar_mediciones(
    netlist: str,
    mediciones_csv: str,
    metodo: str = "sor",
    omega: float = OMEGA_POR_DEFECTO,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
) -> dict:
    """Compara la simulación con las mediciones del CSV (Capa 3 lee, Capa 5 compara).

    Lanza ``ErrorNetlist``, ``ErrorValidacion`` o ``ErrorMediciones`` si la
    entrada no es válida.
    """
    simulacion = simular(netlist, metodo, omega, tolerancia, max_iteraciones)
    potenciales = simulacion["potenciales"]
    mediciones = leer_mediciones_csv(mediciones_csv, num_nodos=len(potenciales))
    return {
        "metadatos": mediciones.metadatos,
        "comparacion": comparar_mediciones(
            potenciales, mediciones.a_dict()["mediciones"], mediciones.incertidumbre_V
        ),
    }


def exportar(potenciales: list[float], limite_v: float, metricas: dict) -> str:
    """CSV de la simulación (Capa 5)."""
    validar_parametros(limite_v=limite_v)
    return exportar_csv(potenciales, limite_v, metricas)


# --------------------------------------------------------------------------- #
# POST /solucion (contrato §7): orquestación de las capas 3, 4 y 5
# --------------------------------------------------------------------------- #


def _errores_terminales(terminales: dict, n: int) -> list[dict]:
    """§7.2: ``a`` y ``b`` deben estar en ``0 … n−1`` y ser distintos."""
    a, b = terminales.get("a"), terminales.get("b")
    errores: list[dict] = []
    for campo, valor in (("terminales.a", a), ("terminales.b", b)):
        if valor is None:
            continue
        if not isinstance(valor, int) or isinstance(valor, bool) or not 0 <= valor < n:
            errores.append(
                {
                    "campo": campo,
                    "mensaje": (
                        f"El terminal {campo[-1]} debe estar entre 0 y {n - 1} "
                        f"(numeración 0-based); se recibió {valor}."
                    ),
                }
            )
    if not errores and a is not None and b is not None and a == b:
        errores.append(
            {"campo": "terminales.b", "mensaje": "Los terminales a y b no pueden ser el mismo nodo."}
        )
    return errores


def _errores_alternativas(alternativas: list[str] | None) -> list[dict]:
    """§7.2: solo se aceptan los tipos de alternativa del contrato."""
    if alternativas is None:
        return []
    desconocidas = [t for t in alternativas if t not in ALTERNATIVAS]
    if not desconocidas:
        return []
    return [
        {
            "campo": "alternativas",
            "mensaje": (
                f"Alternativa(s) desconocida(s): {', '.join(str(t) for t in desconocidas)}; "
                f"use {', '.join(ALTERNATIVAS)}."
            ),
        }
    ]


def _errores_valores_ohm(valores_ohm: list[float] | None) -> list[dict]:
    """§7.2: la lista, si llega, no puede estar vacía y exige resistencias positivas finitas y sin repetir."""
    if valores_ohm is None:
        return []
    if not valores_ohm:
        return [
            {
                "campo": "valores_ohm",
                "mensaje": "Indique al menos una resistencia u omita la lista para que el servidor los proponga.",
            }
        ]
    invalidos = [
        v
        for v in valores_ohm
        if not (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0)
    ]
    if invalidos:
        return [
            {
                "campo": "valores_ohm",
                "mensaje": (
                    "Cada resistencia debe ser un número finito mayor que cero; se recibió "
                    + ", ".join(str(v) for v in invalidos)
                    + "."
                ),
            }
        ]
    # Una resistencia repetida generaría dos candidatas idénticas: se informa sobre este campo
    # y no como error de cuerpo, para que el cliente sepa qué corregir.
    repetidos = sorted({v for v in valores_ohm if valores_ohm.count(v) > 1})
    if repetidos:
        return [
            {
                "campo": "valores_ohm",
                "mensaje": (
                    "Cada resistencia debe aparecer una sola vez; se repite "
                    + ", ".join(str(v) for v in repetidos)
                    + "."
                ),
            }
        ]
    return []


def _errores_limites(limites: dict) -> list[dict]:
    """§7.2: cada límite físico es ``null`` o un número finito mayor que cero."""
    errores: list[dict] = []
    for clave in LIMITES_FISICOS:
        valor = limites.get(clave)
        if valor is None:
            continue
        if not (isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor) and valor > 0):
            errores.append(
                {
                    "campo": f"limites.{clave}",
                    "mensaje": f"El límite '{clave}' debe ser un número finito mayor que cero o null.",
                }
            )
    return errores


def _validar_solucion(terminales: dict, alternativas, valores_ohm, limites: dict, n: int) -> None:
    """Lanza ``ErrorValidacion`` con todos los errores del §7.2 de la petición de solución."""
    errores = [
        *_errores_terminales(terminales, n),
        *_errores_alternativas(alternativas),
        *_errores_valores_ohm(valores_ohm),
        *_errores_limites(limites),
    ]
    if errores:
        raise ErrorValidacion(errores)


def _seleccionar_omega(metodo: str, matriz: MatrizDispersa, omega_manual: float | None) -> tuple[float | None, float | None]:
    """ω sugerido y efectivo del bloque ``simulacion`` (§7.4).

    Si la petición no fija ω, lo propone la Capa 4. Jacobi y Gauss-Seidel no
    usan ω, así que ambos valores son ``None``.
    """
    if metodo == "sor":
        seleccion = seleccionar_omega_sor(matriz, omega_manual)
    elif metodo == "ssor":
        seleccion = seleccionar_omega_ssor(matriz, omega_manual)
    else:
        return None, None
    return seleccion.omega_sugerido, seleccion.omega_efectivo


def _omega_de_resolucion(omega_efectivo: float | None) -> float:
    """``_resolver`` siempre exige un número; solo SOR y SSOR lo usan."""
    return 1.0 if omega_efectivo is None else omega_efectivo


def _metricas_solucion(
    metodo: str, resultado: ResultadoSolucion, omega_sugerido: float | None, omega_efectivo: float | None
) -> dict:
    """Métricas del bloque ``simulacion`` (§7.4), sin ``historial`` ni nombre del método."""
    return {
        "convergio": resultado.convergio,
        "iteraciones": resultado.iteraciones,
        "trabajo_equivalente": trabajo_equivalente(metodo, resultado.iteraciones),
        "residual_max": resultado.residual_max,
        "tiempo_s": resultado.tiempo_s,
        "omega_sugerido": omega_sugerido,
        "omega_efectivo": omega_efectivo,
    }


def _simular_candidata(
    netlist: str,
    metodo: str,
    tolerancia: float,
    max_iteraciones: int,
    limite_v: float,
    omega_sugerido: float | None,
    omega_efectivo: float | None,
) -> dict:
    """Re-parsea la netlist candidata y la simula con los parámetros de la original."""
    estructura = describir_netlist(netlist)
    resultado = _resolver(
        metodo, construir_sistema(netlist), tolerancia, _omega_de_resolucion(omega_efectivo), max_iteraciones
    )
    return resumen_simulacion(
        resultado.potenciales,
        estructura,
        limite_v,
        _metricas_solucion(metodo, resultado, omega_sugerido, omega_efectivo),
    )


def _equivalente(
    matriz: MatrizDispersa, terminal_a: int, terminal_b: int | None, tolerancia: float, max_iteraciones: int
) -> tuple[dict, EquivalenteRed | None]:
    """Bloque ``equivalente`` (§7.3) y el objeto de la Capa 4, si se pudo calcular.

    Un equivalente inválido no es un 422: se informa con ``valido = false`` y
    la generación de candidatas continúa con los ``valores_ohm`` recibidos.
    """
    try:
        calculado = equivalente_thevenin(matriz, terminal_a, terminal_b, tolerancia, max_iteraciones)
    except ValueError as exc:
        return (
            {
                "valido": False,
                "vth_V": None,
                "rth_ohm": None,
                "i_norton_A": None,
                "r_norton_ohm": None,
                "convergio": False,
                "residual_max": None,
                "motivo": str(exc),
            },
            None,
        )
    i_norton, r_norton = equivalente_norton(calculado)
    return (
        {
            "valido": True,
            "vth_V": calculado.vth,
            "rth_ohm": calculado.rth,
            "i_norton_A": i_norton,
            "r_norton_ohm": r_norton,
            "convergio": calculado.convergio,
            "residual_max": calculado.residual_max,
            "motivo": None,
        },
        calculado,
    )


def _umbral_residual(matriz: MatrizDispersa) -> float:
    """Umbral de residual relativo de la Capa 5 (§7.5): ``UMBRAL_RESIDUAL · max|b|``.

    El residual ``‖b − G·V‖∞`` se mide en ampere y su escala depende del
    término independiente del sistema, así que el umbral se calcula aquí, con
    la matriz a la vista, y no con una constante absoluta en la Capa 5. Si
    ``b`` es nulo se conserva ``UMBRAL_RESIDUAL`` para no admitir un residual
    de escala cero.
    """
    magnitud_b = max((abs(valor) for valor in matriz.b), default=0.0)
    return UMBRAL_RESIDUAL * magnitud_b if magnitud_b else UMBRAL_RESIDUAL


def _evaluar_drenaje(
    candidata: Candidata,
    equivalente: EquivalenteRed | None,
    original: dict,
    limites: dict,
    metodo: str,
    tolerancia: float,
    max_iteraciones: int,
    limite_v: float,
    omega_sugerido: float | None,
    omega_efectivo: float | None,
    umbral_residual: float,
) -> dict:
    """Capa 4 estima y simula la candidata de la Capa 3; Capa 5 la evalúa.

    La aceptación usa la simulación de la malla completa, nunca la estimación
    local. El criterio de residual es el umbral relativo que calcula la Capa 2
    (:func:`_umbral_residual`). No se incluye la ``estructura`` completa (§7.6,
    decisión 5).
    """
    simulacion = _simular_candidata(
        candidata.netlist, metodo, tolerancia, max_iteraciones, limite_v, omega_sugerido, omega_efectivo
    )
    cambio = candidata.cambios[0]
    estimacion = None if equivalente is None else asdict(estimar_rama(equivalente, cambio.ohmios_nominal))
    evaluada = evaluar_candidata(candidata.a_dict(), simulacion, original, limites, umbral_residual)
    return {
        "id": evaluada["id"],
        "tipo": evaluada["tipo"],
        "cambios": evaluada["cambios"],
        "netlist": evaluada["netlist"],
        "estimacion": estimacion,
        "simulacion": evaluada["simulacion"],
        "rama": evaluada["rama"],
        "comparacion": evaluada["comparacion"],
        "criterios": evaluada["criterios"],
        "aceptada": evaluada["aceptada"],
        "motivo_rechazo": evaluada["motivo_rechazo"],
    }


def proponer_solucion(
    netlist: str,
    metodo: str = "sor",
    omega: float | None = None,
    tolerancia: float = TOLERANCIA_POR_DEFECTO,
    max_iteraciones: int = MAX_ITERACIONES_POR_DEFECTO,
    limite_v: float = LIMITE_V_POR_DEFECTO,
    terminales: dict | None = None,
    alternativas: list[str] | None = None,
    valores_ohm: list[float] | None = None,
    limites: dict | None = None,
) -> dict:
    """Genera y evalúa alternativas correctivas (contrato §7).

    Orden del §7.1: simular la original, diagnosticar los nodos críticos,
    calcular el equivalente visto desde los terminales, generar las netlists
    candidatas, simular cada una completa y recomendar la que cumple. Los
    parámetros del método son los mismos para la original y las candidatas.
    Un equivalente inválido se informa en ``equivalente.valido`` y no es 422.

    Raises:
        ErrorValidacion: si la petición infringe el §7.2.
        ErrorNetlist: si la netlist no se puede leer.
    """
    validar_netlist_no_vacia(netlist)
    validar_parametros(
        metodo=metodo, tolerancia=tolerancia, omega=omega, max_iteraciones=max_iteraciones, limite_v=limite_v
    )
    leida = leer_netlist(netlist)
    estructura = describir_netlist(leida)
    limites = {clave: (limites or {}).get(clave) for clave in LIMITES_FISICOS}
    _validar_solucion(terminales or {}, alternativas, valores_ohm, limites, estructura["n"])
    if alternativas is None:
        alternativas = [TIPO_DRENAJE]

    sistema = construir_sistema(leida)
    matriz = _matriz(sistema)
    omega_sugerido, omega_efectivo = _seleccionar_omega(metodo, matriz, omega)
    resultado = _resolver(metodo, sistema, tolerancia, _omega_de_resolucion(omega_efectivo), max_iteraciones)
    original = resumen_simulacion(
        resultado.potenciales,
        estructura,
        limite_v,
        _metricas_solucion(metodo, resultado, omega_sugerido, omega_efectivo),
    )

    terminales = terminales or {}
    b = terminales.get("b")
    a = terminales.get("a")
    if a is None:
        a = max(range(len(resultado.potenciales)), key=lambda i: abs(resultado.potenciales[i]))

    equivalente, calculado = _equivalente(matriz, a, b, tolerancia, max_iteraciones)
    if valores_ohm is not None:
        valores = list(valores_ohm)
    elif calculado is None:
        valores = []
    else:
        valores = sugerir_valores_drenaje(calculado.vth, calculado.rth, limite_v)

    candidatas = []
    if TIPO_DRENAJE in alternativas and valores:
        umbral_residual = _umbral_residual(matriz)
        candidatas = [
            _evaluar_drenaje(
                candidata, calculado, original, limites, metodo, tolerancia,
                max_iteraciones, limite_v, omega_sugerido, omega_efectivo, umbral_residual,
            )
            for candidata in candidatas_drenaje(netlist, a, valores, b)
        ]
    seleccion = seleccionar(candidatas)

    avisos = advertencias(limites)
    pendientes = [t for t in alternativas if t not in ALTERNATIVAS_IMPLEMENTADAS]
    if pendientes:
        avisos.append(
            f"Las alternativas {', '.join(pendientes)} todavía no están implementadas; "
            "solo se generan drenajes (A)."
        )

    return {
        "parametros": {
            "metodo": metodo,
            "tolerancia": tolerancia,
            "max_iteraciones": max_iteraciones,
            "limite_v": limite_v,
            "limites": limites,
        },
        "original": {"netlist": netlist, "simulacion": original},
        "nodos_criticos": nodos_criticos(original, estructura),
        "terminales": {
            "a": a,
            "b": b,
            "a_netlist": a + 1,
            "b_netlist": 0 if b is None else b + 1,
            "orientacion": ORIENTACION_TERMINALES,
        },
        "equivalente": equivalente,
        "candidatas": candidatas,
        "recomendada": seleccion["recomendada"],
        "resultado": seleccion["resultado"],
        "razon_seleccion": seleccion["razon_seleccion"],
        "advertencias": avisos,
    }

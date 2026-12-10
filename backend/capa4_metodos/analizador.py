"""Conclusión automática en español a partir de los resultados de los métodos.

Solo biblioteca estándar: recibe los :class:`ResultadoSolucion` ya calculados
y no conoce la API ni las otras capas.

El costo se compara en **barridos** (trabajo equivalente): Jacobi, Gauss-Seidel
y SOR hacen un barrido por iteración; SSOR hace dos (adelante y atrás), así que
su trabajo equivalente es ``2 × iteraciones``.

SOR y SSOR usan ω **independiente**: cada uno informa su ω efectivo, su ω
sugerido, la estrategia con la que se eligió, el tiempo de selección, el de
resolución y el total. El ω de la heurística nunca se presenta como óptimo
global: según ``estrategia_omega`` es una sugerencia bajo las hipótesis de
Young, el resultado de un barrido medido o la semilla de SSOR.
"""

from __future__ import annotations

from .tipos import ResultadoSolucion

NOMBRES = {
    "jacobi": "Jacobi",
    "gauss_seidel": "Gauss-Seidel",
    "sor": "SOR",
    "ssor": "SSOR",
}
BARRIDOS_POR_ITERACION = {"jacobi": 1, "gauss_seidel": 1, "sor": 1, "ssor": 2}
USAN_OMEGA = ("sor", "ssor")

# Cómo justifica la biblioteca el ω que informa. Ninguna estrategia es un
# óptimo global: las dos primeras sugieren, la de SSOR arranca de una semilla.
_EXPLICACION_ESTRATEGIA = {
    "young": "es una sugerencia bajo las cuatro hipótesis de Young, no un óptimo global",
    "barrido": (
        "sale de un barrido medido sobre la rejilla de ω con refinamientos, "
        "no es un óptimo demostrado"
    ),
    "semilla_ssor": (
        "parte de una semilla derivada del ω de SOR y se refina con un barrido medido, "
        "no es un óptimo demostrado"
    ),
    "manual": "es el valor manual de la petición, no un óptimo calculado",
    "demo": (
        "es el valor con el que se precalculó el dataset del Modo Demo, "
        "no un óptimo calculado en esta corrida"
    ),
}
_EXPLICACION_POR_DEFECTO = "es un valor sugerido de ω, no un óptimo global"

# Frases del detalle por método cuando el costo de selección de ω no se midió.
_SIN_SELECCION_MEDIDA = (
    "sin tiempo de selección de ω medido (el dataset del Modo Demo no lo registra)"
)
_SIN_SELECCION_INFORMADA = "tiempo de selección de ω no informado"
_SIN_TOTAL = "tiempo total no informado"


def trabajo_equivalente(metodo: str, iteraciones: int) -> int:
    """Barridos completos sobre la malla que hizo el método."""
    return BARRIDOS_POR_ITERACION.get(metodo, 1) * iteraciones


def generar_conclusion(
    resultados: dict[str, ResultadoSolucion],
    omega: float | None = None,
    *,
    omega_efectivo_sor: float | None = None,
    omega_efectivo_ssor: float | None = None,
    omega_sugerido_sor: float | None = None,
    omega_sugerido_ssor: float | None = None,
    estrategia_sor: str | None = None,
    estrategia_ssor: str | None = None,
    tiempo_seleccion_sor: float | None = None,
    tiempo_seleccion_ssor: float | None = None,
    modo_demo: bool = False,
) -> str:
    """Texto analítico que compara los métodos.

    ``resultados`` va de clave de método (``jacobi``, ``gauss_seidel``, ``sor``,
    ``ssor``) a su resultado. ``omega`` es el ω de respaldo cuando no se informa
    el valor efectivo de cada método: se conserva para los llamadores anteriores
    que usaban un solo número para SOR y SSOR.

    El ω de SOR y el de SSOR se reciben por separado (``omega_efectivo_sor`` y
    ``omega_efectivo_ssor``) junto con el sugerido y la estrategia de cada uno.
    ``tiempo_seleccion_sor`` y ``tiempo_seleccion_ssor`` son el costo medido de
    elegir ω; con ``modo_demo = True`` no se inventan: el texto dice que el
    dataset precalculado no los registra y omite el tiempo total.

    El texto distingue, por método, iteraciones, barridos equivalentes, residual
    máximo con su convergencia, tiempo de resolución y, en SOR y SSOR, tiempo de
    selección de ω y tiempo total. El ω se presenta como sugerencia (hipótesis de
    Young, semilla de SSOR, valor manual o del dataset), nunca como óptimo global.
    """
    if not resultados:
        return "No hay resultados para comparar."

    def efectivo(metodo: str) -> float | None:
        """ω con el que se resolvió cada método que usa ω."""
        if metodo == "sor":
            return omega_efectivo_sor if omega_efectivo_sor is not None else omega
        if metodo == "ssor":
            return omega_efectivo_ssor if omega_efectivo_ssor is not None else omega
        return None

    def sugerido(metodo: str) -> float | None:
        return omega_sugerido_sor if metodo == "sor" else omega_sugerido_ssor

    def estrategia(metodo: str) -> str | None:
        return estrategia_sor if metodo == "sor" else estrategia_ssor

    def seleccion(metodo: str) -> float | None:
        return tiempo_seleccion_sor if metodo == "sor" else tiempo_seleccion_ssor

    def etiqueta(metodo: str) -> str:
        nombre = NOMBRES.get(metodo, metodo)
        valor = efectivo(metodo)
        return f"{nombre} con ω={valor:g}" if valor is not None else nombre

    convergentes = {m: r for m, r in resultados.items() if r.convergio}
    no_convergentes = [m for m, r in resultados.items() if not r.convergio]

    if not convergentes:
        return (
            "Ningún método alcanzó la tolerancia con el máximo de iteraciones indicado. "
            "Aumente el máximo de iteraciones o relaje la tolerancia."
        )

    orden = sorted(
        convergentes,
        key=lambda m: (trabajo_equivalente(m, convergentes[m].iteraciones), convergentes[m].tiempo_s),
    )
    mejor = orden[0]
    r_mejor = convergentes[mejor]
    frases = [
        # No se dice «óptimo»: el ω de SOR y SSOR es una sugerencia heurística y el
        # criterio es de menor trabajo equivalente, no una optimalidad demostrada.
        f"{etiqueta(mejor)} fue el de menor trabajo equivalente con {r_mejor.iteraciones} iteraciones"
        + (
            f" ({trabajo_equivalente(mejor, r_mejor.iteraciones)} barridos equivalentes)"
            if BARRIDOS_POR_ITERACION.get(mejor, 1) > 1
            else ""
        )
        + f" y residual máximo de {r_mejor.residual_max:.2e}."
    ]

    if "jacobi" in convergentes and mejor != "jacobi":
        r_j = convergentes["jacobi"]
        factor = trabajo_equivalente("jacobi", r_j.iteraciones) / max(
            trabajo_equivalente(mejor, r_mejor.iteraciones), 1
        )
        frases.append(
            f"Frente a Jacobi ({r_j.iteraciones} iteraciones) redujo el trabajo {factor:.1f} veces."
        )

    if "jacobi" in convergentes and "gauss_seidel" in convergentes:
        it_j = convergentes["jacobi"].iteraciones
        it_gs = convergentes["gauss_seidel"].iteraciones
        frases.append(
            f"Gauss-Seidel necesitó {it_gs} iteraciones, cerca de la mitad que Jacobi ({it_j}), "
            "porque usa en el mismo barrido los potenciales ya actualizados."
            if it_gs * 1.6 <= it_j
            else f"Gauss-Seidel necesitó {it_gs} iteraciones frente a {it_j} de Jacobi."
        )

    if "ssor" in convergentes:
        r_s = convergentes["ssor"]
        frases.append(
            f"SSOR convergió en {r_s.iteraciones} iteraciones, equivalentes a "
            f"{trabajo_equivalente('ssor', r_s.iteraciones)} barridos por su doble pasada."
        )

    if len(orden) > 1:
        peor = orden[-1]
        frases.append(
            f"El más costoso fue {etiqueta(peor)} con {convergentes[peor].iteraciones} iteraciones."
        )

    if no_convergentes:
        nombres = ", ".join(etiqueta(m) for m in no_convergentes)
        frases.append(f"No alcanzaron la tolerancia: {nombres}.")

    frases.append(
        "Detalle por método: "
        + " ".join(
            _detalle(metodo, etiqueta(metodo), r, seleccion(metodo), modo_demo)
            for metodo, r in resultados.items()
        )
    )

    notas_omega = []
    for metodo in USAN_OMEGA:
        if metodo not in resultados:
            continue
        valor = efectivo(metodo)
        if valor is None:
            continue
        explicacion = _EXPLICACION_ESTRATEGIA.get(estrategia(metodo), _EXPLICACION_POR_DEFECTO)
        notas_omega.append(f"El ω de {NOMBRES[metodo]} ({valor:g}) {explicacion}.")
        valor_sugerido = sugerido(metodo)
        if valor_sugerido is not None and valor_sugerido != valor:
            notas_omega.append(
                f"La heurística sugirió ω={valor_sugerido:g}, pero se resolvió con ω={valor:g}."
            )
    if notas_omega:
        frases.append(" ".join(notas_omega))

    return " ".join(frases)


def _detalle(
    metodo: str,
    etiqueta: str,
    resultado: ResultadoSolucion,
    tiempo_seleccion: float | None,
    modo_demo: bool,
) -> str:
    """Frase con las magnitudes separadas de un método.

    El tiempo total solo se informa cuando el costo de selección de ω se midió:
    sumarlo como cero cuando falta sería inventar un dato que nadie midió.
    """
    datos = [
        f"{etiqueta}: {resultado.iteraciones} iteraciones",
        f"{trabajo_equivalente(metodo, resultado.iteraciones)} barridos equivalentes",
        (
            f"residual máximo {resultado.residual_max:.2e} "
            f"({'convergió' if resultado.convergio else 'no convergió'})"
        ),
        f"tiempo de resolución {resultado.tiempo_s:g} s",
    ]
    if metodo in USAN_OMEGA:
        if tiempo_seleccion is not None:
            datos.append(f"tiempo de selección de ω {tiempo_seleccion:g} s")
            datos.append(f"tiempo total {resultado.tiempo_s + tiempo_seleccion:g} s")
        else:
            datos.append(_SIN_SELECCION_MEDIDA if modo_demo else _SIN_SELECCION_INFORMADA)
            datos.append(_SIN_TOTAL)
    else:
        datos.append("sin selección de ω")
    return ", ".join(datos) + "."

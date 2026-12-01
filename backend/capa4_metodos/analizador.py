"""Conclusión automática en español a partir de los resultados de los métodos.

Solo biblioteca estándar: recibe los :class:`ResultadoSolucion` ya calculados
y no conoce la API ni las otras capas.

El costo se compara en **barridos** (trabajo equivalente): Jacobi, Gauss-Seidel
y SOR hacen un barrido por iteración; SSOR hace dos (adelante y atrás), así que
su trabajo equivalente es ``2 × iteraciones``.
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


def trabajo_equivalente(metodo: str, iteraciones: int) -> int:
    """Barridos completos sobre la malla que hizo el método."""
    return BARRIDOS_POR_ITERACION.get(metodo, 1) * iteraciones


def generar_conclusion(resultados: dict[str, ResultadoSolucion], omega: float) -> str:
    """Texto analítico que compara los métodos.

    ``resultados`` va de clave de método (``jacobi``, ``gauss_seidel``, ``sor``,
    ``ssor``) a su resultado. ``omega`` es el factor usado por SOR y SSOR.
    """
    if not resultados:
        return "No hay resultados para comparar."

    def etiqueta(metodo: str) -> str:
        nombre = NOMBRES.get(metodo, metodo)
        return f"{nombre} con ω={omega:g}" if metodo in USAN_OMEGA else nombre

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
        f"{etiqueta(mejor)} fue el más óptimo con {r_mejor.iteraciones} iteraciones"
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

    return " ".join(frases)

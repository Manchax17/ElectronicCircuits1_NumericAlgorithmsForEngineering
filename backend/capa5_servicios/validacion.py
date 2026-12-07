"""
Capa 5 — Servicios: comparación de potenciales simulados y medidos (Sprint 3, guía 2.7).

Para cada nodo con medición:

- error firmado ``e = V_sim − V_med`` (V);
- error absoluto ``|e|`` (V);
- error relativo ``100·|e| / |V_med|`` (%), que se **omite** cuando
  ``|V_med|`` es menor que el umbral (medición nula o demasiado pequeña para
  que el porcentaje tenga sentido).

El resumen da la media y el máximo de los errores absolutos y relativos.
Sin mediciones, el estado es ``"pendiente"`` y no se informa ningún error:
nunca se rellenan valores.

Recibe listas y diccionarios nativos (las mediciones llegan de la Capa 3 por
medio de la Capa 2); no importa otras capas.

Rol responsable: especialista de datos y servicios.
"""

from __future__ import annotations

import csv
import io
import math

MINIMO_RELATIVO_V = 0.01
"""|V_med| mínimo para calcular el error relativo (propuesta; se usa la incertidumbre si es mayor)."""

ESTADO_PENDIENTE = "pendiente"
ESTADO_PARCIAL = "parcial"
ESTADO_COMPLETA = "completa"

COLUMNAS_CSV = (
    "nodo_0based",
    "simulado_V",
    "medido_V",
    "error_V",
    "error_abs_V",
    "error_rel_pct",
    "observacion",
)


def umbral_relativo(incertidumbre_V: float | None = None, minimo_V: float = MINIMO_RELATIVO_V) -> float:
    """Umbral de |V_med| para el error relativo: el mayor entre el mínimo y la incertidumbre."""
    if incertidumbre_V is not None and math.isfinite(incertidumbre_V) and incertidumbre_V > 0:
        return max(minimo_V, incertidumbre_V)
    return minimo_V


def comparar_mediciones(
    potenciales: list[float],
    mediciones: list[dict],
    incertidumbre_V: float | None = None,
    minimo_relativo_V: float = MINIMO_RELATIVO_V,
) -> dict:
    """Compara la simulación con las mediciones nodo por nodo.

    ``mediciones`` es una lista de ``{"nodo": int (0-based), "medido_V": float,
    "observacion": str (opcional)}``. Devuelve ``estado``, ``filas`` (una por
    nodo de la red, con ``None`` donde no hay medición) y ``resumen``.

    Raises:
        ValueError: si no hay potenciales, un nodo está fuera de rango o se
            repite, o un valor no es finito.
    """
    n = len(potenciales)
    if n == 0:
        raise ValueError("No hay potenciales simulados para comparar.")
    if not (math.isfinite(minimo_relativo_V) and minimo_relativo_V > 0):
        raise ValueError("El mínimo para el error relativo debe ser un número positivo.")

    por_nodo: dict[int, dict] = {}
    for m in mediciones:
        nodo = m["nodo"]
        if isinstance(nodo, bool) or not isinstance(nodo, int) or not 0 <= nodo < n:
            raise ValueError(f"La medición del nodo {nodo!r} no corresponde a un nodo de 0 a {n - 1}.")
        if nodo in por_nodo:
            raise ValueError(f"El nodo {nodo} tiene más de una medición.")
        if not math.isfinite(m["medido_V"]):
            raise ValueError(f"La medición del nodo {nodo} no es un número finito.")
        por_nodo[nodo] = m

    umbral = umbral_relativo(incertidumbre_V, minimo_relativo_V)
    filas = []
    for nodo, simulado in enumerate(potenciales):
        m = por_nodo.get(nodo)
        if m is None:
            filas.append(
                {"nodo": nodo, "simulado_V": simulado, "medido_V": None, "error_V": None, "error_abs_V": None,
                 "error_rel_pct": None, "relativo_omitido": False, "observacion": ""}
            )
            continue
        medido = m["medido_V"]
        error = simulado - medido
        omitido = abs(medido) < umbral
        filas.append(
            {
                "nodo": nodo,
                "simulado_V": simulado,
                "medido_V": medido,
                "error_V": error,
                "error_abs_V": abs(error),
                "error_rel_pct": None if omitido else 100.0 * abs(error) / abs(medido),
                "relativo_omitido": omitido,
                "observacion": m.get("observacion", "") or "",
            }
        )

    medidas = [f for f in filas if f["medido_V"] is not None]
    relativas = [f for f in medidas if f["error_rel_pct"] is not None]
    peor_abs = max(medidas, key=lambda f: (f["error_abs_V"], -f["nodo"]), default=None)
    peor_rel = max(relativas, key=lambda f: (f["error_rel_pct"], -f["nodo"]), default=None)

    if not medidas:
        estado = ESTADO_PENDIENTE
    elif len(medidas) < n:
        estado = ESTADO_PARCIAL
    else:
        estado = ESTADO_COMPLETA

    resumen = {
        "n_nodos": n,
        "n_medidos": len(medidas),
        "nodos_sin_medicion": [f["nodo"] for f in filas if f["medido_V"] is None],
        "media_abs_V": _media([f["error_abs_V"] for f in medidas]),
        "max_abs_V": peor_abs["error_abs_V"] if peor_abs else None,
        "nodo_max_abs": peor_abs["nodo"] if peor_abs else None,
        "media_error_firmado_V": _media([f["error_V"] for f in medidas]),
        "media_rel_pct": _media([f["error_rel_pct"] for f in relativas]),
        "max_rel_pct": peor_rel["error_rel_pct"] if peor_rel else None,
        "nodo_max_rel": peor_rel["nodo"] if peor_rel else None,
        "n_relativos_omitidos": sum(1 for f in medidas if f["relativo_omitido"]),
        "umbral_relativo_V": umbral,
    }
    return {"estado": estado, "filas": filas, "resumen": resumen}


def exportar_validacion_csv(comparacion: dict) -> str:
    """CSV de la comparación (una fila por nodo); celdas vacías donde no hay medición."""
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(COLUMNAS_CSV)
    for f in comparacion["filas"]:
        escritor.writerow(
            [
                f["nodo"],
                _celda(f["simulado_V"]),
                _celda(f["medido_V"]),
                _celda(f["error_V"]),
                _celda(f["error_abs_V"]),
                _celda(f["error_rel_pct"]),
                f["observacion"],
            ]
        )
    return salida.getvalue()


def _media(valores: list[float]) -> float | None:
    return sum(valores) / len(valores) if valores else None


def _celda(valor: float | None) -> str:
    return "" if valor is None else repr(float(valor))

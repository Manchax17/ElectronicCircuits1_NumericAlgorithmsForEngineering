"""
Capa 5 — Servicios: exportación de resultados a CSV.

Genera el archivo descargable de la vista Simulación. Una fila por nodo
(0-based) con su potencial, el porcentaje del límite y el estado del
semáforo; las métricas del método se repiten en cada fila para que el CSV se
pueda abrir y filtrar en una hoja de cálculo sin perder contexto.

Rol responsable: especialista de datos y servicios.
"""

from __future__ import annotations

import csv
import io

from .semaforo import clasificar_nodos

COLUMNAS = (
    "nodo_0based",
    "potencial_V",
    "porcentaje_limite",
    "estado_semaforo",
    "limite_V",
    "metodo",
    "omega",
    "iteraciones",
    "convergio",
    "residual_max",
    "tiempo_s",
)


def exportar_csv(
    potenciales: list[float],
    limite_v: float,
    metricas: dict,
    ruta: str | None = None,
) -> str:
    """Devuelve el CSV como texto y, si se indica ``ruta``, también lo escribe.

    ``metricas`` debe traer ``metodo``, ``omega``, ``iteraciones``,
    ``convergio``, ``residual_max`` y ``tiempo_s``.

    Raises:
        ValueError: si faltan potenciales o métricas, o el límite no es positivo.
        OSError: si no se puede escribir en ``ruta``.
    """
    if not potenciales:
        raise ValueError("No hay potenciales para exportar.")
    faltantes = [c for c in COLUMNAS[5:] if c not in metricas]
    if faltantes:
        raise ValueError(f"Faltan métricas del método: {', '.join(faltantes)}.")

    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(COLUMNAS)
    for nodo in clasificar_nodos(potenciales, limite_v):
        escritor.writerow(
            (
                nodo["nodo"],
                _f(nodo["potencial_V"]),
                f"{nodo['porcentaje_limite']:.2f}",
                nodo["estado"],
                _f(limite_v),
                metricas["metodo"],
                "" if metricas["omega"] is None else _f(metricas["omega"]),
                metricas["iteraciones"],
                "si" if metricas["convergio"] else "no",
                f"{metricas['residual_max']:.3e}",
                f"{metricas['tiempo_s']:.6f}",
            )
        )
    texto = salida.getvalue()

    if ruta is not None:
        with open(ruta, "w", encoding="utf-8", newline="") as archivo:
            archivo.write(texto)
    return texto


def _f(valor: float) -> str:
    return f"{float(valor):.6f}".rstrip("0").rstrip(".") or "0"

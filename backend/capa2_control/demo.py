"""
Capa 2 — Control: Modo Demo (malla 50×50 precalculada).

En la feria, comparar los 4 métodos sobre 2500 nodos en Python puro tarda
varios segundos. El dataset ``datos/demo_50x50.json`` (lo genera
``datos/generador.py``) guarda los resultados de la malla 50×50 con falla en
el centro. Si la netlist pedida es esa misma malla (misma huella) y los
parámetros coinciden, la API responde desde el dataset.

Rol responsable: líder / Capa 2.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from capa3_traduccion import huella_netlist

RUTA_DATASET = Path(__file__).resolve().parents[2] / "datos" / "demo_50x50.json"


@lru_cache(maxsize=1)
def cargar_dataset(ruta: Path = RUTA_DATASET) -> dict | None:
    """Lee el dataset una sola vez; ``None`` si no existe o está dañado."""
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def buscar(netlist: str, tolerancia: float, omega: float, max_iteraciones: int) -> dict | None:
    """Dataset precalculado si la consulta coincide con él; si no, ``None``."""
    dataset = cargar_dataset()
    if dataset is None:
        return None
    p = dataset["parametros"]
    if not (
        math.isclose(tolerancia, p["tolerancia"], rel_tol=1e-12)
        and math.isclose(omega, p["omega"], rel_tol=1e-12)
        and max_iteraciones == p["max_iteraciones"]
    ):
        return None
    if huella_netlist(netlist) != dataset["huella_netlist"]:
        return None
    return dataset

"""
Generador de datos del Sprint 2 (rol D).

Escribe, a partir de la Capa 3 (``generar_malla_unificada``) y la Capa 4:

- ``datos/malla_3x3.json``: la malla del montaje físico con los parámetros
  unificados (enlaces 1 kΩ, fugas 10 kΩ, fuente de 5 V con 220 Ω en serie),
  índices 0-based, el sistema disperso y la solución de referencia.
- ``datos/demo_50x50.json``: resultados precalculados de los 4 métodos sobre
  la malla 50×50 con falla en el centro, para el Modo Demo de ``/comparar``.

Uso (desde la raíz del repositorio)::

    backend/.venv/bin/python datos/generador.py            # ambos archivos
    backend/.venv/bin/python datos/generador.py --solo-3x3

No usa NumPy: la solución de referencia sale de Gauss-Seidel con tolerancia
1e-15, y ``tests/test_datos.py`` la contrasta con ``numpy.linalg.solve``.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from capa3_traduccion import (  # noqa: E402
    FUENTE_V,
    R_ENLACE_OHM,
    R_FUGA_OHM,
    R_SERIE_OHM,
    construir_sistema,
    generar_malla_unificada,
    huella_netlist,
)
from capa4_metodos import MatrizDispersa, gauss_seidel, jacobi, sor, ssor  # noqa: E402

DATOS = RAIZ / "datos"
SOLVERS = {"jacobi": jacobi, "gauss_seidel": gauss_seidel, "sor": sor, "ssor": ssor}

# Deben coincidir con los valores por defecto de la Capa 2 para activar el Modo Demo.
TOLERANCIA = 1e-8
OMEGA = 1.6
MAX_ITERACIONES = 10_000


def _matriz(sistema: dict) -> MatrizDispersa:
    return MatrizDispersa(sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"])


def _redondear(valores: list[float], cifras: int = 12) -> list[float]:
    return [float(f"{v:.{cifras}g}") for v in valores]


def generar_3x3() -> dict:
    filas = columnas = 3
    nodo_falla = 4  # centro, 0-based
    netlist = generar_malla_unificada(filas, columnas, nodo_falla)
    sistema = construir_sistema(netlist)
    referencia = gauss_seidel(_matriz(sistema), 1e-15, 1.0, 100_000)
    return {
        "descripcion": (
            "Malla 3x3 del montaje físico: 12 enlaces de 1 kΩ, 9 fugas de 10 kΩ y fuente de falla "
            "de 5 V con 220 Ω en serie en el nodo central. Índices 0-based (0 a 8)."
        ),
        "parametros": {
            "r_enlace_ohm": R_ENLACE_OHM,
            "r_fuga_ohm": R_FUGA_OHM,
            "fuente_v": FUENTE_V,
            "r_serie_ohm": R_SERIE_OHM,
            "g_enlace_mS": 1000.0 / R_ENLACE_OHM,
            "g_fuga_mS": 1000.0 / R_FUGA_OHM,
        },
        "filas": filas,
        "columnas": columnas,
        "nodo_falla": nodo_falla,
        "netlist": netlist,
        "matriz": sistema,
        "solucion_referencia": referencia.potenciales,
    }


def generar_demo_50x50() -> dict:
    filas = columnas = 50
    nodo_falla = (filas // 2) * columnas + columnas // 2
    netlist = generar_malla_unificada(filas, columnas, nodo_falla)
    sistema = construir_sistema(netlist)
    resultados = {}
    for clave, metodo in SOLVERS.items():
        inicio = time.perf_counter()
        r = metodo(_matriz(sistema), TOLERANCIA, OMEGA, MAX_ITERACIONES)
        print(f"  {clave}: {r.iteraciones} iteraciones, {time.perf_counter() - inicio:.1f} s", flush=True)
        resultados[clave] = {
            "convergio": r.convergio,
            "iteraciones": r.iteraciones,
            "tiempo_s": r.tiempo_s,
            "residual_max": r.residual_max,
            "historial": _redondear(r.historial, 6),
            "potenciales": _redondear(r.potenciales),
        }
    return {
        "descripcion": "Modo Demo: malla 50x50 (1 kΩ, 10 kΩ, 5 V + 220 Ω) con falla en el nodo central.",
        "filas": filas,
        "columnas": columnas,
        "n": sistema["n"],
        "nodo_falla": nodo_falla,
        "huella_netlist": huella_netlist(netlist),
        "parametros": {"tolerancia": TOLERANCIA, "omega": OMEGA, "max_iteraciones": MAX_ITERACIONES},
        "resultados": resultados,
    }


def _escribir(nombre: str, datos: dict, indent: int | None) -> None:
    ruta = DATOS / nombre
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    print(f"Escrito {ruta.relative_to(RAIZ)} ({ruta.stat().st_size / 1024:.0f} KiB)")


def main() -> None:
    _escribir("malla_3x3.json", generar_3x3(), indent=2)
    if "--solo-3x3" not in sys.argv:
        print("Precalculando la malla 50x50 (puede tardar)...")
        _escribir("demo_50x50.json", generar_demo_50x50(), indent=None)


if __name__ == "__main__":
    main()

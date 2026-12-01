"""Pruebas de los datos del Sprint 2 (``datos/malla_3x3.json`` y el dataset del Modo Demo).

NumPy se usa solo aquí, en ``tests/``, como solución de referencia.
"""

import json
from pathlib import Path

import numpy as np
import pytest

from capa3_traduccion import construir_sistema, generar_malla_unificada, huella_netlist, leer_netlist
from capa4_metodos import MatrizDispersa, gauss_seidel, jacobi, sor, ssor
from tests.referencia import resolver_referencia

DATOS = Path(__file__).resolve().parents[2] / "datos"
MALLA = json.loads((DATOS / "malla_3x3.json").read_text(encoding="utf-8"))
DEMO = json.loads((DATOS / "demo_50x50.json").read_text(encoding="utf-8"))


def test_parametros_fisicos_unificados() -> None:
    p = MALLA["parametros"]
    assert (p["r_enlace_ohm"], p["r_fuga_ohm"], p["fuente_v"], p["r_serie_ohm"]) == (1000, 10000, 5, 220)
    netlist = leer_netlist(MALLA["netlist"])
    enlaces = [r for r in netlist.resistencias if 0 not in (r.a, r.b)]
    fugas = [r for r in netlist.resistencias if 0 in (r.a, r.b)]
    assert len(enlaces) == 12 and all(r.ohmios == 1000 for r in enlaces)
    assert len(fugas) == 9 and all(r.ohmios == 10000 for r in fugas)
    assert [(v.voltios, v.ohmios_serie) for v in netlist.fuentes_tension] == [(5, 220)]


def test_indices_0_based() -> None:
    assert MALLA["nodo_falla"] == 4
    assert MALLA["matriz"]["n"] == 9
    indices = {j for fila in MALLA["matriz"]["vecinos"] for j, _ in fila}
    assert indices == set(range(9))
    assert MALLA["matriz"]["b"].index(max(MALLA["matriz"]["b"])) == MALLA["nodo_falla"]


def test_matriz_coincide_con_la_capa_3() -> None:
    assert construir_sistema(MALLA["netlist"]) == MALLA["matriz"]
    assert MALLA["netlist"] == generar_malla_unificada(3, 3, 4)


def test_solucion_de_referencia_contra_numpy() -> None:
    referencia = resolver_referencia(MALLA["matriz"])
    assert np.max(np.abs(np.array(MALLA["solucion_referencia"]) - referencia)) < 1e-9


@pytest.mark.parametrize(("metodo", "omega"), ((jacobi, 1.0), (gauss_seidel, 1.0), (sor, 1.6), (ssor, 1.6)))
def test_metodos_sobre_la_malla_unificada(metodo, omega: float) -> None:
    resultado = metodo(MatrizDispersa(**MALLA["matriz"]), 1e-8, omega, 10_000)
    referencia = resolver_referencia(MALLA["matriz"])
    assert resultado.convergio
    assert np.max(np.abs(np.array(resultado.potenciales) - referencia)) < 1e-6


def test_conservacion_de_corriente() -> None:
    """Lo que entrega la fuente por los 220 Ω sale todo por las fugas: Σ g_t·V_i = I_inyectada."""
    v = MALLA["solucion_referencia"]
    g_fuga = 1 / MALLA["parametros"]["r_fuga_ohm"]
    inyectada = (MALLA["parametros"]["fuente_v"] - v[MALLA["nodo_falla"]]) / MALLA["parametros"]["r_serie_ohm"]
    assert sum(g_fuga * vi for vi in v) == pytest.approx(inyectada, rel=1e-9)


def test_potenciales_fisicamente_razonables() -> None:
    v = MALLA["solucion_referencia"]
    assert all(0 < vi < 5 for vi in v)
    assert max(v) == v[MALLA["nodo_falla"]]


def test_dataset_demo_corresponde_a_la_malla_50x50() -> None:
    netlist = generar_malla_unificada(50, 50, DEMO["nodo_falla"])
    assert DEMO["n"] == 2500
    assert DEMO["huella_netlist"] == huella_netlist(netlist)
    assert set(DEMO["resultados"]) == {"jacobi", "gauss_seidel", "sor", "ssor"}
    for datos in DEMO["resultados"].values():
        assert datos["convergio"]
        assert len(datos["potenciales"]) == 2500
        assert len(datos["historial"]) == datos["iteraciones"]

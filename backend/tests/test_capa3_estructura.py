"""Pruebas de la Capa 3 añadidas en el Sprint 2: fuente de tensión, estructura 0-based y ecuaciones."""

import pytest

from capa3_traduccion import (
    ErrorNetlist,
    construir_sistema,
    describir_netlist,
    generar_malla,
    generar_malla_unificada,
    huella_netlist,
    leer_netlist,
)

MALLA = generar_malla_unificada(3, 3, 4)


def test_fuente_de_tension_equivale_a_su_norton() -> None:
    con_v = "R1 1 2 1000\nR2 1 0 10000\nR3 2 0 10000\nV1 1 0 5 220\n"
    norton = f"R1 1 2 1000\nR2 1 0 10000\nR3 2 0 10000\nR4 1 0 220\nI1 0 1 {5 / 220!r}\n"
    assert construir_sistema(con_v) == pytest.approx(construir_sistema(norton))


def test_fuente_de_tension_entre_dos_nodos() -> None:
    sistema = construir_sistema("R1 1 0 100\nR2 2 0 100\nV1 1 2 10 50\n")
    assert sistema["b"] == pytest.approx([0.2, -0.2])
    assert sistema["vecinos"] == [[[1, -0.02]], [[0, -0.02]]]


def test_la_resistencia_serie_cuenta_como_camino_a_tierra() -> None:
    netlist = leer_netlist("R1 1 2 10\nV1 1 0 5 220\n")
    assert netlist.num_nodos == 2


@pytest.mark.parametrize(
    ("texto", "fragmento"),
    (
        ("R1 1 0 10\nV1 1 0 5\n", "4 campos"),
        ("R1 1 0 10\nV1 1 0 5 0\n", "serie de 'V1' debe ser positiva"),
        ("R1 1 0 10\nV1 1 0 cinco 220\n", "no es un número"),
    ),
)
def test_errores_de_fuente_de_tension(texto: str, fragmento: str) -> None:
    with pytest.raises(ErrorNetlist, match=fragmento) as info:
        leer_netlist(texto)
    assert info.value.linea == 2


def test_estructura_0_based_de_la_malla_3x3() -> None:
    e = describir_netlist(MALLA)
    assert (e["n"], e["filas"], e["columnas"], e["nodo_falla"]) == (9, 3, 3, 4)
    assert len(e["enlaces"]) == 12 and len(e["fugas"]) == 9
    assert {f["nodo"] for f in e["fugas"]} == set(range(9))
    assert all(0 <= x["a"] <= 8 and 0 <= x["b"] <= 8 for x in e["enlaces"])
    assert all(f["ohmios"] == 10000 for f in e["fugas"])
    (fuente,) = e["fuentes"]
    assert fuente["tipo"] == "V" and fuente["nodo"] == 4 and fuente["nodo_negativo"] is None
    assert fuente["amperios"] == pytest.approx(5 / 220)


def test_ecuaciones_nodales() -> None:
    ecuaciones = describir_netlist(MALLA)["ecuaciones"]
    assert len(ecuaciones) == 9
    centro = ecuaciones[4]
    assert centro["diagonal_mS"] == pytest.approx(4.1 + 1000 / 220)
    assert [t["nodo"] for t in centro["terminos"]] == [1, 3, 5, 7]
    assert centro["b_mA"] == pytest.approx(1000 * 5 / 220)
    assert centro["texto"] == "8.6455·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA"
    assert ecuaciones[0]["texto"] == "2.1·V0 − 1·V1 − 1·V3 = 0 mA"


def test_nodo_de_falla_con_fuente_de_corriente() -> None:
    assert describir_netlist(generar_malla(2, 2, 1, 10, 3, 1.0))["nodo_falla"] == 2


def test_huella_ignora_comentarios_espacios_y_mayusculas() -> None:
    a = "# hola\nR1 1 0 10\nV1 1 0 5 220\n"
    b = "r1   1 0 10   # fuga\n\nv1 1 0 5 220"
    assert huella_netlist(a) == huella_netlist(b)
    assert huella_netlist(a) != huella_netlist("R1 1 0 11\nV1 1 0 5 220")


@pytest.mark.parametrize(("filas", "columnas", "nodo"), ((3, 3, 9), (3, 3, -1), (51, 3, 0), (0, 3, 0)))
def test_generador_unificado_rechaza_fuera_de_rango(filas: int, columnas: int, nodo: int) -> None:
    with pytest.raises(ValueError):
        generar_malla_unificada(filas, columnas, nodo)


def test_generador_exige_un_solo_tipo_de_falla() -> None:
    with pytest.raises(ValueError):
        generar_malla(3, 3, 1, 10, 5)
    with pytest.raises(ValueError):
        generar_malla(3, 3, 1, 10, 5, 1.0, fuente_v=5, r_serie=220)

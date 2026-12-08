"""Pruebas de estimación y verificación de ramas resistivas añadidas."""

import json
from pathlib import Path

import pytest

from capa4_metodos import (
    EquivalenteRed,
    MatrizDispersa,
    equivalente_thevenin,
    estimar_rama,
    verificar_rama,
)


FIXTURE = Path(__file__).parent / "fixtures" / "malla_3x3_fisica.json"


def cargar_malla() -> tuple[MatrizDispersa, dict]:
    """Carga la matriz física y conserva el diccionario para las copias."""
    datos = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return MatrizDispersa(**datos["matriz"]), datos["matriz"]


def test_estimaciones_locales_para_varias_resistencias() -> None:
    matriz, _ = cargar_malla()
    equivalente = equivalente_thevenin(matriz, 4)

    for rd, esperado in ((1000.0, 3.6082), (560.0, 3.2080), (470.0, 3.0603)):
        assert estimar_rama(equivalente, rd).vnuevo == pytest.approx(
            esperado, abs=1e-3
        )


def test_estimacion_de_corriente_potencia_y_reduccion() -> None:
    matriz, _ = cargar_malla()
    estimacion = estimar_rama(equivalente_thevenin(matriz, 4), 470.0)

    assert estimacion.corriente_rd == pytest.approx(0.0065113, abs=1e-5)
    assert estimacion.potencia_rd == pytest.approx(0.01993, abs=1e-4)
    assert estimacion.reduccion_porcentual == pytest.approx(28.65, abs=0.05)


def test_verificacion_de_rama_a_gnd_con_carga_de_470_ohmios() -> None:
    matriz, _ = cargar_malla()
    estimacion = estimar_rama(equivalente_thevenin(matriz, 4), 470.0)
    verificacion = verificar_rama(
        matriz, 4, None, 470.0, vnuevo_estimado=estimacion.vnuevo
    )

    assert verificacion.convergio
    assert verificacion.error_estimacion is not None
    assert verificacion.error_estimacion < 1e-6
    assert verificacion.max_potencial == pytest.approx(3.0603, abs=1e-3)
    assert verificacion.max_diferencia_vecinos == pytest.approx(0.500, abs=2e-3)


def test_verificacion_de_rama_entre_nodos() -> None:
    matriz, _ = cargar_malla()
    equivalente = equivalente_thevenin(matriz, 3, 4)
    estimacion = estimar_rama(equivalente, 500.0)
    verificacion = verificar_rama(
        matriz, 3, 4, 500.0, vnuevo_estimado=estimacion.vnuevo
    )

    assert estimacion.vnuevo == pytest.approx(-0.34088, abs=1e-4)
    assert verificacion.convergio
    assert verificacion.error_estimacion is not None
    assert verificacion.error_estimacion < 1e-6


def test_verificacion_no_modifica_la_matriz_original() -> None:
    matriz, _ = cargar_malla()
    diagonal_original = matriz.diagonal.copy()
    vecinos_originales = [fila.copy() for fila in matriz.vecinos]
    b_original = matriz.b.copy()

    verificar_rama(matriz, 4, None, 470.0)

    assert matriz.diagonal == diagonal_original
    assert matriz.vecinos == vecinos_originales
    assert matriz.b == b_original


@pytest.mark.parametrize("rd", (0.0, -1.0, float("nan"), float("inf")))
def test_resistencias_invalidas_lanzan_value_error(rd: float) -> None:
    equivalente = EquivalenteRed(0, None, 1.0, 1.0, 1.0, 1.0, True, 0.0)

    with pytest.raises(ValueError):
        estimar_rama(equivalente, rd)


@pytest.mark.parametrize("rd", (0.0, -1.0, float("nan"), float("inf")))
def test_verificacion_rechaza_resistencias_invalidas(rd: float) -> None:
    matriz, _ = cargar_malla()

    with pytest.raises(ValueError):
        verificar_rama(matriz, 4, None, rd)


@pytest.mark.parametrize(
    ("terminal_a", "terminal_b"),
    ((9, None), (-1, None), (4, 9), (4, -1), (3, 3)),
)
def test_terminales_invalidos_lanzan_value_error(
    terminal_a: int, terminal_b: int | None
) -> None:
    matriz, _ = cargar_malla()

    with pytest.raises(ValueError):
        verificar_rama(matriz, terminal_a, terminal_b, 470.0)


def test_reduccion_porcentual_es_none_si_vth_es_cero() -> None:
    equivalente = EquivalenteRed(0, None, 0.0, 10.0, 0.0, 10.0, True, 0.0)

    assert estimar_rama(equivalente, 470.0).reduccion_porcentual is None

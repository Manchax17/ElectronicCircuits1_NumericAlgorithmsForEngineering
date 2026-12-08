"""Pruebas de equivalentes de Thévenin y Norton en la Capa 4."""

import json
from pathlib import Path

import pytest

from capa4_metodos import (
    MatrizDispersa,
    equivalente_norton,
    equivalente_thevenin,
    omega_optimo,
    sor,
)


FIXTURE = Path(__file__).parent / "fixtures" / "malla_3x3_fisica.json"


def cargar_malla_fisica() -> tuple[MatrizDispersa, dict]:
    """Carga la matriz física de prueba y conserva sus datos originales."""
    datos = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return MatrizDispersa(**datos["matriz"]), datos["matriz"]


def test_fuente_de_cinco_voltios_y_resistencia_serie() -> None:
    matriz = MatrizDispersa(1, [1.0], [[]], [5.0])

    equivalente = equivalente_thevenin(matriz, 0)

    assert equivalente.vth == pytest.approx(5.0)
    assert equivalente.rth == pytest.approx(1.0)
    assert equivalente.i_norton == pytest.approx(5.0)
    assert equivalente.r_norton == pytest.approx(1.0)
    assert equivalente_norton(equivalente) == pytest.approx((5.0, 1.0))


@pytest.mark.parametrize(("diagonal", "esperado"), ((2.0, 2.5), (3.0, 5.0 / 3.0)))
def test_divisor_con_una_o_dos_cargas(diagonal: float, esperado: float) -> None:
    matriz = MatrizDispersa(1, [diagonal], [[]], [5.0])
    resultado = sor(matriz, 1e-12, omega_optimo(matriz), 100000)

    assert resultado.convergio
    assert resultado.potenciales[0] == pytest.approx(esperado, abs=1e-12)


def test_equivalente_fisico_entre_terminal_central_y_gnd() -> None:
    matriz, datos = cargar_malla_fisica()
    equivalente = equivalente_thevenin(matriz, 4)

    assert equivalente.vth == pytest.approx(4.2891, abs=1e-3)
    assert equivalente.rth == pytest.approx(188.72, abs=0.05)
    assert equivalente.i_norton == pytest.approx(0.0227273, abs=1e-6)
    assert equivalente.i_norton == pytest.approx(datos["b"][4], abs=1e-9)


def test_equivalente_fisico_entre_dos_nodos() -> None:
    matriz, _ = cargar_malla_fisica()
    equivalente = equivalente_thevenin(matriz, 3, 4)

    assert equivalente.vth == pytest.approx(-0.7006, abs=1e-3)
    assert equivalente.rth == pytest.approx(527.66, abs=0.05)


def test_estimacion_local_con_resistencia_de_carga() -> None:
    matriz, _ = cargar_malla_fisica()
    equivalente = equivalente_thevenin(matriz, 4)
    resistencia_carga = 470.0

    potencial_estimado = (
        equivalente.vth
        * resistencia_carga
        / (equivalente.rth + resistencia_carga)
    )

    diagonal_con_carga = matriz.diagonal.copy()
    diagonal_con_carga[4] += 1.0 / resistencia_carga
    matriz_con_carga = MatrizDispersa(
        n=matriz.n,
        diagonal=diagonal_con_carga,
        vecinos=matriz.vecinos,
        b=matriz.b.copy(),
    )
    resultado_cargado = sor(
        matriz_con_carga,
        1e-10,
        omega_optimo(matriz_con_carga),
        100000,
    )

    assert resultado_cargado.convergio
    assert potencial_estimado == pytest.approx(
        resultado_cargado.potenciales[4], abs=1e-6
    )


def test_equivalencia_entre_thevenin_y_norton() -> None:
    matriz, _ = cargar_malla_fisica()
    equivalente = equivalente_thevenin(matriz, 4)
    corriente, resistencia = equivalente_norton(equivalente)

    assert equivalente.vth / equivalente.rth == pytest.approx(corriente, abs=1e-9)
    assert resistencia == pytest.approx(equivalente.rth, abs=1e-9)


@pytest.mark.parametrize(
    ("terminal_a", "terminal_b"),
    ((9, None), (-1, None), (0, 9), (0, -1), (1, 1)),
)
def test_terminales_invalidos_lanzan_value_error(
    terminal_a: int, terminal_b: int | None
) -> None:
    matriz = MatrizDispersa(2, [1.0, 1.0], [[], []], [0.0, 0.0])

    with pytest.raises(ValueError):
        equivalente_thevenin(matriz, terminal_a, terminal_b)


def test_la_matriz_de_entrada_no_se_modifica() -> None:
    matriz, _ = cargar_malla_fisica()
    b_original = matriz.b.copy()
    diagonal_original = matriz.diagonal.copy()

    equivalente_thevenin(matriz, 4)

    assert matriz.b == b_original
    assert matriz.diagonal == diagonal_original


def test_tolerancia_mas_estricta_no_mueve_vth() -> None:
    matriz, _ = cargar_malla_fisica()
    vth_1e_10 = equivalente_thevenin(matriz, 4, tolerancia=1e-10).vth
    vth_1e_12 = equivalente_thevenin(matriz, 4, tolerancia=1e-12).vth

    assert abs(vth_1e_10 - vth_1e_12) <= 1e-6

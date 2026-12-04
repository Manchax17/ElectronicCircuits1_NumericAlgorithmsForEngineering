"""Pruebas de los métodos iterativos sobre la malla de referencia."""

import json
from pathlib import Path

import pytest

from capa4_metodos import MatrizDispersa, gauss_seidel, jacobi, sor, ssor
from tests.referencia import resolver_referencia


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "malla_3x3.json"
FIXTURE_FISICA_PATH = Path(__file__).parent / "fixtures" / "malla_3x3_fisica.json"
TOLERANCIA = 1e-8
MAX_ITERACIONES = 10000
METODOS = (jacobi, gauss_seidel, sor, ssor)


def cargar_datos() -> tuple[MatrizDispersa, list[float]]:
    """Carga la matriz y la solución de referencia del fixture 3x3."""
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return MatrizDispersa(**fixture["matriz"]), fixture["solucion_referencia"]


def cargar_datos_fisica() -> tuple[dict, MatrizDispersa, list[float]]:
    """Carga la netlist, matriz y referencia de la malla fÃ­sica 3x3."""
    fixture = json.loads(FIXTURE_FISICA_PATH.read_text(encoding="utf-8"))
    return (
        fixture,
        MatrizDispersa(**fixture["matriz"]),
        fixture["solucion_referencia"],
    )


@pytest.mark.parametrize(
    ("metodo", "omega", "iteraciones_esperadas"),
    (
        (jacobi, 1.0, 435),
        (gauss_seidel, 1.0, 219),
        (sor, 1.6, 38),
        (sor, 1.0, 219),
        (ssor, 1.0, 139),
        (ssor, 1.4, 110),
    ),
)
def test_convergencia_y_conteo_de_iteraciones(
    metodo, omega: float, iteraciones_esperadas: int
) -> None:
    matriz, referencia = cargar_datos()

    resultado = metodo(matriz, TOLERANCIA, omega, MAX_ITERACIONES)

    assert resultado.convergio
    assert resultado.iteraciones == iteraciones_esperadas
    assert max(
        abs(obtenido - esperado)
        for obtenido, esperado in zip(resultado.potenciales, referencia)
    ) < 1e-6
    assert 0 <= resultado.residual_max < 1e-6
    assert resultado.tiempo_s >= 0
    assert len(resultado.historial) == resultado.iteraciones
    assert all(valor >= 0 for valor in resultado.historial)


@pytest.mark.parametrize(
    ("metodo", "omega", "iteraciones_esperadas"),
    (
        (jacobi, 1.0, 138),
        (gauss_seidel, 1.0, 71),
        (sor, 1.6, 40),
        (ssor, 1.0, 46),
        (ssor, 1.6, 50),
    ),
)
def test_convergencia_y_conteo_malla_fisica(
    metodo, omega: float, iteraciones_esperadas: int
) -> None:
    _, matriz, referencia = cargar_datos_fisica()

    resultado = metodo(matriz, TOLERANCIA, omega, MAX_ITERACIONES)

    assert resultado.convergio
    assert resultado.iteraciones == iteraciones_esperadas
    assert max(
        abs(obtenido - esperado)
        for obtenido, esperado in zip(resultado.potenciales, referencia)
    ) < 1e-6
    assert resultado.residual_max < 1e-6


def test_referencia_malla_fisica_coincide_con_numpy() -> None:
    fixture, _, referencia = cargar_datos_fisica()
    calculada = resolver_referencia(fixture["matriz"])

    assert max(
        abs(obtenido - esperado)
        for obtenido, esperado in zip(referencia, calculada)
    ) < 1e-9


@pytest.mark.parametrize("metodo", METODOS)
def test_agotar_maximo_devuelve_no_convergencia(metodo) -> None:
    matriz, _ = cargar_datos()

    resultado = metodo(matriz, TOLERANCIA, 1.0, 5)

    assert resultado.convergio is False
    assert resultado.iteraciones == 5


@pytest.mark.parametrize("metodo", METODOS[:2])
def test_omega_se_ignora_en_jacobi_y_gauss_seidel(metodo) -> None:
    matriz, _ = cargar_datos()

    con_omega_uno = metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)
    con_omega_medio = metodo(matriz, TOLERANCIA, 0.5, MAX_ITERACIONES)

    assert con_omega_medio.iteraciones == con_omega_uno.iteraciones


@pytest.mark.parametrize("metodo", METODOS)
def test_acepta_vecinos_como_tuplas(metodo) -> None:
    matriz, referencia = cargar_datos()
    matriz.vecinos = [tuple(tuple(par) for par in fila) for fila in matriz.vecinos]

    resultado = metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)

    assert resultado.convergio
    assert max(
        abs(obtenido - esperado)
        for obtenido, esperado in zip(resultado.potenciales, referencia)
    ) < 1e-6


@pytest.mark.parametrize("metodo", METODOS)
def test_diagonal_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()
    matriz.diagonal[0] = 0.0

    with pytest.raises(ValueError, match="diagonal"):
        metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)


@pytest.mark.parametrize("metodo", METODOS)
def test_tolerancia_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()

    with pytest.raises(ValueError, match="tolerancia"):
        metodo(matriz, 0.0, 1.0, MAX_ITERACIONES)


@pytest.mark.parametrize("metodo", METODOS)
def test_max_iteraciones_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()

    with pytest.raises(ValueError, match="max_iteraciones"):
        metodo(matriz, TOLERANCIA, 1.0, 0)


@pytest.mark.parametrize("metodo", (sor, ssor))
@pytest.mark.parametrize("omega", (0.0, 2.0, -1.0, 2.5))
def test_omega_fuera_de_rango_lanza_value_error(metodo, omega: float) -> None:
    matriz, _ = cargar_datos()

    with pytest.raises(ValueError, match="omega"):
        metodo(matriz, TOLERANCIA, omega, MAX_ITERACIONES)

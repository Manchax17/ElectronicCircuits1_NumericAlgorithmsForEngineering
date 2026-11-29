"""Pruebas de Jacobi y Gauss-Seidel sobre la malla de referencia."""

import json
from pathlib import Path

import pytest

from capa4_metodos import MatrizDispersa, gauss_seidel, jacobi


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "malla_3x3.json"
TOLERANCIA = 1e-8
MAX_ITERACIONES = 10000


def cargar_datos() -> tuple[MatrizDispersa, list[float]]:
    """Carga la matriz y la solución de referencia del fixture 3x3."""
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    matriz = MatrizDispersa(**fixture["matriz"])
    return matriz, fixture["solucion_referencia"]


@pytest.mark.parametrize(
    ("metodo", "iteraciones_esperadas"),
    ((jacobi, 435), (gauss_seidel, 219)),
)
def test_convergencia_iteraciones_y_metricas(metodo, iteraciones_esperadas) -> None:
    matriz, referencia = cargar_datos()

    resultado = metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)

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


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_agotar_maximo_devuelve_no_convergencia(metodo) -> None:
    matriz, _ = cargar_datos()

    resultado = metodo(matriz, TOLERANCIA, 1.0, 5)

    assert resultado.convergio is False
    assert resultado.iteraciones == 5


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_omega_se_ignora(metodo) -> None:
    matriz, _ = cargar_datos()

    con_omega_uno = metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)
    con_omega_medio = metodo(matriz, TOLERANCIA, 0.5, MAX_ITERACIONES)

    assert con_omega_medio.iteraciones == con_omega_uno.iteraciones


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_acepta_vecinos_como_tuplas(metodo) -> None:
    matriz, referencia = cargar_datos()
    matriz.vecinos = [tuple(tuple(par) for par in fila) for fila in matriz.vecinos]

    resultado = metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)

    assert resultado.convergio
    assert max(
        abs(obtenido - esperado)
        for obtenido, esperado in zip(resultado.potenciales, referencia)
    ) < 1e-6


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_diagonal_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()
    matriz.diagonal[0] = 0.0

    with pytest.raises(ValueError, match="diagonal"):
        metodo(matriz, TOLERANCIA, 1.0, MAX_ITERACIONES)


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_tolerancia_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()

    with pytest.raises(ValueError, match="tolerancia"):
        metodo(matriz, 0.0, 1.0, MAX_ITERACIONES)


@pytest.mark.parametrize("metodo", (jacobi, gauss_seidel))
def test_max_iteraciones_cero_lanza_value_error(metodo) -> None:
    matriz, _ = cargar_datos()

    with pytest.raises(ValueError, match="max_iteraciones"):
        metodo(matriz, TOLERANCIA, 1.0, 0)

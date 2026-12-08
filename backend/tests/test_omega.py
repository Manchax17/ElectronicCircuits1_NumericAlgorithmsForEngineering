"""Pruebas para el omega automático de SOR y SSOR."""

import json
from pathlib import Path

import pytest

from capa4_metodos import (
    MatrizDispersa,
    omega_optimo,
    radio_espectral_jacobi,
    sor,
    ssor,
)


FIXTURES = Path(__file__).parent / "fixtures"
TOLERANCIA = 1e-8
MAX_ITERACIONES = 10000


def cargar_matriz(nombre: str) -> MatrizDispersa:
    """Carga una matriz dispersa desde un fixture JSON."""
    datos = json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))
    return MatrizDispersa(**datos["matriz"])


def generar_malla_fisica(filas: int, columnas: int) -> MatrizDispersa:
    """Genera G para enlaces de 1 mS, fugas de 0.1 mS y fuente central.

    La fuente de 5 V con 220 ohm en serie se representa por su conductancia
    Norton en la diagonal y su corriente equivalente en ``b``.
    """
    n = filas * columnas
    conductancia_enlace = 1e-3
    conductancia_fuga = 0.1e-3
    conductancia_serie = 1.0 / 220.0
    diagonal = [conductancia_fuga] * n
    vecinos: list[list[tuple[int, float]]] = [[] for _ in range(n)]

    for fila in range(filas):
        for columna in range(columnas):
            i = fila * columnas + columna
            for df, dc in ((0, 1), (1, 0)):
                siguiente_fila = fila + df
                siguiente_columna = columna + dc
                if siguiente_fila >= filas or siguiente_columna >= columnas:
                    continue
                j = siguiente_fila * columnas + siguiente_columna
                diagonal[i] += conductancia_enlace
                diagonal[j] += conductancia_enlace
                vecinos[i].append((j, -conductancia_enlace))
                vecinos[j].append((i, -conductancia_enlace))

    nodo_falla = (filas // 2) * columnas + columnas // 2
    diagonal[nodo_falla] += conductancia_serie
    b = [0.0] * n
    b[nodo_falla] = 5.0 * conductancia_serie
    return MatrizDispersa(n, diagonal, vecinos, b)


@pytest.mark.parametrize(
    ("fixture", "radio_esperado", "omega_esperado"),
    (
        ("malla_3x3.json", 0.9639, 1.5796),
        ("malla_3x3_fisica.json", 0.8739, 1.3458),
    ),
)
def test_estimaciones_en_mallas_3x3(
    fixture: str, radio_esperado: float, omega_esperado: float
) -> None:
    matriz = cargar_matriz(fixture)

    assert radio_espectral_jacobi(matriz) == pytest.approx(radio_esperado, abs=1e-3)
    assert omega_optimo(matriz) == pytest.approx(omega_esperado, abs=5e-3)
    assert 1.0 <= omega_optimo(matriz) <= 1.95


def test_malla_fisica_sor_y_ssor_convergen_con_omega_optimo() -> None:
    matriz = cargar_matriz("malla_3x3_fisica.json")
    omega = omega_optimo(matriz)

    resultado_sor = sor(matriz, TOLERANCIA, omega, MAX_ITERACIONES)
    resultado_ssor = ssor(matriz, TOLERANCIA, omega, MAX_ITERACIONES)

    assert resultado_sor.convergio
    assert resultado_sor.iteraciones <= 26
    assert resultado_ssor.convergio
    assert resultado_ssor.iteraciones <= 40


def test_matriz_sin_vecinos_devuelve_omega_uno() -> None:
    matriz = MatrizDispersa(
        n=2,
        diagonal=[1.0, 1.0],
        vecinos=[[], []],
        b=[0.0, 0.0],
    )

    assert radio_espectral_jacobi(matriz) == 0.0
    assert omega_optimo(matriz) == 1.0


def test_omega_optimo_respeta_limite_superior() -> None:
    matriz = MatrizDispersa(
        n=2,
        diagonal=[1.000001, 1.000001],
        vecinos=[[(1, -1.0)], [(0, -1.0)]],
        b=[0.0, 0.0],
    )

    assert omega_optimo(matriz) == 1.95


def test_omega_malla_fisica_10x10() -> None:
    matriz = generar_malla_fisica(10, 10)

    assert omega_optimo(matriz) == pytest.approx(1.6016, abs=1e-2)
    assert 1.0 <= omega_optimo(matriz) <= 1.95

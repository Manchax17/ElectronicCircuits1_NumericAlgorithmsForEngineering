"""Pruebas de comparacion de los cuatro metodos de la Capa 4."""

import copy
import json
from pathlib import Path
from statistics import median

import pytest

from capa4_metodos import MatrizDispersa, comparar_metodos


FIXTURE_FISICA = Path(__file__).parent / "fixtures" / "malla_3x3_fisica.json"
TOLERANCIA = 1e-8
MAX_ITERACIONES = 100000
REPETICIONES = 3
ORDEN_ESPERADO = ("jacobi", "gauss_seidel", "sor", "ssor")


def cargar_malla_fisica_3x3() -> MatrizDispersa:
    """Carga la malla fisica 3x3 del fixture SI."""
    datos = json.loads(FIXTURE_FISICA.read_text(encoding="utf-8"))
    return MatrizDispersa(**datos["matriz"])


def generar_malla_fisica(
    lado: int,
    nodo_falla: int | None = None,
) -> MatrizDispersa:
    """Genera una malla cuadrada fisica con falla central o en una esquina."""
    n = lado * lado
    g_enlace = 1.0 / 1000.0
    g_fuga = 1.0 / 10000.0
    g_serie = 1.0 / 220.0
    diagonal = [g_fuga] * n
    vecinos: list[list[tuple[int, float]]] = [[] for _ in range(n)]

    for fila in range(lado):
        for columna in range(lado):
            i = fila * lado + columna
            for df, dc in ((0, 1), (1, 0)):
                siguiente_fila = fila + df
                siguiente_columna = columna + dc
                if siguiente_fila >= lado or siguiente_columna >= lado:
                    continue
                j = siguiente_fila * lado + siguiente_columna
                diagonal[i] += g_enlace
                diagonal[j] += g_enlace
                vecinos[i].append((j, -g_enlace))
                vecinos[j].append((i, -g_enlace))

    if nodo_falla is None:
        nodo_falla = (lado // 2) * lado + lado // 2
    diagonal[nodo_falla] += g_serie
    b = [0.0] * n
    b[nodo_falla] = 5.0 / 220.0
    return MatrizDispersa(n, diagonal, vecinos, b)


def verificar_tiempos_y_omega(comparacion) -> None:
    """Comprueba medianas, repeticiones y campos de selección de omega."""
    for fila in comparacion.filas:
        assert len(fila.tiempos_s) == REPETICIONES
        assert fila.repeticiones == REPETICIONES
        assert fila.tiempo_mediano_s == median(fila.tiempos_s)
        if fila.metodo in ("jacobi", "gauss_seidel"):
            assert fila.omega_sugerido is None
            assert fila.omega_efectivo is None
            assert fila.estrategia_omega is None
            assert fila.tiempo_seleccion_omega_s is None
        else:
            assert fila.omega_sugerido is not None
            assert fila.omega_efectivo is not None
            assert fila.estrategia_omega is not None
            assert fila.tiempo_seleccion_omega_s is not None
            assert fila.tiempo_seleccion_omega_s >= 0


def test_compara_la_malla_fisica_3x3() -> None:
    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(),
        tolerancia=TOLERANCIA,
        repeticiones=REPETICIONES,
    )
    filas = {fila.metodo: fila for fila in comparacion.filas}

    assert tuple(fila.metodo for fila in comparacion.filas) == ORDEN_ESPERADO
    assert all(fila.convergio for fila in comparacion.filas)
    assert filas["jacobi"].iteraciones == 138
    assert filas["gauss_seidel"].iteraciones == 71
    assert filas["sor"].iteraciones <= 26
    assert filas["ssor"].iteraciones <= 40
    assert filas["ssor"].barridos == 2 * filas["ssor"].iteraciones
    assert comparacion.mejor == "sor"
    assert all(
        fila.residual_max <= comparacion.residual_admisible
        for fila in comparacion.filas
    )
    verificar_tiempos_y_omega(comparacion)


@pytest.mark.parametrize(
    ("lado", "nodo_falla", "jacobi_esperado", "gauss_seidel_esperado"),
    (
        (10, None, 484, 247),
        (10, 0, 502, 246),
        (20, None, 515, 266),
        (20, 0, 490, 238),
    ),
)
def test_compara_mallas_fisicas_cuadradas(
    lado: int,
    nodo_falla: int | None,
    jacobi_esperado: int,
    gauss_seidel_esperado: int,
) -> None:
    comparacion = comparar_metodos(
        generar_malla_fisica(lado, nodo_falla),
        tolerancia=TOLERANCIA,
        repeticiones=REPETICIONES,
    )
    filas = {fila.metodo: fila for fila in comparacion.filas}

    assert all(fila.convergio for fila in comparacion.filas)
    assert abs(filas["jacobi"].iteraciones - jacobi_esperado) <= 3
    assert abs(filas["gauss_seidel"].iteraciones - gauss_seidel_esperado) <= 3
    assert all(
        fila.residual_max <= comparacion.residual_admisible
        for fila in comparacion.filas
    )
    assert comparacion.mejor == "sor"
    assert filas["gauss_seidel"].barridos < filas["jacobi"].barridos
    verificar_tiempos_y_omega(comparacion)


def test_omega_manual_sor_conserva_sugerencia_y_valor_efectivo() -> None:
    sor_fila = next(
        fila
        for fila in comparar_metodos(
            cargar_malla_fisica_3x3(),
            tolerancia=TOLERANCIA,
            repeticiones=REPETICIONES,
            omega_sor=1.7,
        ).filas
        if fila.metodo == "sor"
    )

    assert sor_fila.omega_efectivo == 1.7
    assert sor_fila.omega_sugerido != 1.7


def test_historial_es_el_de_la_ultima_repeticion() -> None:
    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(),
        tolerancia=TOLERANCIA,
        repeticiones=REPETICIONES,
    )

    for fila in comparacion.filas:
        # Un historial por iteración, no la concatenación de las repeticiones.
        assert len(fila.historial) == fila.iteraciones
        assert fila.error_final == fila.historial[-1]


def test_limite_de_iteraciones_conserva_filas_no_convergentes() -> None:
    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(),
        tolerancia=TOLERANCIA,
        max_iteraciones=3,
        repeticiones=REPETICIONES,
    )

    assert all(not fila.convergio for fila in comparacion.filas)
    assert comparacion.mejor is None
    assert "Ningún método" in comparacion.razon


def test_repeticiones_debe_ser_positivo_y_matriz_no_se_modifica() -> None:
    matriz = cargar_malla_fisica_3x3()
    original = copy.deepcopy(matriz)

    with pytest.raises(ValueError, match="repeticiones"):
        comparar_metodos(matriz, repeticiones=0)

    comparar_metodos(matriz, tolerancia=TOLERANCIA, repeticiones=REPETICIONES)

    assert matriz == original

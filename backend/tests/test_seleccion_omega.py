"""Pruebas de las hipótesis de Young y selección de omega."""

import json
from pathlib import Path

import pytest

from capa4_metodos import (
    MatrizDispersa,
    comprobar_hipotesis_young,
    seleccionar_omega_sor,
    seleccionar_omega_ssor,
    sor,
    ssor,
)
from capa4_metodos.utilidades import validar_omega


FIXTURE = Path(__file__).parent / "fixtures" / "malla_3x3_fisica.json"


def cargar_matriz() -> MatrizDispersa:
    """Carga la matriz de la malla física 3×3."""
    datos = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return MatrizDispersa(**datos["matriz"])


def generar_malla_fisica(filas: int, columnas: int) -> MatrizDispersa:
    """Construye la malla física con enlaces y una fuente central."""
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

    nodo_central = (filas // 2) * columnas + columnas // 2
    diagonal[nodo_central] += conductancia_serie
    b = [0.0] * n
    b[nodo_central] = 5.0 * conductancia_serie
    return MatrizDispersa(n, diagonal, vecinos, b)


def agregar_enlace(
    matriz: MatrizDispersa, nodo_a: int, nodo_b: int
) -> MatrizDispersa:
    """Devuelve una copia con un enlace de 0.001 S entre dos nodos."""
    conductancia = 0.001
    diagonal = matriz.diagonal.copy()
    vecinos = [list(fila) for fila in matriz.vecinos]
    diagonal[nodo_a] += conductancia
    diagonal[nodo_b] += conductancia
    for origen, destino in ((nodo_a, nodo_b), (nodo_b, nodo_a)):
        for indice, (vecino, valor) in enumerate(vecinos[origen]):
            if vecino == destino:
                vecinos[origen][indice] = (vecino, valor - conductancia)
                break
        else:
            vecinos[origen].append((destino, -conductancia))
    return MatrizDispersa(matriz.n, diagonal, vecinos, matriz.b.copy())


def _barridos_seleccionados(seleccion, omega: float) -> int | None:
    """Busca el costo registrado para un omega evaluado."""
    return next(costo for valor, costo in seleccion.evaluaciones if valor == omega)


def test_malla_fisica_3x3_justifica_young_y_selecciona_sor() -> None:
    matriz = cargar_matriz()
    hipotesis = comprobar_hipotesis_young(matriz)
    seleccion = seleccionar_omega_sor(matriz)

    assert hipotesis.ordenacion_consistente
    assert hipotesis.justificada
    assert seleccion.estrategia == "young"
    assert seleccion.omega_sugerido == pytest.approx(1.3458, abs=5e-3)
    assert seleccion.evaluaciones == []


def test_malla_fisica_10x10_justifica_young() -> None:
    assert comprobar_hipotesis_young(generar_malla_fisica(10, 10)).justificada


@pytest.mark.parametrize("enlace", ((0, 4), (1, 3)))
def test_enlace_extra_rompe_ordenacion_y_usa_barrido(enlace) -> None:
    matriz = agregar_enlace(cargar_matriz(), *enlace)
    hipotesis = comprobar_hipotesis_young(matriz)
    seleccion = seleccionar_omega_sor(matriz)
    costo_uno = _barridos_seleccionados(seleccion, 1.0)

    assert not hipotesis.ordenacion_consistente
    assert not hipotesis.justificada
    assert seleccion.estrategia == "barrido"
    assert 0.0 < seleccion.omega_sugerido < 2.0
    assert costo_uno is not None
    assert _barridos_seleccionados(seleccion, seleccion.omega_sugerido) <= costo_uno


def test_matriz_asimetrica_no_justifica_young() -> None:
    matriz = MatrizDispersa(
        n=2,
        diagonal=[2.0, 2.0],
        vecinos=[[(1, -1.0)], []],
        b=[1.0, 0.0],
    )

    hipotesis = comprobar_hipotesis_young(matriz)

    assert not hipotesis.simetrica
    assert not hipotesis.justificada


def test_seleccion_ssor_es_mejor_que_uno_y_la_semilla() -> None:
    matriz = cargar_matriz()
    seleccion = seleccionar_omega_ssor(matriz)
    omega_semilla = seleccionar_omega_sor(matriz).omega_sugerido
    omega_semilla = 1.0 + 0.5 * (omega_semilla - 1.0)
    costo_elegido = _barridos_seleccionados(seleccion, seleccion.omega_sugerido)

    assert 0.0 < seleccion.omega_sugerido < 2.0
    assert costo_elegido is not None
    assert costo_elegido <= _barridos_seleccionados(seleccion, 1.0)
    assert costo_elegido <= _barridos_seleccionados(seleccion, omega_semilla)


def test_uno_aparece_en_evaluaciones_para_ambos_metodos_con_enlace_extra() -> None:
    matriz = agregar_enlace(cargar_matriz(), 0, 4)
    seleccion_sor = seleccionar_omega_sor(matriz)
    seleccion_ssor = seleccionar_omega_ssor(matriz)

    assert 1.0 in [omega for omega, _ in seleccion_sor.evaluaciones]
    assert 1.0 in [omega for omega, _ in seleccion_ssor.evaluaciones]


def test_evaluaciones_reportan_los_barridos_reales_de_sor_y_ssor() -> None:
    matriz = agregar_enlace(cargar_matriz(), 0, 4)
    tolerancia_barrido = 1e-6
    max_iteraciones_barrido = 5000
    seleccion_sor = seleccionar_omega_sor(
        matriz,
        tolerancia_barrido=tolerancia_barrido,
        max_iteraciones_barrido=max_iteraciones_barrido,
    )
    seleccion_ssor = seleccionar_omega_ssor(
        matriz,
        tolerancia_barrido=tolerancia_barrido,
        max_iteraciones_barrido=max_iteraciones_barrido,
    )

    for omega, barridos in seleccion_sor.evaluaciones:
        if barridos is None:
            continue
        resultado = sor(matriz, tolerancia_barrido, omega, max_iteraciones_barrido)
        assert resultado.convergio
        assert barridos == resultado.iteraciones

    for omega, barridos in seleccion_ssor.evaluaciones:
        if barridos is None:
            continue
        resultado = ssor(matriz, tolerancia_barrido, omega, max_iteraciones_barrido)
        assert resultado.convergio
        assert barridos == 2 * resultado.iteraciones


def test_omega_manual_se_valida_y_no_cambia_la_sugerencia() -> None:
    matriz = cargar_matriz()
    seleccion = seleccionar_omega_sor(matriz, omega_manual=1.7)

    assert seleccion.omega_efectivo == 1.7
    assert seleccion.omega_sugerido != 1.7
    for omega in (0.0, 2.0, -1.0):
        with pytest.raises(ValueError):
            validar_omega(omega)
        with pytest.raises(ValueError):
            seleccionar_omega_sor(matriz, omega_manual=omega)


def test_duracion_y_matriz_de_entrada_sin_cambios() -> None:
    matriz = cargar_matriz()
    diagonal_original = matriz.diagonal.copy()
    vecinos_originales = [fila.copy() for fila in matriz.vecinos]
    b_original = matriz.b.copy()

    seleccion = seleccionar_omega_sor(matriz)

    assert seleccion.tiempo_seleccion_s >= 0.0
    assert matriz.diagonal == diagonal_original
    assert matriz.vecinos == vecinos_originales
    assert matriz.b == b_original


def test_potenciales_sor_con_omega_distintos_coinciden() -> None:
    matriz = cargar_matriz()
    resultados = [sor(matriz, 1e-10, omega, 100000) for omega in (1.0, 1.3, 1.7)]

    assert all(resultado.convergio for resultado in resultados)
    for resultado in resultados[1:]:
        assert max(
            abs(a - b)
            for a, b in zip(resultados[0].potenciales, resultado.potenciales)
        ) < 1e-6


def test_metodos_importados_son_sor_y_ssor() -> None:
    """Confirma el acceso a los dos solvers que evalúa el selector."""
    matriz = MatrizDispersa(1, [1.0], [[]], [1.0])
    assert sor(matriz, 1e-8, 1.0, 2).convergio
    assert ssor(matriz, 1e-8, 1.0, 2).convergio

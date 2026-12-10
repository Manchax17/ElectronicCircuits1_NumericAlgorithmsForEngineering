"""Pruebas de concurrencia de la caché de radios espectrales.

Los endpoints de FastAPI son sincrónicos y corren en un threadpool, así que
varias peticiones pueden estimar ρ a la vez sobre la misma matriz o sobre
matrices distintas. Estas pruebas verifican tres cosas: que los resultados son
consistentes, que no se produce ningún error y que la cota de la caché se
respeta también bajo carga concurrente.

No se usan tiempos: la sincronización es por barrera y las aserciones son sobre
valores y sobre el tamaño de la caché.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from capa3_traduccion import construir_sistema, generar_malla_unificada, leer_netlist
from capa4_metodos import MatrizDispersa
import capa4_metodos.omega as omega
from capa4_metodos.omega import _estimar_rho

HILOS = 8
# Margen holgado para que la barrera no cuelgue si el planificador es lento.
ESPERA_BARRERA_S = 10


@pytest.fixture(autouse=True)
def cache_limpia():
    omega.limpiar_cache_espectral()
    yield
    omega.limpiar_cache_espectral()


def matriz_de(filas: int) -> MatrizDispersa:
    nodo_falla = (filas // 2) * filas + filas // 2
    sistema = construir_sistema(
        leer_netlist(generar_malla_unificada(filas, filas, nodo_falla))
    )
    return MatrizDispersa(
        sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"]
    )


def valores_esperados(matrices: dict[int, MatrizDispersa]) -> dict[int, float]:
    """Referencia calculada sin caché, para no depender del estado que se prueba."""
    return {
        filas: _estimar_rho(matriz, 1000, 1e-10)
        for filas, matriz in matrices.items()
    }


def en_paralelo(tarea, argumentos: list):
    """Ejecuta la tarea en HILOS hilos que arrancan a la vez."""
    barrera = threading.Barrier(HILOS, timeout=ESPERA_BARRERA_S)

    def envuelto(indice: int):
        barrera.wait()
        return tarea(indice)

    with ThreadPoolExecutor(max_workers=HILOS) as pool:
        futuros = [pool.submit(envuelto, i) for i in map(int, argumentos)]
        # ``result()`` propaga cualquier excepción de los hilos.
        return [futuro.result() for futuro in futuros]


def test_hilos_sobre_la_misma_matriz_coinciden_y_dejan_una_entrada() -> None:
    """Varias peticiones simultáneas sobre la misma matriz dan el mismo ρ."""
    matriz = matriz_de(10)
    esperado = valores_esperados({10: matriz})[10]

    resultados = en_paralelo(
        lambda _: omega.radio_espectral_jacobi(matriz), list(range(HILOS))
    )

    assert len(resultados) == HILOS
    assert all(resultado == esperado for resultado in resultados)
    # Una sola matriz en juego: una sola entrada, por muchas estimaciones
    # concurrentes que hayan ocurrido antes de que la primera terminara.
    assert len(omega._cache) == 1


def test_hilos_sobre_matrices_distintas_dan_su_propio_valor() -> None:
    """Cada matriz obtiene su ρ: la huella no mezcla resultados."""
    matrices = {filas: matriz_de(filas) for filas in (3, 4, 5, 6)}
    esperados = valores_esperados(matrices)
    filas = list(matrices)

    def tarea(indice: int) -> tuple[int, float]:
        cual = filas[indice % len(filas)]
        return cual, omega.radio_espectral_jacobi(matrices[cual])

    resultados = en_paralelo(tarea, list(range(HILOS)))

    for cual, valor in resultados:
        assert valor == esperados[cual], f"ρ incorrecto para la malla {cual}x{cual}"
    assert len(omega._cache) <= len(filas)


def test_la_cota_se_respeta_bajo_concurrencia(monkeypatch) -> None:
    """Con más matrices que capacidad, la caché no crece sin techo."""
    monkeypatch.setattr(omega, "_MAX_CACHE", 2)
    matrices = {filas: matriz_de(filas) for filas in (3, 4, 5, 6, 7)}
    esperados = valores_esperados(matrices)
    filas = list(matrices)

    def tarea(indice: int) -> tuple[int, float]:
        cual = filas[indice % len(filas)]
        return cual, omega.radio_espectral_jacobi(matrices[cual])

    resultados = en_paralelo(tarea, list(range(HILOS * 2)))

    # Aun con desalojo, cada llamada devuelve el valor correcto de su matriz.
    for cual, valor in resultados:
        assert valor == esperados[cual]
    assert len(omega._cache) <= 2


def test_carga_mixta_no_produce_errores() -> None:
    """Mezcla de matrices iguales y distintas, con estimación previa en caché."""
    matrices = {filas: matriz_de(filas) for filas in (3, 5)}
    esperados = valores_esperados(matrices)
    # Calienta una de las dos entradas antes de arrancar los hilos.
    omega.radio_espectral_jacobi(matrices[3])

    def tarea(indice: int) -> tuple[int, float]:
        cual = 3 if indice % 2 else 5
        return cual, omega.radio_espectral_jacobi(matrices[cual])

    resultados = en_paralelo(tarea, list(range(HILOS)))

    for cual, valor in resultados:
        assert valor == esperados[cual]
    assert len(omega._cache) <= len(matrices)


def test_limpiar_cache_es_concurrente_segura() -> None:
    """Limpiar mientras otros hilos estiman no rompe ni devuelve valores falsos."""
    matriz = matriz_de(5)
    esperado = valores_esperados({5: matriz})[5]
    barrera = threading.Barrier(HILOS + 1, timeout=ESPERA_BARRERA_S)

    def estimar(_: int) -> float:
        barrera.wait()
        return omega.radio_espectral_jacobi(matriz)

    def limpiar(_: int) -> None:
        barrera.wait()
        for _ in range(20):
            omega.limpiar_cache_espectral()

    with ThreadPoolExecutor(max_workers=HILOS + 1) as pool:
        futuros = [pool.submit(estimar, i) for i in range(HILOS)]
        futuros.append(pool.submit(limpiar, 0))
        resultados = [futuro.result() for futuro in futuros[:-1]]

    assert all(resultado == esperado for resultado in resultados)

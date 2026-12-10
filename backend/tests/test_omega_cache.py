"""Pruebas de la caché de ρ y de la neutralidad numérica de la optimización.

Controles de regresión computacional **sin tiempos absolutos**: se cuenta cuántas
veces se ejecuta la iteración de potencias, no cuánto tarda.
"""

import pytest

from capa3_traduccion import construir_sistema, generar_malla_unificada, leer_netlist
from capa4_metodos import MatrizDispersa
import capa4_metodos.omega as omega
from capa4_metodos.seleccion_omega import seleccionar_omega_sor, seleccionar_omega_ssor

# Radios de referencia medidos antes de la optimización (tolerancia 1e-10).
RHO_REFERENCIA = {
    10: 0.968566027,
    20: 0.973463442,
    50: 0.975049227,
}


@pytest.fixture(autouse=True)
def cache_limpia():
    omega.limpiar_cache_espectral()
    yield
    omega.limpiar_cache_espectral()


def matriz_de(filas: int) -> MatrizDispersa:
    nodo_falla = (filas // 2) * filas + filas // 2
    sistema = construir_sistema(leer_netlist(generar_malla_unificada(filas, filas, nodo_falla)))
    return MatrizDispersa(
        sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"]
    )


@pytest.fixture
def contador_estimaciones(monkeypatch) -> list[int]:
    """Cuenta ejecuciones reales de la iteración de potencias."""
    llamadas: list[int] = []
    original = omega._estimar_rho

    def espia(matriz, max_iteraciones, tolerancia):
        llamadas.append(1)
        return original(matriz, max_iteraciones, tolerancia)

    monkeypatch.setattr(omega, "_estimar_rho", espia)
    return llamadas


@pytest.mark.parametrize("filas", [10, 20, 50])
def test_radio_espectral_no_cambia_con_la_cache(filas: int) -> None:
    """La optimización es numéricamente neutra: mismo ρ que antes."""
    esperado = RHO_REFERENCIA[filas]
    primero = omega.radio_espectral_jacobi(matriz_de(filas))
    segundo = omega.radio_espectral_jacobi(matriz_de(filas))
    assert primero == pytest.approx(esperado, abs=1e-9)
    # La segunda llamada sale de la caché y devuelve el mismo float.
    assert segundo == primero


def test_sor_estima_rho_una_sola_vez(contador_estimaciones: list[int]) -> None:
    """Antes se estimaba dos veces con el mismo valor."""
    seleccionar_omega_sor(matriz_de(10))
    assert len(contador_estimaciones) == 1


def test_ssor_estima_rho_una_sola_vez(contador_estimaciones: list[int]) -> None:
    """SSOR anida la selección de SOR; antes se estimaba tres veces."""
    seleccionar_omega_ssor(matriz_de(10))
    assert len(contador_estimaciones) == 1


def test_sor_y_ssor_comparten_la_estimacion(contador_estimaciones: list[int]) -> None:
    """Sobre la misma matriz, el segundo método no vuelve a estimar ρ."""
    matriz = matriz_de(10)
    seleccionar_omega_sor(matriz)
    seleccionar_omega_ssor(matriz)
    assert len(contador_estimaciones) == 1


def test_matrices_distintas_no_comparten_entrada(contador_estimaciones: list[int]) -> None:
    """La huella distingue matrices: no hay resultados obsoletos."""
    original = matriz_de(3)
    # Misma malla con una resistencia de enlace cambiada: otra matriz.
    otra = construir_sistema(leer_netlist(generar_malla_unificada(3, 3, 4)))
    vecinos = [list(fila) for fila in otra["vecinos"]]
    vecinos[0][0] = (vecinos[0][0][0], vecinos[0][0][1] * 2)
    modificada = MatrizDispersa(otra["n"], otra["diagonal"], vecinos, otra["b"])

    rho_original = omega.radio_espectral_jacobi(original)
    rho_modificada = omega.radio_espectral_jacobi(modificada)
    assert rho_original != rho_modificada
    assert len(contador_estimaciones) == 2

    # Y la caché devuelve cada una a la suya.
    assert omega.radio_espectral_jacobi(original) == rho_original
    assert omega.radio_espectral_jacobi(modificada) == rho_modificada
    assert len(contador_estimaciones) == 2


def test_parametros_distintos_no_comparten_entrada(contador_estimaciones: list[int]) -> None:
    """La tolerancia forma parte de la huella."""
    matriz = matriz_de(10)
    omega.radio_espectral_jacobi(matriz, tolerancia=1e-10)
    omega.radio_espectral_jacobi(matriz, tolerancia=1e-6)
    assert len(contador_estimaciones) == 2


def test_cache_acotada(monkeypatch, contador_estimaciones: list[int]) -> None:
    """La caché no crece sin techo: cada petición arma matrices nuevas."""
    monkeypatch.setattr(omega, "_MAX_CACHE", 3)
    for filas in (3, 4, 5, 6, 7):
        omega.radio_espectral_jacobi(matriz_de(filas))
    assert len(omega._cache) <= 3


def test_diagonal_nula_sigue_fallando_con_cache() -> None:
    """La validación corre antes de la caché: no se memoriza un error."""
    sistema = construir_sistema(leer_netlist(generar_malla_unificada(3, 3, 4)))
    matriz = MatrizDispersa(
        sistema["n"], [0.0] * sistema["n"], sistema["vecinos"], sistema["b"]
    )
    with pytest.raises(ValueError, match="diagonal"):
        omega.radio_espectral_jacobi(matriz)

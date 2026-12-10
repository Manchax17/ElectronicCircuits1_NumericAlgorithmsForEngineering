"""Datos estructurados de la ecuación nodal que consume la interfaz (S1, S3, S4).

Comprueba, sobre los campos de ``estructura`` y sin construir ninguna matriz
densa, que cada malla trae una ecuación por nodo con coeficientes numéricos,
que el conteo de no nulos coincide con lo medido en el contrato y que la
dispersión sale de ``100 × (1 − nnz/n²)``. Incluye una netlist escrita a mano.

Rol responsable: especialista de datos.
"""

import pytest

from capa3_traduccion import describir_netlist, generar_malla_unificada

CAMPOS_ESTRUCTURA = {
    "n",
    "filas",
    "columnas",
    "separacion_m",
    "nodo_falla",
    "enlaces",
    "fugas",
    "fuentes",
    "ecuaciones",
}

# Malla 2×2 escrita a mano (no generada): enlaces de 1,5 kΩ, fuga de 4,7 kΩ por
# nodo y una fuente de 3 V con 100 Ω en serie en el nodo 4 de la netlist.
NETLIST_PERSONALIZADA = """\
# Malla 2x2 armada a mano
.malla 2 2
R1 1 2 1500
R2 3 4 1500
R3 1 3 1500
R4 2 4 1500
R5 1 0 4700
R6 2 0 4700
R7 3 0 4700
R8 4 0 4700
V1 4 0 3 100
"""


def dispersion(nnz: int, n: int) -> float:
    """Porcentaje de ceros de la matriz n×n sin materializarla."""
    return 100 * (1 - nnz / n**2)


def contar_no_nulos(estructura: dict) -> int:
    """Diagonal más acoplamientos de cada fila."""
    return sum(1 + len(ecuacion["terminos"]) for ecuacion in estructura["ecuaciones"])


def es_numero(valor: object) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


@pytest.mark.parametrize(
    ("filas", "columnas", "nnz_esperado"),
    ((3, 3, 33), (10, 10, 460), (20, 20, 1920), (50, 50, 12300)),
)
def test_cada_nodo_trae_su_ecuacion_con_coeficientes_numericos(
    filas: int, columnas: int, nnz_esperado: int
) -> None:
    estructura = describir_netlist(generar_malla_unificada(filas, columnas, 4))
    n = filas * columnas

    assert set(estructura) == CAMPOS_ESTRUCTURA
    assert estructura["n"] == n
    assert len(estructura["ecuaciones"]) == n
    assert [ecuacion["nodo"] for ecuacion in estructura["ecuaciones"]] == list(range(n))

    for ecuacion in estructura["ecuaciones"]:
        assert es_numero(ecuacion["diagonal_mS"]) and ecuacion["diagonal_mS"] > 0
        assert es_numero(ecuacion["b_mA"])
        assert es_numero(ecuacion["nodo"])
        assert isinstance(ecuacion["terminos"], list)
        for termino in ecuacion["terminos"]:
            assert es_numero(termino["nodo"])
            assert 0 <= termino["nodo"] < n
            assert termino["nodo"] != ecuacion["nodo"]
            assert es_numero(termino["g_mS"])

    assert contar_no_nulos(estructura) == nnz_esperado


def test_dispersion_de_las_mallas_de_referencia() -> None:
    tres = describir_netlist(generar_malla_unificada(3, 3, 4))
    nnz_tres = contar_no_nulos(tres)
    assert nnz_tres == 33
    assert round(dispersion(nnz_tres, tres["n"]), 4) == 59.2593

    cincuenta = describir_netlist(generar_malla_unificada(50, 50, 4))
    nnz_cincuenta = contar_no_nulos(cincuenta)
    assert cincuenta["n"] == 2500
    assert nnz_cincuenta == 12300
    assert round(dispersion(nnz_cincuenta, cincuenta["n"]), 4) == 99.8032


def test_netlist_escrita_a_mano_sigue_el_mismo_camino() -> None:
    estructura = describir_netlist(NETLIST_PERSONALIZADA)

    assert set(estructura) == CAMPOS_ESTRUCTURA
    assert (estructura["n"], estructura["filas"], estructura["columnas"]) == (4, 2, 2)
    assert len(estructura["enlaces"]) == 4 and len(estructura["fugas"]) == 4
    (fuente,) = estructura["fuentes"]
    assert (fuente["nombre"], fuente["nodo"], fuente["voltios"]) == ("V1", 3, 3.0)
    assert fuente["ohmios_serie"] == 100.0
    assert fuente["amperios"] == pytest.approx(3 / 100)

    assert len(estructura["ecuaciones"]) == 4
    assert contar_no_nulos(estructura) == 12
    assert dispersion(contar_no_nulos(estructura), 4) == 25.0

    con_fuente = estructura["ecuaciones"][3]
    assert con_fuente["nodo"] == 3
    assert sorted(termino["nodo"] for termino in con_fuente["terminos"]) == [1, 2]
    assert con_fuente["diagonal_mS"] == pytest.approx(2 * 1000 / 1500 + 1000 / 4700 + 1000 / 100)
    assert con_fuente["b_mA"] == pytest.approx(30.0)

    sin_fuente = estructura["ecuaciones"][0]
    assert sin_fuente["b_mA"] == 0.0
    assert sin_fuente["diagonal_mS"] == pytest.approx(2 * 1000 / 1500 + 1000 / 4700)

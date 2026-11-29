"""Pruebas del contrato común de los métodos de la Capa 4."""

import inspect

from capa4_metodos import (
    MatrizDispersa,
    ResultadoSolucion,
    gauss_seidel,
    jacobi,
    sor,
    ssor,
)


METODOS = (jacobi, gauss_seidel, sor, ssor)


def test_los_metodos_tienen_la_misma_firma_tipificada() -> None:
    firma_esperada = inspect.Signature(
        parameters=(
            inspect.Parameter(
                "matriz", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=MatrizDispersa,
            ),
            inspect.Parameter(
                "tolerancia", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=float,
            ),
            inspect.Parameter(
                "omega", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=float,
            ),
            inspect.Parameter(
                "max_iteraciones", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                annotation=int,
            ),
        ),
        return_annotation=ResultadoSolucion,
    )

    for metodo in METODOS:
        assert inspect.signature(metodo) == firma_esperada


def test_los_cuatro_metodos_resuelven_sistema_1x1() -> None:
    matriz = MatrizDispersa(n=1, diagonal=[2.0], vecinos=[[]], b=[2.0])

    for metodo in METODOS:
        resultado = metodo(matriz, 1e-8, 1.0, 100)

        assert isinstance(resultado, ResultadoSolucion)
        assert resultado.convergio is True
        assert resultado.potenciales == [1.0]

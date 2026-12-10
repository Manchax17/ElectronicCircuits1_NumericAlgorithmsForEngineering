"""Pruebas del generador de conclusión automática (Capa 4)."""

from capa4_metodos import ResultadoSolucion, generar_conclusion, trabajo_equivalente


def resultado(iteraciones: int, convergio: bool = True) -> ResultadoSolucion:
    return ResultadoSolucion(
        potenciales=[], iteraciones=iteraciones, tiempo_s=0.001 * iteraciones,
        convergio=convergio, residual_max=1e-10, historial=[1.0] * iteraciones,
    )


def test_el_mas_optimo_es_el_de_menor_trabajo() -> None:
    texto = generar_conclusion(
        {"jacobi": resultado(435), "gauss_seidel": resultado(219), "sor": resultado(38), "ssor": resultado(30)},
        1.6,
    )
    assert texto.startswith("SOR con ω=1.6 fue el de menor trabajo equivalente con 38 iteraciones")
    assert "SSOR convergió en 30 iteraciones, equivalentes a 60 barridos" in texto
    assert "El más costoso fue Jacobi con 435 iteraciones." in texto


def test_ssor_puede_ganar_si_su_trabajo_es_menor() -> None:
    texto = generar_conclusion({"sor": resultado(50), "ssor": resultado(20)}, 1.2)
    assert texto.startswith("SSOR con ω=1.2 fue el de menor trabajo equivalente con 20 iteraciones (40 barridos equivalentes)")


def test_reporta_los_que_no_convergen() -> None:
    texto = generar_conclusion({"jacobi": resultado(10, False), "sor": resultado(8)}, 1.5)
    assert "No alcanzaron la tolerancia: Jacobi." in texto


def test_ninguno_converge() -> None:
    texto = generar_conclusion({"jacobi": resultado(5, False)}, 1.0)
    assert texto.startswith("Ningún método alcanzó la tolerancia")


def test_trabajo_equivalente() -> None:
    assert trabajo_equivalente("ssor", 25) == 50
    assert trabajo_equivalente("sor", 25) == 25

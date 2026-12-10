"""Pruebas de comparacion de los cuatro metodos de la Capa 4."""

import copy
import json
from pathlib import Path
from statistics import median
from types import SimpleNamespace

import pytest

from capa4_metodos import MatrizDispersa, ResultadoSolucion, comparar_metodos, generar_conclusion
from capa4_metodos import comparador as modulo_comparador
from capa4_metodos.comparador import CRITERIO_PRINCIPAL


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


# --------------------------------------------------------------------------- #
# T2 — la conclusion distingue el omega de SOR y el de SSOR (analizador)
# --------------------------------------------------------------------------- #


def _solucion(
    iteraciones: int, tiempo_s: float, convergio: bool = True, residual_max: float = 1e-10
) -> ResultadoSolucion:
    """Resultado minimo de la Capa 4 para ejercitar la conclusion."""
    return ResultadoSolucion(
        potenciales=[],
        iteraciones=iteraciones,
        tiempo_s=tiempo_s,
        convergio=convergio,
        residual_max=residual_max,
        historial=[1.0] * iteraciones,
    )


def test_conclusion_distingue_el_omega_de_sor_y_el_de_ssor() -> None:
    texto = generar_conclusion(
        {"sor": _solucion(30, 0.004), "ssor": _solucion(40, 0.006)},
        omega_efectivo_sor=1.72,
        omega_efectivo_ssor=1.35,
        omega_sugerido_sor=1.72,
        omega_sugerido_ssor=1.35,
        estrategia_sor="young",
        estrategia_ssor="semilla_ssor",
        tiempo_seleccion_sor=0.002,
        tiempo_seleccion_ssor=0.003,
    )

    assert "SOR con ω=1.72" in texto
    assert "SSOR con ω=1.35" in texto
    for magnitud in (
        "30 iteraciones",
        "barridos equivalentes",
        "residual máximo 1.00e-10 (convergió)",
        "tiempo de resolución 0.004 s",
        "tiempo de selección de ω 0.002 s",
        "tiempo total 0.006 s",
        "tiempo de selección de ω 0.003 s",
        "tiempo total 0.009 s",
    ):
        assert magnitud in texto, magnitud


def test_conclusion_presenta_el_omega_como_sugerencia_y_no_como_optimo() -> None:
    texto = generar_conclusion(
        {"sor": _solucion(30, 0.004), "ssor": _solucion(40, 0.006)},
        omega_efectivo_sor=1.72,
        omega_efectivo_ssor=1.35,
        estrategia_sor="young",
        estrategia_ssor="semilla_ssor",
    )

    assert "hipótesis de Young" in texto
    assert "no un óptimo global" in texto
    assert "no es un óptimo demostrado" in texto


def test_conclusion_en_modo_demo_no_inventa_tiempo_de_seleccion() -> None:
    texto = generar_conclusion(
        {"sor": _solucion(40, 0.005), "ssor": _solucion(50, 0.007)},
        omega_efectivo_sor=1.6,
        omega_efectivo_ssor=1.6,
        estrategia_sor="demo",
        estrategia_ssor="demo",
        modo_demo=True,
    )

    assert "sin tiempo de selección de ω medido" in texto
    assert "dataset del Modo Demo" in texto
    assert "tiempo total no informado" in texto


# --------------------------------------------------------------------------- #
# T3 — cuatro criterios de mejor metodo, con su valor decisivo
# --------------------------------------------------------------------------- #


CRITERIOS_ESPERADOS = ("iteraciones", "barridos", "tiempo_resolucion", "tiempo_total")
ATRIBUTO_DEL_CRITERIO = {
    "iteraciones": "iteraciones",
    "barridos": "barridos",
    "tiempo_resolucion": "tiempo_mediano_s",
    "tiempo_total": "tiempo_total_s",
}


def test_tiempo_total_suma_resolucion_y_seleccion_de_omega() -> None:
    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(), tolerancia=TOLERANCIA, repeticiones=REPETICIONES
    )

    for fila in comparacion.filas:
        seleccion = fila.tiempo_seleccion_omega_s or 0.0
        assert fila.tiempo_total_s == pytest.approx(fila.tiempo_mediano_s + seleccion)


def test_expone_cuatro_criterios_con_su_valor_decisivo() -> None:
    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(), tolerancia=TOLERANCIA, repeticiones=REPETICIONES
    )
    filas = {fila.metodo: fila for fila in comparacion.filas}
    criterios = {criterio.criterio: criterio for criterio in comparacion.criterios}

    assert tuple(criterios) == CRITERIOS_ESPERADOS
    for clave, criterio in criterios.items():
        assert criterio.etiqueta, clave
        assert criterio.metodo in filas, clave
        assert criterio.valor == getattr(filas[criterio.metodo], ATRIBUTO_DEL_CRITERIO[clave])
        elegibles = [f for f in comparacion.filas if f.convergio and f.residual_max <= comparacion.residual_admisible]
        assert criterio.valor == min(
            getattr(fila, ATRIBUTO_DEL_CRITERIO[clave]) for fila in elegibles
        ), clave
    # El criterio principal sigue siendo el que decide ``mejor``.
    assert comparacion.criterio_principal == CRITERIO_PRINCIPAL
    assert comparacion.mejor == "sor"


def _solver_fijo(iteraciones: int, tiempo_s: float):
    """Solver que no itera: fija las metricas para aislar los criterios."""

    def solver(matriz, tolerancia, omega, max_iteraciones):
        return ResultadoSolucion(
            potenciales=[0.0] * matriz.n,
            iteraciones=iteraciones,
            tiempo_s=tiempo_s,
            convergio=True,
            residual_max=1e-12,
            historial=[1.0] * iteraciones,
        )

    return solver


def _seleccion_fija(omega: float, tiempo_seleccion_s: float) -> SimpleNamespace:
    return SimpleNamespace(
        omega_sugerido=omega,
        omega_efectivo=omega,
        estrategia="young",
        tiempo_seleccion_s=tiempo_seleccion_s,
    )


def test_los_cuatro_criterios_pueden_dar_ganadores_distintos(monkeypatch) -> None:
    """Caso sintetico: menos iteraciones no es menor tiempo total.

    SOR resuelve mas rapido que nadie, pero su seleccion de omega cuesta mas
    que toda la resolucion de Gauss-Seidel; SSOR necesita menos iteraciones y
    SOR menos barridos equivalentes. Los cuatro criterios dan ganadores
    distintos y ninguno mueve el criterio principal.
    """
    monkeypatch.setattr(modulo_comparador, "jacobi", _solver_fijo(300, 0.0020))
    monkeypatch.setattr(modulo_comparador, "gauss_seidel", _solver_fijo(100, 0.0010))
    monkeypatch.setattr(modulo_comparador, "sor", _solver_fijo(15, 0.0005))
    monkeypatch.setattr(modulo_comparador, "ssor", _solver_fijo(10, 0.0030))
    monkeypatch.setattr(
        modulo_comparador, "seleccionar_omega_sor", lambda *a, **k: _seleccion_fija(1.7, 0.0100)
    )
    monkeypatch.setattr(
        modulo_comparador, "seleccionar_omega_ssor", lambda *a, **k: _seleccion_fija(1.4, 0.0001)
    )

    comparacion = comparar_metodos(
        cargar_malla_fisica_3x3(), tolerancia=TOLERANCIA, repeticiones=1
    )
    criterios = {criterio.criterio: criterio for criterio in comparacion.criterios}

    assert (criterios["iteraciones"].metodo, criterios["iteraciones"].valor) == ("ssor", 10)
    assert (criterios["barridos"].metodo, criterios["barridos"].valor) == ("sor", 15)
    assert (criterios["tiempo_resolucion"].metodo, criterios["tiempo_resolucion"].valor) == (
        "sor",
        0.0005,
    )
    assert (criterios["tiempo_total"].metodo, criterios["tiempo_total"].valor) == (
        "gauss_seidel",
        0.0010,
    )
    assert criterios["iteraciones"].metodo != criterios["tiempo_total"].metodo
    assert criterios["tiempo_resolucion"].metodo != criterios["tiempo_total"].metodo
    # El criterio principal (convergencia, residual y barridos) no cambia.
    assert comparacion.mejor == "sor"


def test_conclusion_conserva_el_omega_unico_de_los_llamadores_anteriores() -> None:
    """PRESERVE: con un solo ω posicional, SOR y SSOR se rotulan con ese valor."""
    texto = generar_conclusion(
        {"sor": _solucion(30, 0.004), "ssor": _solucion(40, 0.006)}, 1.6
    )

    assert "SOR con ω=1.6" in texto
    assert "SSOR con ω=1.6" in texto

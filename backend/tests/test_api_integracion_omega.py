"""
Pruebas de integración de la selección automática de ω y del comparador.

Cubren las tres reglas del Sprint 4:

- T1: ``POST /comparar`` delega en la biblioteca del comparador y conserva la
  forma de la respuesta (``series`` e ``historial`` incluidos) y el atajo del
  Modo Demo.
- T2: ``omega: null`` pide la heurística de la Capa 4 para SOR y SSOR y no
  cambia el comportamiento de un ω numérico.
- T3: el umbral de residual de la Capa 5 es relativo (``1e-6 · max|b|``).

Las pruebas numéricas contrastan con la solución de referencia de
``datos/malla_3x3.json``, que sale de un solver directo.
"""

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from capa3_traduccion import construir_sistema, describir_netlist, generar_malla_unificada
from capa4_metodos import MatrizDispersa, sor
from capa5_servicios import evaluar_candidata, resumen_simulacion
from main import app

cliente = TestClient(app)

RUTA_3X3 = Path(__file__).resolve().parents[2] / "datos" / "malla_3x3.json"
LIMITE_V = 4.0
TOLERANCIA = 1e-8
MAX_ITERACIONES = 10_000
METODOS = ("jacobi", "gauss_seidel", "sor", "ssor")
ESTRATEGIAS = ("young", "barrido", "semilla_ssor")


def _netlist(lado: int) -> str:
    return cliente.post("/malla", json={"filas": lado, "columnas": lado}).json()["netlist"]


def _simular(netlist: str, metodo: str, omega: float | None) -> dict:
    r = cliente.post(
        "/simular",
        json={
            "netlist": netlist,
            "metodo": metodo,
            "omega": omega,
            "tolerancia": TOLERANCIA,
            "max_iteraciones": MAX_ITERACIONES,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def netlist_3x3() -> str:
    return _netlist(3)


@pytest.fixture(scope="module")
def referencia_3x3() -> list[float]:
    return json.loads(RUTA_3X3.read_text(encoding="utf-8"))["solucion_referencia"]


# --------------------------------------------------------------------------- #
# T2 — ω automático en /simular
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("metodo", ("sor", "ssor"))
def test_simular_con_omega_null_usa_la_heuristica(netlist_3x3: str, metodo: str) -> None:
    d = _simular(netlist_3x3, metodo, None)

    assert d["omega"] is not None
    assert d["omega_sugerido"] is not None
    assert d["omega_efectivo"] is not None
    assert d["omega_efectivo"] == pytest.approx(d["omega"])
    assert d["estrategia_omega"] in ESTRATEGIAS
    assert d["convergio"] is True


@pytest.mark.parametrize("metodo", ("jacobi", "gauss_seidel"))
def test_simular_con_omega_null_no_informa_omega_sin_uso(netlist_3x3: str, metodo: str) -> None:
    d = _simular(netlist_3x3, metodo, None)

    assert d["omega"] is None
    assert d["omega_sugerido"] is None
    assert d["omega_efectivo"] is None
    assert d["estrategia_omega"] is None


def test_simular_con_omega_numerico_se_comporta_como_antes(
    netlist_3x3: str, referencia_3x3: list[float]
) -> None:
    manual = _simular(netlist_3x3, "sor", 1.6)

    # Igual que antes del cambio: ω se usa tal cual, sin gastar la heurística.
    assert manual["omega_efectivo"] == pytest.approx(1.6)
    assert manual["omega_sugerido"] is None
    assert manual["estrategia_omega"] == "manual"
    assert manual["potenciales"] == pytest.approx(referencia_3x3, abs=1e-6)
    # 40 iteraciones es el resultado con ω = 1,6; con el ω automático serían otras.
    assert manual["iteraciones"] == 40


def test_simular_rechaza_omega_fuera_del_intervalo(netlist_3x3: str) -> None:
    r = cliente.post("/simular", json={"netlist": netlist_3x3, "metodo": "sor", "omega": 2.5})

    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == ["omega"]


# --------------------------------------------------------------------------- #
# T1 — el comparador alimenta /comparar
# --------------------------------------------------------------------------- #


def test_comparar_devuelve_series_e_historial(netlist_3x3: str) -> None:
    r = cliente.post("/comparar", json={"netlist": netlist_3x3})
    assert r.status_code == 200, r.text
    d = r.json()

    assert set(d["series"]) == set(METODOS)
    for serie in d["series"].values():
        assert serie["x"] and serie["y"]
        assert min(serie["y"]) > 0
    for fila in d["resultados"]:
        assert fila["historial"], f"{fila['metodo']} no trae historial"
        assert all(valor >= 0 for valor in fila["historial"])


def test_comparar_usa_omega_distinto_en_sor_y_ssor(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3}).json()
    filas = {f["metodo"]: f for f in d["resultados"]}

    assert d["omega"] is None
    assert filas["jacobi"]["omega_efectivo"] is None
    assert filas["gauss_seidel"]["omega_efectivo"] is None
    for metodo in ("sor", "ssor"):
        assert filas[metodo]["omega_sugerido"] is not None
        assert filas[metodo]["omega_efectivo"] == pytest.approx(
            filas[metodo]["omega_sugerido"]
        )
        assert filas[metodo]["estrategia_omega"] in ESTRATEGIAS
    assert filas["sor"]["omega_efectivo"] != pytest.approx(filas["ssor"]["omega_efectivo"])


def test_comparar_mejor_metodo_cumple_el_criterio_del_comparador(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3}).json()
    elegibles = [f for f in d["resultados"] if f["convergio"]]
    admisible = 1e-6 * max(abs(v) for v in construir_sistema(netlist_3x3)["b"])

    assert all(f["residual_max"] <= admisible for f in elegibles)
    mejor = min(elegibles, key=lambda f: (f["trabajo_equivalente"], f["tiempo_s"]))
    assert d["mejor"] == mejor["metodo"]
    assert d["mejor"] == "sor"


def test_comparar_con_omega_numerico_conserva_el_contrato(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3, "omega": 1.6}).json()

    assert [f["iteraciones"] for f in d["resultados"]] == [138, 71, 40, 50]
    assert d["mejor"] == "sor"
    assert d["conclusion"].startswith("SOR con ω=1.6 fue el de menor trabajo equivalente con 40 iteraciones")
    for fila in d["resultados"]:
        if fila["metodo"] in ("sor", "ssor"):
            assert fila["omega"] == pytest.approx(1.6)
            assert fila["omega_efectivo"] == pytest.approx(1.6)


@pytest.mark.parametrize("metodo", METODOS)
def test_los_cuatro_metodos_conservan_los_potenciales(
    netlist_3x3: str, referencia_3x3: list[float], metodo: str
) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3}).json()
    omega = next(f["omega_efectivo"] for f in d["resultados"] if f["metodo"] == metodo)

    assert _simular(netlist_3x3, metodo, omega)["potenciales"] == pytest.approx(
        referencia_3x3, abs=1e-6
    )


def test_modo_demo_50x50_responde_rapido() -> None:
    netlist = _netlist(50)
    cliente.post("/comparar", json={"netlist": netlist})  # carga el dataset una vez
    inicio = time.perf_counter()
    r = cliente.post("/comparar", json={"netlist": netlist})
    transcurrido = time.perf_counter() - inicio

    assert r.status_code == 200, r.text
    d = r.json()
    assert d["modo_demo"] is True
    assert d["mejor"] is not None
    assert d["conclusion"]
    filas = {f["metodo"]: f for f in d["resultados"]}
    assert filas["sor"]["omega_efectivo"] is not None
    assert filas["ssor"]["omega_efectivo"] is not None
    assert filas["sor"]["estrategia_omega"] == "demo"
    assert transcurrido < 2.0


# --------------------------------------------------------------------------- #
# T4 — campos del comparador en /comparar (barridos, tiempos, razón y residual)
# --------------------------------------------------------------------------- #

CAMPOS_DEL_COMPARADOR = ("barridos", "tiempo_mediano_s", "tiempo_seleccion_omega_s")
CAMPOS_PREVIOS_DE_FILA = (
    "metodo",
    "nombre",
    "omega",
    "convergio",
    "iteraciones",
    "historial",
    "residual_max",
    "tiempo_s",
    "trabajo_equivalente",
    "omega_sugerido",
    "omega_efectivo",
    "estrategia_omega",
)
CAMPOS_PREVIOS_DE_RAIZ = (
    "n",
    "omega",
    "tolerancia",
    "max_iteraciones",
    "resultados",
    "series",
    "mejor",
    "conclusion",
    "modo_demo",
)
NOMBRES = {"jacobi": "Jacobi", "gauss_seidel": "Gauss-Seidel", "sor": "SOR", "ssor": "SSOR"}


def test_comparar_expone_barridos_tiempos_razon_y_residual(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3}).json()
    admisible = 1e-6 * max(abs(v) for v in construir_sistema(netlist_3x3)["b"])

    assert d["residual_admisible"] == pytest.approx(admisible)
    assert set(CAMPOS_DEL_COMPARADOR) <= set(d["resultados"][0])
    assert d["mejor"] in NOMBRES
    assert d["razon"].startswith(NOMBRES[d["mejor"]])
    for fila in d["resultados"]:
        assert fila["barridos"] == fila["trabajo_equivalente"]
        assert fila["tiempo_mediano_s"] == pytest.approx(fila["tiempo_s"])
        if fila["metodo"] in ("sor", "ssor"):
            assert fila["tiempo_seleccion_omega_s"] is not None
            assert fila["tiempo_seleccion_omega_s"] >= 0
        else:
            assert fila["tiempo_seleccion_omega_s"] is None
    ganadora = next(f for f in d["resultados"] if f["metodo"] == d["mejor"])
    assert ganadora["convergio"] is True
    assert ganadora["residual_max"] <= admisible


def test_modo_demo_expone_barridos_tiempos_razon_y_residual() -> None:
    netlist = _netlist(50)
    d = cliente.post("/comparar", json={"netlist": netlist}).json()
    admisible = 1e-6 * max(abs(v) for v in construir_sistema(netlist)["b"])

    assert d["modo_demo"] is True
    assert d["residual_admisible"] == pytest.approx(admisible)
    assert d["razon"].startswith(NOMBRES[d["mejor"]])
    for fila in d["resultados"]:
        assert set(CAMPOS_DEL_COMPARADOR) <= set(fila)
        assert fila["barridos"] == fila["trabajo_equivalente"]
        assert fila["tiempo_mediano_s"] == pytest.approx(fila["tiempo_s"])
        # El dataset no mide la selección de ω: no se inventa un tiempo.
        assert fila["tiempo_seleccion_omega_s"] is None


def test_comparar_conserva_los_campos_previos(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3, "omega": 1.6}).json()

    assert set(CAMPOS_PREVIOS_DE_RAIZ) <= set(d)
    for fila in d["resultados"]:
        assert set(CAMPOS_PREVIOS_DE_FILA) <= set(fila)


# --------------------------------------------------------------------------- #
# T3 — residual relativo en la Capa 5
# --------------------------------------------------------------------------- #


def _malla_3x3() -> str:
    return generar_malla_unificada(3, 3, 4)


def _bloque_simulacion(texto: str) -> dict:
    sistema = construir_sistema(texto)
    matriz = MatrizDispersa(sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"])
    resultado = sor(matriz, TOLERANCIA, 1.6, MAX_ITERACIONES)
    return resumen_simulacion(
        resultado.potenciales,
        describir_netlist(texto),
        LIMITE_V,
        {
            "convergio": resultado.convergio,
            "iteraciones": resultado.iteraciones,
            "residual_max": resultado.residual_max,
            "tiempo_s": resultado.tiempo_s,
            "omega_efectivo": 1.6,
        },
    )


def _candidata(ohmios: int) -> dict:
    linea = f"R22 5 0 {ohmios}"
    return {
        "id": f"A-{ohmios}",
        "tipo": "drenaje",
        "netlist": _malla_3x3() + linea + "\n",
        "cambios": [
            {
                "accion": "agregar",
                "elemento": "R22",
                "linea": linea,
                "a": 4,
                "b": None,
                "ohmios_nominal": float(ohmios),
            }
        ],
    }


def test_umbral_residual_relativo_acepta_470_y_rechaza_560_por_nodos() -> None:
    malla = _malla_3x3()
    b = construir_sistema(malla)["b"]
    umbral_relativo = 1e-6 * max(abs(valor) for valor in b)
    original = _bloque_simulacion(malla)

    aceptada = evaluar_candidata(
        _candidata(470), _bloque_simulacion(_candidata(470)["netlist"]), original, None, umbral_relativo
    )
    rechazada = evaluar_candidata(
        _candidata(560), _bloque_simulacion(_candidata(560)["netlist"]), original, None, umbral_relativo
    )

    assert umbral_relativo < 1e-6  # el criterio relativo es más estricto que el absoluto anterior
    assert aceptada["aceptada"] is True
    assert rechazada["aceptada"] is False
    assert rechazada["motivo_rechazo"] == "quedan 1 nodo(s) en alerta y 0 en peligro"
    criterio_residual = next(c for c in rechazada["criterios"] if c["criterio"] == "residual")
    assert criterio_residual["cumple"] is True
    assert criterio_residual["limite"] == pytest.approx(umbral_relativo)


def test_solucion_usa_el_umbral_residual_relativo(netlist_3x3: str) -> None:
    b = construir_sistema(netlist_3x3)["b"]
    umbral_relativo = 1e-6 * max(abs(valor) for valor in b)

    r = cliente.post("/solucion", json={"netlist": netlist_3x3})
    assert r.status_code == 200, r.text
    d = r.json()

    assert d["recomendada"] == "A-470"
    assert d["resultado"] == "solucion_encontrada"
    for candidata in d["candidatas"]:
        criterio = next(c for c in candidata["criterios"] if c["criterio"] == "residual")
        assert criterio["limite"] == pytest.approx(umbral_relativo)


# --------------------------------------------------------------------------- #
# T2/T3 — conclusion con ω por método y cuatro criterios de lectura en /comparar
# --------------------------------------------------------------------------- #

CRITERIOS_DE_LECTURA = ("iteraciones", "barridos", "tiempo_resolucion", "tiempo_total")
ATRIBUTO_DEL_CRITERIO = {
    "iteraciones": "iteraciones",
    "barridos": "barridos",
    "tiempo_resolucion": "tiempo_mediano_s",
    "tiempo_total": "tiempo_total_s",
}


def test_conclusion_menciona_el_omega_de_sor_y_el_de_ssor(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3}).json()
    filas = {f["metodo"]: f for f in d["resultados"]}

    assert filas["sor"]["omega_efectivo"] != pytest.approx(filas["ssor"]["omega_efectivo"])
    assert f"SOR con ω={filas['sor']['omega_efectivo']:g}" in d["conclusion"]
    assert f"SSOR con ω={filas['ssor']['omega_efectivo']:g}" in d["conclusion"]
    # El ω de la heurística se presenta como sugerencia, nunca como óptimo global.
    assert "no un óptimo global" in d["conclusion"]


def test_comparar_expone_los_cuatro_criterios_y_el_tiempo_total(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3, "omega": 1.6}).json()
    admisible = d["residual_admisible"]
    filas = {f["metodo"]: f for f in d["resultados"]}
    elegibles = [
        f for f in d["resultados"] if f["convergio"] and f["residual_max"] <= admisible
    ]

    assert d["criterio_principal"]
    assert "convergencia" in d["criterio_principal"].lower()
    assert list(d["criterios"]) == list(CRITERIOS_DE_LECTURA)
    for clave, criterio in d["criterios"].items():
        assert criterio["etiqueta"], clave
        assert criterio["metodo"] in METODOS, clave
        atributo = ATRIBUTO_DEL_CRITERIO[clave]
        assert criterio["valor"] == pytest.approx(filas[criterio["metodo"]][atributo])
        assert criterio["valor"] == min(f[atributo] for f in elegibles), clave
    assert d["criterios"]["iteraciones"]["metodo"] == "sor"
    assert d["criterios"]["iteraciones"]["valor"] == 40
    assert d["criterios"]["barridos"]["metodo"] == "sor"
    assert d["criterios"]["barridos"]["valor"] == 40
    for fila in d["resultados"]:
        assert fila["tiempo_total_s"] == pytest.approx(
            fila["tiempo_mediano_s"] + (fila["tiempo_seleccion_omega_s"] or 0.0)
        )


def test_los_criterios_no_cambian_el_mejor_ni_la_razon(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3, "omega": 1.6}).json()

    assert d["mejor"] == "sor"
    assert d["razon"] == "SOR fue el mejor con 40 barridos, menos que Gauss-Seidel (71)."


def test_modo_demo_expone_criterios_sin_inventar_el_tiempo_de_seleccion() -> None:
    netlist = _netlist(50)
    d = cliente.post("/comparar", json={"netlist": netlist}).json()

    assert d["modo_demo"] is True
    assert list(d["criterios"]) == list(CRITERIOS_DE_LECTURA)
    for criterio in d["criterios"].values():
        assert criterio["metodo"] in METODOS
        assert criterio["valor"] is not None
    for fila in d["resultados"]:
        # El dataset no mide la selección de ω: el total no la incluye y así se dice.
        assert fila["tiempo_total_s"] == pytest.approx(fila["tiempo_mediano_s"])
    assert "sin tiempo de selección de ω medido" in d["conclusion"]

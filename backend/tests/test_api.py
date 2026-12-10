"""Pruebas de la Capa 2: endpoints, validaciones 422 y Modo Demo."""

import time

import pytest
from fastapi.testclient import TestClient

from main import app

cliente = TestClient(app)


@pytest.fixture(scope="module")
def netlist_3x3() -> str:
    return cliente.post("/malla", json={"filas": 3, "columnas": 3}).json()["netlist"]


def test_health_y_parametros() -> None:
    assert cliente.get("/health").json() == {"status": "ok"}
    p = cliente.get("/parametros").json()
    assert p["fisicos"] == {"r_enlace_ohm": 1000, "r_fuga_ohm": 10000, "fuente_v": 5, "r_serie_ohm": 220}
    assert p["semaforo"]["colores"] == {"seguro": "#22C55E", "alerta": "#EAB308", "peligro": "#EF4444"}


def test_malla_por_defecto_tiene_la_falla_en_el_centro() -> None:
    r = cliente.post("/malla", json={"filas": 3, "columnas": 3})
    assert r.status_code == 200
    assert r.json()["estructura"]["nodo_falla"] == 4
    assert "V1 5 0 5 220" in r.json()["netlist"]


def test_netlist_devuelve_estructura(netlist_3x3: str) -> None:
    e = cliente.post("/netlist", json={"netlist": netlist_3x3}).json()
    assert len(e["enlaces"]) == 12 and len(e["fugas"]) == 9 and len(e["ecuaciones"]) == 9


def test_simular_devuelve_el_contrato(netlist_3x3: str) -> None:
    r = cliente.post("/simular", json={"netlist": netlist_3x3, "metodo": "sor", "omega": 1.6})
    assert r.status_code == 200
    d = r.json()
    for clave in ("potenciales", "iteraciones", "residual_max", "tiempo_s", "historial", "nodos", "veredicto", "estructura"):
        assert clave in d
    assert "historial_error" not in d
    assert d["convergio"] and d["residual_max"] < 1e-6
    assert isinstance(d["tiempo_s"], float)
    assert len(d["potenciales"]) == 9 and [n["nodo"] for n in d["nodos"]] == list(range(9))
    assert d["trayectoria"][-1]["potenciales"] == d["potenciales"]
    assert d["modo_demo"] is False


def test_jacobi_ignora_omega(netlist_3x3: str) -> None:
    d = cliente.post("/simular", json={"netlist": netlist_3x3, "metodo": "jacobi", "omega": 1.9}).json()
    assert d["omega"] is None and d["iteraciones"] == 138


def test_comparar_ejecuta_los_cuatro_metodos(netlist_3x3: str) -> None:
    d = cliente.post("/comparar", json={"netlist": netlist_3x3, "omega": 1.6}).json()
    assert [f["metodo"] for f in d["resultados"]] == ["jacobi", "gauss_seidel", "sor", "ssor"]
    assert [f["iteraciones"] for f in d["resultados"]] == [138, 71, 40, 50]
    assert all("residual_max" in f and "tiempo_s" in f and "historial" in f for f in d["resultados"])
    assert d["mejor"] == "sor"
    assert d["conclusion"].startswith("SOR con ω=1.6 fue el de menor trabajo equivalente con 40 iteraciones")
    assert all(min(s["y"]) > 0 for s in d["series"].values())


@pytest.mark.parametrize(
    ("cambios", "campos"),
    (
        ({"max_iteraciones": 0}, ["max_iteraciones"]),
        ({"tolerancia": 0}, ["tolerancia"]),
        ({"tolerancia": -1e-3}, ["tolerancia"]),
        ({"omega": 0}, ["omega"]),
        ({"omega": 2}, ["omega"]),
        ({"metodo": "newton"}, ["metodo"]),
        ({"limite_v": 0}, ["limite_v"]),
        ({"tolerancia": "abc"}, ["tolerancia"]),
        ({"max_iteraciones": 0, "omega": 2.5}, ["max_iteraciones", "omega"]),
    ),
)
def test_simular_rechaza_con_422(netlist_3x3: str, cambios: dict, campos: list[str]) -> None:
    r = cliente.post("/simular", json={"netlist": netlist_3x3, **cambios})
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == campos
    assert r.json()["detail"]


def test_nodo_falla_fuera_de_rango() -> None:
    r = cliente.post("/malla", json={"filas": 3, "columnas": 3, "nodo_falla": 9})
    assert r.status_code == 422
    assert "entre 0 y 8" in r.json()["detail"]


def test_netlist_invalida_reporta_la_linea() -> None:
    r = cliente.post("/simular", json={"netlist": "R1 1 0 10\nC1 1 0 5"})
    assert r.status_code == 422
    assert r.json()["errores"][0]["linea"] == 2
    assert cliente.post("/netlist", json={"netlist": "   "}).status_code == 422


def test_modo_demo_50x50_responde_rapido() -> None:
    netlist = cliente.post("/malla", json={"filas": 50, "columnas": 50}).json()["netlist"]
    cliente.post("/comparar", json={"netlist": netlist})  # carga el dataset una vez
    inicio = time.perf_counter()
    r = cliente.post("/comparar", json={"netlist": netlist})
    transcurrido = time.perf_counter() - inicio
    assert r.status_code == 200 and r.json()["modo_demo"] is True
    assert transcurrido < 0.15
    assert r.json()["conclusion"]


def test_exportar_csv(netlist_3x3: str) -> None:
    d = cliente.post("/simular", json={"netlist": netlist_3x3}).json()
    r = cliente.post(
        "/exportar",
        json={k: d[k] for k in ("potenciales", "limite_v", "metodo", "omega", "iteraciones", "convergio", "residual_max", "tiempo_s")},
    )
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert r.text.splitlines()[0].startswith("nodo_0based,potencial_V,porcentaje_limite,estado_semaforo")
    assert len(r.text.splitlines()) == 10

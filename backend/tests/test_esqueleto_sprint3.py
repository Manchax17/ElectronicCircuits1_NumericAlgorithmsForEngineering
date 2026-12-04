"""Caso sintético: contrato público actual, no una solución recomendada."""
import json
from pathlib import Path
import re

from capa2_control.contrato_traza import PasoSOR, VecinoUsado

import pytest
from fastapi.testclient import TestClient

from main import app

CASO = json.loads((Path(__file__).parent / "fixtures/esqueleto_sprint3.json").read_text())
cliente = TestClient(app)


def test_ecuaciones_y_muestras_publicas() -> None:
    netlist = cliente.post("/netlist", json={"netlist": CASO["netlist"]})
    simulacion = cliente.post("/simular", json={
        "netlist": CASO["netlist"], "metodo": "sor", "omega": CASO["omega"],
        "max_iteraciones": CASO["max_iteraciones"],
    })
    assert netlist.status_code == simulacion.status_code == 200
    estructura, resultado = netlist.json(), simulacion.json()
    assert estructura == resultado["estructura"]
    assert estructura["filas"] is None and estructura["columnas"] is None
    for i, ecuacion in enumerate(estructura["ecuaciones"]):
        assert ecuacion["nodo"] == i
        assert ecuacion["diagonal_mS"] == pytest.approx(2)
        assert ecuacion["b_mA"] == pytest.approx([1, 0][i])
        assert len(ecuacion["terminos"]) == 1
        assert ecuacion["terminos"][0]["nodo"] == 1 - i
        assert ecuacion["terminos"][0]["g_mS"] == pytest.approx(-1)
    assert len(estructura["ecuaciones"]) == 2
    assert resultado["omega"] == 1.2 and resultado["iteraciones"] == 2
    assert [p["iteracion"] for p in resultado["trayectoria"]] == [1, 2]
    for punto, esperado in zip(resultado["trayectoria"], CASO["instantaneas_V"]):
        assert punto["potenciales"] == pytest.approx(esperado)
    assert resultado["potenciales"] == pytest.approx(CASO["instantaneas_V"][-1])
    assert "traza" not in resultado and "recomendacion" not in resultado


def test_contrato_propuesto_coincide_con_fixture_y_tipos_ts() -> None:
    paso = CASO["paso_ejemplo"]
    assert set(paso) == set(PasoSOR.__required_keys__)
    assert set(paso["vecinos"][0]) == set(VecinoUsado.__required_keys__)
    contrato = (Path(__file__).resolve().parents[2] / "frontend/src/contratoTraza.ts").read_text()
    for nombre, tipo in (("PasoSOR", PasoSOR), ("VecinoUsado", VecinoUsado)):
        cuerpo = contrato.split(f"interface {nombre} {{", 1)[1].split("}", 1)[0]
        campos = set(re.findall(r"^\s*(\w+):", cuerpo, flags=re.MULTILINE))
        assert campos == set(tipo.__required_keys__)
    assert paso["vecinos"][0]["origen"] == "actual"

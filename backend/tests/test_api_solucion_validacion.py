"""Pruebas de la Capa 2: ``POST /validacion``, ``POST /solucion`` y errores del CSV (Sprint 3)."""

import json

import pytest
from fastapi.testclient import TestClient

from capa3_traduccion import construir_sistema, leer_netlist
from capa4_metodos import MatrizDispersa, verificar_rama
from main import app

cliente = TestClient(app)

CSV_VALIDO = """# instrumento: Multímetro digital, escala 20 V DC
# fecha: 2026-12-07
# incertidumbre_V: 0.01
nodo,medido_V,observacion
0,4.80,
1,3.05,
4,0.52,punta con contacto firme
"""

CSV_VOLTAJE_NO_NUMERICO = """# instrumento: Multímetro digital, escala 20 V DC
nodo,medido_V
0,4.80
1,abc
"""


@pytest.fixture(scope="module")
def netlist_3x3() -> str:
    return cliente.post("/malla", json={"filas": 3, "columnas": 3}).json()["netlist"]


def test_validacion_compara_simulacion_y_mediciones(netlist_3x3: str) -> None:
    r = cliente.post(
        "/validacion",
        json={"netlist": netlist_3x3, "mediciones_csv": CSV_VALIDO, "metodo": "sor", "omega": 1.6},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["metadatos"] == {
        "instrumento": "Multímetro digital, escala 20 V DC",
        "fecha": "2026-12-07",
        "incertidumbre_V": "0.01",
    }
    comparacion = d["comparacion"]
    assert set(comparacion) == {"estado", "filas", "resumen"}
    assert comparacion["estado"] == "parcial"
    assert [f["nodo"] for f in comparacion["filas"]] == list(range(9))
    resumen = comparacion["resumen"]
    assert resumen["n_medidos"] == 3
    assert resumen["nodos_sin_medicion"] == [2, 3, 5, 6, 7, 8]
    assert resumen["umbral_relativo_V"] == pytest.approx(0.01)
    fila_0 = comparacion["filas"][0]
    assert fila_0["medido_V"] == pytest.approx(4.80)
    assert fila_0["error_V"] == pytest.approx(fila_0["simulado_V"] - 4.80)


def test_csv_de_mediciones_invalido_responde_422_con_la_linea(netlist_3x3: str) -> None:
    r = cliente.post(
        "/validacion", json={"netlist": netlist_3x3, "mediciones_csv": CSV_VOLTAJE_NO_NUMERICO}
    )
    assert r.status_code == 422
    cuerpo = r.json()
    assert cuerpo["detail"]
    errores = cuerpo["errores"]
    assert len(errores) == 1
    error = errores[0]
    assert error["campo"] == "mediciones"  # no el campo genérico "cuerpo" del manejador de ValueError
    assert isinstance(error["linea"], int)
    assert error["linea"] == 4
    assert "no es un número" in error["mensaje"]


def test_endpoints_existentes_siguen_respondiendo_igual(netlist_3x3: str) -> None:
    assert cliente.get("/health").json() == {"status": "ok"}
    p = cliente.get("/parametros").json()
    assert p["metodo"] == "sor" and p["omega"] == 1.6
    assert p["fisicos"] == {"r_enlace_ohm": 1000, "r_fuga_ohm": 10000, "fuente_v": 5, "r_serie_ohm": 220}
    malla = cliente.post("/malla", json={"filas": 3, "columnas": 3}).json()
    assert malla["estructura"]["nodo_falla"] == 4
    assert "V1 5 0 5 220" in malla["netlist"]
    simulacion = cliente.post("/simular", json={"netlist": netlist_3x3, "metodo": "sor", "omega": 1.6})
    assert simulacion.status_code == 200
    d = simulacion.json()
    assert d["convergio"] is True and d["iteraciones"] == 40
    assert len(d["potenciales"]) == 9


# --------------------------------------------------------------------------- #
# POST /solucion (Sprint 3, S3 y S4)
# --------------------------------------------------------------------------- #

CLAVES_RESPUESTA_SOLUCION = {
    "parametros", "original", "nodos_criticos", "terminales", "equivalente",
    "candidatas", "recomendada", "resultado", "razon_seleccion", "advertencias",
}

CLAVES_SIMULACION = {
    "potenciales", "nodos", "veredicto", "max_potencial_V", "max_diferencia_vecinos_V",
    "corriente_fuente_A", "convergio", "iteraciones", "trabajo_equivalente",
    "residual_max", "tiempo_s", "omega_sugerido", "omega_efectivo",
}

CLAVES_CANDIDATA = {
    "id", "tipo", "cambios", "netlist", "estimacion", "simulacion", "rama",
    "comparacion", "criterios", "aceptada", "motivo_rechazo",
}

CLAVES_EQUIVALENTE = {
    "valido", "vth_V", "rth_ohm", "i_norton_A", "r_norton_ohm", "convergio",
    "residual_max", "motivo",
}

LIMITES_NULOS = {"corriente_max_A": None, "potencia_max_W": None, "delta_v_max_V": None}


def _pedir_solucion(netlist_3x3: str, **cambios):
    """``POST /solucion`` sobre la malla 3×3 con los parámetros de la guía (ω = 1,6)."""
    cuerpo = {"netlist": netlist_3x3, "metodo": "sor", "omega": 1.6, "limite_v": 4.0, **cambios}
    return cliente.post("/solucion", json=cuerpo)


def test_solucion_responde_el_esquema_del_contrato(netlist_3x3: str) -> None:
    r = _pedir_solucion(netlist_3x3)
    assert r.status_code == 200
    d = r.json()
    assert set(d) == CLAVES_RESPUESTA_SOLUCION

    assert d["parametros"] == {
        "metodo": "sor",
        "tolerancia": 1e-8,
        "max_iteraciones": 10000,
        "limite_v": 4.0,
        "limites": LIMITES_NULOS,
    }

    assert d["original"]["netlist"] == netlist_3x3
    simulacion = d["original"]["simulacion"]
    assert CLAVES_SIMULACION <= set(simulacion)
    assert simulacion["convergio"] is True
    assert len(simulacion["potenciales"]) == 9
    assert simulacion["max_potencial_V"] == pytest.approx(4.289, abs=1e-3)
    assert simulacion["max_diferencia_vecinos_V"] == pytest.approx(0.701, abs=1e-3)
    assert simulacion["corriente_fuente_A"] == pytest.approx(3.23e-3, abs=1e-5)
    assert simulacion["veredicto"]["conteo"] == {"seguro": 0, "alerta": 8, "peligro": 1}
    assert simulacion["omega_sugerido"] == pytest.approx(1.3458, abs=1e-3)
    assert simulacion["omega_efectivo"] == pytest.approx(1.6)

    criticos = d["nodos_criticos"]
    assert len(criticos) == 9
    assert (criticos[0]["nodo"], criticos[0]["fila"], criticos[0]["columna"]) == (4, 1, 1)
    assert criticos[0]["estado"] == "peligro"

    terminales = d["terminales"]
    assert terminales["a"] == 4  # por defecto, el nodo de mayor |V|
    assert terminales["b"] is None
    assert terminales["a_netlist"] == 5 and terminales["b_netlist"] == 0
    assert "V_a − V_b" in terminales["orientacion"]

    equivalente = d["equivalente"]
    assert set(equivalente) == CLAVES_EQUIVALENTE
    assert equivalente["valido"] is True and equivalente["convergio"] is True
    assert equivalente["motivo"] is None
    assert equivalente["vth_V"] == pytest.approx(4.289, abs=1e-3)
    assert equivalente["rth_ohm"] == pytest.approx(188.72, rel=1e-4)
    assert equivalente["r_norton_ohm"] == equivalente["rth_ohm"]
    assert equivalente["i_norton_A"] == pytest.approx(22.73e-3, abs=1e-4)

    assert [c["id"] for c in d["candidatas"]] == ["A-560", "A-470", "A-390"]
    assert d["recomendada"] == "A-470"
    assert d["resultado"] == "solucion_encontrada"
    assert "R22 5 0 470" in d["razon_seleccion"]
    assert len(d["advertencias"]) == 3  # dos fijas + los límites que no se definieron
    assert all(isinstance(a, str) for a in d["advertencias"])


def test_cada_candidata_trae_los_bloques_del_contrato(netlist_3x3: str) -> None:
    d = _pedir_solucion(netlist_3x3, valores_ohm=[1000, 560, 470]).json()
    for candidata in d["candidatas"]:
        assert set(candidata) == CLAVES_CANDIDATA
        assert CLAVES_SIMULACION <= set(candidata["simulacion"])
        assert set(candidata["estimacion"]) == {
            "rd", "vnuevo", "corriente_rd", "potencia_rd", "reduccion_porcentual",
        }
        assert set(candidata["rama"]) == {"corriente_A", "potencia_W", "por_elemento"}
        assert set(candidata["comparacion"]) == {"reduccion_max_porcentual", "delta_max_potencial_V"}
        assert [c["criterio"] for c in candidata["criterios"]] == [
            "convergencia", "residual", "sin_alerta_ni_peligro",
            "corriente_rama", "potencia_rama", "delta_v_vecinos",
        ]
        assert (candidata["cambios"][0]["accion"], candidata["cambios"][0]["elemento"]) == ("agregar", "R22")


def test_las_candidatas_no_repiten_la_estructura_completa(netlist_3x3: str) -> None:
    d = _pedir_solucion(netlist_3x3, valores_ohm=[1000, 560, 470]).json()
    for candidata in d["candidatas"]:
        # Decisión 5 del §7.6: solo ``cambios`` + ``netlist``, no la estructura entera.
        assert "estructura" not in candidata
        assert "estructura" not in candidata["simulacion"]
        assert candidata["netlist"].startswith(netlist_3x3)
        assert f"R22 5 0 {candidata['cambios'][0]['ohmios_nominal']:g}" in candidata["netlist"]


def test_solucion_usa_los_valores_ohm_de_la_peticion(netlist_3x3: str) -> None:
    d = _pedir_solucion(netlist_3x3, valores_ohm=[1000, 560, 470]).json()
    assert [c["id"] for c in d["candidatas"]] == ["A-1000", "A-560", "A-470"]
    assert [c["aceptada"] for c in d["candidatas"]] == [False, False, True]
    assert d["candidatas"][0]["motivo_rechazo"] == "quedan 1 nodo(s) en alerta y 0 en peligro"
    assert d["candidatas"][2]["motivo_rechazo"] is None
    assert d["recomendada"] == "A-470"


def test_solucion_registra_omega_sugerido_y_efectivo(netlist_3x3: str) -> None:
    automatico = _pedir_solucion(netlist_3x3, omega=None, valores_ohm=[470]).json()["original"]["simulacion"]
    assert automatico["omega_sugerido"] == automatico["omega_efectivo"]
    assert automatico["omega_efectivo"] == pytest.approx(1.3458, abs=1e-3)

    manual = _pedir_solucion(netlist_3x3, omega=1.6, valores_ohm=[470]).json()["original"]["simulacion"]
    assert manual["omega_efectivo"] == pytest.approx(1.6)
    assert manual["omega_sugerido"] == pytest.approx(1.3458, abs=1e-3)

    sin_omega = _pedir_solucion(netlist_3x3, metodo="jacobi", omega=None, valores_ohm=[470])
    assert sin_omega.status_code == 200
    jacobi = sin_omega.json()["original"]["simulacion"]
    assert jacobi["omega_sugerido"] is None and jacobi["omega_efectivo"] is None


@pytest.mark.parametrize(
    "terminales, campo",
    [
        ({"a": 9}, "terminales.a"),
        ({"a": -1}, "terminales.a"),
        ({"a": 4, "b": 4}, "terminales.b"),
    ],
)
def test_solucion_422_con_terminales_invalidos(netlist_3x3: str, terminales: dict, campo: str) -> None:
    r = _pedir_solucion(netlist_3x3, terminales=terminales)
    assert r.status_code == 422
    cuerpo = r.json()
    assert cuerpo["detail"]
    assert [e["campo"] for e in cuerpo["errores"]] == [campo]


@pytest.mark.parametrize("valores", [[1000, 0], [-470], []])
def test_solucion_422_con_valores_ohm_invalidos(netlist_3x3: str, valores: list) -> None:
    r = _pedir_solucion(netlist_3x3, valores_ohm=valores)
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == ["valores_ohm"]


def test_solucion_422_con_valores_ohm_repetidos(netlist_3x3: str) -> None:
    # Contrato §7.7: una resistencia repetida se informa sobre su propio campo, no como error de cuerpo.
    r = _pedir_solucion(netlist_3x3, valores_ohm=[470, 470])
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == ["valores_ohm"]


def test_solucion_422_con_valor_ohm_no_finito(netlist_3x3: str) -> None:
    # JSON no tiene literal de infinito: 1e400 desborda a ``inf`` al parsear.
    cuerpo = json.dumps({"netlist": netlist_3x3, "valores_ohm": [470]}).replace("470", "1e400")
    r = cliente.post("/solucion", content=cuerpo, headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == ["valores_ohm"]


def test_solucion_422_con_alternativa_desconocida(netlist_3x3: str) -> None:
    r = _pedir_solucion(netlist_3x3, alternativas=["drenaje", "magia"])
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == ["alternativas"]


@pytest.mark.parametrize(
    "limites, campo",
    [
        ({"corriente_max_A": 0}, "limites.corriente_max_A"),
        ({"potencia_max_W": -1}, "limites.potencia_max_W"),
        ({"delta_v_max_V": 0.0}, "limites.delta_v_max_V"),
    ],
)
def test_solucion_422_con_limites_invalidos(netlist_3x3: str, limites: dict, campo: str) -> None:
    r = _pedir_solucion(netlist_3x3, limites=limites)
    assert r.status_code == 422
    assert [e["campo"] for e in r.json()["errores"]] == [campo]


def test_solucion_con_equivalente_invalido_no_es_422(netlist_3x3: str) -> None:
    """Un equivalente no convergente se informa en ``valido = false`` y la generación sigue.

    ``max_iteraciones = 1`` hace que ni la simulación ni el equivalente
    converjan; es la forma más simple de alcanzar ese ramal del §7.2 sin
    inventar una netlist imposible.
    """
    r = _pedir_solucion(netlist_3x3, max_iteraciones=1, valores_ohm=[470])
    assert r.status_code == 200
    d = r.json()
    assert d["original"]["simulacion"]["convergio"] is False
    assert d["equivalente"]["valido"] is False
    assert d["equivalente"]["convergio"] is False
    assert d["equivalente"]["rth_ohm"] is None
    assert d["equivalente"]["motivo"]
    assert [c["id"] for c in d["candidatas"]] == ["A-470"]  # sigue con los valores recibidos
    assert d["candidatas"][0]["estimacion"] is None
    assert d["candidatas"][0]["aceptada"] is False
    assert d["candidatas"][0]["motivo_rechazo"] == "no convergió"
    assert d["recomendada"] is None
    assert d["resultado"] == "sin_solucion"


def test_la_candidata_se_verifica_reparseando_su_netlist(netlist_3x3: str) -> None:
    """Comprobación cruzada (§7.6, decisión 3): la simulación de la candidata

    reproduce la red completa resuelta tras estampar la rama con
    ``verificar_rama``. Producción re-parsea la netlist; esta prueba solo
    confirma que el resultado es el mismo.
    """
    d = _pedir_solucion(netlist_3x3, valores_ohm=[470]).json()
    sistema = construir_sistema(leer_netlist(netlist_3x3))
    matriz = MatrizDispersa(sistema["n"], sistema["diagonal"], sistema["vecinos"], sistema["b"])
    verificacion = verificar_rama(matriz, 4, None, 470.0, 1e-8, 10000)

    simulacion = d["candidatas"][0]["simulacion"]
    assert simulacion["potenciales"] == pytest.approx(verificacion.potenciales, abs=1e-6)
    assert simulacion["max_potencial_V"] == pytest.approx(max(abs(v) for v in verificacion.potenciales), abs=1e-6)

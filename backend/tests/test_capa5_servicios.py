"""Pruebas de la Capa 5: semáforo, exportación CSV y series logarítmicas."""

import csv
import io

import pytest

from capa5_servicios import (
    COLUMNAS,
    clasificar_nodos,
    estado_semaforo,
    exportar_csv,
    porcentaje_limite,
    serie_logaritmica,
    series_convergencia,
    veredicto,
)

METRICAS = {
    "metodo": "sor",
    "omega": 1.6,
    "iteraciones": 40,
    "convergio": True,
    "residual_max": 2.1e-11,
    "tiempo_s": 0.0012,
}


@pytest.mark.parametrize(
    ("porcentaje", "estado"),
    ((0, "seguro"), (79.99, "seguro"), (80, "alerta"), (100, "alerta"), (100.01, "peligro"), (250, "peligro")),
)
def test_umbrales_del_semaforo(porcentaje: float, estado: str) -> None:
    assert estado_semaforo(porcentaje) == estado


def test_colores_fijos() -> None:
    nodos = clasificar_nodos([1.0, 3.5, 4.5], 4.0)
    assert [n["color"] for n in nodos] == ["#22C55E", "#EAB308", "#EF4444"]
    assert [n["nodo"] for n in nodos] == [0, 1, 2]


def test_porcentaje_y_limite_invalido() -> None:
    assert porcentaje_limite(3.0, 4.0) == pytest.approx(75.0)
    with pytest.raises(ValueError):
        porcentaje_limite(1.0, 0)


def test_veredicto_toma_el_peor_estado() -> None:
    assert veredicto(clasificar_nodos([1.0, 1.0], 4.0))["estado"] == "seguro"
    assert veredicto(clasificar_nodos([1.0, 3.5], 4.0))["estado"] == "alerta"
    v = veredicto(clasificar_nodos([1.0, 3.5, 4.5], 4.0))
    assert v["estado"] == "peligro" and v["conteo"] == {"seguro": 1, "alerta": 1, "peligro": 1}


def test_csv_tiene_las_columnas_del_contrato(tmp_path) -> None:
    ruta = tmp_path / "resultados.csv"
    texto = exportar_csv([3.4176, 4.2891], 4.0, METRICAS, ruta=str(ruta))
    filas = list(csv.DictReader(io.StringIO(texto)))
    assert tuple(filas[0].keys()) == COLUMNAS
    assert filas[0]["nodo_0based"] == "0" and filas[1]["nodo_0based"] == "1"
    assert filas[0]["estado_semaforo"] == "alerta" and filas[1]["estado_semaforo"] == "peligro"
    assert filas[1]["porcentaje_limite"] == "107.23"
    assert filas[0]["metodo"] == "sor" and filas[0]["iteraciones"] == "40"
    assert ruta.read_text(encoding="utf-8") == texto


def test_csv_jacobi_sin_omega() -> None:
    texto = exportar_csv([1.0], 4.0, {**METRICAS, "metodo": "jacobi", "omega": None})
    assert next(csv.DictReader(io.StringIO(texto)))["omega"] == ""


def test_csv_errores() -> None:
    with pytest.raises(ValueError, match="potenciales"):
        exportar_csv([], 4.0, METRICAS)
    with pytest.raises(ValueError, match="tiempo_s"):
        exportar_csv([1.0], 4.0, {k: v for k, v in METRICAS.items() if k != "tiempo_s"})


def test_serie_reemplaza_valores_no_positivos() -> None:
    serie = serie_logaritmica([1e-2, 0.0, -1.0, float("nan"), 1e-9])
    assert serie["x"] == [1, 2, 3, 4, 5]
    assert all(y > 0 for y in serie["y"])
    assert serie["y"][0] == 1e-2 and serie["y"][-1] == 1e-9


def test_serie_submuestrea_conservando_extremos() -> None:
    historial = [10.0 ** (-k / 500) for k in range(5000)]
    serie = serie_logaritmica(historial, max_puntos=200)
    assert len(serie["x"]) <= 200
    assert serie["x"][0] == 1 and serie["x"][-1] == 5000
    assert serie["y"][-1] == historial[-1]


def test_series_de_los_cuatro_metodos() -> None:
    series = series_convergencia({"jacobi": [1.0, 0.1], "sor": [1.0, 0.0]})
    assert set(series) == {"jacobi", "sor"}
    assert min(series["sor"]["y"]) > 0

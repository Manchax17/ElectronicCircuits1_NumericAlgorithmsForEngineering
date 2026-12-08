"""
Pruebas de la comparación simulación–medición de la Capa 5 (Sprint 3, guía 2.7).

Todos los "medidos" son **sintéticos** y elegidos para que los errores se
puedan verificar a mano; no son lecturas del montaje.
"""

import csv
import io
import math
import unittest

from capa5_servicios import (
    COLUMNAS_VALIDACION,
    ESTADO_COMPLETA,
    ESTADO_PARCIAL,
    ESTADO_PENDIENTE,
    comparar_mediciones,
    exportar_validacion_csv,
    umbral_relativo,
)

SIMULADO = [4.0, 2.0, 0.005, 1.0]


def med(nodo: int, v: float, obs: str = "") -> dict:
    return {"nodo": nodo, "medido_V": v, "observacion": obs}


class ComparacionTest(unittest.TestCase):
    def test_errores_por_nodo(self) -> None:
        c = comparar_mediciones(SIMULADO, [med(0, 3.8), med(1, 2.1), med(2, 0.004), med(3, 1.0, "ok")])
        f0, f1, f2, f3 = c["filas"]

        self.assertAlmostEqual(f0["error_V"], 0.2)
        self.assertAlmostEqual(f0["error_abs_V"], 0.2)
        self.assertAlmostEqual(f0["error_rel_pct"], 100 * 0.2 / 3.8)
        self.assertAlmostEqual(f1["error_V"], -0.1)  # firmado: V_sim − V_med
        self.assertAlmostEqual(f1["error_abs_V"], 0.1)
        # |V_med| = 4 mV < 10 mV: el relativo se omite, el absoluto no.
        self.assertIsNone(f2["error_rel_pct"])
        self.assertTrue(f2["relativo_omitido"])
        self.assertAlmostEqual(f2["error_abs_V"], 0.001)
        self.assertEqual(f3["error_V"], 0.0)
        self.assertEqual(f3["observacion"], "ok")
        self.assertEqual(c["estado"], ESTADO_COMPLETA)

    def test_resumen(self) -> None:
        r = comparar_mediciones(SIMULADO, [med(0, 3.8), med(1, 2.1), med(2, 0.004), med(3, 1.0)])["resumen"]
        self.assertEqual((r["n_nodos"], r["n_medidos"], r["nodos_sin_medicion"]), (4, 4, []))
        self.assertAlmostEqual(r["media_abs_V"], (0.2 + 0.1 + 0.001 + 0.0) / 4)
        self.assertAlmostEqual(r["max_abs_V"], 0.2)
        self.assertEqual(r["nodo_max_abs"], 0)
        self.assertAlmostEqual(r["media_error_firmado_V"], (0.2 - 0.1 + 0.001 + 0.0) / 4)
        relativos = [100 * 0.2 / 3.8, 100 * 0.1 / 2.1, 0.0]
        self.assertAlmostEqual(r["media_rel_pct"], sum(relativos) / 3)
        self.assertAlmostEqual(r["max_rel_pct"], max(relativos))
        self.assertEqual(r["nodo_max_rel"], 0)
        self.assertEqual(r["n_relativos_omitidos"], 1)
        self.assertEqual(r["umbral_relativo_V"], 0.01)

    def test_parcial(self) -> None:
        c = comparar_mediciones(SIMULADO, [med(1, 2.0)])
        self.assertEqual(c["estado"], ESTADO_PARCIAL)
        self.assertEqual(c["resumen"]["nodos_sin_medicion"], [0, 2, 3])
        self.assertIsNone(c["filas"][0]["medido_V"])
        self.assertIsNone(c["filas"][0]["error_V"])

    def test_pendiente_no_inventa_valores(self) -> None:
        c = comparar_mediciones(SIMULADO, [])
        self.assertEqual(c["estado"], ESTADO_PENDIENTE)
        r = c["resumen"]
        for clave in ("media_abs_V", "max_abs_V", "nodo_max_abs", "media_rel_pct", "max_rel_pct"):
            self.assertIsNone(r[clave], clave)
        self.assertTrue(all(f["medido_V"] is None and f["error_V"] is None for f in c["filas"]))
        self.assertEqual([f["simulado_V"] for f in c["filas"]], SIMULADO)

    def test_incertidumbre_eleva_el_umbral(self) -> None:
        self.assertEqual(umbral_relativo(None), 0.01)
        self.assertEqual(umbral_relativo(0.005), 0.01)
        self.assertEqual(umbral_relativo(0.05), 0.05)
        c = comparar_mediciones([1.0, 0.04], [med(0, 1.0), med(1, 0.03)], incertidumbre_V=0.05)
        self.assertIsNone(c["filas"][1]["error_rel_pct"])
        self.assertEqual(c["resumen"]["umbral_relativo_V"], 0.05)

    def test_medicion_negativa_usa_valor_absoluto(self) -> None:
        c = comparar_mediciones([-2.0], [med(0, -2.5)])
        self.assertAlmostEqual(c["filas"][0]["error_V"], 0.5)
        self.assertAlmostEqual(c["filas"][0]["error_rel_pct"], 20.0)


class ValidacionEntradaTest(unittest.TestCase):
    def test_entradas_invalidas(self) -> None:
        casos = [
            ([], []),
            (SIMULADO, [med(4, 1.0)]),
            (SIMULADO, [med(-1, 1.0)]),
            (SIMULADO, [{"nodo": True, "medido_V": 1.0}]),
            (SIMULADO, [med(0, 1.0), med(0, 2.0)]),
            (SIMULADO, [med(0, math.nan)]),
        ]
        for potenciales, mediciones in casos:
            with self.subTest(mediciones=mediciones), self.assertRaises(ValueError):
                comparar_mediciones(potenciales, mediciones)
        with self.assertRaises(ValueError):
            comparar_mediciones(SIMULADO, [], minimo_relativo_V=0)


class ExportacionTest(unittest.TestCase):
    def test_csv(self) -> None:
        c = comparar_mediciones(SIMULADO, [med(0, 3.8, "punta, nueva"), med(2, 0.004)])
        filas = list(csv.reader(io.StringIO(exportar_validacion_csv(c))))
        self.assertEqual(tuple(filas[0]), COLUMNAS_VALIDACION)
        self.assertEqual(len(filas), 1 + len(SIMULADO))
        self.assertEqual(filas[1][0], "0")
        self.assertAlmostEqual(float(filas[1][3]), 0.2)
        self.assertEqual(filas[1][6], "punta, nueva")
        self.assertEqual(filas[2][2:6], ["", "", "", ""])  # nodo sin medición
        self.assertEqual(filas[3][5], "")  # relativo omitido


if __name__ == "__main__":
    unittest.main()

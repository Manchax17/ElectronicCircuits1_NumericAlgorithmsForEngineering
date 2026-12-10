"""
Pruebas del lector de mediciones de la Capa 3 (Sprint 3, guía 2.7).

Los voltajes de estas pruebas son **sintéticos**: verifican el formato, no
representan lecturas del montaje.
"""

import unittest
from pathlib import Path

from capa3_traduccion import ErrorMediciones, leer_mediciones_csv

PLANTILLA = Path(__file__).resolve().parents[2] / "datos" / "mediciones_3x3.csv"

CSV_COMA = """\
# instrumento: Multímetro de prueba
# fecha: 2026-12-07
# incertidumbre_V: 0.02
# nota libre sin clave
nodo,medido_V
0,3.40
4,4.25
2,
"""

CSV_PUNTO_Y_COMA = """\
﻿# incertidumbre_V: 0,02
nodo;medido_V;observacion
0;3,40;
1;3,58;"punta, reacomodada"
"""


class LecturaTest(unittest.TestCase):
    def test_coma_y_metadatos(self) -> None:
        m = leer_mediciones_csv(CSV_COMA, num_nodos=9)
        self.assertEqual([(x.nodo, x.medido_V) for x in m.mediciones], [(0, 3.40), (4, 4.25)])
        self.assertEqual(m.nodos_sin_medicion, [2])
        self.assertEqual(m.metadatos["instrumento"], "Multímetro de prueba")
        self.assertEqual(m.metadatos["fecha"], "2026-12-07")
        self.assertNotIn("nota libre sin clave", m.metadatos)
        self.assertEqual(m.incertidumbre_V, 0.02)
        self.assertEqual(m.mediciones[1].linea, 7)

    def test_punto_y_coma_con_coma_decimal_y_bom(self) -> None:
        m = leer_mediciones_csv(CSV_PUNTO_Y_COMA)
        self.assertEqual([(x.nodo, x.medido_V) for x in m.mediciones], [(0, 3.40), (1, 3.58)])
        self.assertEqual(m.mediciones[1].observacion, "punta, reacomodada")
        self.assertEqual(m.incertidumbre_V, 0.02)

    def test_a_dict(self) -> None:
        d = leer_mediciones_csv(CSV_COMA).a_dict()
        self.assertEqual(d["mediciones"][0], {"nodo": 0, "medido_V": 3.40, "observacion": ""})
        self.assertEqual(d["nodos_sin_medicion"], [2])
        self.assertEqual(d["incertidumbre_V"], 0.02)

    def test_plantilla_del_repositorio_esta_vacia(self) -> None:
        m = leer_mediciones_csv(PLANTILLA.read_text(encoding="utf-8"), num_nodos=9)
        self.assertEqual(m.mediciones, [])
        self.assertEqual(m.nodos_sin_medicion, list(range(9)))
        self.assertIsNone(m.incertidumbre_V)
        # Solo los metadatos que muestra la vista Validación: un comentario con
        # "Palabra: …" no debe colarse como metadato.
        self.assertEqual(
            set(m.metadatos),
            {"instrumento", "fecha", "incertidumbre_V", "responsable", "condiciones", "conclusion"},
        )


class ErroresTest(unittest.TestCase):
    def assertError(self, texto: str, linea: int | None, fragmento: str, **kw) -> None:
        with self.assertRaises(ErrorMediciones) as ctx:
            leer_mediciones_csv(texto, **kw)
        self.assertEqual(ctx.exception.linea, linea)
        self.assertIn(fragmento, str(ctx.exception))

    def test_sin_cabecera(self) -> None:
        self.assertError("# solo comentarios\n", None, "cabecera")

    def test_cabecera_incompleta_o_desconocida(self) -> None:
        self.assertError("nodo,voltaje\n0,1\n", 1, "medido_V")
        self.assertError("nodo,medido_V,extra\n0,1,2\n", 1, "extra")

    def test_nodo_invalido(self) -> None:
        self.assertError("nodo,medido_V\nA,1\n", 2, "no es un entero")
        self.assertError("nodo,medido_V\n-1,1\n", 2, "negativo")
        self.assertError("nodo,medido_V\n9,1\n", 2, "de 0 a 8", num_nodos=9)

    def test_nodo_repetido(self) -> None:
        self.assertError("nodo,medido_V\n0,1\n\n0,2\n", 4, "línea 2")

    def test_voltaje_invalido(self) -> None:
        self.assertError("nodo,medido_V\n0,abc\n", 2, "no es un número")
        self.assertError("nodo,medido_V\n0,inf\n", 2, "no es finito")
        # Con separador coma, una coma decimal parte el valor en dos columnas.
        self.assertError("nodo,medido_V\n0,3,4\n", 2, "3 valores")

    def test_sin_filas(self) -> None:
        self.assertError("nodo,medido_V\n", None, "no tiene filas")

    def test_no_es_texto(self) -> None:
        with self.assertRaises(ErrorMediciones):
            leer_mediciones_csv(None)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()

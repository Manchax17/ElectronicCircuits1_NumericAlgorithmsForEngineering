"""
Pruebas de las netlists candidatas de la Capa 3 (Sprint 3, guía 2.3).

Caso de referencia: malla 3×3 unificada (enlaces de 1 kΩ, fugas de 10 kΩ,
fuente de 5 V con 220 Ω en el índice 4). Ocupa R1..R21 y V1, así que el
primer drenaje es ``R22 5 0 470``, como en la guía.

La prueba de integración resuelve las candidatas con el SOR existente para
comprobar que las netlists generadas reproducen la tabla de la guía (p. 6).
"""

import math
import unittest

from capa3_traduccion import (
    TIPO_DRENAJE,
    TIPO_INTERCONEXION,
    ErrorNetlist,
    candidata_rama,
    candidatas_drenaje,
    construir_sistema,
    generar_malla_unificada,
    leer_netlist,
    siguiente_nombre_resistencia,
)
from capa4_metodos.sor import sor
from capa4_metodos.tipos import MatrizDispersa

MALLA_3X3 = generar_malla_unificada(3, 3, 4)
NODO_FALLA = 4


def _resolver(texto: str) -> list[float]:
    s = construir_sistema(texto)
    r = sor(MatrizDispersa(s["n"], s["diagonal"], s["vecinos"], s["b"]), 1e-10, 1.6, 100000)
    assert r.convergio
    return r.potenciales


class PreservacionOriginalTest(unittest.TestCase):
    def test_la_original_no_cambia(self) -> None:
        copia = str(MALLA_3X3)
        antes = leer_netlist(MALLA_3X3)

        candidatas_drenaje(MALLA_3X3, NODO_FALLA, [1000, 560, 470])

        self.assertEqual(MALLA_3X3, copia)
        self.assertEqual(leer_netlist(MALLA_3X3), antes)
        self.assertEqual(len(antes.resistencias), 21)

    def test_la_candidata_contiene_la_original_intacta_al_inicio(self) -> None:
        c = candidata_rama(MALLA_3X3, NODO_FALLA, 470)
        self.assertTrue(c.netlist.startswith(MALLA_3X3))

    def test_original_sin_salto_final(self) -> None:
        sin_salto = MALLA_3X3.rstrip("\n")
        c = candidata_rama(sin_salto, NODO_FALLA, 470)
        self.assertTrue(c.netlist.startswith(sin_salto + "\n"))
        leer_netlist(c.netlist)

    def test_fuente_y_resistencias_originales_se_conservan(self) -> None:
        original = leer_netlist(MALLA_3X3)
        nueva = leer_netlist(candidata_rama(MALLA_3X3, NODO_FALLA, 470).netlist)

        self.assertEqual(nueva.fuentes_tension, original.fuentes_tension)
        self.assertEqual(nueva.fuentes, original.fuentes)
        self.assertEqual(nueva.geometria, original.geometria)
        self.assertEqual(nueva.num_nodos, original.num_nodos)
        self.assertEqual(nueva.resistencias[:21], original.resistencias)
        self.assertEqual(len(nueva.resistencias), 22)


class DrenajeTest(unittest.TestCase):
    def test_ejemplo_de_la_guia_r22_5_0_470(self) -> None:
        c = candidata_rama(MALLA_3X3, NODO_FALLA, 470)

        self.assertEqual(c.id, "A-470")
        self.assertEqual(c.tipo, TIPO_DRENAJE)
        self.assertEqual(len(c.cambios), 1)
        cambio = c.cambios[0]
        self.assertEqual(cambio.accion, "agregar")
        self.assertEqual(cambio.elemento, "R22")
        self.assertEqual(cambio.linea, "R22 5 0 470")
        self.assertEqual(cambio.a, 4)
        self.assertIsNone(cambio.b)
        self.assertEqual(cambio.ohmios_nominal, 470.0)

        r22 = leer_netlist(c.netlist).resistencias[-1]
        self.assertEqual((r22.nombre, r22.a, r22.b, r22.ohmios), ("R22", 5, 0, 470.0))

    def test_solo_cambia_la_diagonal_del_nodo(self) -> None:
        original = construir_sistema(MALLA_3X3)
        nueva = construir_sistema(candidata_rama(MALLA_3X3, NODO_FALLA, 470).netlist)

        for i in range(9):
            esperado = original["diagonal"][i] + (1 / 470 if i == NODO_FALLA else 0.0)
            self.assertAlmostEqual(nueva["diagonal"][i], esperado, places=15)
        self.assertEqual(nueva["vecinos"], original["vecinos"])
        self.assertEqual(nueva["b"], original["b"])

    def test_varias_candidatas_son_independientes(self) -> None:
        cs = candidatas_drenaje(MALLA_3X3, NODO_FALLA, [1000, 560, 470])

        self.assertEqual([c.id for c in cs], ["A-1000", "A-560", "A-470"])
        self.assertEqual([c.cambios[0].linea for c in cs], ["R22 5 0 1000", "R22 5 0 560", "R22 5 0 470"])
        for c in cs:
            self.assertEqual(len(leer_netlist(c.netlist).resistencias), 22)

    def test_valor_decimal_sin_perdida(self) -> None:
        c = candidata_rama(MALLA_3X3, 0, 332.5)
        self.assertEqual(c.cambios[0].linea, "R22 1 0 332.5")
        self.assertEqual(c.id, "A-332.5")

    def test_a_dict_sigue_el_contrato(self) -> None:
        d = candidata_rama(MALLA_3X3, NODO_FALLA, 470).a_dict()
        self.assertEqual(set(d), {"id", "tipo", "netlist", "cambios"})
        self.assertEqual(
            d["cambios"][0],
            {"accion": "agregar", "elemento": "R22", "linea": "R22 5 0 470",
             "a": 4, "b": None, "ohmios_nominal": 470.0},
        )


class InterconexionTest(unittest.TestCase):
    def test_rama_entre_dos_nodos(self) -> None:
        c = candidata_rama(MALLA_3X3, 3, 470, b=4)

        self.assertEqual(c.tipo, TIPO_INTERCONEXION)
        self.assertEqual(c.id, "B-470")
        self.assertEqual(c.cambios[0].linea, "R22 4 5 470")
        self.assertEqual(c.cambios[0].b, 4)

        original = construir_sistema(MALLA_3X3)
        nueva = construir_sistema(c.netlist)
        g = 1 / 470
        self.assertAlmostEqual(nueva["diagonal"][3], original["diagonal"][3] + g, places=15)
        self.assertAlmostEqual(nueva["diagonal"][4], original["diagonal"][4] + g, places=15)
        acople = dict((j, v) for j, v in nueva["vecinos"][3])
        self.assertAlmostEqual(acople[4], -1 / 1000 - g, places=15)


class NombresTest(unittest.TestCase):
    def test_siguiente_nombre_libre(self) -> None:
        self.assertEqual(siguiente_nombre_resistencia(leer_netlist(MALLA_3X3)), "R22")

    def test_respeta_huecos_y_mayusculas(self) -> None:
        texto = "r1 1 0 10\nR10 1 2 5\nRfuga 2 0 10\nI1 0 1 1\n"
        self.assertEqual(siguiente_nombre_resistencia(leer_netlist(texto)), "R11")
        c = candidata_rama(texto, 0, 100)
        self.assertEqual(c.cambios[0].elemento, "R11")
        leer_netlist(c.netlist)


class ValidacionTest(unittest.TestCase):
    def test_nodo_fuera_de_rango(self) -> None:
        for nodo in (-1, 9):
            with self.assertRaises(ValueError):
                candidata_rama(MALLA_3X3, nodo, 470)
        with self.assertRaises(ValueError):
            candidata_rama(MALLA_3X3, 0, 470, b=9)

    def test_nodo_no_entero(self) -> None:
        for nodo in (4.0, True, "4"):
            with self.assertRaises(ValueError):
                candidata_rama(MALLA_3X3, nodo, 470)

    def test_nodos_iguales(self) -> None:
        with self.assertRaises(ValueError):
            candidata_rama(MALLA_3X3, 4, 470, b=4)

    def test_resistencia_invalida(self) -> None:
        for valor in (0, -470, math.inf, math.nan, True, "470"):
            with self.assertRaises(ValueError):
                candidata_rama(MALLA_3X3, NODO_FALLA, valor)

    def test_lista_de_valores_vacia_o_repetida(self) -> None:
        with self.assertRaises(ValueError):
            candidatas_drenaje(MALLA_3X3, NODO_FALLA, [])
        with self.assertRaises(ValueError):
            candidatas_drenaje(MALLA_3X3, NODO_FALLA, [470, 470.0])

    def test_original_invalida(self) -> None:
        with self.assertRaises(ErrorNetlist):
            candidata_rama("R1 1 2 10\n", 0, 470)


class ReferenciaGuiaTest(unittest.TestCase):
    """Resuelve las candidatas con el SOR existente (guía Sprint 3, p. 6)."""

    def test_maximos_de_la_tabla(self) -> None:
        self.assertAlmostEqual(max(_resolver(MALLA_3X3)), 4.289, places=3)
        esperados = {"A-1000": 3.608, "A-560": 3.208, "A-470": 3.060}
        for c in candidatas_drenaje(MALLA_3X3, NODO_FALLA, [1000, 560, 470]):
            self.assertAlmostEqual(max(_resolver(c.netlist)), esperados[c.id], places=3, msg=c.id)


if __name__ == "__main__":
    unittest.main()

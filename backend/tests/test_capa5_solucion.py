"""
Pruebas de la Capa 5 para la vista Solución (Sprint 3, guía 2.1, 2.4 y 2.5).

Las pruebas de aceptación usan el caso documentado en la guía (p. 6): malla
3×3 unificada, fuente de 5 V + 220 Ω en el índice 4, SOR con ω = 1,6,
tolerancia 1e-8 y límite de 4 V. Las candidatas se escriben a mano
(``R22 5 0 <ohm>``) para no depender del generador de la Capa 3.
"""

import math
import unittest

from capa3_traduccion import construir_sistema, describir_netlist, generar_malla_unificada
from capa4_metodos.sor import sor
from capa4_metodos.tipos import MatrizDispersa
from capa5_servicios import (
    RESULTADO_ENCONTRADA,
    RESULTADO_SIN_SOLUCION,
    advertencias,
    corriente_fuente,
    corriente_rama,
    evaluar_candidata,
    max_diferencia_vecinos,
    nodos_criticos,
    resumen_simulacion,
    seleccionar,
    sugerir_valores_drenaje,
)

LIMITE_V = 4.0
MALLA_3X3 = generar_malla_unificada(3, 3, 4)
SIN_LIMITES = {"corriente_max_A": None, "potencia_max_W": None, "delta_v_max_V": None}


def _matriz(sistema: dict, b: list[float] | None = None) -> MatrizDispersa:
    return MatrizDispersa(sistema["n"], sistema["diagonal"], sistema["vecinos"], b or sistema["b"])


def _simular(texto: str) -> dict:
    estructura = describir_netlist(texto)
    r = sor(_matriz(construir_sistema(texto)), 1e-8, 1.6, 10000)
    metricas = {
        "convergio": r.convergio,
        "iteraciones": r.iteraciones,
        "residual_max": r.residual_max,
        "tiempo_s": r.tiempo_s,
        "omega_efectivo": 1.6,
    }
    return resumen_simulacion(r.potenciales, estructura, LIMITE_V, metricas)


def _drenaje(ohmios: float) -> dict:
    valor = f"{ohmios:g}"
    linea = f"R22 5 0 {valor}"
    return {
        "id": f"A-{valor}",
        "tipo": "drenaje",
        "netlist": MALLA_3X3 + linea + "\n",
        "cambios": [{"accion": "agregar", "elemento": "R22", "linea": linea,
                     "a": 4, "b": None, "ohmios_nominal": float(ohmios)}],
    }


ORIGINAL = _simular(MALLA_3X3)


def _evaluar(ohmios: float, limites: dict | None = None) -> dict:
    candidata = _drenaje(ohmios)
    return evaluar_candidata(candidata, _simular(candidata["netlist"]), ORIGINAL, limites)


# --------------------------------------------------------------------------- #
# Aceptación 2.5: tabla de la guía
# --------------------------------------------------------------------------- #


class AceptacionGuiaTest(unittest.TestCase):
    def test_original(self) -> None:
        self.assertAlmostEqual(ORIGINAL["max_potencial_V"], 4.289, places=3)
        self.assertEqual(ORIGINAL["veredicto"]["conteo"], {"seguro": 0, "alerta": 8, "peligro": 1})
        self.assertAlmostEqual(ORIGINAL["corriente_fuente_A"] * 1000, 3.23, places=2)
        self.assertAlmostEqual(ORIGINAL["max_diferencia_vecinos_V"], 0.701, places=3)

    def test_tabla_de_variantes(self) -> None:
        esperados = {
            1000: (3.608, {"seguro": 8, "alerta": 1, "peligro": 0}, False),
            560: (3.208, {"seguro": 8, "alerta": 1, "peligro": 0}, False),
            470: (3.060, {"seguro": 9, "alerta": 0, "peligro": 0}, True),
        }
        for ohmios, (maximo, conteo, aceptada) in esperados.items():
            with self.subTest(ohmios=ohmios):
                ev = _evaluar(ohmios)
                self.assertAlmostEqual(ev["simulacion"]["max_potencial_V"], maximo, places=3)
                self.assertEqual(ev["simulacion"]["veredicto"]["conteo"], conteo)
                self.assertEqual(ev["aceptada"], aceptada)

    def test_metricas_470(self) -> None:
        ev = _evaluar(470)
        # La guía dice "aproximadamente 28,7 %"; el valor exacto es 28,65 %.
        self.assertAlmostEqual(ev["comparacion"]["reduccion_max_porcentual"], 28.7, delta=0.06)
        self.assertAlmostEqual(ev["simulacion"]["corriente_fuente_A"] * 1000, 8.82, places=2)
        self.assertAlmostEqual(ev["rama"]["potencia_W"] * 1000, 19.93, delta=0.02)
        self.assertAlmostEqual(ev["simulacion"]["max_diferencia_vecinos_V"], 0.500, places=3)
        self.assertIsNone(ev["motivo_rechazo"])

    def test_seleccion_entre_las_tres(self) -> None:
        sel = seleccionar([_evaluar(r) for r in (1000, 560, 470)])
        self.assertEqual(sel["recomendada"], "A-470")
        self.assertEqual(sel["resultado"], RESULTADO_ENCONTRADA)
        self.assertIn("R22 5 0 470", sel["razon_seleccion"])

    def test_560_se_rechaza_por_un_nodo_en_alerta(self) -> None:
        ev = _evaluar(560)
        self.assertEqual(ev["motivo_rechazo"], "quedan 1 nodo(s) en alerta y 0 en peligro")

    def test_sugerencia_con_thevenin_de_la_malla(self) -> None:
        sistema = construir_sistema(MALLA_3X3)
        prueba = [0.0] * 9
        prueba[4] = 1.0
        rth = sor(_matriz(sistema, prueba), 1e-12, 1.6, 100000).potenciales[4]
        vth = ORIGINAL["potenciales"][4]
        self.assertAlmostEqual(rth, 188.72, places=2)

        valores = sugerir_valores_drenaje(vth, rth, LIMITE_V)
        self.assertEqual(valores, [560.0, 470.0, 390.0])

        evaluadas = [_evaluar(v) for v in valores]
        self.assertEqual([e["aceptada"] for e in evaluadas], [False, True, True])
        self.assertEqual(seleccionar(evaluadas)["recomendada"], "A-470")


# --------------------------------------------------------------------------- #
# Diagnóstico 2.1
# --------------------------------------------------------------------------- #


class NodosCriticosTest(unittest.TestCase):
    def test_malla_original(self) -> None:
        criticos = nodos_criticos(ORIGINAL, describir_netlist(MALLA_3X3))

        self.assertEqual(len(criticos), 9)
        centro = criticos[0]
        self.assertEqual((centro["nodo"], centro["nodo_netlist"], centro["fila"], centro["columna"]), (4, 5, 1, 1))
        self.assertEqual(centro["estado"], "peligro")
        self.assertEqual(centro["fuentes"], ["V1"])
        self.assertEqual(len(centro["fugas"]), 1)
        self.assertEqual(sorted(v["nodo"] for v in centro["vecinos"]), [1, 3, 5, 7])
        for v in centro["vecinos"]:
            self.assertAlmostEqual(v["delta_V"], 0.701, places=3)
        potenciales = [abs(c["potencial_V"]) for c in criticos]
        self.assertEqual(potenciales, sorted(potenciales, reverse=True))

    def test_sin_criticos_tras_470(self) -> None:
        ev = _evaluar(470)
        texto = _drenaje(470)["netlist"]
        self.assertEqual(nodos_criticos(ev["simulacion"], describir_netlist(texto)), [])

    def test_sin_malla_declarada(self) -> None:
        estructura = _estructura_2_nodos()
        sim = resumen_simulacion([3.5, 1.0], estructura, LIMITE_V, {"convergio": True, "residual_max": 0.0})
        (critico,) = nodos_criticos(sim, estructura)
        self.assertEqual(critico["nodo"], 0)
        self.assertIsNone(critico["fila"])
        self.assertIsNone(critico["columna"])
        self.assertAlmostEqual(critico["vecinos"][0]["delta_V"], 2.5)


# --------------------------------------------------------------------------- #
# Unidades
# --------------------------------------------------------------------------- #


def _estructura_2_nodos(fuentes: list[dict] | None = None) -> dict:
    return {
        "n": 2, "filas": None, "columnas": None,
        "enlaces": [{"nombre": "R1", "a": 0, "b": 1, "ohmios": 1000.0}],
        "fugas": [{"nombre": "R2", "nodo": 0, "ohmios": 1000.0}, {"nombre": "R3", "nodo": 1, "ohmios": 1000.0}],
        "fuentes": fuentes if fuentes is not None else [
            {"nombre": "V1", "tipo": "V", "nodo": 0, "nodo_negativo": None, "voltios": 5.0, "ohmios_serie": 220.0}
        ],
    }


class MetricasTest(unittest.TestCase):
    def test_corriente_fuente(self) -> None:
        self.assertAlmostEqual(corriente_fuente([2.8, 1.0], _estructura_2_nodos()), 0.01)

    def test_corriente_fuente_ambigua_o_ausente(self) -> None:
        v = {"nombre": "V", "tipo": "V", "nodo": 0, "nodo_negativo": None, "voltios": 5.0, "ohmios_serie": 220.0}
        i = {"nombre": "I1", "tipo": "I", "nodo": 0, "nodo_negativo": None, "voltios": None, "ohmios_serie": None}
        self.assertIsNone(corriente_fuente([1.0, 1.0], _estructura_2_nodos([])))
        self.assertIsNone(corriente_fuente([1.0, 1.0], _estructura_2_nodos([v, dict(v, nombre="V2")])))
        self.assertIsNone(corriente_fuente([1.0, 1.0], _estructura_2_nodos([i])))

    def test_max_diferencia_sin_enlaces(self) -> None:
        estructura = dict(_estructura_2_nodos(), enlaces=[])
        self.assertEqual(max_diferencia_vecinos([1.0, 2.0], estructura), 0.0)

    def test_resumen_exige_metricas_y_tamano(self) -> None:
        with self.assertRaises(ValueError):
            resumen_simulacion([1.0, 1.0], _estructura_2_nodos(), LIMITE_V, {"convergio": True})
        with self.assertRaises(ValueError):
            resumen_simulacion([1.0], _estructura_2_nodos(), LIMITE_V, {"convergio": True, "residual_max": 0.0})

    def test_corriente_rama_entre_nodos(self) -> None:
        cambio = {"elemento": "R9", "a": 0, "b": 1, "ohmios_nominal": 100.0}
        r = corriente_rama(cambio, [3.0, 1.0])
        self.assertAlmostEqual(r["corriente_A"], 0.02)
        self.assertAlmostEqual(r["potencia_W"], 0.04)


class SugerenciaTest(unittest.TestCase):
    def test_valor_exacto_e12(self) -> None:
        # R_d = 470 · 3.2 / (6.4 − 3.2) = 470 exactamente.
        self.assertEqual(sugerir_valores_drenaje(6.4, 470.0, 4.0), [560.0, 470.0, 390.0])

    def test_decadas_pequenas_y_cambio_de_decada(self) -> None:
        self.assertEqual(sugerir_valores_drenaje(6.4, 4.7, 4.0), [5.6, 4.7, 3.9])
        self.assertEqual(sugerir_valores_drenaje(6.4, 1000.0, 4.0), [1200.0, 1000.0, 820.0])

    def test_terminal_ya_seguro(self) -> None:
        self.assertEqual(sugerir_valores_drenaje(3.0, 188.8, 4.0), [])

    def test_signo_de_vth(self) -> None:
        self.assertEqual(sugerir_valores_drenaje(-6.4, 470.0, 4.0), [560.0, 470.0, 390.0])

    def test_entradas_invalidas(self) -> None:
        for vth, rth, limite in ((5, 0, 4), (5, -1, 4), (5, math.inf, 4), (5, 100, 0), (math.nan, 100, 4)):
            with self.assertRaises(ValueError):
                sugerir_valores_drenaje(vth, rth, limite)


class EvaluacionTest(unittest.TestCase):
    def test_limites_nulos_no_bloquean(self) -> None:
        ev = _evaluar(470, SIN_LIMITES)
        por_nombre = {c["criterio"]: c for c in ev["criterios"]}
        for nombre in ("corriente_rama", "potencia_rama", "delta_v_vecinos"):
            self.assertIsNone(por_nombre[nombre]["cumple"])
            self.assertIsNone(por_nombre[nombre]["limite"])
        self.assertTrue(ev["aceptada"])

    def test_limite_de_potencia_rechaza(self) -> None:
        ev = _evaluar(470, {"potencia_max_W": 0.01})
        self.assertFalse(ev["aceptada"])
        self.assertIn("potencia de la rama", ev["motivo_rechazo"])

    def test_limite_de_delta_v_cumple(self) -> None:
        ev = _evaluar(470, {"delta_v_max_V": 0.6})
        self.assertTrue(ev["aceptada"])

    def test_no_convergente_nunca_se_acepta(self) -> None:
        candidata = _drenaje(470)
        sim = dict(_simular(candidata["netlist"]), convergio=False)
        ev = evaluar_candidata(candidata, sim, ORIGINAL)
        self.assertFalse(ev["aceptada"])
        self.assertEqual(ev["motivo_rechazo"], "no convergió")

    def test_residual_alto_rechaza(self) -> None:
        candidata = _drenaje(470)
        sim = dict(_simular(candidata["netlist"]), residual_max=1e-3)
        ev = evaluar_candidata(candidata, sim, ORIGINAL)
        self.assertFalse(ev["aceptada"])
        self.assertIn("residual", ev["motivo_rechazo"])

    def test_conserva_campos_de_la_candidata(self) -> None:
        ev = _evaluar(470)
        for clave in ("id", "tipo", "netlist", "cambios", "simulacion", "rama", "comparacion",
                      "criterios", "aceptada", "motivo_rechazo"):
            self.assertIn(clave, ev)


def _evaluada(id_: str, ohmios: list[float], aceptada: bool, maximo: float = 3.0,
              convergio: bool = True, motivo: str | None = None) -> dict:
    return {
        "id": id_,
        "cambios": [{"linea": f"R{i} 1 0 {r:g}", "ohmios_nominal": r} for i, r in enumerate(ohmios, 22)],
        "simulacion": {"max_potencial_V": maximo, "convergio": convergio},
        "comparacion": {"reduccion_max_porcentual": 10.0},
        "aceptada": aceptada,
        "motivo_rechazo": motivo,
    }


class SeleccionTest(unittest.TestCase):
    def test_menos_cambios_primero(self) -> None:
        sel = seleccionar([_evaluada("B-doble", [5000, 5000], True), _evaluada("A-100", [100], True)])
        self.assertEqual(sel["recomendada"], "A-100")

    def test_empate_prefiere_mayor_resistencia(self) -> None:
        sel = seleccionar([_evaluada("A-390", [390], True, 2.9), _evaluada("A-470", [470], True, 3.06)])
        self.assertEqual(sel["recomendada"], "A-470")
        self.assertIn("A-390", sel["razon_seleccion"])

    def test_sin_solucion_cita_la_mas_cercana(self) -> None:
        sel = seleccionar([
            _evaluada("A-1000", [1000], False, 3.608, motivo="quedan 1 nodo(s) en alerta y 0 en peligro"),
            _evaluada("A-560", [560], False, 3.208, motivo="quedan 1 nodo(s) en alerta y 0 en peligro"),
        ])
        self.assertIsNone(sel["recomendada"])
        self.assertEqual(sel["resultado"], RESULTADO_SIN_SOLUCION)
        self.assertIn("A-560", sel["razon_seleccion"])
        self.assertIn("El umbral no se modificó", sel["razon_seleccion"])

    def test_ninguna_convergio(self) -> None:
        sel = seleccionar([_evaluada("A-470", [470], False, convergio=False, motivo="no convergió")])
        self.assertEqual(sel["resultado"], RESULTADO_SIN_SOLUCION)
        self.assertIn("Ninguna candidata convergió", sel["razon_seleccion"])

    def test_lista_vacia(self) -> None:
        sel = seleccionar([])
        self.assertIsNone(sel["recomendada"])
        self.assertIn("No se evaluaron candidatas", sel["razon_seleccion"])


class AdvertenciasTest(unittest.TestCase):
    def test_lista_limites_no_definidos(self) -> None:
        textos = advertencias({"corriente_max_A": 0.05, "potencia_max_W": None})
        self.assertEqual(len(textos), 3)
        self.assertIn("potencia de la rama", textos[-1])
        self.assertNotIn("corriente de la rama", textos[-1])

    def test_todos_definidos(self) -> None:
        self.assertEqual(len(advertencias({"corriente_max_A": 1, "potencia_max_W": 1, "delta_v_max_V": 1})), 2)


if __name__ == "__main__":
    unittest.main()

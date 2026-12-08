"""
Genera ``frontend/src/datos/solucion_ejemplo.json``: una respuesta de ejemplo de
``POST /solucion`` (``docs/contrato_api.md`` §7.3) calculada con el código real.

Mientras la Capa 2 no exponga el endpoint, este script hace a mano la
orquestación que hará el controlador, sobre la malla 3×3 de referencia
(5 V + 220 Ω en el índice 4, SOR ω = 1,6, tolerancia 1e-8, límite 4 V). La
vista Solución lo usa solo en desarrollo y con un aviso visible.

Requiere ``capa3_traduccion.candidatas`` (#23) y ``capa5_servicios.solucion`` (#24).

Uso (desde la raíz del repositorio)::

    backend/.venv/bin/python datos/generar_solucion_ejemplo.py [backend] [salida.json]
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BACKEND = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "backend"
SALIDA = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "frontend" / "src" / "datos" / "solucion_ejemplo.json"
sys.path.insert(0, str(BACKEND))

from capa3_traduccion import candidatas_drenaje, construir_sistema, describir_netlist, generar_malla_unificada  # noqa: E402
from capa4_metodos.sor import sor  # noqa: E402
from capa4_metodos.tipos import MatrizDispersa  # noqa: E402
from capa5_servicios import (  # noqa: E402
    advertencias,
    evaluar_candidata,
    nodos_criticos,
    resumen_simulacion,
    seleccionar,
    sugerir_valores_drenaje,
)

LIMITE, TOL, OMEGA, MAXIT = 4.0, 1e-8, 1.6, 10000
LIMITES = {"corriente_max_A": None, "potencia_max_W": None, "delta_v_max_V": None}


def matriz(s, b=None):
    return MatrizDispersa(s["n"], s["diagonal"], s["vecinos"], b if b is not None else s["b"])


def simular(texto):
    est = describir_netlist(texto)
    r = sor(matriz(construir_sistema(texto)), TOL, OMEGA, MAXIT)
    metricas = {
        "convergio": r.convergio, "iteraciones": r.iteraciones, "trabajo_equivalente": r.iteraciones,
        "residual_max": r.residual_max, "tiempo_s": r.tiempo_s,
        "omega_sugerido": None, "omega_efectivo": OMEGA,
    }
    return est, resumen_simulacion(r.potenciales, est, LIMITE, metricas)


def main() -> None:
    original_txt = generar_malla_unificada(3, 3, 4)
    est, original = simular(original_txt)
    a = max(range(est["n"]), key=lambda i: abs(original["potenciales"][i]))

    # Thévenin desde (a, GND): V_th = V_a en circuito abierto; R_th con 1 A inyectado y fuentes apagadas.
    s = construir_sistema(original_txt)
    prueba = [0.0] * s["n"]
    prueba[a] = 1.0
    r_prueba = sor(matriz(s, prueba), 1e-12, OMEGA, 100000)
    vth = original["potenciales"][a]
    rth = r_prueba.potenciales[a]

    evaluadas = []
    for c in candidatas_drenaje(original_txt, a, sugerir_valores_drenaje(vth, rth, LIMITE)):
        _, sim = simular(c.netlist)
        d = c.a_dict()
        rd = c.cambios[0].ohmios_nominal
        vnuevo = vth * rd / (rth + rd)
        d["estimacion"] = {
            "rd": rd, "vnuevo": vnuevo, "corriente_rd": vnuevo / rd, "potencia_rd": vnuevo**2 / rd,
            "reduccion_porcentual": 100 * (abs(vth) - abs(vnuevo)) / abs(vth),
        }
        evaluadas.append(evaluar_candidata(d, sim, original, LIMITES))

    respuesta = {
        "parametros": {"metodo": "sor", "tolerancia": TOL, "max_iteraciones": MAXIT, "limite_v": LIMITE,
                       "limites": LIMITES},
        "original": {"netlist": original_txt, "simulacion": original},
        "nodos_criticos": nodos_criticos(original, est),
        "terminales": {"a": a, "b": None, "a_netlist": a + 1, "b_netlist": 0,
                       "orientacion": "V_a − V_b; b = null es GND"},
        "equivalente": {
            "valido": True, "vth_V": vth, "rth_ohm": rth, "i_norton_A": vth / rth, "r_norton_ohm": rth,
            "convergio": r_prueba.convergio, "residual_max": r_prueba.residual_max, "motivo": None,
        },
        "candidatas": evaluadas,
        **seleccionar(evaluadas),
        "advertencias": advertencias(LIMITES),
    }

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(respuesta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{SALIDA}: a = {a}, V_th = {vth:.4f} V, R_th = {rth:.3f} Ω → {respuesta['recomendada']}")


if __name__ == "__main__":
    main()

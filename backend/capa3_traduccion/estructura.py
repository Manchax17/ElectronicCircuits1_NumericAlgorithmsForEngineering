"""
Capa 3 — Traducción: estructura de la netlist para la interfaz.

La netlist se escribe con nodos 1..N (0 = tierra). Todo lo que sale hacia la
API usa la **numeración 0-based** del Sprint 2: el nodo ``k`` de la netlist es
el nodo ``k - 1`` de la interfaz, de 0 a N-1. La tierra no tiene índice: se
indica con ``None`` (``null`` en JSON).

:func:`describir_netlist` separa los componentes en enlaces (entre dos nodos),
fugas a tierra y fuentes, que es lo que muestra el visor de netlist, y
:func:`ecuaciones_nodales` escribe la ecuación KCL de cada nodo para el hover
del mapa de calor.

Rol responsable: especialista de datos.
"""

from __future__ import annotations

import hashlib

from .constructor_sistema import construir_sistema
from .netlist_reader import NODO_TIERRA, Netlist, leer_netlist


def a_indice(nodo: int) -> int | None:
    """Nodo de la netlist (1..N, 0 = tierra) → índice 0-based (``None`` = tierra)."""
    return None if nodo == NODO_TIERRA else nodo - 1


def nodo_de_falla(netlist: Netlist) -> int | None:
    """Índice 0-based del nodo donde entra la falla, o ``None`` si no hay fuentes.

    Es el borne + de la primera fuente de tensión o, si no hay, el nodo al que
    inyecta la primera fuente de corriente.
    """
    for v in netlist.fuentes_tension:
        if v.positivo != NODO_TIERRA:
            return a_indice(v.positivo)
    for fuente in netlist.fuentes:
        destino = fuente.hacia if fuente.hacia != NODO_TIERRA else fuente.desde
        return a_indice(destino)
    return None


def describir_netlist(netlist: str | Netlist) -> dict:
    """Estructura completa de la netlist, en 0-based y serializable a JSON.

    Devuelve::

        {
          "n": 9, "filas": 3, "columnas": 3, "separacion_m": None,
          "nodo_falla": 4,
          "enlaces": [{"nombre": "R1", "a": 0, "b": 1, "ohmios": 1000.0, "linea": 3}, ...],
          "fugas":   [{"nombre": "R13", "nodo": 0, "ohmios": 10000.0, "linea": 15}, ...],
          "fuentes": [{"nombre": "V1", "tipo": "V", "nodo": 4, "hacia_tierra": True,
                        "voltios": 5.0, "ohmios_serie": 220.0, "amperios": 0.0227..., "linea": 24}],
          "ecuaciones": [...]   # ver ecuaciones_nodales
        }

    ``filas`` y ``columnas`` son ``None`` si la netlist no declara ``.malla``.

    Raises:
        ErrorNetlist: si el texto no es una netlist válida.
    """
    if isinstance(netlist, str):
        netlist = leer_netlist(netlist)

    enlaces, fugas = [], []
    for r in netlist.resistencias:
        if NODO_TIERRA in (r.a, r.b):
            nodo = r.b if r.a == NODO_TIERRA else r.a
            fugas.append({"nombre": r.nombre, "nodo": a_indice(nodo), "ohmios": r.ohmios, "linea": r.linea})
        else:
            enlaces.append(
                {"nombre": r.nombre, "a": a_indice(r.a), "b": a_indice(r.b), "ohmios": r.ohmios, "linea": r.linea}
            )

    fuentes = []
    for v in netlist.fuentes_tension:
        fuentes.append(
            {
                "nombre": v.nombre,
                "tipo": "V",
                "nodo": a_indice(v.positivo),
                "nodo_negativo": a_indice(v.negativo),
                "voltios": v.voltios,
                "ohmios_serie": v.ohmios_serie,
                "amperios": v.amperios_norton,
                "linea": v.linea,
            }
        )
    for i in netlist.fuentes:
        fuentes.append(
            {
                "nombre": i.nombre,
                "tipo": "I",
                "nodo": a_indice(i.hacia),
                "nodo_negativo": a_indice(i.desde),
                "voltios": None,
                "ohmios_serie": None,
                "amperios": i.amperios,
                "linea": i.linea,
            }
        )

    geometria = netlist.geometria
    return {
        "n": netlist.num_nodos,
        "filas": geometria.filas if geometria else None,
        "columnas": geometria.columnas if geometria else None,
        "separacion_m": geometria.separacion_m if geometria else None,
        "nodo_falla": nodo_de_falla(netlist),
        "enlaces": enlaces,
        "fugas": fugas,
        "fuentes": fuentes,
        "ecuaciones": ecuaciones_nodales(construir_sistema(netlist)),
    }


def ecuaciones_nodales(sistema: dict) -> list[dict]:
    """Ecuación KCL de cada nodo, ``Σ_j G_ij·V_j = b_i``, en mS, V y mA.

    Para cada índice ``i`` (0-based) devuelve::

        {"nodo": 4, "diagonal_mS": 4.5545, "terminos": [{"nodo": 1, "g_mS": -1.0}, ...],
         "b_mA": 22.7273, "texto": "4.5545·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA"}
    """
    ecuaciones = []
    for i in range(sistema["n"]):
        diagonal = sistema["diagonal"][i] * 1000.0
        terminos = [{"nodo": int(j), "g_mS": valor * 1000.0} for j, valor in sistema["vecinos"][i]]
        b = sistema["b"][i] * 1000.0
        texto = f"{_num(diagonal)}·V{i}"
        for t in terminos:
            signo = "−" if t["g_mS"] < 0 else "+"
            texto += f" {signo} {_num(abs(t['g_mS']))}·V{t['nodo']}"
        texto += f" = {_num(b)} mA"
        ecuaciones.append(
            {"nodo": i, "diagonal_mS": diagonal, "terminos": terminos, "b_mA": b, "texto": texto}
        )
    return ecuaciones


def huella_netlist(texto: str) -> str:
    """Huella SHA-256 de una netlist, insensible a comentarios, espacios y mayúsculas.

    Dos netlists con los mismos componentes en el mismo orden tienen la misma
    huella; la usa el Modo Demo para reconocer la malla precalculada.
    """
    lineas = []
    for linea in texto.splitlines():
        limpia = " ".join(linea.split("#", 1)[0].split()).upper()
        if limpia:
            lineas.append(limpia)
    return hashlib.sha256("\n".join(lineas).encode("utf-8")).hexdigest()


def _num(valor: float) -> str:
    """Número compacto para mostrar (hasta 4 decimales, sin ceros sobrantes)."""
    texto = f"{valor:.4f}".rstrip("0").rstrip(".")
    return "0" if texto in ("-0", "") else texto

"""
Capa 5 — Servicios: diagnóstico, evaluación y selección de alternativas (Sprint 3).

Implementa los bloques de Capa 5 del borrador ``POST /solucion``
(``docs/contrato_api.md`` §7):

- :func:`resumen_simulacion`: bloque ``simulacion`` común a la malla original
  y a cada candidata (semáforo, máximo, ΔV entre vecinos, corriente de la
  fuente y métricas del método).
- :func:`nodos_criticos`: nodos en alerta o peligro con sus conexiones.
- :func:`sugerir_valores_drenaje`: valores E12 a partir de Thévenin.
- :func:`evaluar_candidata`: criterios de aceptación de una candidata.
- :func:`seleccionar`: recomendación entre las candidatas evaluadas.
- :func:`advertencias`: límites de la demostración.

Trabaja con diccionarios y listas nativas: no importa la Capa 3 (de donde
sale ``estructura``) ni la Capa 4 (de donde salen potenciales y métricas).
La Capa 2 orquesta.

La aceptación se decide con la simulación de la **malla completa** de cada
candidata, nunca con la estimación local de Thévenin. El umbral del semáforo
no se relaja cuando ninguna candidata cumple.

Rol responsable: especialista de datos y servicios.
"""

from __future__ import annotations

import math

from .semaforo import UMBRAL_ALERTA, clasificar_nodos, veredicto

UMBRAL_RESIDUAL = 1e-6
"""Factor del residual relativo: el umbral efectivo es ``1e-6 · max|b|``.

La Capa 2 calcula ese umbral con la matriz del sistema y lo pasa como
``umbral_residual`` a :func:`evaluar_candidata`, que así no necesita conocer la
matriz. El valor por defecto del parámetro queda para llamadores que no
disponen de ``b``: equivale a un término independiente de magnitud 1.
"""

SERIE_E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
"""Mantisas E12 multiplicadas por 10 para operar con enteros."""

RESULTADO_ENCONTRADA = "solucion_encontrada"
RESULTADO_SIN_SOLUCION = "sin_solucion"

LIMITES = ("corriente_max_A", "potencia_max_W", "delta_v_max_V")

ADVERTENCIAS_FIJAS = (
    "El semáforo por potencial nodal es un criterio didáctico; no certifica tensión de paso ni de contacto.",
    "Las alternativas son simulaciones académicas, no instrucciones para intervenir instalaciones reales.",
)

_DESCRIPCION_LIMITE = {
    "corriente_max_A": "corriente de la rama",
    "potencia_max_W": "potencia de la rama",
    "delta_v_max_V": "diferencia de potencial entre vecinos",
}


# --------------------------------------------------------------------------- #
# Métricas de una simulación
# --------------------------------------------------------------------------- #


def _potencial(potenciales: list[float], nodo: int | None) -> float:
    """Potencial de un nodo 0-based; ``None`` es tierra (0 V)."""
    return 0.0 if nodo is None else potenciales[nodo]


def diferencias_vecinos(potenciales: list[float], estructura: dict) -> list[dict]:
    """``|V_a − V_b|`` en cada enlace entre dos nodos de la malla."""
    return [
        {
            "elemento": e["nombre"],
            "a": e["a"],
            "b": e["b"],
            "delta_V": abs(potenciales[e["a"]] - potenciales[e["b"]]),
        }
        for e in estructura["enlaces"]
    ]


def max_diferencia_vecinos(potenciales: list[float], estructura: dict) -> float:
    """Mayor diferencia de potencial entre nodos unidos por un enlace (0 si no hay)."""
    return max((d["delta_V"] for d in diferencias_vecinos(potenciales, estructura)), default=0.0)


def corriente_fuente(potenciales: list[float], estructura: dict) -> float | None:
    """Corriente que entrega la única fuente de tensión: ``(E − (V+ − V−)) / Rs``.

    Devuelve ``None`` si no hay exactamente una fuente de tensión, porque
    entonces no existe una "corriente de la fuente" única.
    """
    fuentes_v = [f for f in estructura["fuentes"] if f["tipo"] == "V"]
    if len(fuentes_v) != 1:
        return None
    f = fuentes_v[0]
    tension = _potencial(potenciales, f["nodo"]) - _potencial(potenciales, f["nodo_negativo"])
    return (f["voltios"] - tension) / f["ohmios_serie"]


def resumen_simulacion(
    potenciales: list[float],
    estructura: dict,
    limite_v: float,
    metricas: dict,
) -> dict:
    """Bloque ``simulacion`` del contrato (§7.4), igual para original y candidatas.

    ``metricas`` son las de la Capa 4 (``convergio``, ``iteraciones``,
    ``residual_max``, ``tiempo_s``, ``omega_efectivo``…); se copian tal cual.

    Raises:
        ValueError: si faltan ``convergio`` o ``residual_max`` en ``metricas``
            o la cantidad de potenciales no coincide con ``estructura["n"]``.
    """
    for clave in ("convergio", "residual_max"):
        if clave not in metricas:
            raise ValueError(f"Faltan las métricas del método: '{clave}'.")
    if len(potenciales) != estructura["n"]:
        raise ValueError("La cantidad de potenciales no coincide con los nodos de la netlist.")

    nodos = clasificar_nodos(potenciales, limite_v)
    return {
        **metricas,
        "potenciales": list(potenciales),
        "nodos": nodos,
        "veredicto": veredicto(nodos),
        "max_potencial_V": max((abs(v) for v in potenciales), default=0.0),
        "max_diferencia_vecinos_V": max_diferencia_vecinos(potenciales, estructura),
        "corriente_fuente_A": corriente_fuente(potenciales, estructura),
    }


# --------------------------------------------------------------------------- #
# Diagnóstico
# --------------------------------------------------------------------------- #


def nodos_criticos(simulacion: dict, estructura: dict) -> list[dict]:
    """Nodos en ``alerta`` o ``peligro``, de mayor a menor ``|V|``.

    Cada vecino lleva ``delta_V = V_nodo − V_vecino`` con signo: positivo si
    el nodo crítico está por encima del vecino. ``fila`` y ``columna`` son
    ``None`` si la netlist no declara ``.malla``.
    """
    potenciales = simulacion["potenciales"]
    columnas = estructura.get("columnas")

    criticos = []
    for info in simulacion["nodos"]:
        if info["estado"] not in ("alerta", "peligro"):
            continue
        i = info["nodo"]
        vecinos = []
        for e in estructura["enlaces"]:
            if i in (e["a"], e["b"]):
                j = e["b"] if e["a"] == i else e["a"]
                vecinos.append(
                    {"nodo": j, "elemento": e["nombre"], "ohmios": e["ohmios"],
                     "delta_V": potenciales[i] - potenciales[j]}
                )
        criticos.append(
            {
                "nodo": i,
                "nodo_netlist": i + 1,
                "fila": i // columnas if columnas else None,
                "columna": i % columnas if columnas else None,
                "potencial_V": info["potencial_V"],
                "porcentaje_limite": info["porcentaje_limite"],
                "estado": info["estado"],
                "color": info["color"],
                "vecinos": vecinos,
                "fugas": [
                    {"elemento": f["nombre"], "ohmios": f["ohmios"]}
                    for f in estructura["fugas"] if f["nodo"] == i
                ],
                "fuentes": [
                    f["nombre"] for f in estructura["fuentes"]
                    if i in (f["nodo"], f["nodo_negativo"])
                ],
            }
        )
    criticos.sort(key=lambda c: (-abs(c["potencial_V"]), c["nodo"]))
    return criticos


# --------------------------------------------------------------------------- #
# Propuesta de valores
# --------------------------------------------------------------------------- #


def _valor_e12(mantisa: int, exponente: int) -> float:
    """``mantisa/10 · 10^exponente`` sin errores de redondeo binario."""
    e = exponente - 1
    return float(mantisa * 10**e) if e >= 0 else mantisa / 10**-e


def sugerir_valores_drenaje(vth_V: float, rth_ohm: float, limite_v: float) -> list[float]:
    """Valores de drenaje E12 para bajar el terminal por debajo del umbral de alerta.

    Con ``V_obj = 0.8 · limite_v`` se despeja
    ``R_d = R_th · V_obj / (|V_th| − V_obj)`` y se devuelven, de mayor a
    menor, el E12 inmediatamente superior, el mayor E12 ``≤ R_d`` y el
    siguiente inferior. Es una propuesta: cada valor se verifica luego con la
    malla completa. Devuelve ``[]`` si el terminal ya está por debajo del
    umbral.

    Raises:
        ValueError: si ``rth_ohm`` o ``limite_v`` no son finitos y positivos,
            o ``vth_V`` no es finito.
    """
    if not (math.isfinite(rth_ohm) and rth_ohm > 0):
        raise ValueError("R_th debe ser un número finito mayor que cero.")
    if not (math.isfinite(limite_v) and limite_v > 0):
        raise ValueError("El límite de tensión debe ser un número positivo.")
    if not math.isfinite(vth_V):
        raise ValueError("V_th debe ser un número finito.")

    v_obj = UMBRAL_ALERTA / 100.0 * limite_v
    exceso = abs(vth_V) - v_obj
    if exceso <= 0:
        return []
    rd = rth_ohm * v_obj / exceso

    decada = math.floor(math.log10(rd))
    serie = sorted(_valor_e12(m, d) for d in (decada - 1, decada, decada + 1) for m in SERIE_E12)
    tolerancia = rd * 1e-12
    indice = max(i for i, v in enumerate(serie) if v <= rd + tolerancia)
    return [serie[indice + 1], serie[indice], serie[indice - 1]]


# --------------------------------------------------------------------------- #
# Evaluación y selección
# --------------------------------------------------------------------------- #


def corriente_rama(cambio: dict, potenciales: list[float]) -> dict:
    """Corriente ``(V_a − V_b) / R`` y potencia ``I²·R`` de una rama nueva."""
    r = cambio["ohmios_nominal"]
    corriente = (_potencial(potenciales, cambio["a"]) - _potencial(potenciales, cambio["b"])) / r
    return {"elemento": cambio["elemento"], "corriente_A": corriente, "potencia_W": corriente**2 * r}


def _criterio(nombre: str, valor, limite, cumple) -> dict:
    return {"criterio": nombre, "cumple": cumple, "valor": valor, "limite": limite}


def evaluar_candidata(
    candidata: dict,
    simulacion: dict,
    original: dict,
    limites: dict | None = None,
    umbral_residual: float = UMBRAL_RESIDUAL,
) -> dict:
    """Aplica los criterios de aceptación (§7.5) a una candidata ya simulada.

    ``candidata`` trae ``id``, ``tipo``, ``cambios`` y ``netlist`` (Capa 3);
    ``simulacion`` y ``original`` son bloques de :func:`resumen_simulacion`.
    ``umbral_residual`` es el **absoluto** que corresponde al problema: la Capa
    2 lo calcula como ``UMBRAL_RESIDUAL · max|b|``, de modo que el criterio sea
    relativo a la escala del sistema y comparable con el del comparador.
    Un límite ``None`` produce ``cumple: None`` y no bloquea la aceptación.
    ``rama`` informa los máximos entre las ramas nuevas.
    """
    limites = {clave: (limites or {}).get(clave) for clave in LIMITES}
    potenciales = simulacion["potenciales"]

    ramas = [corriente_rama(c, potenciales) for c in candidata["cambios"]]
    corriente = max((abs(r["corriente_A"]) for r in ramas), default=0.0)
    potencia = max((r["potencia_W"] for r in ramas), default=0.0)

    max_original = original["max_potencial_V"]
    max_nuevo = simulacion["max_potencial_V"]
    reduccion = None if max_original == 0 else 100.0 * (max_original - max_nuevo) / max_original

    conteo = simulacion["veredicto"]["conteo"]
    no_seguros = conteo["alerta"] + conteo["peligro"]
    residual = simulacion["residual_max"]
    delta_v = simulacion["max_diferencia_vecinos_V"]

    def con_limite(valor: float, limite: float | None) -> bool | None:
        return None if limite is None else valor <= limite

    criterios = [
        _criterio("convergencia", bool(simulacion["convergio"]), None, bool(simulacion["convergio"])),
        _criterio("residual", residual, umbral_residual,
                  math.isfinite(residual) and residual <= umbral_residual),
        _criterio("sin_alerta_ni_peligro", no_seguros, 0, no_seguros == 0),
        _criterio("corriente_rama", corriente, limites["corriente_max_A"],
                  con_limite(corriente, limites["corriente_max_A"])),
        _criterio("potencia_rama", potencia, limites["potencia_max_W"],
                  con_limite(potencia, limites["potencia_max_W"])),
        _criterio("delta_v_vecinos", delta_v, limites["delta_v_max_V"],
                  con_limite(delta_v, limites["delta_v_max_V"])),
    ]
    aceptada = all(c["cumple"] is not False for c in criterios)

    return {
        **candidata,
        "simulacion": simulacion,
        "rama": {"corriente_A": corriente, "potencia_W": potencia, "por_elemento": ramas},
        "comparacion": {
            "reduccion_max_porcentual": reduccion,
            "delta_max_potencial_V": max_nuevo - max_original,
        },
        "criterios": criterios,
        "aceptada": aceptada,
        "motivo_rechazo": None if aceptada else _motivo_rechazo(criterios, conteo),
    }


def _motivo_rechazo(criterios: list[dict], conteo: dict) -> str:
    fallidos = {c["criterio"]: c for c in criterios if c["cumple"] is False}
    if "convergencia" in fallidos:
        return "no convergió"
    motivos = []
    if "residual" in fallidos:
        c = fallidos["residual"]
        motivos.append(f"residual {c['valor']:.3g} mayor que {c['limite']:.3g}")
    if "sin_alerta_ni_peligro" in fallidos:
        motivos.append(f"quedan {conteo['alerta']} nodo(s) en alerta y {conteo['peligro']} en peligro")
    for nombre, clave in (("corriente_rama", "corriente_max_A"), ("potencia_rama", "potencia_max_W"),
                          ("delta_v_vecinos", "delta_v_max_V")):
        if nombre in fallidos:
            c = fallidos[nombre]
            motivos.append(f"{_DESCRIPCION_LIMITE[clave]} {c['valor']:.4g} supera {c['limite']:.4g}")
    return "; ".join(motivos)


def _ohmios_totales(candidata: dict) -> float:
    return sum(c["ohmios_nominal"] for c in candidata["cambios"])


def seleccionar(evaluadas: list[dict]) -> dict:
    """Recomienda una candidata entre las evaluadas (§7.5).

    Entre las aceptadas: menos cambios; en empate, mayor resistencia nominal
    (menos corriente y potencia en la rama nueva); luego menor potencial
    máximo. Si ninguna cumple, ``recomendada`` es ``None`` y la razón cita la
    candidata convergente más cercana. El umbral no se modifica.
    """
    aceptadas = [c for c in evaluadas if c["aceptada"]]
    if aceptadas:
        orden = sorted(
            aceptadas,
            key=lambda c: (len(c["cambios"]), -_ohmios_totales(c), c["simulacion"]["max_potencial_V"], c["id"]),
        )
        elegida = orden[0]
        lineas = ", ".join(c["linea"] for c in elegida["cambios"])
        sim = elegida["simulacion"]
        razon = (
            f"{elegida['id']} ({lineas}) cumple todos los criterios evaluados: "
            f"máximo {sim['max_potencial_V']:.3f} V y 0 nodos en alerta o peligro."
        )
        reduccion = elegida["comparacion"]["reduccion_max_porcentual"]
        if reduccion is not None:
            razon += f" Reduce el potencial máximo un {reduccion:.1f} %."
        if len(aceptadas) > 1:
            otras = ", ".join(c["id"] for c in orden[1:])
            razon += (
                f" Se prefiere sobre {otras} por tener menos cambios o, con los mismos cambios, "
                "mayor resistencia nominal (menos corriente y potencia en la rama nueva)."
            )
        return {"recomendada": elegida["id"], "resultado": RESULTADO_ENCONTRADA, "razon_seleccion": razon}

    if not evaluadas:
        razon = "No se evaluaron candidatas."
    else:
        convergentes = [c for c in evaluadas if c["simulacion"]["convergio"]]
        if not convergentes:
            razon = "Ninguna candidata convergió; no se puede recomendar una modificación."
        else:
            cercana = min(convergentes, key=lambda c: (c["simulacion"]["max_potencial_V"], c["id"]))
            razon = (
                f"Ninguna candidata cumple los criterios. La más cercana, {cercana['id']}, "
                f"no cumple porque {cercana['motivo_rechazo']}."
            )
        razon += " El umbral no se modificó."
    return {"recomendada": None, "resultado": RESULTADO_SIN_SOLUCION, "razon_seleccion": razon}


def advertencias(limites: dict | None = None) -> list[str]:
    """Advertencias fijas más los límites físicos que no se evaluaron."""
    limites = limites or {}
    faltantes = [_DESCRIPCION_LIMITE[c] for c in LIMITES if limites.get(c) is None]
    resultado = list(ADVERTENCIAS_FIJAS)
    if faltantes:
        resultado.append(
            "No se evaluaron los límites de " + ", ".join(faltantes) + " porque no se definieron."
        )
    return resultado

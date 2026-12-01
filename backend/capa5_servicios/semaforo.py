"""
Capa 5 — Servicios: semáforo de seguridad.

Estándar [FIJO] del Sprint 2, igual en el mapa de calor y en los veredictos:

| Estado  | Condición (potencial / límite) | Color     |
| ------- | ------------------------------ | --------- |
| seguro  | < 80 %                         | #22C55E   |
| alerta  | 80 % a 100 %                   | #EAB308   |
| peligro | > 100 %                        | #EF4444   |

Rol responsable: especialista de datos y servicios.
"""

from __future__ import annotations

import math

UMBRAL_ALERTA = 80.0
UMBRAL_PELIGRO = 100.0

COLORES = {
    "seguro": "#22C55E",
    "alerta": "#EAB308",
    "peligro": "#EF4444",
}

ETIQUETAS = {
    "seguro": "Seguro",
    "alerta": "Alerta",
    "peligro": "Peligro",
}


def porcentaje_limite(potencial: float, limite_v: float) -> float:
    """Potencial como porcentaje del límite de tensión (``|V| / límite · 100``)."""
    if not (limite_v > 0 and math.isfinite(limite_v)):
        raise ValueError("El límite de tensión debe ser un número positivo.")
    return abs(potencial) / limite_v * 100.0


def estado_semaforo(porcentaje: float) -> str:
    """``seguro`` (< 80 %), ``alerta`` (80 %–100 %) o ``peligro`` (> 100 %)."""
    if porcentaje < UMBRAL_ALERTA:
        return "seguro"
    if porcentaje <= UMBRAL_PELIGRO:
        return "alerta"
    return "peligro"


def clasificar_nodos(potenciales: list[float], limite_v: float) -> list[dict]:
    """Clasifica cada nodo (índice 0-based) según el semáforo."""
    nodos = []
    for i, v in enumerate(potenciales):
        porcentaje = porcentaje_limite(v, limite_v)
        estado = estado_semaforo(porcentaje)
        nodos.append(
            {
                "nodo": i,
                "potencial_V": v,
                "porcentaje_limite": porcentaje,
                "estado": estado,
                "color": COLORES[estado],
            }
        )
    return nodos


def veredicto(nodos: list[dict]) -> dict:
    """Veredicto global: el peor estado de la malla y cuántos nodos hay en cada uno."""
    conteo = {estado: 0 for estado in COLORES}
    for nodo in nodos:
        conteo[nodo["estado"]] += 1
    if conteo["peligro"]:
        estado = "peligro"
        mensaje = f"{conteo['peligro']} nodo(s) superan el límite de tensión: la malla es insegura."
    elif conteo["alerta"]:
        estado = "alerta"
        mensaje = f"{conteo['alerta']} nodo(s) están entre el 80 % y el 100 % del límite."
    else:
        estado = "seguro"
        mensaje = "Todos los nodos están por debajo del 80 % del límite."
    return {"estado": estado, "color": COLORES[estado], "etiqueta": ETIQUETAS[estado], "mensaje": mensaje, "conteo": conteo}

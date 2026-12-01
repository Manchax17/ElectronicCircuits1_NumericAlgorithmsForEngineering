"""
Capa 3 — Traducción: generador de mallas sintéticas.

Escribe la netlist de una malla rectangular ``filas × columnas`` para los
casos de estudio (10×10, 20×20, 50×50) sin tener que escribirla a mano. La
salida es texto en el mismo formato que lee :func:`leer_netlist`, de modo que
una malla generada y una escrita a mano siguen exactamente el mismo camino.

Numeración: el nodo ``k`` ocupa la fila ``(k-1) // columnas`` y la columna
``(k-1) % columnas``. Orden de las resistencias: enlaces horizontales,
enlaces verticales y luego fugas a tierra (igual que el ejemplo 3×3 del
contrato).

Parámetros físicos unificados del Sprint 2 (montaje en protoboard): enlaces
de 1 kΩ, fugas de 10 kΩ y una fuente de falla de 5 V con 220 Ω en serie.
:func:`generar_malla_unificada` los aplica y recibe el nodo de falla en
numeración 0-based, como el resto de la API.

Rol responsable: especialista de datos.
"""

from __future__ import annotations

R_ENLACE_OHM = 1000.0
R_FUGA_OHM = 10000.0
FUENTE_V = 5.0
R_SERIE_OHM = 220.0
TAMANO_MAXIMO = 50


def generar_malla(
    filas: int,
    columnas: int,
    r_enlace: float,
    r_fuga: float,
    nodo_falla: int,
    corriente: float | None = None,
    separacion_m: float | None = None,
    *,
    fuente_v: float | None = None,
    r_serie: float | None = None,
) -> str:
    """Genera la netlist de una malla rectangular con fuga uniforme a tierra.

    La falla se modela con una fuente de corriente (``corriente``) o con una
    fuente de tensión con resistencia en serie (``fuente_v`` y ``r_serie``),
    nunca con ambas.

    Args:
        filas, columnas: dimensiones de la malla (nodos por lado).
        r_enlace: resistencia entre nodos vecinos (Ω). Menor = conductores más densos.
        r_fuga: resistencia de cada nodo hacia la tierra profunda (Ω).
        nodo_falla: nodo (desde 1, numeración de la netlist) donde entra la falla.
        corriente: corriente de falla inyectada (A).
        separacion_m: distancia entre nodos vecinos; se escribe en ``.malla``.
        fuente_v, r_serie: fuente de falla en tensión (V) y su resistencia en serie (Ω).

    Raises:
        ValueError: si algún parámetro está fuera de rango.
    """
    if filas <= 0 or columnas <= 0:
        raise ValueError("Las dimensiones de la malla deben ser positivas.")
    if r_enlace <= 0 or r_fuga <= 0:
        raise ValueError("Las resistencias deben ser positivas.")
    total = filas * columnas
    if not 1 <= nodo_falla <= total:
        raise ValueError(f"El nodo de falla debe estar entre 1 y {total}.")
    if separacion_m is not None and separacion_m <= 0:
        raise ValueError("La separación debe ser positiva.")
    usa_tension = fuente_v is not None or r_serie is not None
    if usa_tension == (corriente is not None):
        raise ValueError("Indique la corriente de falla o la fuente de tensión con su resistencia en serie, no ambas.")
    if usa_tension and (fuente_v is None or r_serie is None or r_serie <= 0):
        raise ValueError("La fuente de tensión necesita su valor y una resistencia en serie positiva.")

    def nodo(f: int, c: int) -> int:
        return f * columnas + c + 1

    if usa_tension:
        falla = f"fuente de {_fmt(fuente_v)} V con {_fmt(r_serie)} ohm en serie"
    else:
        falla = f"falla de {_fmt(corriente)} A"
    sep = f" {_fmt(separacion_m)}" if separacion_m is not None else ""
    lineas = [
        f"# Malla {filas}x{columnas}, enlaces de {_fmt(r_enlace)} ohm, fuga de {_fmt(r_fuga)} ohm "
        f"por nodo, {falla} en el nodo {nodo_falla}",
        f".malla {filas} {columnas}{sep}",
    ]

    k = 0
    for f in range(filas):
        for c in range(columnas - 1):
            k += 1
            lineas.append(f"R{k} {nodo(f, c)} {nodo(f, c + 1)} {_fmt(r_enlace)}")
    for f in range(filas - 1):
        for c in range(columnas):
            k += 1
            lineas.append(f"R{k} {nodo(f, c)} {nodo(f + 1, c)} {_fmt(r_enlace)}")
    for n in range(1, total + 1):
        k += 1
        lineas.append(f"R{k} {n} 0 {_fmt(r_fuga)}")

    if usa_tension:
        lineas.append(f"V1 {nodo_falla} 0 {_fmt(fuente_v)} {_fmt(r_serie)}")
    else:
        lineas.append(f"I1 0 {nodo_falla} {_fmt(corriente)}")
    return "\n".join(lineas) + "\n"


def generar_malla_unificada(filas: int, columnas: int, nodo_falla: int) -> str:
    """Malla con los parámetros físicos unificados del Sprint 2.

    ``nodo_falla`` es 0-based (de 0 a ``filas*columnas - 1``); la netlist que
    se escribe usa la numeración 1..N, y la Capa 3 la traduce de vuelta.

    Raises:
        ValueError: si la malla supera 50×50 o el nodo está fuera de rango.
    """
    if not (1 <= filas <= TAMANO_MAXIMO and 1 <= columnas <= TAMANO_MAXIMO):
        raise ValueError(f"La malla debe tener entre 1 y {TAMANO_MAXIMO} nodos por lado.")
    total = filas * columnas
    if not 0 <= nodo_falla < total:
        raise ValueError(f"El nodo de falla debe estar entre 0 y {total - 1}.")
    return generar_malla(
        filas,
        columnas,
        R_ENLACE_OHM,
        R_FUGA_OHM,
        nodo_falla + 1,
        fuente_v=FUENTE_V,
        r_serie=R_SERIE_OHM,
    )


def _fmt(valor: float) -> str:
    """Formato compacto y sin pérdida (``repr`` de float, sin ``.0`` sobrante)."""
    texto = repr(float(valor))
    return texto[:-2] if texto.endswith(".0") else texto

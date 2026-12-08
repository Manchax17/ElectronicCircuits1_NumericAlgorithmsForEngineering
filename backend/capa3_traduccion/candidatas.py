"""
Capa 3 — Traducción: netlists candidatas para la vista Solución (Sprint 3).

Construye una copia de la netlist original por cada alternativa correctiva y
registra el cambio exacto. La original nunca se modifica: cada candidata es
el texto original, intacto, más las líneas nuevas al final. Toda candidata
pasa por :func:`leer_netlist` antes de devolverse.

Alternativas soportadas (ver ``docs/contrato_api.md`` §7):

- ``drenaje`` (A): una resistencia entre un nodo y tierra (GND).
- ``interconexion`` (B): una resistencia entre dos nodos de la malla.

La fuente de falla, el nodo de falla y el umbral no se tocan. Los índices de
nodo que reciben estas funciones son 0-based, como el resto de la API; la
netlist escrita usa 1..N.

Este módulo no decide qué valores probar ni cuál candidata es mejor: eso es
de la Capa 5. Tampoco resuelve el sistema: eso es de la Capa 4.

Rol responsable: especialista de datos.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .netlist_reader import NODO_TIERRA, Netlist, leer_netlist

TIPO_DRENAJE = "drenaje"
TIPO_INTERCONEXION = "interconexion"
PREFIJO_TIPO = {TIPO_DRENAJE: "A", TIPO_INTERCONEXION: "B"}

_SUFIJO_NUMERICO = re.compile(r"^R(\d+)$", re.IGNORECASE)


@dataclass(frozen=True)
class Cambio:
    """Un cambio exacto sobre la netlist original.

    ``a`` y ``b`` son índices 0-based; ``b = None`` significa tierra.
    ``ohmios_nominal`` es el valor escrito en la netlist, no una lectura.
    """

    accion: str
    elemento: str
    linea: str
    a: int
    b: int | None
    ohmios_nominal: float

    def a_dict(self) -> dict:
        return {
            "accion": self.accion,
            "elemento": self.elemento,
            "linea": self.linea,
            "a": self.a,
            "b": self.b,
            "ohmios_nominal": self.ohmios_nominal,
        }


@dataclass(frozen=True)
class Candidata:
    """Netlist candidata con los cambios que la distinguen de la original."""

    id: str
    tipo: str
    netlist: str
    cambios: tuple[Cambio, ...] = field(default_factory=tuple)

    def a_dict(self) -> dict:
        return {
            "id": self.id,
            "tipo": self.tipo,
            "netlist": self.netlist,
            "cambios": [c.a_dict() for c in self.cambios],
        }


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #


def siguiente_nombre_resistencia(netlist: Netlist) -> str:
    """Primer nombre ``R<k>`` libre, con ``k`` mayor que todos los sufijos usados.

    Los nombres se comparan sin distinguir mayúsculas, igual que el parser.
    """
    usados = {r.nombre.upper() for r in netlist.resistencias}
    usados |= {f.nombre.upper() for f in netlist.fuentes}
    usados |= {v.nombre.upper() for v in netlist.fuentes_tension}

    mayor = 0
    for nombre in usados:
        coincidencia = _SUFIJO_NUMERICO.match(nombre)
        if coincidencia:
            mayor = max(mayor, int(coincidencia.group(1)))

    k = mayor + 1
    while f"R{k}" in usados:  # defensivo: no debería ocurrir
        k += 1
    return f"R{k}"


def candidata_rama(
    texto_original: str,
    a: int,
    ohmios: float,
    b: int | None = None,
    id_candidata: str | None = None,
) -> Candidata:
    """Candidata con una resistencia nueva entre ``a`` y ``b`` (o GND).

    Si ``b`` es ``None`` es un drenaje (A); si no, una interconexión (B).

    Raises:
        ErrorNetlist: si la netlist original o la candidata no son válidas.
        ValueError: si los nodos o el valor de la resistencia son inválidos.
    """
    original = leer_netlist(texto_original)
    _validar_ohmios(ohmios)
    _validar_nodo(a, original.num_nodos, "a")
    if b is not None:
        _validar_nodo(b, original.num_nodos, "b")
        if a == b:
            raise ValueError("Los nodos a y b de la rama no pueden ser iguales.")

    tipo = TIPO_DRENAJE if b is None else TIPO_INTERCONEXION
    nombre = siguiente_nombre_resistencia(original)
    nodo_b_netlist = NODO_TIERRA if b is None else b + 1
    linea = f"{nombre} {a + 1} {nodo_b_netlist} {_fmt(ohmios)}"

    destino = "GND" if b is None else f"el nodo {b + 1}"
    comentario = f"# Candidata {tipo}: {nombre} de {_fmt(ohmios)} ohm entre el nodo {a + 1} y {destino}"
    base = texto_original if texto_original.endswith("\n") else texto_original + "\n"
    texto = f"{base}{comentario}\n{linea}\n"

    leer_netlist(texto)  # la candidata debe pasar por el parser existente

    cambio = Cambio(
        accion="agregar",
        elemento=nombre,
        linea=linea,
        a=a,
        b=b,
        ohmios_nominal=float(ohmios),
    )
    if id_candidata is None:
        id_candidata = f"{PREFIJO_TIPO[tipo]}-{_fmt(ohmios)}"
    return Candidata(id=id_candidata, tipo=tipo, netlist=texto, cambios=(cambio,))


def candidatas_drenaje(
    texto_original: str,
    nodo: int,
    valores_ohm: list[float],
    b: int | None = None,
) -> list[Candidata]:
    """Una candidata por valor de resistencia, todas a partir de la misma original.

    Cada candidata es independiente: todas añaden el mismo nombre de elemento
    (por ejemplo ``R22``) porque cada una es una copia distinta de la original.

    Raises:
        ValueError: si ``valores_ohm`` está vacía o repite valores.
    """
    if not valores_ohm:
        raise ValueError("Indique al menos un valor de resistencia.")
    if len(set(float(v) for v in valores_ohm)) != len(valores_ohm):
        raise ValueError("Los valores de resistencia no se pueden repetir.")
    return [candidata_rama(texto_original, nodo, valor, b) for valor in valores_ohm]


# --------------------------------------------------------------------------- #
# Auxiliares
# --------------------------------------------------------------------------- #


def _validar_ohmios(ohmios: float) -> None:
    if isinstance(ohmios, bool) or not isinstance(ohmios, (int, float)):
        raise ValueError("La resistencia de la rama debe ser un número.")
    if not math.isfinite(ohmios) or ohmios <= 0:
        raise ValueError("La resistencia de la rama debe ser un número finito mayor que cero.")


def _validar_nodo(nodo: int, num_nodos: int, campo: str) -> None:
    if isinstance(nodo, bool) or not isinstance(nodo, int):
        raise ValueError(f"El nodo {campo} debe ser un entero.")
    if not 0 <= nodo < num_nodos:
        raise ValueError(f"El nodo {campo} debe estar entre 0 y {num_nodos - 1}.")


def _fmt(valor: float) -> str:
    """Formato compacto y sin pérdida, igual que el generador de mallas."""
    texto = repr(float(valor))
    return texto[:-2] if texto.endswith(".0") else texto

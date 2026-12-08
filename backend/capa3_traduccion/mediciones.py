"""
Capa 3 — Traducción: lectura del CSV de mediciones físicas (Sprint 3, guía 2.7).

Formato (ver ``docs/formato_mediciones.md``)::

    # instrumento: Multímetro digital, escala 20 V DC
    # fecha: 2026-12-07
    # incertidumbre_V: 0.01
    nodo,medido_V
    0,3.41
    1,
    ...

- Las líneas ``# clave: valor`` antes de la cabecera son metadatos; las demás
  líneas que empiezan con ``#`` son comentarios.
- La cabecera es obligatoria: ``nodo`` y ``medido_V``; se admite una columna
  opcional ``observacion``.
- ``nodo`` es **0-based**, como el resto de la API (en la 3×3, de 0 a 8).
- ``medido_V`` vacío significa "sin medición": así el mismo archivo sirve de
  plantilla mientras no se mida.
- Separador ``,`` con punto decimal, o ``;`` con coma decimal (exportación de
  hojas de cálculo en español).

Este módulo solo lee y valida; no compara con la simulación (Capa 5) ni
inventa valores. Solo usa la biblioteca estándar y no importa otras capas.

Rol responsable: especialista de datos.
"""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass, field

COLUMNAS_OBLIGATORIAS = ("nodo", "medido_V")
COLUMNAS_OPCIONALES = ("observacion",)


class ErrorMediciones(ValueError):
    """Error de formato en el CSV de mediciones; ``linea`` desde 1 o ``None``."""

    def __init__(self, mensaje: str, linea: int | None = None) -> None:
        self.mensaje = mensaje
        self.linea = linea
        prefijo = f"Línea {linea}: " if linea is not None else ""
        super().__init__(prefijo + mensaje)


@dataclass(frozen=True)
class Medicion:
    """Potencial medido en un nodo (0-based), respecto a GND."""

    nodo: int
    medido_V: float
    linea: int
    observacion: str = ""


@dataclass
class Mediciones:
    """Contenido validado del CSV: mediciones, nodos sin medir y metadatos."""

    mediciones: list[Medicion] = field(default_factory=list)
    nodos_sin_medicion: list[int] = field(default_factory=list)
    metadatos: dict[str, str] = field(default_factory=dict)

    @property
    def incertidumbre_V(self) -> float | None:
        """Incertidumbre declarada en los metadatos, si es un número positivo."""
        texto = self.metadatos.get("incertidumbre_V", "").replace(",", ".")
        try:
            valor = float(texto)
        except ValueError:
            return None
        return valor if math.isfinite(valor) and valor > 0 else None

    def a_dict(self) -> dict:
        return {
            "mediciones": [
                {"nodo": m.nodo, "medido_V": m.medido_V, "observacion": m.observacion} for m in self.mediciones
            ],
            "nodos_sin_medicion": list(self.nodos_sin_medicion),
            "metadatos": dict(self.metadatos),
            "incertidumbre_V": self.incertidumbre_V,
        }


def leer_mediciones_csv(texto: str, num_nodos: int | None = None) -> Mediciones:
    """Lee y valida el CSV de mediciones.

    Si se da ``num_nodos``, exige nodos entre 0 y ``num_nodos − 1``.

    Raises:
        ErrorMediciones: con el número de línea cuando aplica.
    """
    if not isinstance(texto, str):
        raise ErrorMediciones("El archivo de mediciones debe ser texto.")
    lineas = texto.lstrip("﻿").splitlines()

    metadatos: dict[str, str] = {}
    cabecera_idx = None
    for i, cruda in enumerate(lineas):
        linea = cruda.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            contenido = linea[1:].strip()
            if ":" in contenido:
                clave, valor = contenido.split(":", 1)
                if clave.strip() and " " not in clave.strip():
                    metadatos[clave.strip()] = valor.strip()
            continue
        cabecera_idx = i
        break
    if cabecera_idx is None:
        raise ErrorMediciones("El archivo no tiene la cabecera 'nodo,medido_V'.")

    separador = ";" if ";" in lineas[cabecera_idx] else ","
    columnas = [c.strip() for c in lineas[cabecera_idx].split(separador)]
    faltan = [c for c in COLUMNAS_OBLIGATORIAS if c not in columnas]
    if faltan:
        raise ErrorMediciones(
            f"La cabecera debe incluir {', '.join(COLUMNAS_OBLIGATORIAS)}; falta {', '.join(faltan)}.",
            cabecera_idx + 1,
        )
    desconocidas = [c for c in columnas if c not in COLUMNAS_OBLIGATORIAS + COLUMNAS_OPCIONALES]
    if desconocidas:
        raise ErrorMediciones(f"Columna desconocida: {', '.join(desconocidas)}.", cabecera_idx + 1)
    pos = {c: columnas.index(c) for c in columnas}

    mediciones: list[Medicion] = []
    sin_medicion: list[int] = []
    vistos: dict[int, int] = {}
    lector = csv.reader(io.StringIO("\n".join(lineas[cabecera_idx + 1 :])), delimiter=separador)
    for desplazamiento, campos in enumerate(lector, start=cabecera_idx + 2):
        if not campos or all(not c.strip() for c in campos) or campos[0].strip().startswith("#"):
            continue
        if len(campos) > len(columnas):
            raise ErrorMediciones(
                f"Hay {len(campos)} valores y la cabecera declara {len(columnas)} columnas.", desplazamiento
            )
        campos += [""] * (len(columnas) - len(campos))

        nodo = _leer_nodo(campos[pos["nodo"]], desplazamiento, num_nodos)
        if nodo in vistos:
            raise ErrorMediciones(f"El nodo {nodo} ya aparece en la línea {vistos[nodo]}.", desplazamiento)
        vistos[nodo] = desplazamiento

        texto_valor = campos[pos["medido_V"]].strip()
        observacion = campos[pos["observacion"]].strip() if "observacion" in pos else ""
        if not texto_valor:
            sin_medicion.append(nodo)
            continue
        mediciones.append(
            Medicion(nodo, _leer_voltaje(texto_valor, separador, desplazamiento), desplazamiento, observacion)
        )

    if not vistos:
        raise ErrorMediciones("El archivo no tiene filas de nodos.")
    return Mediciones(sorted(mediciones, key=lambda m: m.nodo), sorted(sin_medicion), metadatos)


def _leer_nodo(texto: str, linea: int, num_nodos: int | None) -> int:
    texto = texto.strip()
    try:
        nodo = int(texto)
    except ValueError:
        raise ErrorMediciones(f"El nodo '{texto}' no es un entero.", linea) from None
    if nodo < 0:
        raise ErrorMediciones(f"El nodo {nodo} es negativo; los nodos son 0-based.", linea)
    if num_nodos is not None and nodo >= num_nodos:
        raise ErrorMediciones(f"El nodo {nodo} no existe: la red tiene nodos de 0 a {num_nodos - 1}.", linea)
    return nodo


def _leer_voltaje(texto: str, separador: str, linea: int) -> float:
    normalizado = texto.replace(",", ".") if separador == ";" else texto
    try:
        valor = float(normalizado)
    except ValueError:
        raise ErrorMediciones(f"El voltaje '{texto}' no es un número.", linea) from None
    if not math.isfinite(valor):
        raise ErrorMediciones(f"El voltaje '{texto}' no es finito.", linea)
    return valor

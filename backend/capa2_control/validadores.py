"""
Capa 2 — Control: validaciones de entrada.

Toda entrada inválida produce :class:`ErrorValidacion`, que la API convierte
en una respuesta HTTP 422 con mensajes en español, uno por campo.

Rol responsable: líder / Capa 2.
"""

from __future__ import annotations

import math

METODOS = ("jacobi", "gauss_seidel", "sor", "ssor")
MAX_ITERACIONES_TOPE = 100_000
TAMANO_MAXIMO = 50


class ErrorValidacion(ValueError):
    """Uno o varios parámetros inválidos: ``errores = [{"campo", "mensaje"}, ...]``."""

    def __init__(self, errores: list[dict]) -> None:
        self.errores = errores
        super().__init__("; ".join(e["mensaje"] for e in errores))


def _numero_finito(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def errores_parametros(
    *,
    metodo: str | None = None,
    tolerancia: float | None = None,
    omega: float | None = None,
    max_iteraciones: int | None = None,
    limite_v: float | None = None,
) -> list[dict]:
    """Lista de errores de los parámetros del solver (vacía si todo es válido).

    Solo se revisan los parámetros que no son ``None``. En particular
    ``omega = None`` es el modo automático de ``/simular`` y ``/comparar``: no
    hay factor que validar porque lo elige la Capa 4.
    """
    errores: list[dict] = []
    if metodo is not None and metodo not in METODOS:
        errores.append(
            {
                "campo": "metodo",
                "mensaje": f"Método '{metodo}' desconocido; use jacobi, gauss_seidel, sor o ssor.",
            }
        )
    if max_iteraciones is not None:
        if not isinstance(max_iteraciones, int) or isinstance(max_iteraciones, bool) or max_iteraciones < 1:
            errores.append(
                {"campo": "max_iteraciones", "mensaje": "El número máximo de iteraciones debe ser un entero mayor o igual a 1."}
            )
        elif max_iteraciones > MAX_ITERACIONES_TOPE:
            errores.append(
                {
                    "campo": "max_iteraciones",
                    "mensaje": f"El número máximo de iteraciones no puede superar {MAX_ITERACIONES_TOPE}.",
                }
            )
    if tolerancia is not None and not (_numero_finito(tolerancia) and tolerancia > 0):
        errores.append({"campo": "tolerancia", "mensaje": "La tolerancia debe ser un número mayor que 0."})
    if omega is not None and not (_numero_finito(omega) and 0 < omega < 2):
        errores.append(
            {"campo": "omega", "mensaje": "El factor de relajación ω debe estar en el intervalo abierto (0, 2)."}
        )
    if limite_v is not None and not (_numero_finito(limite_v) and limite_v > 0):
        errores.append({"campo": "limite_v", "mensaje": "El límite de tensión debe ser un número mayor que 0 V."})
    return errores


def validar_parametros(**parametros) -> None:
    """Lanza :class:`ErrorValidacion` si algún parámetro del solver es inválido."""
    errores = errores_parametros(**parametros)
    if errores:
        raise ErrorValidacion(errores)


def validar_dimensiones(filas: int, columnas: int) -> None:
    """La malla debe tener entre 1 y 50 nodos por lado."""
    errores = []
    for campo, valor in (("filas", filas), ("columnas", columnas)):
        if not isinstance(valor, int) or isinstance(valor, bool) or not 1 <= valor <= TAMANO_MAXIMO:
            errores.append(
                {"campo": campo, "mensaje": f"El número de {campo} debe ser un entero entre 1 y {TAMANO_MAXIMO}."}
            )
    if errores:
        raise ErrorValidacion(errores)


def validar_nodo_falla(nodo_falla: int, n: int) -> None:
    """El nodo de falla es 0-based: debe estar entre 0 y ``n - 1``."""
    if not isinstance(nodo_falla, int) or isinstance(nodo_falla, bool) or not 0 <= nodo_falla < n:
        raise ErrorValidacion(
            [
                {
                    "campo": "nodo_falla",
                    "mensaje": f"El nodo de falla debe estar entre 0 y {n - 1} (numeración 0-based); se recibió {nodo_falla}.",
                }
            ]
        )


def validar_netlist_no_vacia(netlist: str) -> None:
    if not isinstance(netlist, str) or not netlist.strip():
        raise ErrorValidacion([{"campo": "netlist", "mensaje": "La netlist está vacía: cargue o escriba una malla."}])

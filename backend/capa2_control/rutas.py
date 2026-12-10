"""
Capa 2 — Control: endpoints HTTP.

Contrato completo en ``docs/contrato_api.md``. Los errores de validación y de
netlist responden 422 con mensajes en español (ver ``main.py``).

Rol responsable: líder / Capa 2.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import controlador as c

router = APIRouter()


class PeticionMalla(BaseModel):
    filas: int = 3
    columnas: int = 3
    nodo_falla: int | None = Field(default=None, description="Índice 0-based; por defecto, el nodo central.")


class PeticionNetlist(BaseModel):
    netlist: str


class PeticionComparar(BaseModel):
    netlist: str
    omega: float | None = Field(
        default=None, description="null: la Capa 4 sugiere ω para SOR y SSOR; un número lo fija."
    )
    tolerancia: float = c.TOLERANCIA_POR_DEFECTO
    max_iteraciones: int = c.MAX_ITERACIONES_POR_DEFECTO


class PeticionSimular(PeticionComparar):
    metodo: str = "sor"
    limite_v: float = c.LIMITE_V_POR_DEFECTO


class PeticionValidacion(BaseModel):
    netlist: str
    mediciones_csv: str
    metodo: str = "sor"
    omega: float = c.OMEGA_POR_DEFECTO
    tolerancia: float = c.TOLERANCIA_POR_DEFECTO
    max_iteraciones: int = c.MAX_ITERACIONES_POR_DEFECTO


class PeticionExportar(BaseModel):
    potenciales: list[float]
    limite_v: float = c.LIMITE_V_POR_DEFECTO
    metodo: str
    omega: float | None = None
    iteraciones: int
    convergio: bool
    residual_max: float
    tiempo_s: float


class TerminalesSolucion(BaseModel):
    """Terminales del equivalente; índices 0-based y ``b = null`` es GND."""

    a: int | None = Field(default=None, description="Nodo 0-based; por defecto, el de mayor |V|.")
    b: int | None = Field(default=None, description="Nodo 0-based; null es GND.")


class LimitesFisicos(BaseModel):
    """Ficha de aceptación; ``null`` desactiva el criterio."""

    corriente_max_A: float | None = None
    potencia_max_W: float | None = None
    delta_v_max_V: float | None = None


class PeticionSolucion(BaseModel):
    netlist: str
    metodo: str = "sor"
    omega: float | None = Field(default=None, description="null: la Capa 4 sugiere ω.")
    tolerancia: float = c.TOLERANCIA_POR_DEFECTO
    max_iteraciones: int = c.MAX_ITERACIONES_POR_DEFECTO
    limite_v: float = c.LIMITE_V_POR_DEFECTO
    terminales: TerminalesSolucion | None = None
    alternativas: list[str] | None = None
    valores_ohm: list[float] | None = None
    limites: LimitesFisicos | None = None


@router.get("/parametros", tags=["simulacion"])
def parametros() -> dict:
    """Valores por defecto de la interfaz, semáforo y parámetros físicos."""
    return c.parametros_por_defecto()


@router.post("/malla", tags=["simulacion"])
def malla(peticion: PeticionMalla) -> dict:
    """Genera la netlist de una malla (1 kΩ, 10 kΩ, 5 V + 220 Ω) y su estructura."""
    return c.cargar_malla(peticion.filas, peticion.columnas, peticion.nodo_falla)


@router.post("/netlist", tags=["simulacion"])
def netlist(peticion: PeticionNetlist) -> dict:
    """Valida una netlist y devuelve su estructura 0-based (enlaces, fugas, fuentes, ecuaciones)."""
    return c.analizar_netlist(peticion.netlist)


@router.post("/simular", tags=["simulacion"])
def simular(peticion: PeticionSimular) -> dict:
    """Resuelve con un método: potenciales, semáforo, métricas, historial y estructura."""
    return c.simular(
        peticion.netlist,
        peticion.metodo,
        peticion.omega,
        peticion.tolerancia,
        peticion.max_iteraciones,
        peticion.limite_v,
    )


@router.post("/comparar", tags=["simulacion"])
def comparar(peticion: PeticionComparar) -> dict:
    """Ejecuta los 4 métodos, con series logarítmicas y conclusión automática."""
    return c.comparar(peticion.netlist, peticion.omega, peticion.tolerancia, peticion.max_iteraciones)


@router.post("/validacion", tags=["validacion"])
def validacion(peticion: PeticionValidacion) -> dict:
    """Compara la simulación con las mediciones del CSV: metadatos y error por nodo."""
    return c.validar_mediciones(
        peticion.netlist,
        peticion.mediciones_csv,
        peticion.metodo,
        peticion.omega,
        peticion.tolerancia,
        peticion.max_iteraciones,
    )


@router.post("/solucion", tags=["solucion"])
def solucion(peticion: PeticionSolucion) -> dict:
    """Diagnóstico, equivalente, candidatas simuladas y recomendación (contrato §7)."""
    return c.proponer_solucion(
        peticion.netlist,
        peticion.metodo,
        peticion.omega,
        peticion.tolerancia,
        peticion.max_iteraciones,
        peticion.limite_v,
        peticion.terminales.model_dump() if peticion.terminales else None,
        peticion.alternativas,
        peticion.valores_ohm,
        peticion.limites.model_dump() if peticion.limites else None,
    )


@router.post("/exportar", tags=["simulacion"])
def exportar(peticion: PeticionExportar) -> Response:
    """CSV descargable: nodo_0based, potencial_V, porcentaje_limite, estado_semaforo y métricas."""
    metricas = peticion.model_dump(exclude={"potenciales", "limite_v"})
    texto = c.exportar(peticion.potenciales, peticion.limite_v, metricas)
    return Response(
        content=texto,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="resultados_{peticion.metodo}.csv"'},
    )

"""
Punto de entrada del backend (FastAPI).

Monta las rutas de la Capa 2 y traduce los errores de entrada a respuestas
HTTP 422 con mensajes en español::

    {"detail": "<primer mensaje>", "errores": [{"campo": "...", "mensaje": "...", "linea": 3}]}
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from capa2_control.rutas import router
from capa2_control.validadores import ErrorValidacion
from capa3_traduccion import ErrorMediciones, ErrorNetlist

app = FastAPI(
    title="GroundSafe Analytics — API",
    version="0.2.0",
    description="Análisis nodal de mallas de puesta a tierra con Jacobi, Gauss-Seidel, SOR y SSOR.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TIPOS_ESPERADOS = {
    "int_parsing": "un número entero",
    "int_type": "un número entero",
    "int_from_float": "un número entero",
    "float_parsing": "un número",
    "float_type": "un número",
    "string_type": "un texto",
    "bool_parsing": "verdadero o falso",
    "bool_type": "verdadero o falso",
    "list_type": "una lista",
}


def _respuesta_422(errores: list[dict]) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": errores[0]["mensaje"], "errores": errores})


@app.exception_handler(ErrorValidacion)
async def _error_validacion(_: Request, exc: ErrorValidacion) -> JSONResponse:
    return _respuesta_422(exc.errores)


@app.exception_handler(ErrorNetlist)
async def _error_netlist(_: Request, exc: ErrorNetlist) -> JSONResponse:
    return _respuesta_422([{"campo": "netlist", "mensaje": str(exc), "linea": exc.linea}])


@app.exception_handler(ErrorMediciones)
async def _error_mediciones(_: Request, exc: ErrorMediciones) -> JSONResponse:
    return _respuesta_422([{"campo": "mediciones", "mensaje": str(exc), "linea": exc.linea}])


@app.exception_handler(ValueError)
async def _error_valor(_: Request, exc: ValueError) -> JSONResponse:
    # Errores de dominio de las capas 3-5 (p. ej. diagonal nula en la Capa 4).
    return _respuesta_422([{"campo": "cuerpo", "mensaje": str(exc)}])


@app.exception_handler(RequestValidationError)
async def _error_formato(_: Request, exc: RequestValidationError) -> JSONResponse:
    errores = []
    for e in exc.errors():
        campo = ".".join(str(p) for p in e["loc"] if p != "body") or "cuerpo"
        if e["type"] == "missing":
            mensaje = f"Falta el campo '{campo}'."
        elif e["type"] in TIPOS_ESPERADOS:
            mensaje = f"El campo '{campo}' debe ser {TIPOS_ESPERADOS[e['type']]}."
        else:
            mensaje = f"El campo '{campo}' tiene un formato inválido."
        errores.append({"campo": campo, "mensaje": mensaje})
    return _respuesta_422(errores or [{"campo": "cuerpo", "mensaje": "La petición no tiene el formato esperado."}])


@app.get("/health", tags=["infraestructura"])
def health() -> dict[str, str]:
    """Indica que el servicio está en ejecución."""
    return {"status": "ok"}


app.include_router(router)

# Endpoints POST /validacion y POST /solucion (Capa 2, cierre Sprint 3)

Capa 2 — conectar las dos vistas que hoy responden 404. Rama `feat/endpoints-solucion-validacion`.

## Specs

**S1 — `POST /validacion`.** Cuerpo que ya envía el frontend: `{netlist, mediciones_csv, metodo, omega, tolerancia, max_iteraciones}`.
Pasos: (1) parsear netlist y resolver con el método (por defecto SOR); (2) `m = leer_mediciones_csv(mediciones_csv, num_nodos=N)`; (3) `comparar_mediciones(V, m.a_dict()["mediciones"], m.incertidumbre_V)`; (4) responder `{metadatos, comparacion}`.

**S2 — Errores de mediciones.** "Errores: manejador de ErrorMediciones → 422 `{campo: "mediciones", linea, mensaje}`, igual que ErrorNetlist." Detalle: `docs/formato_mediciones.md` §4.

**S3 — `POST /solucion`.** "Petición y respuesta en `docs/contrato_api.md` §7.2 y §7.3 (la vista ya está programada contra ese esquema)." Orquestación, no cálculo nuevo: simular original → nodos críticos → equivalente → candidatas → simular cada una → evaluar → seleccionar.

**S4 — Decisiones del contrato §7.6.** Propuesta de M, a confirmar por L: (1) ruta propia `POST /solucion`; (2) umbral de residual `1e-6`, límites físicos de la ficha (si no hay, `null` y no bloquean); (3) verificar la candidata re-parseando su netlist, `verificar_rama` solo en pruebas; (4) alternativas B y C quedan como ampliación, este sprint solo drenaje (A); (5) no mandar la estructura completa en cada candidata, solo `cambios` + `netlist`.

**S5 — Montaje físico 3×3.** "Las 9 mediciones en `datos/mediciones_3x3.csv` (plantilla lista; llenar medido_V e instrumento, fecha, incertidumbre_V, responsable)." Datos experimentales reales.

**S6 — Casos de estudio.** `frontend/src/datos/casos_estudio.json` tiene 3 huecos: por cada caso `titulo`, `descripcion`, `filas`+`columnas` (o `netlist`), `nodo_falla` (0-based o null = centro) y `densidad`. También `justificacion_limite` (por qué 4 V).

## Tasks

| ID | Spec | Qué | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S1, S2 | `POST /validacion` + manejador `ErrorMediciones` → 422 | controlador, rutas, main, tests | `2a41ce3` |
| T2 | S3, S4 | `POST /solucion` orquestando capas 3/4/5 + validaciones 422 | controlador, rutas, tests | `2a41ce3` |
| T3 | S4 | Responder las 5 decisiones del §7.6 | docs | — |
| T4 | S5 | Mediciones reales del montaje 3×3 | `datos/mediciones_3x3.csv` | bloqueada |
| T5 | S6 | Contenido de los 3 casos de estudio | `frontend/src/datos/casos_estudio.json` | — |
| T6 | — | Revisar PR #32 (docs de estado del sprint) | docs | — |

Slice 1 (`2a41ce3`): 470 líneas autoradas — los dos endpoints de Capa 2, el handler de `ErrorMediciones` y 21 pruebas. Es el slice máximo recomendado; conviene revisarlo antes de abrir PR.

## Log

**L1** — Pedido original del usuario, verbatim:

> Hola, mira, entonces en este momento se encuentran ya todas las PRs resueltas y todo bien, me gustaria que trajeras los cambios a local y que al mismo tiempo hagas todos los cambios que hay que hacerle para integrarlo y asegurarse de que todas las funciones son correctas en este momento, las funcoines son:
>
> [ticket de M a L: 1) ENDPOINTS EN capa2_control/rutas.py (lo más urgente) — POST /validacion y POST /solucion; 2) DECISIONES DEL CONTRATO (§7.6); 3) MONTAJE FÍSICO 3×3; 4) CASOS DE ESTUDIO. "Con 1 y 3 la app queda completa para el jueves."]

**L2** — Estado de partida verificado: `develop` en `db01b39` (PR #32 mergeada). `POST /validacion` y `POST /solucion` responden 404. Las piezas de capa 3/4/5 invocadas por el ticket existen con las firmas esperadas; `estimar_rama` y `verificar_rama` están en `capa4_metodos/modificaciones.py`, no en `equivalentes.py`.

**L3** — Límite de T4: no hay datos experimentales. La plantilla `datos/mediciones_3x3.csv` está vacía y su propio encabezado dice "No usar valores ficticios". Inventar `medido_V`, instrumento, fecha o incertidumbre sería falsificar mediciones de laboratorio para una presentación de ingeniería. T4 queda bloqueada hasta que L complete el CSV. La foto `frontend/public/validacion/montaje_3x3.jpg` es igualmente un binario que solo L puede aportar.

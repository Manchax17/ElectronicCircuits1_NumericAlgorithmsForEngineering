# Cierre de pendientes del Sprint 3 (solicitudes de Fabiano)

Rama `feat/endpoints-solucion-validacion`. Cerrar lo que Fabiano dejó abierto, sin ampliar alcance.

## Specs

**S1 — Casos de estudio.** Aprobados los tres escenarios (3×3 falla central, 10×10 falla central, 20×20 falla en la esquina). Consolidarlos como oficiales y justificar la elección por: cantidad de incógnitas, dimensiones de la matriz de conductancias, cantidad de conexiones, ubicación de la falla, distribución de potenciales y comportamiento/costo de Jacobi, Gauss-Seidel, SOR y SSOR. El límite de 4 V se conserva como criterio didáctico configurable, **sin validez normativa**.

**S2 — Ficha de criterios de aceptación.** Resolver los pendientes del contrato §7.6: corriente máxima, potencia máxima, ΔV máxima, residual máximo, convergencia, potencial máximo tras la modificación y ausencia de nodos en alerta/peligro. Diferenciar **límites calculados**, **didácticos** y **que requieren confirmación experimental**. Proponer valores sólo si se justifican con ecuaciones, unidades, supuestos y márgenes. **No activar automáticamente límites físicos no justificados.** Verificar compatibilidad con la solución de drenaje de 470 Ω y explicar cualquier cambio de recomendación.

**S3 — Guía de validación 3×3.** Guía reproducible para obtener las nueve mediciones: netlist exacta, componentes, valores, fuente, tabla de conexiones, correspondencia de numeración netlist↔interfaz, procedimiento en Tinkercad, procedimiento de medición de los nueve potenciales respecto de GND, formato exacto del CSV y valores teóricos esperados para comprobar el conexionado. Conservar la plantilla física original **sin inventar datos**. Si hace falta, plantilla aparte para lecturas de Tinkercad, identificadas como simulador externo y **no** como mediciones físicas. **No usar los resultados de GroundSafe como referencia experimental.**

**S4 — Evidencias.** Indicar exactamente qué capturas o fotografías obtener y dónde almacenarlas. Nada ficticio.

**S5 — Cabos sueltos §7.7.** Cuatro: candidatas vacías para terminales a–b; inconsistencia de etiquetado drenaje/interconexión; 422 con `valores_ohm` repetidos; costo de `/solucion` en 50×50. Corregir sólo lo que no cambie el alcance del Sprint 3 ni interfiera con otros responsables; el resto se documenta con causa, responsable y solución propuesta.

## Restricciones (del pedido, verbatim)

> - No rediseñar la interfaz.
> - No crear nuevas vistas.
> - No implementar todavía las alternativas B y C completas.
> - No duplicar los endpoints existentes.
> - No modificar innecesariamente los métodos numéricos.
> - No alterar los archivos locales ajenos a esta tarea.
> - No realizar merge a `develop` ni push sin mi autorización.

## Tasks

| ID | Spec | Qué | Ruta |
| --- | --- | --- | --- |
| T1 | S5 | Corregir el 422 de `valores_ohm` repetidos; documentar los otros tres cabos | controlador, contrato §7.7 |
| T2 | S2 | Ficha técnica de criterios de aceptación | `docs/criterios_aceptacion.md` |
| T3 | S3, S4 | Guía de montaje/medición 3×3 + plantilla CSV de Tinkercad | `docs/guia_montaje_3x3.md`, `datos/mediciones_tinkercad_3x3.csv` |
| T4 | S1 | Justificación y consolidación de los tres casos | `docs/casos_estudio.md` |
| T5 | S3 | Validar la plantilla de Tinkercad contra la API (`leer_mediciones_csv`) | código/tests |
| T6 | — | Verificación completa y entregables | — |

Todo el cierre va en el commit `dc05f74`. La suite pasa de 284 a 285.

**Corrección de la evidencia de partida:** la consigna original de esta tarea decía que «SSOR no gana en ninguno de los tres casos». Es falso por iteraciones: en la 20×20 con falla central SSOR hace 54 contra 64 de SOR, y en el caso-3 (20×20 esquina) 48 contra 49. Sólo es cierto por tiempo, porque cada iteración de SSOR son dos barridos. `docs/casos_estudio.md` §2.6 lo documenta así.

## Evidencia medida (usar estos números, no re-medir)

### Independiente de los solvers del proyecto

Solución **directa densa** (`numpy.linalg.solve`) del sistema nodal 3×3, calculada aparte de los métodos iterativos del proyecto. Residuo `|G·V − b|∞ = 6.9e-18`.

| idx 0-based | netlist | V (V) | % del límite de 4 V | zona |
| --- | --- | --- | --- | --- |
| 0, 2, 6, 8 | 1, 3, 7, 9 | **3.417612** | 85.4 % | esquinas |
| 1, 3, 5, 7 | 2, 4, 6, 8 | **3.588492** | 89.7 % | bordes |
| 4 | 5 | **4.289103** | 107.2 % | centro (falla) |

Diagonal de `G`: `[0.0021, 0.0031, 0.0021, 0.0031, 0.008645, 0.0031, 0.0021, 0.0031, 0.0021]` S. `b = [0,0,0,0,0.022727,0,0,0,0]` A.

### Costo del solver puro (mediana de 5 corridas en caliente, `tolerancia 1e-8`, SOR ω = 1.6)

| caso | n (incógnitas) | matriz | enlaces | fugas | Jacobi it/ms | Gauss-Seidel it/ms | SOR it/ms | SSOR it/ms |
| --- | ---: | --- | ---: | ---: | --- | --- | --- | --- |
| 3×3 | 9 | 9×9 | 12 | 9 | 138 / 1.9 | 71 / 0.6 | **40 / 0.4** | 50 / 1.3 |
| 10×10 | 100 | 100×100 | 180 | 100 | 484 / 70.9 | 247 / 36.7 | **48 / 8.1** | 63 / 19.4 |
| 20×20 | 400 | 400×400 | 760 | 400 | 515 / 312.2 | 266 / 173.6 | **64 / 39.4** | 54 / 67.9 |
| 50×50 | 2500 | 2500×2500 | 4900 | 2500 | 481 / 680.5 | 249 / 357.9 | 76 / 112.3 | **41 / 117.2** |

### Solución de drenaje A-470 (`/solucion` sobre la 3×3, SOR ω = 1.6, tolerancia 1e-8)

`R22 5 0 470` — rama del nodo de falla (índice 4) a GND.

| magnitude | valor |
| --- | --- |
| corriente de la rama | 6.511 mA |
| potencia de la rama | 19.926 mW |
| potencial máximo | 3.0603 V (era 4.2891 V) |
| ΔV máxima entre vecinos | 0.49989 V |
| reducción del máximo | 28.65 % (−1.2288 V) |
| residual | 2.79e-11 |
| iteraciones / convergencia | 40 / sí |
| veredicto | 9 seguros / 0 alerta / 0 peligro |
| criterios sin límites | corriente, potencia y ΔV dan `cumple: null` |

Con límites de **16.3 mA / 125 mW / ΔV null** la candidata **sigue aceptada** y la recomendación **no cambia** (A-470).

### Aviso de método

`/simular` mide tiempo total del endpoint, que incluye la trayectoria paso a paso; para costo del método hay que usar el solver puro. Las mediciones por HTTP del 10×10 resultan **más lentas** que las del 20×20 por ese motivo. No usar esas cifras en la justificación.

## Log

**L1** — Pedido del usuario, verbatim en lo esencial: cerrar los pendientes del Sprint 3 identificados por Fabiano sobre `feat/endpoints-solucion-validacion`, sin ampliar alcance ni rediseñar vistas, con seis secciones (casos de estudio, ficha de criterios, validación 3×3, evidencias, cabos sueltos, restricciones) y siete entregables.

**L2** — Estado de partida: `develop` `db01b39`; rama de trabajo con `2a41ce3` (endpoints), `44f2d42` (docs y casos) y `a1a15c4` (cita corregida). Suite 284 en verde. Casos de estudio ya escritos y aprobados por el usuario en este pedido.

**L3** — Límite duro: la plantilla `datos/mediciones_3x3.csv` y la foto del montaje **no se completan**. No hay mediciones ni instrumento reales. Se conserva la plantilla vacía y se prepara una plantilla aparte para Tinkercad, marcada como simulador externo.

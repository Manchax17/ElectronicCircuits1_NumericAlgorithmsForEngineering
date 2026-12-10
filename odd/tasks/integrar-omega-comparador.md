# Integrar las heurísticas de ω y el comparador en el flujo existente

Rama de trabajo a crear desde `develop` `029d304`. Sin vistas nuevas, sin rediseño.

## Specs

**S1 — ω automático y manual.** Dos modalidades de selección de ω para SOR y SSOR: automática (heurísticas de la Capa 4) y manual (factor de relajación). Automática por defecto. En Jacobi y Gauss-Seidel no se muestra parámetro editable. En la configuración deshabilitada posterior a la simulación: ω sugerido, ω efectivo y estrategia.

**S2 — Análisis del método iterativo.** Integrar en la comparación existente: ω individual para SOR y SSOR, iteraciones y barridos equivalentes, residual máximo y convergencia, mediana de tiempos, tiempo de selección de ω separado del de resolución, y mejor método justificado numéricamente. Conservar curvas de convergencia, historiales, selector de iteraciones, voltajes nodales y exportaciones. No ejecutar dos comparadores independientes. Si el comparador nuevo no devuelve historiales, evaluar ampliación compatible.

**S3 — Casos de estudio.** Cada escenario usa la heurística automática sobre su propia matriz. En «Criterio y parámetros» se sustituye la referencia al ω fijo por la estrategia automática. La tabla «Comparación de escenarios» suma una columna con el ω efectivo. Iteraciones y residuales salen de resultados reales. Conservar parámetros eléctricos, fallas, límites y clasificaciones. Aclarar que comparten estrategia, tolerancia y criterios, pero pueden usar ω distintos.

**S4 — Consistencia numérica.** Revisar la diferencia entre el residual admisible de la Capa 4 y el umbral fijo de la Capa 5, y unificar con criterio documentado. No presentar el ω sugerido como óptimo global si la heurística no lo garantiza.

**S5 — Restricciones.** No crear vistas, no rediseñar, conservar colores/componentes/estilos, no reimplementar métodos ni heurísticas en el frontend, no alterar la validación con Tinkercad de la PR #36, no usar resultados ficticios ni ω hardcodeados, mantener compatibilidad de endpoints y exportaciones. No hacer merge automático.

## Decisiones tomadas por el usuario

1. **ω automático por defecto**: `omega: float | None = None`; `null` = automático, número = manual. Reusa la semántica que ya tiene `/solucion`.
2. **Residual unificado en relativo**: la Capa 5 pasa a `1e-6 · max|b|`, igual que el comparador.
3. **Mejor método = criterio del comparador**: filtra convergencia y residual admisible, ordena por barridos y mediana de tiempo.

## Evidencia medida (antes de implementar)

### Costo de `comparar_metodos` (malla canónica, tolerancia 1e-8, `max_iteraciones` 10 000)

| caso | reps=1 | reps=3 | reps=5 |
| --- | ---: | ---: | ---: |
| 3×3 | 8 ms | 10 ms | 13 ms |
| 10×10 | 215 ms | 306 ms | 414 ms |
| 20×20 | 1 412 ms | 1 845 ms | 2 290 ms |
| 50×50 | 14 304 ms | 17 883 ms | 19 244 ms |

### Costo de la selección de ω sola

| caso | SOR | SSOR |
| --- | --- | --- |
| 10×10 | 38 ms (young, 0 eval) | 169 ms (semilla_ssor, 18 eval) |
| 20×20 | 430 ms (young, 0 eval) | 1 128 ms (semilla_ssor, 18 eval) |
| 50×50 | **6 656 ms** (young, 0 eval) | **9 371 ms** (semilla_ssor, 18 eval) |

**El costo dominante es la selección de ω, no las repeticiones.** En 50×50 son ~16 s de los ~14–19 s totales. `comprobar_hipotesis_young` (estimación de ρ) se lleva los 6,7 s de SOR aun sin evaluar ningún ω.

### Dos restricciones de rendimiento que la implementación no puede ignorar

1. **Modo Demo.** `controlador.comparar` responde la 50×50 canónica desde el dataset precalculado en milisegundos (`controlador.py:240-256`). `comparar_metodos` no conoce ese atajo. Delegate sin conservarlo convierte la demo de 5 ms en ~19 s: **regresión inaceptable**. El atajo debe quedar **antes** de llamar al comparador.
2. **ω automático tiene que ser pagable.** Con automático por defecto, `/comparar` en 50×50 no puede sumar 16 s. Mitigación propuesta: pasar a la heurística presupuestos más chicos en el camino interactivo (`max_iteraciones_barrido` y `refinamientos` son parámetros) y documentar el compromiso; `/solucion` conserva el barrido completo. Medir el resultado, no estimarlo.

## Tasks

| ID | Spec | Qué |
| --- | --- | --- |
| T1 | S2, S1 | Añadir `historial` a `FilaComparacion`; `controlador.comparar` delega en `comparar_metodos` conservando Modo Demo y la forma de la respuesta |
| T2 | S1 | `omega: float \| None` en `/simular` y `/comparar`; `null` usa la heurística |
| T3 | S4 | Capa 5 pasa a residual relativo `1e-6 · max\|b\|`; verificar que ninguna recomendación cambie |
| T4 | S2, S3 | Frontend: panel Automático/Manual, columnas nuevas, casos de estudio con ω propio |
| T5 | — | Pruebas de integración y verificación |

## Log

**L1** — Pedido del usuario: integrar las heurísticas de ω y el comparador de la PR #35 al flujo existente, sin vistas nuevas ni duplicar funcionalidad. Exige «Antes de implementar, presentar un diagnóstico de la arquitectura actual, los archivos afectados y un plan de cambios que minimice las regresiones».

**L2** — Diagnóstico entregado y decisiones respondidas: ω automático por defecto (`null`), residual relativo a `max|b|`, mejor método por criterio del comparador.

**L3** — Estado de partida verificado: `develop` `029d304`, 293 pruebas en verde, PRs #34/#35/#36 fusionadas. Las heurísticas no tienen dependencia de `equivalentes.py` ni `modificaciones.py` (verificado por imports).

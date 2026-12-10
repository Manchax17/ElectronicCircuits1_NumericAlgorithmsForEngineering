# Optimizar la selección de ω y corregir conclusiones y criterios

Rama `feat/integrar-omega-comparador`. Ampliación autorizada por el usuario. Sin vistas nuevas, sin tocar Thévenin/Norton, sin alterar resultados eléctricos.

## Specs

**S1 — Optimizar la selección automática.** Identificar por qué `comprobar_hipotesis_young` y la estimación del radio espectral cuestan tanto en mallas grandes; determinar si hay matriz densa innecesaria, si se desaprovecha la estructura dispersa, **si SOR y SSOR repiten estimaciones sobre la misma matriz** y si hay cálculo redundante entre selección y resolución. Optimizar conservando la validez matemática. Evaluar métodos iterativos dispersos. Incorporar caché por huella de matriz y parámetros si evita cálculos repetidos sin resultados obsoletos. **No** reemplazar heurísticas por valores fijos ni desactivarlas en mallas grandes.

**S2 — Conclusiones.** `generar_conclusion` debe admitir ω independiente para SOR y SSOR, y distinguir: ω efectivo de SOR, ω efectivo de SSOR, iteraciones, barridos, tiempo de selección de ω, tiempo de resolución, tiempo total, residual y convergencia. No presentar como óptimo global un parámetro heurístico.

**S3 — Criterio del mejor método.** Diferenciar explícitamente: menos iteraciones, menos barridos, menor tiempo de resolución, menor tiempo total (incluida la selección de ω). Pueden dar ganadores distintos. Conservar un criterio principal documentado y permitir interpretar los demás.

**S4 — Residual.** Verificar consistencia del umbral escalado `1e-6 · max|b|` entre simulación, comparación y evaluación de soluciones. Documentar unidades, norma y comportamiento cuando `b` es cero o muy pequeño.

**S5 — Pruebas de rendimiento.** Comparativa antes/después en 3×3, 10×10, 20×20 y 50×50, incluyendo escenarios **fuera del dataset del Modo Demo**, distinguiendo caché fría y caliente. Reportar tiempos, ρ estimado, ω, iteraciones, barridos, residual y convergencia. Añadir pruebas de correctitud y **controles de regresión computacional que no dependan de tiempos absolutos**.

**S6 — Restricciones.** Modo Demo intacto; ω manual compatible; no tocar Thévenin/Norton innecesariamente; no alterar resultados eléctricos; no rediseñar vistas; no push ni merge; documentar los cambios en los módulos de Ospino para facilitar su revisión.

## Diagnóstico medido (antes de optimizar)

`radio_espectral_jacobi` **no construye matriz densa**: usa iteración de potencias sobre `matriz.vecinos` (disperso). El costo no está en la representación.

| caso | n | nnz | ρ a `tol=1e-10` | ρ a `tol=1e-6` |
| --- | ---: | ---: | --- | --- |
| 10×10 | 100 | 720 | 0.968566027 · 14.2 ms | 0.968561162 · 4.2 ms |
| 20×20 | 400 | 3 040 | 0.973463442 · 187.3 ms | 0.973443458 · 53.6 ms |
| 50×50 | 2 500 | 19 600 | 0.975049227 · **2 138 ms** | 0.974925640 · 367 ms |

A `tol=1e-8` tarda lo mismo que a `1e-10` (2 145 ms): **la iteración nunca corta antes del tope de 1 000**. Con ρ ≈ 0.975 el radio de contracción de la iteración de potencias es ≈ 0.95, así que la tolerancia absoluta pedida sobre un valor ~0.95 es inalcanzable en 1 000 pasos y siempre se paga el máximo.

### La causa dominante: estimaciones repetidas de ρ sobre la misma matriz

Con un espía sobre `radio_espectral_jacobi`, en **una sola** selección:

| caso | método | tiempo | estimaciones de ρ | valores |
| --- | --- | ---: | ---: | --- |
| 20×20 | SOR | 380 ms | **2** | 0.97346344 (idénticos) |
| 20×20 | SSOR | 953 ms | **3** | 0.97346344 (idénticos) |
| 50×50 | SOR | 4 580 ms | **2** | 0.97504923 (idénticos) |
| 50×50 | SSOR | 9 127 ms | **3** | 0.97504923 (idénticos) |

Las llamadas salen de `seleccion_omega.py:84` (`comprobar_hipotesis_young`) y `omega.py:74` (`omega_optimo`), que SSOR vuelve a disparar al anidar la selección de SOR. En `/comparar` corren SOR y SSOR: **5 estimaciones idénticas a 2 138 ms ≈ 10,7 s desperdiciados** en la 50×50.

### Oportunidad elegida

La caché por huella de matriz colapsa esas 5 estimaciones en 1 **sin cambiar un solo valor**: los números ya son idénticos hoy. Es la optimización con riesgo matemático nulo, y es la que se implementa como principal. La relajación de tolerancia queda como mejora secundaria opcional, medida y documentada, nunca como sustituto.

## Tasks

| ID | Spec | Qué |
| --- | --- | --- |
| T1 | S1 | Caché de ρ por huella de matriz y parámetros + eliminar la duplicación dentro de una selección |
| T2 | S2 | `generar_conclusion` con ω independiente para SOR y SSOR y las nueve magnitudes |
| T3 | S3 | Cuatro criterios de mejor método diferenciados en el comparador |
| T4 | S4 | Consistencia del residual: unidades, norma, `b = 0` y `b` muy pequeño |
| T5 | S5 | Comparativa antes/después, caché fría y caliente, y pruebas de regresión computacional |

## Log

**L1** — Ampliación de alcance autorizada sobre `feat/integrar-omega-comparador`, conservando lo ya implementado (commits `12a5a7f` y `3a44383`, 314 pruebas).

**L3** — Cierre, decidido por el usuario al dar por completada la integración funcional:

- **Residual:** se conserva el criterio relativo `1e-6 · max|b|` tal como está. El piso absoluto de `1e-12` A **no se implementa**; queda como posible mejora futura documentada en `docs/criterios_aceptacion.md`.
- **50×50 fuera del Modo Demo (~10 s tras la optimización):** se conserva como **observación documentada**. No se modifican tolerancias, estimación del radio espectral ni estrategias de selección para bajar más el tiempo.
- **Concurrencia:** la caché de ρ queda cubierta por `backend/tests/test_omega_cache_concurrencia.py` (matrices iguales, matrices distintas, cota bajo carga y limpieza concurrente).
- La rama queda lista para revisión de Ospino y posterior integración en `develop`. Sin push ni merge.

**L4** — Diagnóstico: la causa del costo no es la representación matricial ni el método, sino la **estimación repetida de ρ sobre la misma matriz** (2 veces en SOR, 3 en SSOR, con valores idénticos) sumada a una iteración de potencias que nunca corta antes del tope por una tolerancia inalcanzable con ρ ≈ 0.975.

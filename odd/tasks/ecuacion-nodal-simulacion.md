# Explicación de la ecuación nodal en Simulación

Rama `feat/integrar-omega-comparador`. Sección nueva **dentro de Simulación**. Sin vistas principales nuevas. No se tocan ω, comparador, criterios de aceptación ni Tinkercad.

## Specs

**S1 — Construcción individual de la ecuación.** Explicación desplegable de cómo se obtiene la ecuación de un nodo seleccionado: identificación de resistencias y conexiones, ley de corrientes de Kirchhoff, conversión de resistencias a conductancias, agrupación de coeficientes y correspondencia con la fila de A y el término b. Con datos reales del circuito; **sin reconstruir la lógica física en el frontend**.

**S2 — Relación con el método numérico.** Mostrar el sistema `Ax = b` vinculado al método iterativo elegido, su fórmula de actualización y, cuando haya datos, su aplicación sobre una ecuación nodal. **Sincronizar el vector x con el Paso a paso.** Sin iteraciones ficticias; ninguna aproximación intermedia se presenta como solución final. Si la traza completa exigiera modificar sustancialmente los solvers, **documentar la limitación** en lugar de ampliar alcance.

**S3 — Precisión y unidades.** Las vistas se construyen desde **campos numéricos estructurados**, nunca desde `texto`. Consistencia de unidades backend↔frontend. Redondeo **sólo en presentación**. Dispersión: `100 × (1 − nnz/n²)`.

**S4 — Escalabilidad.** Pruebas con 3×3, 10×10, 20×20, 50×50 y netlists personalizadas. Patrones de dispersión, consulta de filas y paginación/virtualización. **Sin materializar matrices densas.**

**S5 — Integración.** La rama ya incluye la integración de las heurísticas de ω y el comparador centralizado (commits `12a5a7f`…`5b348b1`). No se modifican esos algoritmos, los criterios de aceptación ni la validación con Tinkercad.

## Datos disponibles (verificado, no hace falta backend nuevo)

`estructura` ya trae, por nodo, todo lo necesario:

| campo | ejemplo (nodo 4 de la 3×3) | unidad |
| --- | --- | --- |
| `ecuaciones[i].diagonal_mS` | `8.645454545454546` | mS |
| `ecuaciones[i].terminos[{nodo, g_mS}]` | `[{nodo:1, g_mS:-1.0}, …]` (4 términos) | mS |
| `ecuaciones[i].b_mA` | `22.727272727272727` | mA |
| `enlaces[{nombre,a,b,ohmios,linea}]` | `{nombre:"R1", a:0, b:1, ohmios:1000.0, linea:3}` | Ω |
| `fugas[{nombre,nodo,ohmios,linea}]` | `{nombre:"R13", nodo:0, ohmios:10000.0, linea:15}` | Ω |
| `fuentes[{nombre,nodo,voltios,ohmios_serie,amperios,linea}]` | `{nombre:"V1", nodo:4, voltios:5.0, ohmios_serie:220.0, …}` | V, Ω, A |

`ecuaciones[i].texto` existe pero **no se usa para nada visual** (S3).

### Dispersión medida desde los campos estructurados

`nnz = Σ(1 + len(terminos))`, sin construir la matriz:

| malla | n | nnz | n² | dispersión |
| --- | ---: | ---: | ---: | ---: |
| 3×3 | 9 | 33 | 81 | 59.2593 % |
| 50×50 | 2 500 | 12 300 | 6 250 000 | 99.8032 % |

### Vector x disponible

`trayectoria: {iteracion, potenciales[]}[] | null`. Sólo existe para mallas ≤ 100 nodos y hasta 60 puntos (`_trayectoria` en `controlador.py`). `Simulacion.tsx:73-74` ya calcula `potencialesMostrados` e `iteracionMostrada` sincronizados con el paso elegido: es el anclaje para S2.

### Restricción de tamaño

`estructura` de la 50×50 pesa **1 156 KiB**. La interfaz **no puede renderizar 2 500 ecuaciones**: hay que mostrar sólo el nodo seleccionado y paginar el selector de nodos.

## Tasks

| ID | Spec | Qué |
| --- | --- | --- |
| T1 | S1, S3 | Módulo puro `ecuacionNodo.ts`: arma la derivación desde campos estructurados y calcula dispersión |
| T2 | S1, S2 | Componente desplegable dentro de Simulación con las cinco etapas y la fórmula del método |
| T3 | S4 | Selector de nodo paginado y patrón de dispersión; sin matrices densas |
| T4 | S2 | Sincronización con Paso a paso y límite declarado cuando no hay trayectoria |
| T5 | S4 | Pruebas: 3×3, 10×10, 20×20, 50×50 y netlist personalizada |

## Log

**L1** — Pedido: hacer visible y comprensible el sistema `Ax = b` que la aplicación ya construye y resuelve, dentro de Simulación, conservando los componentes existentes.

**L2** — Verificado que la rama incluye las heurísticas de ω y el comparador centralizado; nada de eso se modifica acá. Los datos para la derivación **ya existen** en `estructura`; no se agregan campos al backend salvo que resulte imprescindible.

**L3** — Límite declarado: la traza detallada por iteración del contrato `contratoTraza.py` sigue sin cablear y **no se cablea en esta tarea**. Las aproximaciones intermedias que muestra el Paso a paso provienen de re-resolver el sistema con `k` iteraciones (comportamiento ya existente), no de instrumentar los solvers, así que no se presentan como solución final y no hay iteraciones inventadas.

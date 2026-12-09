# Funcionalidades pendientes

Inventario organizado por componente funcional y prioridad, no por sprint. Cada entrada indica el estado real verificado en el código, el objetivo, las dependencias, los componentes afectados y los criterios de aceptación.

Las prioridades son una propuesta organizativa y pueden ajustarse según las dependencias técnicas.

> **Estado verificado al 8 de diciembre de 2026 (cierre del Sprint 3, PR #16–#31 fusionadas en `develop`).**
>
> Las cinco capas están implementadas y conectadas: **`POST /solucion` y `POST /validacion` ya existen** en la Capa 2 (commit `2a41ce3`), así que las vistas Solución y Validación reciben datos reales en lugar de mostrar *pendiente*. Lo que sigue bloqueando son los datos y los acuerdos de producto: el montaje físico y sus mediciones (V1, V2), su foto y la confirmación de los escenarios de casos de estudio (V4, ya propuestos en `casos_estudio.json`), la ficha de aceptación con los límites físicos (contrato §7.6 punto 2, hoy `null`), la elección manual de terminales en la interfaz y las alternativas B y C (contrato §7.6 punto 4).

---

## Prioridad alta — Diagnóstico y propuestas correctivas

### A1. Cálculo automático del equivalente de Thévenin

- **Estado actual:** implementado en la Capa 4 (`capa4_metodos/equivalentes.py`, `equivalente_thevenin`). Resuelve dos sistemas con SOR, sin invertir `G`. Tiene pruebas en `tests/test_equivalentes.py` (PR #19). Expuesto por `POST /solucion` (Capa 2, commit `2a41ce3`).
- **Objetivo:** obtener \(V_{Th}\) y \(R_{Th}\) de la red vista desde dos terminales seleccionados.
- **Dependencias:** matriz de conductancias, solvers existentes, definición de terminales y orientación.
- **Componentes afectados:** Capa 3 (acceso a `G` y `b`), Capa 4 (reutilización de solvers), Capa 2 (orquestación y contrato), Capa 5 (presentación de resultados).
- **Criterios de aceptación:**
  - para un circuito de prueba con solución analítica, \(V_{Th}\) y \(R_{Th}\) coinciden dentro de la tolerancia;
  - no se calcula explícitamente la inversa completa de `G`;
  - se documenta la orientación de los terminales y el signo;
  - existen pruebas unitarias y de integración.

### A2. Cálculo del equivalente Norton de una red

- **Estado actual:** implementado en la Capa 4 (`equivalente_norton`, PR #19). Si \(R_{Th}\) no es positiva y finita, `equivalente_thevenin` lanza un error explícito. Expuesto por `POST /solucion` (Capa 2, commit `2a41ce3`).
- **Objetivo:** calcular \(I_N\) y \(R_N\) de la red desde dos terminales.
- **Dependencias:** A1.
- **Componentes afectados:** Capa 3, Capa 4, Capa 2, Capa 5.
- **Criterios de aceptación:**
  - \(I_N=V_{Th}/R_{Th}\) y \(R_N=R_{Th}\) se verifican con un caso conocido;
  - se maneja \(R_{Th}=0\) o \(R_{Th}\to\infty\) con un error explícito;
  - la respuesta distingue Norton de la transformación local de fuentes.

### A3. Selección de nodos y terminales críticos

- **Estado actual:** parcial. La Capa 5 identifica los nodos críticos (`capa5_servicios/solucion.py`, `nodos_criticos`, PR #24). El contrato §7 toma por defecto como terminal `a` el nodo de mayor \(|V|\), con `b` en GND. La vista Solución muestra los terminales analizados, y `POST /solucion` ya acepta `terminales` (§7.2, commit `2a41ce3`). **Pendiente:** la elección manual de terminales en la interfaz.
- **Objetivo:** permitir elegir nodos en alerta/peligro y definir los terminales \(a\), \(b\) para el análisis.
- **Dependencias:** resultados de simulación, estructura 0-based.
- **Componentes afectados:** Capa 2 (nuevo contrato), Capa 1 (selección visual).
- **Criterios de aceptación:**
  - se pueden seleccionar nodos y terminales con índices 0-based;
  - se validan los índices y la orientación;
  - la selección conserva el límite y los parámetros de la simulación original;
  - la interfaz informa si el nodo no existe o no es crítico.

### A4. Generación de propuestas correctivas

- **Estado actual:** implementado para el drenaje a GND (alternativa A). `sugerir_valores_drenaje` propone tres valores E12 a partir de \(R_{Th}\) (Capa 5, PR #24). La interconexión (B) solo existe como generador de netlist en la Capa 3. La modificación de topología (C) no está implementada. El alcance quedó acordado en el contrato §7.6 punto 4: `POST /solucion` existe (commit `2a41ce3`) y este sprint solo genera drenaje (A); si la petición pide `interconexion` o `topologia`, se avisa en `advertencias`. **Pendiente:** generar B y C como alternativas evaluadas.
- **Objetivo:** proponer modificaciones resistivas representables en el modelo actual.
- **Dependencias:** A1–A3, criterio de aceptación definido por el usuario/docente.
- **Componentes afectados:** Capa 2 (orquestación), Capa 3 (netlists), Capa 4 (simulación), Capa 5 (comparación).
- **Criterios de aceptación:**
  - cada propuesta incluye problema, región, modificación, justificación, parámetros, resultado estimado y limitaciones;
  - las modificaciones son válidas para el modelo resistivo;
  - no se presentan Norton/Thévenin como soluciones físicas;
  - las propuestas se pueden reproducir.

### A5. Generación de netlists modificadas

- **Estado actual:** implementado en `capa3_traduccion/candidatas.py` (`candidata_rama`, `candidatas_drenaje`, PR #23), con pruebas en `tests/test_capa3_candidatas.py`. La original no se modifica, la rama nueva recibe el siguiente `R<n>` libre y cada candidata se valida con `leer_netlist`.
- **Objetivo:** representar cada propuesta como una netlist nueva sin alterar la original.
- **Dependencias:** A4, [`formato_netlist.md`](formato_netlist.md).
- **Componentes afectados:** Capa 3, Capa 2.
- **Criterios de aceptación:**
  - la netlist original se conserva;
  - la nueva netlist pasa por `leer_netlist` sin errores;
  - se registra el cambio exacto;
  - se conserva la numeración consecutiva y el camino a tierra.

### A6. Simulación automática de alternativas

- **Estado actual:** las piezas existen: los cuatro solvers, `estimar_rama` y `verificar_rama` (Capa 4, PR #20), y `resumen_simulacion` (Capa 5). La orquestación está en la Capa 2 (commit `2a41ce3`): `POST /solucion` simula la original y cada candidata con los mismos parámetros y verifica cada netlist re-parseándola (contrato §7.6 punto 3).
- **Objetivo:** ejecutar la simulación de cada propuesta con los métodos existentes.
- **Dependencias:** A5.
- **Componentes afectados:** Capa 2, Capa 4.
- **Criterios de aceptación:**
  - se reutilizan los solvers existentes, sin crear métodos nuevos innecesarios;
  - se verifica convergencia y residual;
  - se registran método, ω, tolerancia, iteraciones y tiempo;
  - una alternativa que no converge se informa como tal.

### A7. Comparación del estado original y modificado

- **Estado actual:** implementada en la Capa 5 (`evaluar_candidata`, `seleccionar`, `advertencias`, PR #24). Evalúa la malla completa con el mismo límite, aplica los criterios de aceptación e informa `sin_solucion` si ninguna candidata cumple. La vista Solución la muestra (PR #25) y `POST /solucion` la expone (Capa 2, commit `2a41ce3`).
- **Objetivo:** comparar cuantitativamente la malla original y cada alternativa.
- **Dependencias:** A6.
- **Componentes afectados:** Capa 2, Capa 5, Capa 1.
- **Criterios de aceptación:**
  - se comparan potencial máximo, nodos afectados, conteo por estado, reducción porcentual, diferencias entre nodos, convergencia, residual y número de modificaciones;
  - se evalúa toda la malla, no solo el nodo modificado;
  - se conserva el mismo límite y criterio en ambas simulaciones;
  - se informa si ninguna alternativa cumple.

### A8. Visualización de propuestas de solución

- **Estado actual:** implementada en `frontend/src/views/Solucion.tsx` (PR #25), según el contrato §7. Muestra los nodos críticos, los equivalentes, la tabla de candidatas, los mapas original y modificado, los criterios, la rama nueva resaltada en el banco virtual y la descarga de la netlist candidata. La vista pide el resultado a `POST /solucion` (commit `2a41ce3`); el aviso de endpoint ausente queda solo como respaldo para una respuesta 404 o 405, y el ejemplo 3×3 (`frontend/src/datos/solucion_ejemplo.json`) sigue disponible únicamente en desarrollo.
- **Objetivo:** mostrar problema, equivalentes, propuestas, circuito original/modificado, mapas de calor y comparación.
- **Dependencias:** A1–A7, contrato de API extendido.
- **Componentes afectados:** Capa 1, Capa 2.
- **Criterios de aceptación:**
  - la vista distingue calculado, estimado y no disponible;
  - no declara una solución válida si no convergió;
  - muestra la justificación de la alternativa recomendada;
  - reutiliza los componentes visuales existentes cuando sea posible.

---

## Prioridad media — Análisis numérico y visualización

### M1. Traza detallada de las actualizaciones de SOR por nodo

- **Estado actual:** contrato preliminar en `backend/capa2_control/contrato_traza.py` y `frontend/src/contratoTraza.ts`; **no conectado** a la API ni al solver. La `trayectoria` actual solo guarda instantáneas después de iteraciones completas.
- **Objetivo:** registrar cada actualización real de SOR durante su único recorrido.
- **Dependencias:** instrumentación del solver SOR, límites de nodos/pasos, política de muestreo.
- **Componentes afectados:** Capa 4 (SOR), Capa 2 (contrato y activación), Capa 1 (visualización).
- **Criterios de aceptación:**
  - cada paso registra iteración 1-based, nodo 0-based, ω, voltaje antes/después, punto Gauss-Seidel, diagonal en S y b en A;
  - `vecinos: null` significa no observado, nunca cero inferido;
  - no se resuelve dos veces para generar la traza;
  - existen pruebas de costo y fidelidad;
  - la traza no altera el comportamiento de producción mientras no se active.

### M2. Asociación de ecuaciones nodales con sus actualizaciones

- **Estado actual:** `estructura.ecuaciones` ya asocia cada fila con su nodo y sus términos. Falta asociar cada actualización de la futura traza con la ecuación correspondiente.
- **Objetivo:** vincular `ecuaciones[nodo]` con el paso de actualización de ese nodo.
- **Dependencias:** M1.
- **Componentes afectados:** Capa 2, Capa 1.
- **Criterios de aceptación:**
  - el nodo del paso identifica la fila de la ecuación;
  - las unidades se convierten correctamente entre S/A y mS/mA;
  - la interfaz resalta la ecuación y los vecinos usados.

### M3. Visualización del voltaje anterior y posterior

- **Estado actual:** `PasoAPaso.tsx` muestra instantáneas por iteración, no el antes/después de una actualización por nodo.
- **Objetivo:** mostrar `voltaje_antes_V` y `voltaje_despues_V` de cada paso.
- **Dependencias:** M1.
- **Componentes afectados:** Capa 1.
- **Criterios de aceptación:**
  - se distingue claramente el valor anterior, el posterior y el punto Gauss-Seidel;
  - la variación mostrada es `V_despues − V_antes`, no el residual;
  - los valores no observados se muestran como no disponibles.

### M4. Identificación de los valores de vecinos utilizados durante cada iteración

- **Estado actual:** no implementado. La `trayectoria` actual no registra qué voltaje de vecino se usó.
- **Objetivo:** mostrar, por paso, los vecinos con su coeficiente, voltaje usado y origen (`actual` o `anterior`).
- **Dependencias:** M1.
- **Componentes afectados:** Capa 4, Capa 2, Capa 1.
- **Criterios de aceptación:**
  - cada vecino incluye `nodo`, `coeficiente_S`, `voltaje_usado_V` y `origen`;
  - `origen = actual` si el vecino ya fue actualizado en el barrido;
  - `origen = anterior` si aún no lo fue;
  - `vecinos: null` si no se observó el detalle.

### M5. Evaluación del parámetro de relajación ω

- **Estado actual:** parcial. `capa4_metodos/seleccion_omega.py` (PR #21) registra cada ω ensayado con sus iteraciones (`evaluaciones`) y mide aparte el tiempo de selección (`tiempo_seleccion_s`). En la API y en la interfaz, ω sigue siendo manual y validado en `(0, 2)`. No hay una curva de iteraciones contra ω.
- **Objetivo:** evaluar el efecto de ω en SOR y SSOR para una misma matriz.
- **Dependencias:** solvers SOR/SSOR, presupuesto de ejecuciones.
- **Componentes afectados:** Capa 4 (análisis), Capa 2 (orquestación), Capa 5 (series), Capa 1 (gráfica).
- **Criterios de aceptación:**
  - se registran los valores de ω ensayados y los resultados;
  - se comparan iteraciones, barridos, residual y tiempo;
  - no se declara un óptimo universal;
  - se distingue el tiempo de elegir ω del tiempo de resolver.

### M6. Estrategias de ajuste de ω para SOR y SSOR

- **Estado actual:** implementadas en la Capa 4 (`omega.py` y `seleccion_omega.py`, PR #17 y #21). `comprobar_hipotesis_young` verifica las hipótesis. `seleccionar_omega_sor` usa Young si se cumplen y, si no, un barrido. `seleccionar_omega_ssor` parte de la semilla amortiguada. Cada resultado devuelve `omega_sugerido`, `omega_efectivo` y `estrategia`. Conectado a la Capa 2 (commit `2a41ce3`): con `omega: null`, `POST /solucion` pide el ω a la Capa 4 y registra el sugerido y el efectivo; un número es una selección manual. **Pendiente:** la curva de iteraciones contra ω (M5) y aplicar la selección automática en `/simular`, donde ω sigue siendo manual.
- **Objetivo:** proponer un ω candidato con hipótesis explícitas y, si no se pueden justificar, usar un barrido medido.
- **Dependencias:** M5.
- **Componentes afectados:** Capa 4, Capa 2.
- **Criterios de aceptación:**
  - la fórmula de Young se usa solo si se cumplen sus hipótesis (ordenación consistente/propiedad A, autovalores reales de Jacobi, \(\rho<1\));
  - se documenta el ω sugerido, el ω efectivo y el motivo;
  - la estimación es dispersa y sin NumPy en producción;
  - el modo automático no cambia el comportamiento de las ejecuciones manuales.

> Fórmulas de referencia, implementadas en `seleccion_omega.py`:
>
> \[
> B_J = I - D^{-1}G,\qquad
> \omega_Y = \frac{2}{1+\sqrt{1-\rho(B_J)^2}}.
> \]
>
> Para SSOR, una semilla amortiguada posible es
>
> \[
> \omega_{\text{semilla}} = 1 + \alpha(\omega_{SOR}-1),\qquad \alpha=0.5.
> \]
>
> La semilla no es un teorema ni un ajuste adaptativo del barrido.

---

## Validación y casos de estudio

### V1. Montaje físico experimental

- **Estado actual:** pendiente. No hay evidencia de un montaje físico en el repositorio. La vista Validación ya reserva el lugar de la foto (`frontend/public/validacion/montaje_3x3.jpg`), que todavía no existe.
- **Objetivo:** construir la malla 3×3 nominal y medir los nueve potenciales respecto a GND.
- **Dependencias:** componentes físicos, instrumentos, protocolo de medición.
- **Componentes afectados:** documentación, datos, validación.
- **Criterios de aceptación:**
  - se registra el circuito realmente montado, las resistencias y la fuente;
  - se mide cada nodo con fecha e instrumento;
  - se guarda una fotografía del montaje;
  - los datos se separan de los resultados simulados.

### V2. Registro de mediciones reales

- **Estado actual:** formato listo y datos pendientes. La plantilla `datos/mediciones_3x3.csv` está versionada sin valores, y su formato se describe en [`formato_mediciones.md`](formato_mediciones.md) (PR #28). La Capa 3 la lee con `leer_mediciones_csv`. Faltan las nueve lecturas del montaje, el instrumento, la fecha y la incertidumbre.
- **Objetivo:** conservar las mediciones en un CSV independiente y trazable.
- **Dependencias:** V1.
- **Componentes afectados:** `datos/`, documentación.
- **Criterios de aceptación:**
  - una fila por nodo con potencial medido, incertidumbre y unidades;
  - se registran fecha, instrumento y condiciones;
  - el archivo no se confunde con el CSV de resultados de la API.

### V3. Comparación entre resultados teóricos, numéricos y experimentales

- **Estado actual:** parcial. La Capa 5 (`capa5_servicios/validacion.py`, `comparar_mediciones`, PR #28) ya calcula el error firmado, el absoluto y el relativo (este último se omite por debajo del umbral), con media y máximo. La vista `frontend/src/views/Validacion/Validacion.tsx` está implementada (PR #29) y muestra *pendiente* sin datos. `POST /validacion` existe (Capa 2, commit `2a41ce3`) y devuelve `{metadatos, comparacion}`. **Pendiente:** los datos de V2.
- **Objetivo:** comparar la solución calculada con la medición física.
- **Dependencias:** V1, V2, solver.
- **Componentes afectados:** Capa 2 (posible endpoint), Capa 5 (métricas), Capa 1 (vista).
- **Criterios de aceptación:**
  - se calcula error firmado \(V_{sim}-V_{med}\) y error absoluto por nodo;
  - se informa máximo y promedio;
  - se omite el error relativo cuando la medición es nula o demasiado pequeña;
  - se discuten las fuentes de discrepancia.

### V4. Casos de estudio de aplicación

- **Estado actual:** parcial. La vista `frontend/src/views/CasosReales/CasosReales.tsx` está implementada (PR #30). Resuelve cada caso con `POST /malla` o con su netlist, y muestra el mapa y el veredicto con los mismos parámetros. **Pendiente:** definir los tres escenarios (tamaño, nodo de falla y densidad) y la justificación del límite en `frontend/src/datos/casos_estudio.json`, que hoy tiene los tres huecos vacíos.
- **Objetivo:** definir al menos tres escenarios comparables.
- **Dependencias:** generador de mallas, solver, criterio de aceptación.
- **Componentes afectados:** datos, Capa 1, documentación.
- **Criterios de aceptación:**
  - cada escenario define tamaño, ubicación de falla y densidad;
  - los resultados son reproducibles;
  - se presenta mapa de calor y veredicto;
  - se explica el límite usado.

### V5. Evaluación de las limitaciones del modelo resistivo

- **Estado actual:** las limitaciones están documentadas, pero no se ha realizado una evaluación experimental.
- **Objetivo:** cuantificar en qué medida el modelo resistivo explica lo observado.
- **Dependencias:** V1–V4.
- **Componentes afectados:** documentación, análisis.
- **Criterios de aceptación:**
  - se identifican las fuentes de discrepancia (tolerancia de resistencias, fuente, contactos, instrumento, discretización);
  - se reporta el error dentro de una discrepancia acotada;
  - se explicita que el modelo no certifica IEEE Std 80.

---

## Otros pendientes identificados

### O1. Endpoint `/veredicto`

- **Estado actual:** no existe. El veredicto se calcula dentro de `POST /simular`.
- **Objetivo:** exponer el veredicto de forma independiente si el producto lo requiere.
- **Dependencias:** contrato de API.
- **Componentes afectados:** Capa 2, Capa 5.
- **Criterios de aceptación:** respuesta compatible con el veredicto actual; pruebas de contrato; no duplicar la lógica.

### O2. Endpoint `/validacion`

- **Estado actual:** implementado (Capa 2, commit `2a41ce3`). `POST /validacion` acepta `{netlist, mediciones_csv, metodo, omega, tolerancia, max_iteraciones}`, resuelve con el método pedido, lee el CSV de mediciones y responde `{metadatos, comparacion}`. Un `ErrorMediciones` devuelve 422 `{campo: "mediciones", linea, mensaje}`, igual que `ErrorNetlist`. El detalle está en [`formato_mediciones.md`](formato_mediciones.md) §4.
- **Objetivo:** comparar potenciales simulados con mediciones.
- **Dependencias:** V2, V3.
- **Componentes afectados:** Capa 2, Capa 5, Capa 1.
- **Criterios de aceptación:** error por nodo, máximo y promedio; mediciones separadas de resultados calculados.

### O3. Importación y exportación de archivos `.net` o `.txt`

- **Estado actual:** implementado en el Inicio (PR #26) con los botones «Importar .net / .txt» y «Guardar .net». Una netlist inválida no reemplaza la vigente. Ejemplo: `datos/red_irregular.net`.
- **Objetivo:** importar/exportar netlists recuperables.
- **Dependencias:** parser existente.
- **Componentes afectados:** Capa 1, Capa 2.
- **Criterios de aceptación:** una netlist válida se importa, descarga y reimporta conservando componentes, valores y conexiones; una inválida no reemplaza el circuito vigente.

### O4. Exportación PNG de la gráfica de convergencia

- **Estado actual:** implementada (PR #27). El botón «Descargar PNG» guarda la curva de convergencia mostrada, con su título, sobre fondo blanco.
- **Objetivo:** descargar la gráfica como imagen.
- **Dependencias:** componente de gráfica.
- **Componentes afectados:** Capa 1.
- **Criterios de aceptación:** la imagen corresponde a los datos mostrados y conserva título, ejes y leyenda.

### O5. Integración con Tinkercad

- **Estado actual:** parcial. Solo existe un enlace externo opcional para la 3×3 canónica si se configura `VITE_TINKERCAD_3X3_URL`. No hay iframe ni importación de circuitos.
- **Objetivo:** definir si se desea una integración real o mantener solo el enlace.
- **Dependencias:** decisión de producto.
- **Componentes afectados:** Capa 1.
- **Criterios de aceptación:** si se implementa, se documenta el alcance y no se presenta como simulación propia.

### O6. Automatización de pruebas y CI

- **Estado actual:** no hay workflows de GitHub Actions en el repositorio. Las pruebas del backend se ejecutan localmente; el frontend tiene pruebas `.mjs` y `npm run build`, pero `package.json` no define un script `test`.
- **Objetivo:** ejecutar pruebas automáticamente en cada PR.
- **Dependencias:** decisión de infraestructura.
- **Componentes afectados:** CI, documentación.
- **Criterios de aceptación:** build y pruebas del backend/frontend se ejecutan en CI; un fallo bloquea la integración.

### O7. Manual de usuario y guía de demostración

- **Estado actual:** implementado en [`manual_usuario.md`](manual_usuario.md) (PR #31), con instalación, recorrido de las vistas, lectura del semáforo, limitaciones y la lista de pruebas de interfaz UI-01…UI-20. **Pendiente:** repetir esas pruebas con los datos de V1, V2 y V4, porque `POST /solucion` y `POST /validacion` ya existen.
- **Objetivo:** permitir que una persona sin formación reproduzca la demo y lea los resultados.
- **Dependencias:** funcionalidades estables.
- **Componentes afectados:** documentación.
- **Criterios de aceptación:** instalación desde cero, recorrido de las vistas, lectura del semáforo y limitaciones explicadas.

---

## Resumen de estado al cierre del Sprint 3

| Entrada | Estado | Qué falta |
| --- | --- | --- |
| A1, A2, A5 | Implementadas y expuestas | `POST /solucion` publica los equivalentes (A1, A2) y usa las netlists candidatas (A5). |
| A3, A4, A6, A7, A8 | Implementadas y orquestadas por `POST /solucion` (Capa 2) | La elección manual de terminales en la interfaz (A3), las alternativas B y C (contrato §7.6 punto 4) y los límites físicos de la ficha de aceptación (contrato §7.6 punto 2, hoy `null`). |
| M1–M4 | Contrato preliminar de traza, sin conectar | Instrumentar SOR (Capa 4) y conectar la traza (Capa 2). |
| M5, M6 | Selección de ω implementada en la Capa 4 y conectada a `POST /solucion` vía `omega: null` | La curva de iteraciones contra ω y el uso automático desde `/simular`, donde ω sigue manual. |
| V1, V2 | Formato y plantilla listos | Montaje, foto y nueve mediciones. |
| V3, O2 | Capa 5, vista y `POST /validacion` (Capa 2) implementados | Los datos de V2, sin los que la comparación queda en *pendiente*. |
| V4 | Vista implementada | Tres escenarios y justificación del límite en `casos_estudio.json`. |
| V5 | Pendiente | Depende de V1–V4. |
| O1, O5, O6 | Sin cambios | Según la decisión de producto o de infraestructura. |
| O3, O4, O7 | Implementadas | Repetir las pruebas UI del manual con la API completa. |

## Resumen de prioridades

| Prioridad | Funcionalidades |
| --- | --- |
| Alta | A1–A8: Thévenin, Norton, selección de nodos, propuestas, netlists modificadas, simulación de alternativas, comparación y visualización. |
| Media | M1–M6: traza SOR, asociación con ecuaciones, antes/después, vecinos, evaluación y ajuste de ω. |
| Validación y casos | V1–V5: montaje, mediciones, comparación, casos de estudio y limitaciones del modelo. |
| Otros | O1–O7: endpoints adicionales, importación/exportación, PNG, Tinkercad, CI y manual. |

## Documentos relacionados

- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): diseño del módulo futuro.
- [`modelo_matematico.md`](modelo_matematico.md): fundamentos de Thévenin, Norton y ω.
- [`contrato_api.md`](contrato_api.md): contrato vigente y traza futura.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): alcance del diagnóstico actual.

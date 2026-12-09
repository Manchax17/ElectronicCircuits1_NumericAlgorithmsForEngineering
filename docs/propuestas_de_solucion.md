# Propuestas de solución

> **ESTADO AL 8 DE DICIEMBRE DE 2026: PIEZAS IMPLEMENTADAS, ENDPOINT PENDIENTE.**
>
> Las capas 3, 4 y 5 y la vista Solución ya implementan el módulo para la alternativa de drenaje (A), según el contrato de [`contrato_api.md`](contrato_api.md) §7 (PR #19–#25). **Falta la ruta `POST /solucion` en la Capa 2.** Hasta que exista, la aplicación no genera propuestas con datos reales: la vista Solución lo avisa y, solo en desarrollo, ofrece el ejemplo 3×3 de §10. El estado por componente está en §12.

## 1. Objetivo del módulo

Transformar GroundSafe Analytics de una herramienta exclusivamente diagnóstica en una herramienta de apoyo a la toma de decisiones de ingeniería. El módulo deberá:

1. identificar los nodos críticos de la simulación original;
2. obtener el equivalente de Thévenin/Norton de la red vista desde los terminales de interés;
3. proponer modificaciones eléctricas representables en el modelo resistivo;
4. generar una netlist modificada por propuesta;
5. simular la alternativa con los métodos existentes;
6. comparar cuantitativamente el estado original y el modificado;
7. presentar la comparación y una justificación de la alternativa recomendada.

La funcionalidad es académica. No certifica seguridad eléctrica ni reemplaza un estudio de puesta a tierra.

## 2. Identificación de nodos críticos

A partir de los resultados de `POST /simular`:

- seleccionar los nodos cuyo `estado` sea `alerta` o `peligro`;
- registrar `nodo`, `potencial_V`, `porcentaje_limite`, `estado` y `color`;
- registrar sus conexiones (enlaces y fugas) y las resistencias asociadas;
- registrar su posición dentro de la malla cuando exista `.malla`;
- conservar el límite y los parámetros del método usados en la simulación original.

La Capa 5 implementa esta selección en `nodos_criticos` (`capa5_servicios/solucion.py`), que ordena los nodos por \(|V|\) de mayor a menor. Por defecto, el terminal \(a\) es el nodo de mayor \(|V|\) y \(b\) es GND (contrato §7.2).

## 3. Obtención del equivalente de Thévenin

Para un nodo crítico o un par de terminales seleccionados \(a\) y \(b\):

1. **Tensión de circuito abierto.** Resolver la red original con los métodos existentes y calcular
   \[
   V_{Th}=V_a-V_b.
   \]
   No se agrega una carga entre los terminales.
2. **Resistencia equivalente.** Desactivar las fuentes independientes:
   - fuentes de tensión a 0 V, conservando su resistencia en serie;
   - fuentes de corriente a 0 A.
   
   Inyectar una corriente de prueba \(I_{test}\) entre \(a\) y \(b\), resolver el sistema con la misma matriz de conductancias y calcular
   \[
   R_{Th}=\frac{V_a-V_b}{I_{test}}.
   \]
3. **Representación.** Expresar la red como una fuente \(V_{Th}\) en serie con \(R_{Th}\).

Para un sistema resistivo lineal, el cálculo puede aprovechar la matriz de conductancias y los métodos numéricos existentes. **No se debe calcular explícitamente la inversa completa de la matriz**: basta con resolver sistemas lineales adicionales con el mismo solver.

## 4. Obtención del equivalente de Norton

A partir del equivalente de Thévenin, y siempre que \(R_{Th}>0\):

\[
I_N=\frac{V_{Th}}{R_{Th}},
\qquad
R_N=R_{Th}.
\]

La red se representa como una fuente de corriente \(I_N\) en paralelo con \(R_N\). Norton y Thévenin son dos formas equivalentes de la misma red lineal; **no son soluciones físicas por sí mismos** ni reducen el potencial de la malla.

## 5. Generación de propuestas correctivas

El módulo deberá estudiar modificaciones eléctricas representables en el modelo resistivo actual:

- añadir caminos resistivos hacia tierra;
- reducir la resistencia equivalente de determinadas conexiones a tierra;
- añadir conexiones entre nodos;
- modificar resistencias de interconexión;
- incrementar la densidad de la malla;
- representar la incorporación de electrodos adicionales como resistencias o nodos nuevos.

Cada propuesta deberá incluir, como mínimo:

| Campo | Contenido |
| --- | --- |
| Problema identificado | Nodo o región en alerta/peligro y su potencial. |
| Nodo o región afectada | Índices 0-based y posición en la malla. |
| Modificación propuesta | Componente añadido, eliminado o modificado. |
| Justificación matemática | Efecto esperado sobre `G` y `b`. |
| Parámetros eléctricos modificados | Resistencias, conductancias o fuentes. |
| Resultado estimado | Potencial esperado o criterio de mejora. |
| Limitaciones | Qué no modela la propuesta y qué validación requiere. |

Norton y Thévenin se usarán como herramientas de análisis, no como sustitutos de una modificación física del circuito.

## 6. Generación de una netlist modificada

Cada propuesta deberá representarse mediante una nueva netlist:

- la netlist original se conserva sin modificaciones;
- la nueva netlist se construye en el mismo formato de [`formato_netlist.md`](formato_netlist.md);
- la nueva netlist pasa por las validaciones existentes antes de simular;
- se registra el cambio exacto (por ejemplo, `R22 5 0 470`);
- si la propuesta añade nodos, se respeta la numeración consecutiva y el camino a tierra.

## 7. Nueva simulación

La alternativa se resolverá con los métodos existentes (Jacobi, Gauss-Seidel, SOR o SSOR). **No se crearán nuevos métodos de resolución innecesariamente.**

Antes de aceptar una alternativa se debe comprobar:

- que el solver converge (`convergio = true`);
- que el residual es aceptable para la tolerancia y el máximo de iteraciones usados;
- que la netlist modificada es válida;
- que el resultado es comparable con el original (mismo límite, misma tolerancia y mismos criterios).

## 8. Comparación de resultados

La comparación deberá incluir, como mínimo:

- potencial máximo de la malla;
- potencial de los nodos afectados;
- cantidad de nodos seguros, en alerta y en peligro;
- reducción porcentual del potencial;
- diferencias de potencial entre nodos, cuando corresponda;
- convergencia y residual;
- cantidad de modificaciones realizadas;
- trabajo equivalente o iteraciones, si se compara el costo.

La comparación debe verificar **toda la malla**, no únicamente el nodo sobre el que se aplicó la modificación. Una mejora local puede empeorar otra zona.

## 9. Presentación de soluciones al usuario

La vista `frontend/src/views/Solucion.tsx` (PR #25) se abre desde Simulación con **Proponer solución**. Muestra:

- problema detectado;
- equivalente de Thévenin;
- equivalente de Norton;
- propuestas correctivas;
- circuito original y circuito modificado;
- mapa de calor original y mapa de calor modificado;
- comparación cuantitativa;
- justificación de la alternativa recomendada.

La vista separa lo calculado (simulación de la malla completa) de lo estimado (Thévenin). No declara válida una candidata que no convergió o que no cumple el criterio. También resalta la rama nueva en el banco virtual y permite descargar la netlist de cada candidata.

## 10. Ejemplo numérico de referencia

El siguiente ejemplo ilustra el enfoque. Se obtuvo manualmente con el solver existente sobre la malla 3×3 de `datos/malla_3x3.json`, con fuente de 5 V + 220 Ω, falla en el nodo 4, \(\omega=1.6\), tolerancia `1e-8` y límite didáctico de 4 V. **No es una medición física.**

Con las reglas del contrato §7.5, la Capa 5 obtiene \(R_{Th} = 188.72\ \Omega\) y \(R_d \approx 555\ \Omega\), y propone 560, 470 y 390 Ω. El ejemplo de desarrollo de la vista Solución (`frontend/src/datos/solucion_ejemplo.json`, generado con `datos/generar_solucion_ejemplo.py`) recomienda A-470, rechaza A-560 y acepta A-390, en coherencia con la tabla.

| Variante simulada | Máximo respecto a GND | Seguro / alerta / peligro |
| --- | ---: | ---: |
| Inicial, sin drenaje adicional | 4.289 V | 0 / 8 / 1 |
| Rama de 1 kΩ desde el nodo de falla a GND | 3.608 V | 8 / 1 / 0 |
| Rama de 560 Ω desde el mismo nodo a GND | 3.208 V | 8 / 1 / 0 |
| Rama de 470 Ω desde el mismo nodo a GND | 3.060 V | 9 / 0 / 0 |

En este conjunto, solo la rama de 470 Ω dejó todos los nodos por debajo del 80 % del límite. En la netlist sería `R22 5 0 470`; el nodo 5 equivale al índice 4 de la API. La fuente `V1 5 0 5 220` no se modifica: conserva su transformación local a Norton.

Este ejemplo muestra que una modificación resistiva puede reducir el potencial máximo, pero no demuestra que la instalación sea segura ni que la tensión de paso o de contacto quede dentro de un límite normativo.

## 11. Limitaciones

- Las propuestas son alternativas de simulación académica.
- Una reducción del potencial nodal no garantiza automáticamente una reducción suficiente de las tensiones de paso y contacto.
- La aplicación real de las modificaciones requiere parámetros físicos adicionales, validación experimental y evaluación conforme a las normas de seguridad eléctrica aplicables.
- El modelo actual no incluye resistividad del terreno, estratificación, geometría tridimensional ni régimen transitorio.
- El equivalente de Thévenin/Norton es válido solo para redes lineales resistivas con fuentes independientes.
- La selección de la “mejor” propuesta requiere un criterio explícito del usuario o del docente: no existe un óptimo universal.

## 12. Dependencias y estado

| Componente | Capa | Estado al 8-dic-2026 |
| --- | --- | --- |
| Nodos críticos | 5 | Implementado: `nodos_criticos` en `capa5_servicios/solucion.py` (PR #24). |
| Equivalente de Thévenin de la red | 4 | Implementado: `equivalente_thevenin` en `capa4_metodos/equivalentes.py` (PR #19). |
| Equivalente de Norton de la red | 4 | Implementado: `equivalente_norton` (PR #19). |
| Generación de propuestas | 5 | Implementado para el drenaje (A): `sugerir_valores_drenaje` da valores E12 a partir de \(R_{Th}\) (PR #24). B y C dependen del acuerdo de §7.6. |
| Netlist modificada | 3 | Implementado: `candidata_rama` y `candidatas_drenaje` en `capa3_traduccion/candidatas.py` (PR #23). Admite drenaje (A) e interconexión (B), deja la original intacta, registra el cambio y valida con `leer_netlist`. |
| Estimación y verificación local de la rama | 4 | Implementado: `estimar_rama` y `verificar_rama` en `capa4_metodos/modificaciones.py` (PR #20). |
| Evaluación, criterios y selección | 5 | Implementado: `evaluar_candidata`, `seleccionar` y `advertencias` (PR #24). |
| Visualización de soluciones | 1 | Implementada: `frontend/src/views/Solucion.tsx` (PR #25). |
| **Orquestación y ruta `POST /solucion`** | **2** | **Pendiente.** Debe simular la original y cada candidata con los mismos parámetros y unir los bloques según §7.3. |
| Puntos abiertos del contrato (§7.6) | 2 y 5 | Pendiente de acuerdo: ruta, umbral del residual, límites físicos, verificación por netlist y alcance de B y C. |

La implementación deberá respetar el desacoplamiento de capas descrito en [`arquitectura.md`](arquitectura.md) y el contrato de [`contrato_api.md`](contrato_api.md).

## 13. Documentos relacionados

- [`diagnostico_electrico.md`](diagnostico_electrico.md): diagnóstico actual.
- [`modelo_matematico.md`](modelo_matematico.md): Thévenin, Norton y métodos numéricos.
- [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md): inventario y prioridades.
- [`formato_netlist.md`](formato_netlist.md): formato de las netlists modificadas.

# Contrato de API

Este documento describe el contrato vigente entre la Capa 1 (frontend), la Capa 2 (control) y las capas internas. La API no cambia como consecuencia de la reorganización documental: los endpoints, payloads y códigos de error aquí descritos son los que implementa el código actual.

## 1. Convenciones comunes

- **Índices 0-based** en todos los payloads (`nodo_falla`, `potenciales`, `nodos`, `enlaces`, `ecuaciones`, `trayectoria`). En una malla 3×3 van de 0 a 8.
- La netlist se escribe con nodos `1..N` y `0` para tierra. La Capa 3 traduce a índices 0-based.
- **Unidades:** potenciales en voltios (V), corrientes en amperios (A) y conductancias en siemens (S). La estructura de la interfaz expresa las ecuaciones en milivoltios y miliamperios (`mS`, `mA`).
- **Tiempo:** `tiempo_s` en segundos (`float`).
- **Convergencia:** `historial` es `list[float]` con la variación `max|V^(k+1) − V^k|` de cada iteración. No existe `historial_error`.
- **Residual:** `residual_max = ‖b − G·V‖∞`, calculado al final por la Capa 4. Es una magnitud distinta de la variación por iteración.
- **Semáforo:** `seguro` (|V| < 80 % del límite, `#22C55E`), `alerta` (80 % ≤ |V| ≤ 100 %, `#EAB308`), `peligro` (|V| > 100 %, `#EF4444`).
- **Parámetros físicos unificados:** enlaces de 1 kΩ, fugas de 10 kΩ y fuente de falla de 5 V con 220 Ω en serie.
- **Límite por defecto:** `limite_v = 4.0 V`. Es un valor didáctico configurable, no un umbral normativo.

## 2. Endpoints

| Método | Ruta | Función |
| --- | --- | --- |
| `GET` | `/health` | Estado del servicio. |
| `GET` | `/parametros` | Valores por defecto y parámetros físicos. |
| `POST` | `/malla` | Genera una netlist rectangular y su estructura. |
| `POST` | `/netlist` | Valida una netlist y devuelve su estructura. |
| `POST` | `/simular` | Resuelve con un método y devuelve resultados. |
| `POST` | `/comparar` | Ejecuta los cuatro métodos y los compara. |
| `POST` | `/exportar` | Devuelve un CSV de resultados. |
| `POST` | `/solucion` | **Borrador (§7), no implementado.** Genera y evalúa alternativas correctivas. |

### 2.1 Errores: HTTP 422

Toda entrada inválida responde **422** con mensajes en español, uno por campo:

```json
{
  "detail": "El número máximo de iteraciones debe ser un entero mayor o igual a 1.",
  "errores": [
    {"campo": "max_iteraciones", "mensaje": "El número máximo de iteraciones debe ser un entero mayor o igual a 1."},
    {"campo": "omega", "mensaje": "El factor de relajación ω debe estar en el intervalo abierto (0, 2)."}
  ]
}
```

| Campo | Se rechaza si |
| --- | --- |
| `max_iteraciones` | no es entero, `< 1` o `> 100000` |
| `tolerancia` | `≤ 0` o no es un número finito |
| `omega` | fuera de `(0, 2)` (se valida siempre, aunque Jacobi y Gauss-Seidel lo ignoren) |
| `metodo` | no es `jacobi`, `gauss_seidel`, `sor` ni `ssor` |
| `limite_v` | `≤ 0` o no es un número finito |
| `nodo_falla` | fuera de `0 … n−1` |
| `filas`, `columnas` | fuera de `1 … 50` |
| `netlist` | vacía o con errores de formato (el error trae `linea`) |

Los errores de dominio de las capas 3–5 también se traducen a 422. Un error de netlist incluye `linea` cuando el problema es localizable.

### 2.2 `GET /health`

```json
{"status": "ok"}
```

### 2.3 `GET /parametros`

Devuelve los valores por defecto de la interfaz:

- `metodos`: lista de métodos con `clave`, `nombre` y `usa_omega`.
- `metodo` (`"sor"`), `tolerancia` (`1e-8`), `omega` (`1.6`), `max_iteraciones` (`10000`), `limite_v` (`4.0`).
- `semaforo`: umbrales y colores.
- `fisicos`: `r_enlace_ohm`, `r_fuga_ohm`, `fuente_v`, `r_serie_ohm`.
- `mallas`: predefinidas 3×3, 10×10, 20×20 y 50×50.

### 2.4 `POST /malla`

Genera la netlist de una malla con los parámetros unificados.

```json
{"filas": 3, "columnas": 3, "nodo_falla": 4}
```

- `filas` y `columnas` deben ser enteros entre 1 y 50.
- `nodo_falla` es opcional y 0-based; por defecto se usa el nodo central.
- Respuesta: `{"netlist": "...", "estructura": {...}}`.

### 2.5 `POST /netlist`

Valida una netlist escrita por el usuario y devuelve su `estructura`:

```json
{
  "n": 9, "filas": 3, "columnas": 3, "separacion_m": null, "nodo_falla": 4,
  "enlaces": [{"nombre": "R1", "a": 0, "b": 1, "ohmios": 1000.0, "linea": 3}],
  "fugas": [{"nombre": "R13", "nodo": 0, "ohmios": 10000.0, "linea": 15}],
  "fuentes": [{"nombre": "V1", "tipo": "V", "nodo": 4, "nodo_negativo": null, "voltios": 5.0,
               "ohmios_serie": 220.0, "amperios": 0.022727, "linea": 24}],
  "ecuaciones": [{"nodo": 4, "diagonal_mS": 8.6455, "terminos": [{"nodo": 1, "g_mS": -1.0}],
                  "b_mA": 22.7273, "texto": "8.6455·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA"}]
}
```

(Listas recortadas.) `nodo_negativo: null` significa tierra. `filas`, `columnas` y `separacion_m` son `null` si la netlist no declara `.malla`.

### 2.6 `POST /simular`

```json
{"netlist": "...", "metodo": "sor", "omega": null, "tolerancia": 1e-8, "max_iteraciones": 10000, "limite_v": 4.0}
```

`omega` elige cómo se selecciona el factor de relajación de SOR y SSOR:

- `null` (por defecto): lo sugiere la heurística de la Capa 4 sobre la matriz de la malla. La heurística usa un presupuesto de barrido reducido para el camino interactivo (1 500 iteraciones y un refinamiento, en lugar de 5 000 y tres) porque el costo dominante en 50×50 es la estimación del radio espectral, no el barrido.
- Un número en (0, 2): se usa tal cual, sin ejecutar la heurística, igual que antes de la selección automática.
- Jacobi y Gauss-Seidel no usan ω: el valor se ignora.

Respuesta:

| Campo | Tipo | Contenido |
| --- | --- | --- |
| `metodo`, `nombre` | `str` | Clave y nombre del método |
| `omega` | `float \| null` | ω efectivo; `null` para Jacobi y Gauss-Seidel |
| `omega_sugerido` | `float \| null` | ω que propone la Capa 4; `null` si no se ejecutó la heurística (ω manual) o el método no usa ω |
| `omega_efectivo` | `float \| null` | ω con el que se resolvió; en el Modo Demo, el del dataset |
| `estrategia_omega` | `str \| null` | `young`, `barrido` o `semilla_ssor` (heurística), `manual` (ω de la petición), `demo` (dataset precalculado), `null` si el método no usa ω |
| `convergio` | `bool` | Si alcanzó la tolerancia |
| `iteraciones` | `int` | Iteraciones realizadas |
| `trabajo_equivalente` | `int` | Barridos (SSOR = 2 × iteraciones) |
| `residual_max` | `float` | `‖b − G·V‖∞` |
| `tiempo_s` | `float` | Tiempo del método en segundos |
| `historial` | `list[float]` | Variación máxima por iteración |
| `tolerancia`, `max_iteraciones`, `limite_v` | numéricos | Parámetros efectivos usados |
| `potenciales` | `list[float]` | V por nodo, 0-based |
| `nodos` | `list` | `{nodo, potencial_V, porcentaje_limite, estado, color}` |
| `veredicto` | `object` | Peor estado de la malla, mensaje y conteo por estado |
| `estructura` | `object` | Igual que `POST /netlist` |
| `trayectoria` | `list \| null` | `{iteracion, potenciales}` para el paso a paso (solo mallas de hasta 100 nodos) |
| `modo_demo` | `bool` | `true` si se sirvió del dataset precalculado |

**Modo Demo:** la malla 50×50 precalculada se sirve del dataset cuando coinciden la netlist, la tolerancia, el máximo de iteraciones y el ω consultado (en modo automático se consulta con 1,6, el ω del dataset). El método puede variar (se elige su fila del dataset), `limite_v` se aplica al clasificar y la heurística no se ejecuta: `omega_sugerido` es `null`, `omega_efectivo` el del dataset y `estrategia_omega` vale `demo`.

### 2.7 `POST /comparar`

```json
{"netlist": "...", "omega": null, "tolerancia": 1e-8, "max_iteraciones": 10000}
```

Ejecuta los cuatro métodos delegando en el comparador de la Capa 4 (`comparar_metodos`). No hay un comparador paralelo: `omega: null` (por defecto) hace que SOR y SSOR seleccionen su propio ω con la misma heurística que `/simular`, y un número se usa tal cual en ambos. Respuesta:

- `n`, `omega`, `tolerancia`, `max_iteraciones` y `residual_admisible`: parámetros efectivos de la comparación. `omega` es el de la petición (`null` en modo automático) y `residual_admisible` el umbral del criterio de validez (`1e-6 · max|b|`).
- `resultados`: una fila por método con `metodo`, `nombre`, `omega`, `omega_sugerido`, `omega_efectivo`, `estrategia_omega`, `convergio`, `iteraciones`, `trabajo_equivalente`, `residual_max`, `tiempo_s` (mediana de las repeticiones) e `historial`. Cada fila repite además, con el nombre que usa la Capa 4, `barridos` (igual a `trabajo_equivalente`), `tiempo_mediano_s` (igual a `tiempo_s`), `tiempo_seleccion_omega_s` y `tiempo_total_s`: el costo de elegir ω se informa aparte del de resolver y vale `null` en Jacobi y Gauss-Seidel, que no lo buscan; `tiempo_total_s` es `tiempo_mediano_s + tiempo_seleccion_omega_s` (sin el costo de selección cuando ese costo no se midió), de modo que el criterio de tiempo total queda auditable. SOR y SSOR pueden informar **ω distintos** en la misma corrida: el valor de cada uno está en su fila.
- `series`: `{metodo: {"x": [...], "y": [...]}}`. Los valores ≤ 0 o no finitos se sustituyen por un piso positivo (`1e-16`) para que la escala logarítmica no tenga huecos; si hay más de 600 puntos, se submuestrea. Sale del `historial` de cada fila.
- `mejor`: método convergente con residual máximo `≤ residual_admisible` y menor número de barridos; en empate, menor tiempo mediano. `null` si ninguno cumple. Es el **criterio principal** del comparador, no el de una sola corrida.
- `razon`: texto en español del comparador que justifica `mejor` con sus números (barridos, tiempo mediano y desempate). Si `mejor` es `null`, explica que ningún método cumplió el criterio.
- `criterio_principal`: texto que documenta el criterio que decide `mejor` (convergencia con residual admisible, luego barridos equivalentes y, en empate, tiempo mediano) y aclara que los cuatro criterios de lectura no lo reemplazan.
- `criterios`: los cuatro ganadores de **lectura académica**, calculados entre los métodos convergentes con residual admisible. Claves en este orden: `iteraciones` (menos iteraciones), `barridos` (menos barridos equivalentes), `tiempo_resolucion` (menor `tiempo_mediano_s`) y `tiempo_total` (menor `tiempo_total_s`, que incluye la selección de ω). Cada uno es `{"etiqueta": str, "metodo": str | null, "valor": number | null}` con el valor que lo decide; los empates se resuelven por el orden de los métodos. **Pueden dar ganadores distintos entre sí y distintos de `mejor`**: por ejemplo el método de menos iteraciones no tiene por qué ser el de menor tiempo total, porque su selección de ω cuesta más. No modifican `mejor`.
- `conclusion`: texto en español de la Capa 4. Distingue, por método, iteraciones, barridos equivalentes, residual máximo con su convergencia, tiempo de resolución y, en SOR y SSOR, **ω efectivo propio**, tiempo de selección de ω y tiempo total. El ω se presenta como sugerencia —bajo las hipótesis de Young, como resultado de un barrido medido, como semilla de SSOR, como valor manual o como el valor del dataset—, nunca como óptimo global.
- `modo_demo`: `true` si se sirvió del dataset precalculado.

**Presupuesto de ω.** El barrido de la heurística se ejecuta con el presupuesto interactivo reducido (1 500 iteraciones y un refinamiento) para no sumar segundos a la respuesta; la biblioteca conserva 5 000 y tres refinamientos. En las mallas 3×3, 10×10 y 20×20 medidas, el ω elegido con ese presupuesto coincide con el del barrido completo.

**Modo Demo:** si la netlist es la malla 50×50 con falla en el centro (misma huella que `datos/demo_50x50.json`) y coinciden tolerancia y máximo de iteraciones, la respuesta sale de los resultados precalculados (`modo_demo: true`, respuesta de milisegundos). El atajo se evalúa **antes** del comparador y también en modo automático: el dataset se calculó con ω = 1,6 y así se informa (`omega_efectivo: 1.6`, `estrategia_omega: "demo"`), porque recalcular la heurística en 2 500 nodos cuesta más de diez segundos. El dataset no guarda la razón ni el costo de selección de ω, así que `razon` se redacta con los barridos y el tiempo precalculado, `tiempo_seleccion_omega_s` es `null`, `tiempo_total_s` es igual a `tiempo_mediano_s` (no se le suma una selección que no se midió) y la conclusión lo dice explícitamente en lugar de inventar ese costo. Los cuatro `criterios` se informan igual, con `tiempo_total` igual al tiempo de resolución por la misma razón. `barridos` y `tiempo_mediano_s` se repiten desde `trabajo_equivalente` y `tiempo_s`. `residual_admisible` se calcula con `max|b|` de la netlist pedida. Fuera del dataset (otra netlist, otra tolerancia, otro máximo u ω distinto de 1,6) se ejecuta el cálculo completo: en 50×50 medido, ~19 s dominados por la selección de ω, no por las iteraciones.

### 2.8 `POST /exportar`

Recibe `potenciales`, `limite_v` y las métricas del método (`metodo`, `omega`, `iteraciones`, `convergio`, `residual_max`, `tiempo_s`). Devuelve `text/csv` con las columnas:

```text
nodo_0based, potencial_V, porcentaje_limite, estado_semaforo, limite_V,
metodo, omega, iteraciones, convergio, residual_max, tiempo_s
```

El CSV contiene resultados calculados; no contiene mediciones físicas.

### 2.9 Referencia: malla 3×3 unificada

Con `datos/malla_3x3.json` (tolerancia `1e-8`, falla en el nodo 4, ω = 1.6):

| Método | Iteraciones | Trabajo equivalente |
| --- | ---: | ---: |
| Jacobi | 138 | 138 |
| Gauss-Seidel | 71 | 71 |
| SOR | 40 | 40 |
| SSOR | 50 | 100 |

Los potenciales de referencia son aproximadamente `3.418 V` en las esquinas, `3.588 V` en los bordes y `4.289 V` en el centro, todos respecto a tierra. Son valores calculados, no mediciones.

Las cifras 435 / 219 / 38 corresponden al fixture anterior de 1 Ω, 10 Ω y 1 A en `backend/tests/fixtures/malla_3x3.json`; se conserva para las pruebas de la Capa 4 y no debe confundirse con la malla nominal.

## 3. Formato interno disperso

La matriz se representa con la dimensión, una diagonal separada, las entradas fuera de diagonal agrupadas por fila y el vector derecho `b`. El siguiente objeto `matriz` se copia del fixture completo de la malla 3×3 en `backend/tests/fixtures/malla_3x3.json`:

```json
{
  "n": 9,
  "diagonal": [2.1, 3.1, 2.1, 3.1, 4.1, 3.1, 2.1, 3.1, 2.1],
  "vecinos": [
    [[1, -1.0], [3, -1.0]],
    [[0, -1.0], [2, -1.0], [4, -1.0]],
    [[1, -1.0], [5, -1.0]],
    [[0, -1.0], [4, -1.0], [6, -1.0]],
    [[1, -1.0], [3, -1.0], [5, -1.0], [7, -1.0]],
    [[2, -1.0], [4, -1.0], [8, -1.0]],
    [[3, -1.0], [7, -1.0]],
    [[4, -1.0], [6, -1.0], [8, -1.0]],
    [[5, -1.0], [7, -1.0]]
  ],
  "b": [0, 0, 0, 0, 1.0, 0, 0, 0, 0]
}
```

Reglas de representación:

- Los índices empiezan en 0: el nodo 1 del netlist es el índice 0.
- El nodo 0 (tierra) no es una incógnita.
- `diagonal[i]` contiene por separado el elemento `G_ii`.
- `vecinos[i]` contiene pares `[j, G_ij]`, con `j` distinto de `i`; no incluye la diagonal.
- La matriz es simétrica: si `j` está en `vecinos[i]`, entonces `i` está en `vecinos[j]` con el mismo valor.
- En este modelo resistivo, `G_ij` suele ser negativo para nodos conectados por una resistencia.
- Los pares de `vecinos` pueden llegar como listas o tuplas; la Capa 4 los trata igual.

### 3.1 Justificación de memoria

Una malla de 50×50 contiene 2500 incógnitas. En formato denso tendría 6 250 000 entradas. En formato disperso de diagonal más vecinos hay hasta 5 entradas por fila, contando la diagonal: unas 12 500 entradas en total. El formato disperso evita reservar y recorrer las entradas nulas.

## 4. Ecuaciones nodales

`POST /netlist` y `POST /simular` incluyen `estructura.ecuaciones`: una ecuación por nodo, en la forma

\[
G_{ii}V_i + \sum_{j \in \mathcal N_i} G_{ij}V_j = b_i.
\]

La interfaz la presenta multiplicada por 1000 para expresar `G` en mS y `b` en mA:

```text
8.6455·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA
```

Cada elemento de `ecuaciones` contiene:

- `nodo`: índice 0-based de la fila.
- `diagonal_mS`: `1000 · G_ii`.
- `terminos`: lista de `{nodo, g_mS}` con `j ≠ i`.
- `b_mA`: `1000 · b_i`.
- `texto`: representación legible de la ecuación.

La ecuación describe la fila que resuelve el solver; no describe por sí sola el orden interno de actualización de SOR.

## 5. Trayectorias de iteración

### 5.1 Trayectoria actualmente disponible

`POST /simular` devuelve `trayectoria` con instantáneas **después** de iteraciones completas:

```json
[
  {"iteracion": 1, "potenciales": [0.0, 0.6, 0.36]},
  {"iteracion": 2, "potenciales": [0.0, 0.696, 0.3456]}
]
```

Limitaciones verificadas en el código:

- Solo se genera para mallas de hasta **100 nodos** (`MAX_NODOS_TRAYECTORIA`).
- Se guardan como máximo **60 muestras** (`MAX_PUNTOS_TRAYECTORIA`). Si hay más iteraciones, se submuestrea de forma uniforme conservando la primera y la última.
- Puede ser `null`: en mallas de más de 100 nodos, si no hubo iteraciones o en Modo Demo.
- No se interpolan pasos ni se infiere qué voltaje de vecino se usó en cada fila.
- La implementación actual reconstruye cada instantánea resolviendo de nuevo con `max_iteraciones = k`. Es una limitación de implementación, no un contrato para el futuro.
- La variación de un nodo es `V_despues − V_antes`; no es el residual `b − G·V` ni el máximo cambio registrado al final de una iteración.

### 5.2 Traza detallada futura (pendiente)

Existe un contrato preliminar, **no conectado a la API ni al solver**:

- `backend/capa2_control/contrato_traza.py`
- `frontend/src/contratoTraza.ts`
- `frontend/src/components/EsqueletoTraza.tsx` (ranura no montada)

La futura traza describiría una actualización observada por nodo y por iteración:

| Campo | Tipo | Significado |
| --- | --- | --- |
| `iteracion` | `int` | Iteración desde 1 |
| `nodo` | `int` | Nodo 0-based; también identifica la ecuación |
| `omega` | `float` | ω suministrado/efectivo, no optimizado |
| `voltaje_antes_V` | `float` | Potencial antes de la actualización |
| `voltaje_despues_V` | `float` | Potencial después de la actualización |
| `gauss_seidel_V` | `float` | Punto Gauss-Seidel sin relajación |
| `diagonal_S` | `float` | `G_ii` en S |
| `b_A` | `float` | `b_i` en A |
| `vecinos` | `list \| null` | Vecinos usados, o `null` si no se observaron |

Cada vecino tendría `nodo`, `coeficiente_S`, `voltaje_usado_V` y `origen` (`"actual"` si ya fue actualizado en el barrido, `"anterior"` si aún no). `None` significa información no disponible; **nunca** un cero inferido de una instantánea.

El fixture `backend/tests/fixtures/esqueleto_sprint3.json` y la prueba `backend/tests/test_esqueleto_sprint3.py` conservan sus nombres internos con `sprint3`, pero se usan como caso sintético de verificación del contrato. No representan un resultado de un circuito real.

## 6. Limitaciones de almacenamiento y muestreo

- El sistema disperso evita materializar la matriz densa. Es la representación de trabajo de la Capa 4.
- La `trayectoria` actual es una lista de instantáneas, no una traza completa de actualizaciones. Su tamaño está acotado por nodos y muestras.
- El Modo Demo evita recalcular la 50×50 canónica; los tiempos incluidos son los medidos al generar el dataset.
- La API no persiste simulaciones. El CSV es el único artefacto de exportación de resultados.
- Una futura traza detallada requerirá definir límites de nodos, pasos, política de muestreo/truncamiento y pruebas de costo y fidelidad antes de activarla.

## 7. `POST /solucion` (Sprint 3)

> **ESTADO: IMPLEMENTADO.** `capa2_control/controlador.py` (`proponer_solucion`) y `capa2_control/rutas.py`. Las cinco decisiones del §7.6 quedaron acordadas y esta sección describe el comportamiento real. Las cifras del ejemplo del §7.3 siguen siendo ilustrativas: el endpoint devuelve valores calculados en vivo. Los nombres de la Capa 4 se toman de `EquivalenteRed`, `EstimacionRama` y `VerificacionRama` (PR #19 y #20).

### 7.1 Propósito

A partir de una netlist que ya se simuló, el endpoint:

1. diagnostica la red original e identifica los nodos críticos;
2. calcula el equivalente de Thévenin/Norton visto desde los terminales;
3. genera netlists candidatas con modificaciones resistivas;
4. simula cada candidata completa con los métodos existentes;
5. aplica los criterios de aceptación y recomienda una candidata, o informa que ninguna cumple.

Thévenin y Norton son **herramientas de análisis**. La solución física es la rama añadida que aparece en `cambios`.

### 7.2 Petición

```json
{
  "netlist": "...",
  "metodo": "sor",
  "omega": null,
  "tolerancia": 1e-8,
  "max_iteraciones": 10000,
  "limite_v": 4.0,
  "terminales": {"a": 4, "b": null},
  "alternativas": ["drenaje"],
  "valores_ohm": [1000, 560, 470],
  "limites": {"corriente_max_A": null, "potencia_max_W": null, "delta_v_max_V": null}
}
```

| Campo | Obligatorio | Significado |
| --- | --- | --- |
| `netlist`, `metodo`, `tolerancia`, `max_iteraciones`, `limite_v` | sí | Iguales que en `POST /simular`. Se usan los **mismos** valores para la original y para todas las candidatas. |
| `omega` | no | `null`: la Capa 4 sugiere ω. Si llega un número, es una selección manual. La respuesta registra el ω sugerido y el efectivo. |
| `terminales.a` | no | Nodo 0-based. Por defecto, el nodo de mayor `|V|` de la simulación original. |
| `terminales.b` | no | Nodo 0-based o `null` (GND). Orientación: `V_th = V_a − V_b`. |
| `alternativas` | no | Subconjunto de `"drenaje"` (A, mínimo), `"interconexion"` (B) y `"topologia"` (C). Por defecto `["drenaje"]`. |
| `valores_ohm` | no | Resistencias nominales que se van a probar. Si se omite, la Capa 5 propone valores a partir de `R_th` (§7.5). |
| `limites.*` | no | Límites físicos de la ficha de aceptación de L. `null` significa que el criterio no se aplica y la respuesta lo indica. |

Errores **422**, con el mismo formato que §2.1, además de los siguientes:

| Campo | Se rechaza si |
| --- | --- |
| `terminales` | `a` o `b` están fuera de `0 … n−1`, o `a == b` |
| `alternativas` | contiene un valor desconocido |
| `valores_ohm` | algún valor es `≤ 0`, no es finito, se repite o la lista está vacía |
| `limites.*` | algún valor no es `null` y es `≤ 0` o no finito |

Un equivalente inválido (`R_th ≤ 0` o no convergente) **no** es un 422. Se informa en `equivalente.valido = false` y la generación continúa con los `valores_ohm` de la petición, si se enviaron.

### 7.3 Respuesta

```json
{
  "parametros": {
    "metodo": "sor", "tolerancia": 1e-8, "max_iteraciones": 10000, "limite_v": 4.0,
    "limites": {"corriente_max_A": null, "potencia_max_W": null, "delta_v_max_V": null}
  },
  "original": {
    "netlist": "...",
    "simulacion": { "...": "ver §7.4 Simulación" }
  },
  "nodos_criticos": [
    {
      "nodo": 4, "nodo_netlist": 5, "fila": 1, "columna": 1,
      "potencial_V": 4.289, "porcentaje_limite": 107.2, "estado": "peligro", "color": "#EF4444",
      "vecinos": [{"nodo": 1, "elemento": "R4", "ohmios": 1000.0, "delta_V": 0.701}],
      "fugas": [{"elemento": "R17", "ohmios": 10000.0}],
      "fuentes": ["V1"]
    }
  ],
  "terminales": {"a": 4, "b": null, "a_netlist": 5, "b_netlist": 0, "orientacion": "V_a − V_b; b = null es GND"},
  "equivalente": {
    "valido": true, "vth_V": 4.289, "rth_ohm": 188.72, "i_norton_A": 0.02273, "r_norton_ohm": 188.72,
    "convergio": true, "residual_max": 0.0, "motivo": null
  },
  "candidatas": [
    {
      "id": "A-470",
      "tipo": "drenaje",
      "cambios": [
        {"accion": "agregar", "elemento": "R22", "linea": "R22 5 0 470",
         "a": 4, "b": null, "ohmios_nominal": 470.0}
      ],
      "netlist": "...",
      "estimacion": {"rd": 470.0, "vnuevo": 3.060, "corriente_rd": 0.00651, "potencia_rd": 0.01993, "reduccion_porcentual": 28.7},
      "simulacion": { "...": "ver §7.4 Simulación" },
      "rama": {
        "corriente_A": 0.00651, "potencia_W": 0.01993,
        "por_elemento": [{"elemento": "R22", "corriente_A": 0.00651, "potencia_W": 0.01993}]
      },
      "comparacion": {"reduccion_max_porcentual": 28.65, "delta_max_potencial_V": -1.229},
      "criterios": [
        {"criterio": "convergencia", "cumple": true, "valor": true, "limite": null},
        {"criterio": "residual", "cumple": true, "valor": 3.1e-9, "limite": 2.27e-8},
        {"criterio": "sin_alerta_ni_peligro", "cumple": true, "valor": 0, "limite": 0},
        {"criterio": "corriente_rama", "cumple": null, "valor": 0.00651, "limite": null},
        {"criterio": "potencia_rama", "cumple": null, "valor": 0.01993, "limite": null},
        {"criterio": "delta_v_vecinos", "cumple": null, "valor": 0.500, "limite": null}
      ],
      "aceptada": true,
      "motivo_rechazo": null
    }
  ],
  "recomendada": "A-470",
  "resultado": "solucion_encontrada",
  "razon_seleccion": "Única candidata con 0 nodos en alerta o peligro; es un solo cambio (una rama a GND).",
  "advertencias": [
    "El semáforo por potencial nodal es un criterio didáctico; no certifica tensión de paso ni de contacto.",
    "Los límites de corriente, potencia y ΔV no se evaluaron porque no se definieron."
  ]
}
```

Las cifras del ejemplo provienen de la guía del Sprint 3 (p. 6) y de las pruebas del PR #20. **No son una respuesta real del endpoint.** `rth_ohm` se calculó con el SOR existente, inyectando 1 A en el nodo 4 con las fuentes desactivadas (prueba de `test_capa5_solucion.py`, #24). Da 188,72 Ω, así que `i_norton_A = 4.289 / 188.72 ≈ 22,73 mA ≈ 5 V / 220 Ω`. Los nombres de elementos (`R4`, `R17`) son ilustrativos. Los valores de `residual_max` también son ilustrativos.

### 7.4 Bloques y responsables

**Simulación** (`original.simulacion` y `candidatas[].simulacion`). Es el mismo bloque en los dos casos, para que la vista dibuje los dos mapas con una sola función:

| Campo | Tipo | Origen |
| --- | --- | --- |
| `potenciales` | `list[float]` | Capa 4 |
| `nodos`, `veredicto` | igual que `POST /simular` | Capa 5 (`semaforo.py`) |
| `max_potencial_V` | `float` | Capa 5: `max(|V|)` |
| `max_diferencia_vecinos_V` | `float` | Capa 5, a partir de `estructura.enlaces` |
| `corriente_fuente_A` | `float \| null` | Capa 5: `(V_fuente − V_nodo) / R_serie`. Es `null` si hay más de una fuente. |
| `convergio`, `iteraciones`, `trabajo_equivalente`, `residual_max`, `tiempo_s` | igual que `POST /simular` | Capa 4 |
| `omega_sugerido`, `omega_efectivo` | `float \| null` | Capa 4 (`seleccion_omega`). `null` en Jacobi y Gauss-Seidel. |

**Resto de la respuesta:**

| Bloque | Produce | Notas |
| --- | --- | --- |
| `parametros` | Capa 2 | Es el umbral común. No cambia entre la original y las candidatas. |
| `nodos_criticos` | Capa 5 | Nodos en `alerta` o `peligro`, ordenados por `|V|` descendente. `fila` y `columna` son `null` si la netlist no declara `.malla`. |
| `equivalente` | Capa 4 (`equivalente_thevenin`) | Se renombra con unidades: `vth` → `vth_V`, `rth` → `rth_ohm`, etc. |
| `candidatas[].cambios`, `netlist` | Capa 3 | La netlist original nunca se modifica. Cada rama nueva recibe el siguiente nombre libre `R<n>`. |
| `candidatas[].estimacion` | Capa 4 (`estimar_rama`) | Es una estimación local. **No** sirve para aceptar una candidata. |
| `candidatas[].simulacion` | Capa 4 sobre la netlist candidata | La candidata se acepta o se rechaza con esta verificación de la malla completa. |
| `rama`, `comparacion`, `criterios`, `aceptada`, `motivo_rechazo` | Capa 5 | Se calculan a partir de `simulacion`, no de `estimacion`. `rama.corriente_A` y `rama.potencia_W` son los máximos entre las ramas nuevas; `rama.por_elemento` detalla cada una. |
| `recomendada`, `resultado`, `razon_seleccion` | Capa 5 | `resultado` puede ser `"solucion_encontrada"` o `"sin_solucion"`. |
| `advertencias` | Capa 5 | Textos fijos más los criterios que no se aplicaron. |

**Valores nominales y calculados.** Los valores nominales son los que el usuario o el generador escriben en la netlist: `ohmios_nominal`, `linea` y `valores_ohm`. Los calculados son las lecturas de la simulación: `simulacion`, `rama` y `estimacion`. La interfaz los muestra en columnas separadas.

### 7.5 Reglas de generación y selección (propuesta)

- **Drenaje (A).** Se agrega una rama entre `a` y GND, o entre `a` y `b` si se dio `b`. Si no llegan `valores_ohm`, se toma `V_obj = 0.8 · limite_v` y se despeja `R_d = R_th · V_obj / (|V_th| − V_obj)`. Se prueban tres valores E12: el inmediatamente superior a `R_d`, el mayor que no supera `R_d` y el siguiente inferior. En la malla 3×3, `R_d ≈ 555 Ω`, lo que da 560, 470 y 390 Ω. Si el terminal ya está por debajo de `V_obj`, no se proponen valores.
- **Aceptación.** Una candidata se acepta si converge, si `residual_max ≤ 1e-6 · max|b|` (umbral **relativo** al término independiente del sistema), si tiene 0 nodos en `alerta` o `peligro`, y si cumple cada límite físico que no sea `null`. Un criterio con `limite: null` lleva `cumple: null` y no bloquea la aceptación. El umbral efectivo lo calcula la Capa 2 con la matriz a la vista y lo pasa a la Capa 5; el comparador de la Capa 4 usa el mismo criterio, de modo que «mejor método» y «candidata aceptada» midan la validez numérica de la misma forma.
- **Selección.** Entre las candidatas aceptadas, se elige la de menos `cambios`. Si empatan, la de **mayor** resistencia nominal, porque es la que menos corriente y potencia exige a la rama nueva. Si persiste el empate, la de menor `max_potencial_V`.
- **Sin solución.** Si ninguna candidata cumple, `recomendada` es `null`, `resultado` es `"sin_solucion"` y `razon_seleccion` explica qué criterio falló en la mejor de ellas. El umbral no se relaja.
- **No convergencia.** Si una candidata no converge, `aceptada` es `false` con `motivo_rechazo: "no convergió"`. Nunca se presenta como válida.

### 7.6 Decisiones acordadas

1. **Ruta propia `POST /solucion`.** Acordado. No se extiende `/simular`: la respuesta tiene otra forma y otro costo (una simulación por candidata).
2. **Umbral de residual relativo `1e-6 · max|b|`.** Acordado y en uso (`UMBRAL_RESIDUAL` es el factor). El residual se mide en ampere y su escala depende del término independiente, así que el umbral absoluto anterior (`1e-6` A) no era comparable entre mallas: en la malla unificada `max|b| = 5/220 ≈ 0,0227`, el umbral efectivo es `2,27e-8` A, más estricto que el anterior, y las candidatas medidas siguen cumpliéndolo con margen (`~2e-12` A). Usa el mismo criterio que el comparador de la Capa 4, que ya lo calculaba así. Los límites de corriente, potencia y ΔV siguen **pendientes de la ficha de aceptación**: mientras lleguen en `null`, los tres criterios responden `cumple: null` y no bloquean. El umbral no se relaja. La ficha técnica con los valores propuestos, sus ecuaciones y sus supuestos está en [`criterios_aceptacion.md`](criterios_aceptacion.md); **esos valores no se activan por defecto**: los sigue enviando el cliente.
3. **La candidata se verifica re-parseando su netlist.** Acordado e implementado, para que se pueda descargar y reproducir. `verificar_rama` queda como comprobación cruzada en las pruebas, nunca en producción.
4. **Alternativas B y C quedan como ampliación.** Acordado. Este sprint solo genera drenaje (A). Si la petición pide `interconexion` o `topologia`, se avisa en `advertencias` para que un `sin_solucion` no se lea como "no hay solución" cuando esa alternativa no se generó.
5. **No se incluye `estructura` completa en cada candidata.** Acordado e implementado: solo `cambios` + `netlist`, porque pesa en 50×50. La vista ya tiene la estructura de `original`.

### 7.7 Cabos sueltos: estado

Los cuatro puntos que quedaron abiertos al implementar, con su causa, su responsable y su solución. Sólo el tercero se corrigió: los demás tocan capas de otros responsables o cambiarían el alcance acordado del Sprint 3.

**Corregido**

1. ~~`valores_ohm` con valores repetidos respondía 422 con `campo: "cuerpo"`.~~ **Resuelto.** Causa: la Capa 3 rechaza la lista duplicada con un `ValueError` de dominio, que el manejador genérico reporta como error de cuerpo. Responsable: Capa 2 (este contrato). Solución aplicada: `_errores_valores_ohm` detecta los repetidos antes de llegar a la Capa 3 y responde `422` con `campo: "valores_ohm"` y el detalle de cuáles se repiten. Cubierto por `test_solucion_422_con_valores_ohm_repetidos`.

**Abiertos, con solución propuesta**

2. **Rama a–b sin `valores_ohm`.** Si la petición trae `terminales.b` y no trae `valores_ohm`, la regla del §7.5 («si el terminal ya está por debajo de `V_obj`, no se proponen valores») puede devolver `candidatas: []` y `resultado: "sin_solucion"` aunque el nodo siga en peligro **respecto de GND**. Medido: `{"a": 4, "b": 0}` → `V_th = 0.871 V < 3.2 V` → 0 candidatas. *Causa:* `sugerir_valores_drenaje` no distingue «no hace falta corregir entre a y b» de «no hay nada que proponer»; la Capa 5 aplica la regla al pie de la letra. *Responsable:* Capa 5 (`capa5_servicios/solucion.py`). *Solución propuesta:* que `proponer_solucion` caiga al diagnóstico contra GND cuando la lista quede vacía por esa razón, y lo informe en `advertencias`; alternativamente, que la Capa 5 devuelva los valores igual y la vista explique que la diferencia a–b ya cumple. Requiere decisión de contrato, no es un bug.
3. **Etiqueta de la rama a–b.** Con `b` informado, la Capa 3 clasifica la candidata como `tipo: "interconexion"` e `id: "B-<ohm>"`, mientras el §7.5 agrupa la rama a–b dentro de drenaje (A). *Causa:* `PREFIJO_TIPO` de `capa3_traduccion/candidatas.py` decide el tipo por la presencia de `b`; el §7.5 quedó escrito pensando sólo en ramas a GND. *Responsable:* Capa 3 (`capa3_traduccion/candidatas.py`). *Solución propuesta:* alinear el vocabulario en el próximo sprint, cuando B entre de verdad (hoy B y C son ampliación, §7.6 punto 4). No se tocó para no interferir con el generador de la Capa 3. Es inconsistencia de nombres, no de cálculo: la candidata se simula y se evalúa correctamente.
4. **Costo en 50×50.** Una petición equivale a un equivalente (2 resoluciones) + la original + una simulación completa por candidata: medido en **~7,3 s** en 50×50 con 3 candidatas, y ~0,1 s en 10×10. *Causa:* el costo es lineal en la cantidad de candidatas y cada una re-resuelve la malla entera, que es justamente lo que exige la verificación del §7.5. *Responsable:* Capa 2 (orquestación) y Capa 1 (percepción de espera). *Solución propuesta:* no optimizar el endpoint —la simulación completa por candidata es una garantía del contrato—; mostrar progreso en la vista Solución y, si hace falta, pedir `valores_ohm` explícitos para no generar candidatas de más. Medir antes de tocar: el cuello de botella es el solver, no la serialización.

### 7.8 Referencias de cálculo

Los valores de potencial de la malla 3×3 que se usan como comprobación (`3.417612 V` esquinas, `3.588492 V` bordes, `4.289103 V` centro) los aporta una **solución directa densa** independiente de los solvers iterativos del proyecto, con residuo `6.9e-18`. No son una medición ni una salida de este endpoint.

## 8. Documentos relacionados

- [`arquitectura.md`](arquitectura.md): capas, módulos y flujo de datos.
- [`formato_netlist.md`](formato_netlist.md): sintaxis de entrada.
- [`modelo_matematico.md`](modelo_matematico.md): fundamentos y métodos.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): semáforo y veredicto.
- [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md): traza futura y otras tareas.

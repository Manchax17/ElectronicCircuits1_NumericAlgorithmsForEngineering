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
{"netlist": "...", "metodo": "sor", "omega": 1.6, "tolerancia": 1e-8, "max_iteraciones": 10000, "limite_v": 4.0}
```

Respuesta:

| Campo | Tipo | Contenido |
| --- | --- | --- |
| `metodo`, `nombre` | `str` | Clave y nombre del método |
| `omega` | `float \| null` | `null` para Jacobi y Gauss-Seidel |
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

### 2.7 `POST /comparar`

```json
{"netlist": "...", "omega": 1.6, "tolerancia": 1e-8, "max_iteraciones": 10000}
```

Ejecuta los cuatro métodos. Respuesta:

- `n`, `omega`, `tolerancia` y `max_iteraciones`: parámetros efectivos de la comparación.
- `resultados`: una fila por método con `metodo`, `nombre`, `omega`, `convergio`, `iteraciones`, `trabajo_equivalente`, `residual_max`, `tiempo_s`, `historial`.
- `series`: `{metodo: {"x": [...], "y": [...]}}`. Los valores ≤ 0 o no finitos se sustituyen por un piso positivo (`1e-16`) para que la escala logarítmica no tenga huecos; si hay más de 600 puntos, se submuestrea.
- `mejor`: método con menor trabajo equivalente y, en empate, menor tiempo; `null` si ninguno converge.
- `conclusion`: texto en español de la Capa 4.
- `modo_demo`: `true` si se sirvió del dataset precalculado.

**Modo Demo:** si la netlist es la malla 50×50 con falla en el centro (misma huella que `datos/demo_50x50.json`) y coinciden ω, tolerancia y máximo de iteraciones con los del dataset, la respuesta sale de los resultados precalculados (`modo_demo: true`, respuesta muy rápida). El método puede variar (se elige su fila del dataset) y `limite_v` se aplica al clasificar. Si cambia la netlist o alguno de esos tres parámetros, se ejecuta el cálculo real.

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

## 7. Documentos relacionados

- [`arquitectura.md`](arquitectura.md): capas, módulos y flujo de datos.
- [`formato_netlist.md`](formato_netlist.md): sintaxis de entrada.
- [`modelo_matematico.md`](modelo_matematico.md): fundamentos y métodos.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): semáforo y veredicto.
- [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md): traza futura y otras tareas.

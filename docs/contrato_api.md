# Contrato de API

> **Documento compartido:** cada responsable añade su sección. «Formato interno disperso» corresponde a N (Ingeniero numérico); la sección de endpoints y respuestas de la Capa 2 la añade L (Líder).

## Endpoints (Capa 2)

Reglas comunes del Sprint 2 [FIJO]:

- **Índices 0-based** en todos los payloads (`nodo_falla`, `potenciales`, `nodos`, `enlaces`, `ecuaciones`): de 0 a 8 en la malla 3×3. La netlist se sigue escribiendo con nodos 1..N (0 = tierra); la Capa 3 hace la traducción.
- Tiempo en segundos bajo **`tiempo_s`** (`float`) y convergencia por iteración bajo **`historial`** (`list[float]`, variación `max|V^(k+1) − V^k|`). Ya no existe `historial_error`.
- **`residual_max`** = `‖G·V − I‖∞`, calculado por la Capa 4. No hay columna de error contra una solución de referencia.
- Semáforo: `seguro` (< 80 % del límite, `#22C55E`), `alerta` (80–100 %, `#EAB308`), `peligro` (> 100 %, `#EF4444`).
- Parámetros físicos unificados: enlaces 1 kΩ, fugas 10 kΩ, fuente de falla de 5 V con 220 Ω en serie.

### Errores: HTTP 422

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
| `tolerancia` | `≤ 0` o no es un número |
| `omega` | fuera de `(0, 2)` (se valida siempre, aunque Jacobi y Gauss-Seidel lo ignoren) |
| `metodo` | no es `jacobi`, `gauss_seidel`, `sor` ni `ssor` |
| `limite_v` | `≤ 0` |
| `nodo_falla` | fuera de `0 … n−1` |
| `filas`, `columnas` | fuera de `1 … 50` |
| `netlist` | vacía o con errores de formato (el error trae `linea`) |

### `GET /health`

`{"status": "ok"}`

### `GET /parametros`

Valores por defecto de la interfaz: `metodos`, `metodo` (`"sor"`), `tolerancia` (`1e-8`), `omega` (`1.6`), `max_iteraciones` (`10000`), `limite_v` (`4.0`), `semaforo`, `fisicos` (resistencias y fuente) y `mallas` predefinidas (3×3, 10×10, 20×20, 50×50).

### `POST /malla`

Genera la netlist de una malla con los parámetros unificados.

```json
{"filas": 3, "columnas": 3, "nodo_falla": 4}
```

`nodo_falla` es opcional (por defecto, el nodo central). Respuesta: `{"netlist": "...", "estructura": {...}}`.

### `POST /netlist`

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

(listas recortadas). `nodo_negativo: null` significa tierra.

### `POST /simular`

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
| `residual_max` | `float` | `‖G·V − I‖∞` |
| `tiempo_s` | `float` | Tiempo del método en segundos |
| `historial` | `list[float]` | Variación máxima por iteración |
| `potenciales` | `list[float]` | V por nodo, 0-based |
| `nodos` | `list` | `{nodo, potencial_V, porcentaje_limite, estado, color}` |
| `veredicto` | `object` | Peor estado de la malla, mensaje y conteo por estado |
| `estructura` | `object` | Igual que `POST /netlist` |
| `trayectoria` | `list \| null` | `{iteracion, potenciales}` para el paso a paso (solo mallas de hasta 100 nodos) |
| `modo_demo` | `bool` | `true` si se sirvió del dataset precalculado |

### `POST /comparar`

```json
{"netlist": "...", "omega": 1.6, "tolerancia": 1e-8, "max_iteraciones": 10000}
```

Ejecuta los 4 métodos. Respuesta: `resultados` (una fila por método con `metodo`, `nombre`, `omega`, `convergio`, `iteraciones`, `trabajo_equivalente`, `residual_max`, `tiempo_s`, `historial`), `series` (`{metodo: {"x": [...], "y": [...]}}`, sin valores ≤ 0, listas para escala logarítmica), `mejor`, `conclusion` (texto en español de la Capa 4) y `modo_demo`.

**Modo Demo:** si la netlist es la malla 50×50 con falla en el centro (misma huella que `datos/demo_50x50.json`) y los parámetros son los por defecto, la respuesta sale del dataset precalculado (`modo_demo: true`, < 150 ms).

### `POST /exportar`

Recibe `potenciales`, `limite_v` y las métricas del método (`metodo`, `omega`, `iteraciones`, `convergio`, `residual_max`, `tiempo_s`). Devuelve `text/csv` con las columnas `nodo_0based, potencial_V, porcentaje_limite, estado_semaforo, limite_V, metodo, omega, iteraciones, convergio, residual_max, tiempo_s`.

### Referencia: malla 3×3 unificada

Con `datos/malla_3x3.json` (tolerancia `1e-8`, falla en el nodo 4): Jacobi **138**, Gauss-Seidel **71**, SOR ω = 1.6 **40**, SSOR ω = 1.6 **50** iteraciones. Las cifras 435 / 219 / 38 del plan corresponden al fixture anterior (1 Ω, 10 Ω, 1 A) en `backend/tests/fixtures/malla_3x3.json`, que se mantiene para las pruebas de la Capa 4.

## Formato interno disperso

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

### Justificación de memoria

Una malla de 50×50 contiene 2500 incógnitas. En formato denso tendría 6 250 000 entradas. En formato disperso de diagonal más vecinos hay hasta 5 entradas por fila, contando la diagonal: unas 12 500 entradas en total. El formato disperso evita reservar y recorrer las entradas nulas.

**Acordado por:** N (Ingeniero numérico) y D (Especialista de datos)

N: ____________________    D: ____________________    Fecha: ____________________

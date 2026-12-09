# Formato de netlist

La netlist es la entrada de la Capa 3 (traducción). Describe una malla de puesta a tierra como una red de resistencias, fugas a tierra y fuentes. La implementación está en `backend/capa3_traduccion/netlist_reader.py` y el sistema se construye en `backend/capa3_traduccion/constructor_sistema.py`.

## 1. Ejemplo

Malla 3×3 con enlaces de 1 Ω, fuga de 10 Ω por nodo y una falla de 1 A en el nodo central:

```text
# Malla 3x3, enlaces de 1 ohm, fuga de 10 ohm por nodo, falla de 1 A en el nodo 5
.malla 3 3
R1  1 2 1
R2  2 3 1
R3  4 5 1
R4  5 6 1
R5  7 8 1
R6  8 9 1
R7  1 4 1
R8  4 7 1
R9  2 5 1
R10 5 8 1
R11 3 6 1
R12 6 9 1
R13 1 0 10      # fugas a tierra: una por nodo
R14 2 0 10
R15 3 0 10
R16 4 0 10
R17 5 0 10
R18 6 0 10
R19 7 0 10
R20 8 0 10
R21 9 0 10
I1  0 5 1.0     # inyecta 1 A en el nodo 5
```

```text
 1 ── 2 ── 3
 │    │    │
 4 ── 5 ── 6        cada nodo, además, con una R de fuga al nodo 0
 │    │    │
 7 ── 8 ── 9
```

## 2. Sintaxis

Una línea por elemento. Los campos se separan con espacios o tabulaciones. El texto después de `#` es un comentario.

| Línea | Significado |
| --- | --- |
| `R<id> a b ohmios` | Resistencia de `ohmios` Ω entre los nodos `a` y `b`. |
| `I<id> desde hacia amperios` | Fuente de corriente que lleva `amperios` A del nodo `desde` al nodo `hacia`. |
| `V<id> positivo negativo voltios ohmios_serie` | Fuente de tensión con una resistencia en serie (sección 2.4). |
| `.malla filas columnas [separacion_m]` | Opcional. Declara que los nodos forman una cuadrícula (para el mapa de calor) y, si se da, la distancia entre nodos vecinos en metros. |
| `# texto` | Comentario, en línea propia o al final de una línea. |
| línea vacía | Se ignora. |

- **Nombres:** `R`, `I` o `V` seguido de un identificador (`R1`, `R_fuga3`, `I1`). No distinguen mayúsculas (`r1` = `R1`) y no pueden repetirse.
- **Valores:** números decimales con punto; se admite notación científica (`1e-3`, `2.5E2`). No se admiten sufijos tipo `1k`: escriba `1000`.
- **Nodo 0:** es la tierra profunda, la referencia de potencial (`V = 0`). No es una incógnita.
- **Nodos 1..N:** enteros consecutivos, sin huecos. El nodo `k` de la netlist es el índice `k-1` del vector de potenciales.
- **Unidades:** resistencias en ohmios (Ω), corrientes en amperios (A) y tensiones en voltios (V).

### 2.1 Fugas a tierra

La fuga de corriente al terreno se escribe como resistencias hacia el nodo 0. Son obligatorias: sin ellas la matriz `G` tiene filas que suman cero, es singular y el sistema admite infinitas soluciones. Por eso la Capa 3 rechaza cualquier netlist en la que un grupo de nodos no tenga un camino resistivo hasta el nodo 0.

La resistencia en serie de una fuente `V` también cuenta como camino resistivo a tierra para esta validación.

### 2.2 Sentido de las fuentes

`I1 0 5 1.0` lleva 1 A **desde** la tierra **hacia** el nodo 5, es decir, inyecta la corriente de falla en el nodo 5. En el vector `b`: `b[hacia] += amperios` y `b[desde] -= amperios`; el término del nodo 0 se omite.

Una corriente negativa equivale a invertir el sentido. Las fuentes de corriente con valor 0 o negativo se aceptan.

### 2.3 Directiva `.malla`

Con `.malla F C`, el nodo `k` ocupa la fila `(k-1) // C` y la columna `(k-1) % C`, con la fila 0 arriba. `F × C` debe ser igual al número de nodos. Si la netlist no la incluye, la conversión a grilla necesita que se indiquen las dimensiones aparte; el mapa de calor usa una disposición automática.

### 2.4 Fuente de tensión con resistencia en serie

`V1 5 0 5 220` es la fuente de falla del montaje nominal: 5 V con 220 Ω en serie, borne + en el nodo 5 y borne − en tierra.

El análisis nodal no admite fuentes de tensión ideales. La Capa 3 transforma cada fuente `V` con resistencia en serie a su **equivalente Norton local**:

- una conductancia `1/220 S` entre los dos bornes (suma a la diagonal del nodo 5 o a la diagonal de ambos nodos si ninguno es tierra);
- una fuente de corriente de `5/220 A ≈ 22.73 mA` que entra por el borne +.

Esta transformación es una operación local sobre una fuente con su resistencia en serie. **No** es el equivalente de Thévenin/Norton de una red completa desde dos terminales; ese cálculo lo hace `equivalente_thevenin` de la Capa 4 y se describe en [`modelo_matematico.md`](modelo_matematico.md) y [`propuestas_de_solucion.md`](propuestas_de_solucion.md).

La resistencia en serie debe ser positiva y cuenta como camino resistivo a tierra. Con los parámetros unificados (enlaces de 1 kΩ, fugas de 10 kΩ), la malla 3×3 se escribe así (es lo que produce `generar_malla_unificada(3, 3, 4)` y lo que guarda `datos/malla_3x3.json`):

```text
.malla 3 3
R1 1 2 1000
...
R12 6 9 1000
R13 1 0 10000
...
R21 9 0 10000
V1 5 0 5 220
```

La API devuelve todo en 0-based: el nodo 5 de la netlist es el nodo **4** de la interfaz.

## 3. Reglas de error

Toda netlist inválida produce un `ErrorNetlist` con un mensaje en español y, cuando aplica, el número de línea. La Capa 2 lo traduce a una respuesta HTTP 422 con ese mensaje y el campo `linea`.

| Situación | Ejemplo | Mensaje (resumen) |
| --- | --- | --- |
| Elemento desconocido | `C1 1 0 5` | Componente desconocido; se esperaba R, I o V |
| Sin identificador | `R 1 0 10` | Necesita un identificador |
| Número de campos incorrecto | `R1 1 0`, `V1 5 0 5` | R e I: 3 campos después del nombre; V: 4 campos |
| Fuente de tensión sin resistencia en serie | `V1 5 0 5 0` | La resistencia en serie debe ser positiva |
| Nodo no entero o negativo | `R1 a 0 10`, `R1 -1 0 10` | No es un entero / es negativo |
| Valor no numérico o no finito | `R1 1 0 diez`, `R1 1 0 inf` | No es un número / no es finito |
| Resistencia ≤ 0 | `R1 1 0 0` | Debe ser positiva |
| Elemento entre un nodo y sí mismo | `R1 3 3 5` | Conecta el nodo consigo mismo |
| Nombre repetido | dos `R1` | Ya se usó en la línea N |
| Directiva desconocida o mal formada | `.nodos 3`, `.malla 0 3` | Directiva desconocida / dimensiones positivas |
| `.malla` repetida | dos `.malla` | Aparece más de una vez |
| Netlist sin resistencias | archivo vacío o solo fuentes | No contiene resistencias |
| Huecos en la numeración | nodos 1 y 3 sin 2 | Faltan: 2 |
| Fuente de corriente en un nodo sin resistencias | `I1 0 7 1` y el nodo 7 sin `R` | El nodo no tiene ninguna resistencia |
| Nodos sin camino a tierra | isla `R3 3 4 1` sin fuga | Sin camino resistivo a tierra; G sería singular |
| `.malla` incoherente | `.malla 2 2` con 9 nodos | Declara 4 nodos, la netlist tiene 9 |

## 4. Generación de mallas sintéticas

`generar_malla(filas, columnas, r_enlace, r_fuga, nodo_falla, corriente=None, separacion_m=None, *, fuente_v=None, r_serie=None)` escribe la netlist de una malla rectangular en este mismo formato.

- La numeración de la netlist es 1..N; `nodo_falla` se recibe en esa numeración.
- El orden de las resistencias es: enlaces horizontales, enlaces verticales y luego fugas a tierra.
- La falla se modela con una fuente de corriente (`corriente`) **o** con una fuente de tensión con resistencia en serie (`fuente_v` y `r_serie`), nunca con ambas.
- `generar_malla_unificada(filas, columnas, nodo_falla)` aplica los parámetros unificados y recibe `nodo_falla` en 0-based.
- Las dimensiones máximas admitidas por la API son 50×50.

## 5. Salida de la Capa 3

`construir_sistema(netlist)` devuelve el formato disperso del contrato entre capas:

```json
{
  "n": 9,
  "diagonal": [2.1, 3.1, 2.1, 3.1, 4.1, 3.1, 2.1, 3.1, 2.1],
  "vecinos": [[[1, -1.0], [3, -1.0]], [[0, -1.0], [2, -1.0], [4, -1.0]], "..."],
  "b": [0, 0, 0, 0, 1.0, 0, 0, 0, 0]
}
```

- `diagonal[i]` = `G_ii`: suma de las conductancias que tocan el nodo `i+1`, incluida la fuga.
- `vecinos[i]` = lista de `[j, G_ij]` con `j ≠ i`, ordenada por `j`. `G_ij = -1/R`. Las resistencias en paralelo entre el mismo par se suman.
- `b[i]` = corriente neta inyectada en el nodo `i+1`.

Es un `dict` de tipos nativos, serializable a JSON. La Capa 2 lo convierte a `MatrizDispersa` antes de llamar a la Capa 4.

Para volver del vector solución a algo interpretable están `potenciales_por_nodo(V)` (tabla `nodo → potencial`) y `potenciales_a_grilla(V, geometria)` (matriz `filas × columnas` para el mapa de calor). `grilla_a_potenciales(grilla)` hace el camino contrario.

## 6. Ejemplos de circuitos válidos

### 6.1 Malla irregular sin `.malla`

```text
# Tres nodos, sin geometría declarada
R1 1 2 1000
R2 2 3 1500
R3 1 0 10000
R4 2 0 10000
R5 3 0 10000
V1 2 0 5 220
```

Es válida: todos los nodos tienen camino a tierra y la fuente `V` tiene resistencia en serie positiva. El mapa de calor usará una disposición automática.

### 6.2 Falla con fuente de corriente

```text
.malla 2 2
R1 1 2 1000
R2 3 4 1000
R3 1 3 1000
R4 2 4 1000
R5 1 0 10000
R6 2 0 10000
R7 3 0 10000
R8 4 0 10000
I1 0 1 0.001
```

Inyecta 1 mA en el nodo 1 de la netlist (índice 0 de la API).

### 6.3 Falla con fuente de tensión y resistencia en serie

```text
.malla 2 2
R1 1 2 1000
R2 3 4 1000
R3 1 3 1000
R4 2 4 1000
R5 1 0 10000
R6 2 0 10000
R7 3 0 10000
R8 4 0 10000
V1 2 0 5 220
```

La fuente se transforma internamente a Norton para construir `G·V = b`.

## 7. Restricciones del modelo eléctrico

La netlist representa únicamente un circuito **resistivo, lineal y en estado estacionario**:

- no admite fuentes de tensión ideales sin resistencia en serie;
- no admite fuentes dependientes ni controladas;
- no admite condensadores, inductores ni efectos transitorios;
- no modela resistividad del terreno, capas de suelo ni geometría tridimensional;
- no modela tensiones de paso o de contacto como magnitudes certificadas;
- no es compatible con SPICE general ni con importación directa desde Tinkercad.

Para el análisis nodal, cada nodo es un punto discretizado de la malla y cada resistencia representa una conexión o una fuga al terreno de referencia.

## 8. Importar y guardar desde la interfaz

En la tarjeta «Entrada de Netlist» de la vista Inicio:

- **Importar .net / .txt** lee un archivo de texto (máximo 1 MB, UTF-8; se ignora un BOM inicial) y lo valida con `POST /netlist` **antes** de reemplazar el circuito activo. Si es inválido, se muestra el mensaje del parser con su número de línea y el circuito actual se conserva. Si es válido, se actualizan el texto, la vista previa y el circuito virtual.
- **Guardar .net** descarga la netlist vigente, es decir, la última validada. Si el texto se editó sin pulsar «Cargar Malla», el botón queda deshabilitado para no guardar una netlist sin validar. El archivo guardado se puede volver a importar sin cambios.

[`datos/red_irregular.net`](../datos/red_irregular.net) es una red de 5 nodos sin `.malla` (un lazo, una rama colgante y fugas solo en algunos nodos) para probar el ciclo importar → guardar → reimportar.

## 9. Documentos relacionados

- [`contrato_api.md`](contrato_api.md): estructura de respuesta y ecuaciones nodales.
- [`modelo_matematico.md`](modelo_matematico.md): construcción de `G·V = b`, Norton y Thévenin.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): uso de los potenciales en el diagnóstico.

# Criterios de aceptación de una candidata

Ficha técnica de los criterios con los que `POST /solucion` decide si una modificación resistiva (una candidata) se acepta, y de los límites físicos que el cliente puede enviar en `limites.*`. Cierra los puntos abiertos del contrato [`contrato_api.md`](contrato_api.md) §7.6 y desarrolla las reglas de aceptación del §7.5.

Rol responsable: especialista de datos y servicios (Capa 5) con revisión del responsable de documentación. La implementación de referencia es `backend/capa5_servicios/solucion.py`, función `evaluar_candidata`.

## 1. Alcance

**Esta ficha decide:**

- qué mide cada criterio de aceptación, en qué unidad y quién lo calcula;
- qué límites son configurables por el cliente y qué límites están fijos en el código;
- qué valores de límite se proponen, con su ecuación, su unidad, sus supuestos y su margen;
- qué límites son **calculados**, cuáles son **didácticos** y cuáles **requieren confirmación experimental o normativa**;
- la compatibilidad de la propuesta con la solución de drenaje de 470 Ω (A-470) ya documentada.

**Esta ficha no decide:**

- **No activa límites físicos.** En el contrato §7.2 los tres límites físicos siguen en `null` por defecto:

  ```json
  "limites": {"corriente_max_A": null, "potencia_max_W": null, "delta_v_max_V": null}
  ```

  Un límite `null` produce `cumple: null` en la respuesta y **no bloquea** la aceptación (`aceptada` es `true` salvo que algún criterio tenga `cumple: false`). El cliente envía el valor cuando lo tenga confirmado para su montaje. Esta ficha no cambia ese comportamiento ni ningún valor por defecto del código.
- No redefine el semáforo (`limite_v` configurable, 4 V por defecto), ni el umbral de residual (`UMBRAL_RESIDUAL = 1e-6`, que ahora es el **factor** de un criterio relativo: `1e-6 · max|b|`), ni los métodos numéricos.
- No cubre la generación de las alternativas B (interconexión) y C (topología), que el §7.6.4 deja como ampliación.
- No certifica seguridad eléctrica, no evalúa tensión de paso ni de contacto y no reemplaza una evaluación normativa (§10).

Las cifras de comportamiento que se citan provienen de la sección «Evidencia medida» del pedido de cierre del Sprint 3 (`odd/tasks/cierre-pendientes-fabiano.md`): solución directa densa independiente, corridas de `/solucion` sobre la malla 3×3 y del solver puro. No son mediciones físicas y no se re-midieron para esta ficha.

## 2. Los criterios que aplica `evaluar_candidata`

El §7.6 enumera **siete** puntos abiertos: corriente máxima, potencia máxima, ΔV máxima, residual máximo, convergencia, potencial máximo tras la modificación y ausencia de nodos en alerta o peligro. En el código hay **seis** criterios, porque «potencial máximo tras la modificación» no se evalúa por separado: queda subsumido por `sin_alerta_ni_peligro` (§3).

| # | `criterio` (nombre literal en el código) | Qué mide | Unidad | Quién lo calcula | Límite configurable |
| --- | --- | --- | --- | --- | --- |
| 1 | `convergencia` | Si el método iterativo convergió para la malla completa de la candidata (`simulacion.convergio`) | — (booleano) | Capa 4; la Capa 5 lo copia al criterio | **No.** `limite` es `null` y `cumple` es el propio booleano: sin convergencia no hay aceptación |
| 2 | `residual` | ‖b − G·V‖∞ de la simulación de la candidata (`residual_max`), es decir la mayor corriente de desbalance nodal | A | Capa 4 (`residual_max` en `capa4_metodos/utilidades.py`); la Capa 2 calcula `1e-6 · max|b|` y la Capa 5 lo compara con ese umbral | **No.** El factor queda fijo en `1e-6` (§7.6, decisión 2; §7 más abajo); el umbral efectivo depende de `max|b|` |
| 3 | `sin_alerta_ni_peligro` | Cantidad de nodos en estado `alerta` o `peligro` según el semáforo, con el `limite_v` de la petición | cantidad de nodos | Capa 5 (`semaforo.py`: `clasificar_nodos`, `veredicto`) | **No.** El límite es literalmente `0` nodos; lo que sí es configurable es `limite_v` |
| 4 | `corriente_rama` | Mayor &#124;I&#124; entre las ramas nuevas: &#124;V_a − V_b&#124; / R, con `b = null` → GND (0 V) | A | Capa 5 (`corriente_rama`) desde `cambios` (Capa 3) y los potenciales simulados (Capa 4) | **Sí:** `limites.corriente_max_A` |
| 5 | `potencia_rama` | Mayor I²·R entre las ramas nuevas | W | Capa 5 (`corriente_rama`), misma fuente que el criterio 4 | **Sí:** `limites.potencia_max_W` |
| 6 | `delta_v_vecinos` | Mayor &#124;V_a − V_b&#124; sobre los **enlaces** de la malla (`simulacion.max_diferencia_vecinos_V`) | V | Capa 5 (`max_diferencia_vecinos`) desde `estructura.enlaces` (Capa 3) y los potenciales (Capa 4) | **Sí:** `limites.delta_v_max_V` |

Notas de lectura de la tabla:

- Los tres límites configurables son exactamente los de la tupla `LIMITES = ("corriente_max_A", "potencia_max_W", "delta_v_max_V")`. Un valor no `null` en cualquiera de esas tres claves que sea `≤ 0` o no finito se rechaza con **422** (§7.2). Todo criterio con `limite: null` devuelve `cumple: null` y no bloquea.
- Los criterios 4 y 5 informan el **máximo entre las ramas nuevas** (`rama.corriente_A`, `rama.potencia_W`); `rama.por_elemento` detalla cada rama. En las candidatas de drenaje hay una sola rama nueva, así que máximo y valor por elemento coinciden.
- La corriente de la rama se calcula con signo `(V_a − V_b)/R` y el criterio usa su valor absoluto; la potencia usa `I²·R`, siempre positiva.
- Todo se calcula sobre la **simulación de la malla completa** de la candidata, nunca sobre `estimacion` (la estimación local de Thévenin en la Capa 4, que no sirve para aceptar).
- Los dos primeros criterios no son magnitudes físicas del montaje: son condiciones numéricas. Sin ellas, los otros cuatro no serían verificables.

## 3. Potencial máximo después de la modificación

**No es un criterio separado en el código.** `evaluar_candidata` no compara `max_potencial_V` contra ningún umbral: lo informa en `simulacion.max_potencial_V` y en `comparacion`, pero no lo evalúa. La exigencia de potencial queda subsumida —y de forma **más estricta**— por `sin_alerta_ni_peligro`.

La razón, con los valores por defecto:

1. `limite_v = 4 V` por defecto (didáctico, §4).
2. El semáforo pasa a `alerta` desde el **80 %** del límite (`UMBRAL_ALERTA = 80.0`), es decir desde `0,8 · 4 V = 3,2 V`. El borde del 80 % ya es `alerta`; `seguro` es estrictamente menor que el 80 %.
3. `sin_alerta_ni_peligro` exige **0** nodos en `alerta` o `peligro`, es decir que **todos** los nodos queden en `seguro`.
4. Por lo tanto, cumplir el criterio 3 equivale a exigir `max |V_i| < 3,2 V`, que es más duro que exigir `max |V_i| < 4 V`.

Consecuencia práctica: agregar un criterio «potencial máximo < 4 V» no cambiaría ninguna decisión de aceptación que el criterio 3 no tome antes; sólo debilitaría la exigencia si se aplicara solo. Por eso el código no lo tiene y esta ficha no lo propone. El máximo se conserva como **dato de comparación** (cuánto bajó, `reduccion_max_porcentual`, `delta_max_potencial_V`), no como criterio.

El efecto se ve en la malla 3×3 sin modificar, con la solución directa densa independiente de los solvers del proyecto:

| Zona | Nodos (índice 0-based) | V (V) | % de 4 V | Estado resultante |
| --- | --- | ---: | ---: | --- |
| Esquinas | 0, 2, 6, 8 | 3.417612 | 85.4 % | `alerta` (≥ 80 %) |
| Bordes | 1, 3, 5, 7 | 3.588492 | 89.7 % | `alerta` (≥ 80 %) |
| Centro (falla) | 4 | 4.289103 | 107.2 % | `peligro` (> 100 %) |

La red original tiene entonces 8 nodos en `alerta` y 1 en `peligro`: ningún nodo está por debajo de 3,2 V, aunque todos salvo el centro estén por debajo de 4 V. Los cuatro nodos de borde (3.588492 V) son el caso que muestra la diferencia: cumplen «< 4 V» y no cumplen «< 3,2 V».

## 4. Clasificación de los límites

Las tres categorías son excluyentes para el valor propuesto, con los matices que se indican.

| Criterio | Límite propuesto | Categoría | Justificación |
| --- | --- | --- | --- |
| `convergencia` | obligatoria (sin límite numérico) | **Calculado** | Es una condición del método numérico: si el vector de potenciales no satisface el sistema dentro de `tolerancia` y `max_iteraciones`, no hay solución que evaluar. No admite valor de compromiso y no se relaja (§7). |
| `residual` | `1e-6 · max\|b\|` A (en la malla unificada, `2,27e-8` A) | **Calculado** (numérico, no físico) | Umbral de consistencia relativo a la escala del sistema, no una magnitud del montaje. Está muy por encima del residual observado (§7) y muy por debajo de cualquier corriente física del modelo. Factor fijado en `UMBRAL_RESIDUAL`, no configurable. |
| `sin_alerta_ni_peligro` | `limite_v = 4 V`; 0 nodos en alerta o peligro | **Didáctico** | El límite de 4 V es una elección del proyecto, configurable, **sin validez normativa** (contrato §7.2, `diagnostico_electrico.md` §3). La exigencia de 0 nodos hereda esa categoría: es una meta de diseño del ejercicio, no un criterio de seguridad eléctrica. |
| `corriente_rama` | `0.0179` A (17.90 mA) | **Calculado**, derivado de la potencia (§5) | Sale de `I_max = √(P_max/R)`. Depende de dos insumos: la potencia nominal de la resistencia (1/4 W) y el derrateo del 50 %. El primero es una propiedad del componente comprado y **requiere confirmación experimental** del montaje real; el segundo es una convención de diseño. Como límite independiente es redundante con la potencia. |
| `potencia_rama` | `0.125` W | **Calculado** (insumos por confirmar) | `P_max = 0,5 · 0,25 W`. La aritmética es exacta; los dos factores de entrada son el supuesto declarado en §5.1. Es el criterio físico **vinculante** de la rama. |
| `delta_v_vecinos` | `null` — **no se propone valor** | **Requiere confirmación normativa o experimental** | Un límite con sentido físico es una tensión de paso o de contacto, que depende de normas (IEEE Std 80, IEC 60479) y de parámetros del terreno que el modelo no tiene (§6). |

Ninguno de estos valores se activa por defecto: siguen en `null` en el contrato hasta que el cliente los envíe. La categoría indica el grado de respaldo del número, no una autorización para aplicarlo a un montaje real.

## 5. Corriente y potencia de la rama nueva

### 5.1 Supuesto de partida

Las resistencias del montaje son de **película de carbono de 1/4 W (0.25 W)**, **serie E12** con tolerancia **±5 %**. Es el supuesto que fija toda la aritmética de esta sección. Si el montaje usa otra potencia nominal, los números escalan **linealmente** en potencia y como `√(P_nom)` en corriente: por ejemplo, con resistencias de 1/2 W los límites se duplican en potencia; con 1/8 W se reducen a la mitad.

La tolerancia ±5 % no entra en el cálculo del límite: se absorbe en el derrateo del 50 %, que es mucho mayor que la dispersión de la tolerancia.

### 5.2 Ecuaciones

Para una rama nueva entre el nodo `a` y `b` (con `b = null` → GND, 0 V), con `V_rama = |V_a − V_b|`:

\[
I = \frac{V_{rama}}{R}, \qquad P = I^2 R = \frac{V_{rama}^2}{R}.
\]

Es exactamente lo que calcula `corriente_rama` en la Capa 5, y coincide con `V²/R` porque el modelo es resistivo y lineal.

Derrateo del **50 %** sobre la potencia nominal:

\[
P_{max} = 0{,}5 \cdot 0{,}25\ \text{W} = 0{,}125\ \text{W}, \qquad
I_{max}(R) = \sqrt{\frac{P_{max}}{R}} = \sqrt{\frac{0{,}125}{R}}.
\]

El derrateo al 50 % es una convención de diseño conservadora y no una exigencia normativa: deja margen para el calentamiento dentro del gabinete, la tolerancia y el envejecimiento.

### 5.3 Verificación con A-470

La solución de drenaje A-470 agrega `R22 5 0 470` y deja el nodo de falla (índice 4) en **3.0603 V**. Toda esa tensión cae sobre la rama nueva, porque el otro extremo es GND:

\[
I = \frac{3{,}0603\ \text{V}}{470\ \Omega} = 6{,}511\ \text{mA}, \qquad
P = \frac{(3{,}0603\ \text{V})^2}{470\ \Omega} = 19{,}926\ \text{mW}.
\]

Ambos valores coinciden con la evidencia medida del documento de cierre (6.511 mA y 19.926 mW). La rama disipa el **15,9 %** de `P_max = 0.125 W`: queda un margen de 6,27 veces hasta el límite.

### 5.4 `I_max` depende de `R`: tabla de los valores E12 propuestos

La Capa 5 propone, para la malla 3×3, los valores E12 **560, 470 y 390 Ω** (§7.5 del contrato). La corriente de la rama cambia con `R`, y también `I_max(R)`, porque `P = I²·R` crece con `R` a corriente fija:

| R (Ω) | V_rama (V) | I = V_rama/R (mA) | P = V_rama²/R (mW) | I_max = √(0.125/R) (mA) |
| ---: | ---: | ---: | ---: | ---: |
| 390 | 3.0603 | 7.847 | 24.014 | **17.90** |
| 470 | 3.0603 | 6.511 | 19.926 | **16.31** |
| 560 | 3.0603 | 5.465 | 16.724 | **14.94** |

(Las tres corrientes y potencias usan el mismo `V_rama = 3.0603 V`, el potencial que queda en el nodo 4 con A-470 aplicada. Son valores de referencia para dimensionar el límite, no la verificación de cada candidata: cada candidata se verifica con su propia simulación de la malla completa.)

Una única constante `corriente_max_A` tiene que servir para el conjunto que la Capa 5 genera. El valor que **cubre el conjunto** es el `I_max` de la **resistencia más chica propuesta**, 390 Ω:

\[
I_{max}(390\ \Omega) = \sqrt{\frac{0{,}125}{390}} = 0{,}01790\ \text{A} = 17{,}90\ \text{mA}.
\]

Con 17.90 mA la constante no rechaza ninguna rama del conjunto que la potencia admita: para 390 Ω coincide con su `I_max`, y para 470 y 560 Ω la cota que actúa primero es la de potencia. Es la constante menos restrictiva compatible con el conjunto.

### 5.5 Recomendación concreta

```json
"limites": {"corriente_max_A": 0.0179, "potencia_max_W": 0.125, "delta_v_max_V": null}
```

| Parámetro | Valor | Categoría | Papel |
| --- | --- | --- | --- |
| `potencia_max_W` | **0.125** W | Calculado (insumos por confirmar) | Criterio físico **vinculante**: `I²·R ≤ 0,125 W` es la condición que no se puede violar sin sobrecalentar la resistencia de 1/4 W. |
| `corriente_max_A` | **0.0179** A | Calculado | Criterio **redundante**: acota la corriente a un valor que el conjunto de resistencias propuesto admite. Sirve como cota rápida y como lectura directa para el usuario. |
| `delta_v_max_V` | `null` | Requiere confirmación normativa o experimental | Sin valor propuesto (§6). |

**Límite explícito de la constante de corriente.** Por construcción, `0.0179 A` es el `I_max` de 390 Ω. Como la potencia a corriente fija crece con `R`, usada **sola** la constante admite demasiada potencia en las resistencias más grandes del conjunto: a 17,90 mA, una rama de 470 Ω disiparía 150,6 mW y una de 560 Ω, 179,4 mW, ambas por encima de `P_max`. Por eso la recomendación lleva los dos límites juntos y el de potencia es el vinculante. Si se quisiera una constante de corriente que sea segura **por sí sola** para todo el conjunto, habría que tomar el mínimo, `I_max(560 Ω) = 14,94 mA`; se descarta porque se vuelve más estricta que la física en las resistencias más chicas: una rama de 390 Ω que conduzca 16 mA disipa 99,8 mW y estaría dentro de `P_max`, pero sería rechazada.

**Cobertura del conjunto.** Las dos constantes están calibradas para el conjunto E12 que la Capa 5 genera a partir de la malla 3×3 (390–560 Ω). Con `valores_ohm` más chicos, la constante de corriente deja de corresponder al conjunto: por debajo de 390 Ω se vuelve **más estricta que la física de la rama** (una rama de 100 Ω admitiría hasta √(0.125/100) = 35,4 mA) y rechazaría candidatas válidas. En ese caso hay que recalcular `corriente_max_A` para el nuevo conjunto; `potencia_max_W = 0.125 W` sigue siendo válido mientras las resistencias sigan siendo de 1/4 W, porque no depende de `R`.

## 6. ΔV entre vecinos

`delta_v_vecinos` mide la **máxima diferencia de potencial entre dos nodos adyacentes de la malla**, tomando el mayor `|V_a − V_b|` sobre los enlaces de `estructura.enlaces`. Se informa como `simulacion.max_diferencia_vecinos_V` en el bloque común de simulación (§7.4 del contrato) y es 0 si la netlist no declara ningún enlace.

Precisiones del cálculo real:

- Sólo cuentan las resistencias **entre dos nodos de malla**; las resistencias a GND se clasifican como `fugas` y quedan fuera del máximo (`estructura.py`). Por eso la propia rama de drenaje a GND no entra en el ΔV entre vecinos.
- Es un máximo **global de la malla**, no una lectura por nodo: cada nodo crítico lista además sus `vecinos` con su `delta_V` con signo, pero eso es diagnóstico, no criterio.
- Es independiente del semáforo: no se compara contra `limite_v`.

Un límite físicamente significativo sobre esta magnitud sería una **tensión de paso o de contacto** admisible, no una diferencia entre nodos de la grilla. Traducir `|V_a − V_b|` a tensión de paso exige:

- resistividad y estratificación del terreno;
- geometría de los electrodos, profundidad y separación;
- trayectoria de la corriente a través del cuerpo, tiempo de exposición y frecuencia;
- los criterios de las normas aplicables (IEEE Std 80 para puesta a tierra de subestaciones, IEC 60479 para los efectos de la corriente en el cuerpo humano).

Ninguno de esos parámetros está en el modelo: la malla es una grilla resistiva con resistencias de 1 kΩ y no tiene resistividad, geometría tridimensional ni régimen transitorio. En consecuencia:

- **Categoría: requiere confirmación normativa o experimental.**
- **No se propone un valor.** `delta_v_max_V` queda en `null` y el criterio responde `cumple: null`, como en la evidencia de A-470 (0.49989 V sin límite aplicado).
- El dato se conserva como comparación entre original y candidata y como insumo de diagnóstico del nodo crítico.

## 7. Residual y convergencia

**Residual.** El criterio compara `residual_max` con `1e-6 · max|b|` (`cumple` exige además que el valor sea finito). Mide ‖b − G·V‖∞, o sea la mayor corriente de desbalance nodal del sistema: en ampere, no es una magnitud del montaje. El umbral efectivo lo calcula la Capa 2 con la matriz del sistema y la Capa 5 lo recibe como `umbral_residual`; `UMBRAL_RESIDUAL = 1e-6` es el factor, no un valor absoluto.

**Unidades y norma.** El residual es `‖b − G·V‖∞`: la **norma infinito** del vector de desbalance nodal, es decir `max_i |b_i − (G·V)_i|`. Sus componentes son corrientes, así que se mide en **ampere**. No es un voltaje ni un porcentaje: no se compara contra `limite_v` ni contra el semáforo. El umbral es `1e-6 · max_i |b_i|`, también en ampere, y por eso **escala con el sistema**: un umbral absoluto no sería comparable entre la 3×3 y la 50×50.

**Cuando `b` es cero o muy pequeño.**
- **`b` nulo** (`max|b| = 0`, sistema sin excitación): el umbral relativo sería `0`, un criterio de escala cero que sólo aceptaría un residual exactamente nulo y rechazaría cualquier solución con error de redondeo. Para no caer en eso, la Capa 2 conserva entonces el factor absoluto `1e-6` A como umbral (`controlador._umbral_residual`), y la solución trivial `V = 0` lo cumple.
- **`b` muy pequeño** (excitación débil): el umbral se vuelve proporcionalmente estricto, hasta el orden de `1e-6 · max|b|`. En la práctica el residual alcanzado por los solvers es del orden de `1e-11`–`1e-12` A en estas mallas, así que sigue habiendo margen; pero en un sistema excitado con corrientes del orden de `1e-6` A el criterio pasaría a exigir `1e-12` A y podría rechazar candidatas correctas. Es una limitación conocida del criterio relativo, no un defecto de la implementación. La mitigación natural sería fijar un piso absoluto, por ejemplo `max(1e-6 · max|b|, 1e-12)`. Queda documentada como **mejora futura** y **no se implementa** mientras siga vigente el criterio acordado en el contrato §7.6: cambiarlo modificaría un umbral ya pactado.

**Por qué es relativo.** El residual tiene la escala del término independiente `b`: multiplicar `b` por una constante multiplica el residual por la misma constante. Un umbral absoluto, por lo tanto, es más laxo en los sistemas «grandes» y más estricto en los «chicos» sin que cambie la calidad de la solución. El comparador de la Capa 4 ya usaba `1e-6 · max|b|` para decidir el mejor método; la Capa 5 usa ahora el mismo criterio, de modo que «candidata aceptada» y «mejor método» miden la validez numérica con la misma vara (§7.6, decisión 2).

Justificación del factor:

- Deja el umbral **muy por debajo de cualquier magnitud física relevante** del modelo. En la malla unificada `max|b| = 5/220 ≈ 0,0227`, así que el umbral efectivo es `2,27e-8` A, más de cinco órdenes de magnitud menor que la corriente de la rama nueva (6,511 mA) y que la de la fuente (22,7 mA).
- El caso real de referencia lo supera con holgura: la solución de A-470 alcanza `2.79e-11` A, unas **8e2 veces** por debajo del umbral relativo (`1e-6` absoluto quedaba 3,6e4 veces por encima, con el mismo residual). La solución directa densa independiente, utilizada como control, alcanza `6.9e-18` A.
- **Es más estricto que el umbral absoluto anterior**, no más laxo, en todas las mallas del proyecto (`max|b| = 0,0227 < 1`). Verificado: `/solucion` sobre 3×3, 10×10 y 20×20 devuelve la misma `recomendada` y el mismo `resultado` antes y después del cambio.
- **No se relaja.** Es una condición de validez numérica: si el residual supera el umbral, los potenciales no satisfacen el sistema al nivel necesario para que los otros cuatro criterios signifiquen algo. Se mantiene fijo en el código (argumento `umbral_residual` de `evaluar_candidata`) y no se expone en `limites`.

**Convergencia.** Es booleana y **no configurable**: no tiene valor de límite (`limite: null`) y `cumple` es el propio `convergio`. Si una candidata no converge:

- `aceptada` es `false` y `motivo_rechazo` es `"no convergió"`;
- no se presenta como válida ni se recomienda, aunque sus índices intermedios parezcan buenos;
- si ninguna candidata converge, `resultado` es `"sin_solucion"` y la razón lo dice explícitamente.

A-470 converge en **40 iteraciones** con SOR ω = 1.6 y tolerancia `1e-8`, con residual `2.79e-11` A: los dos criterios numéricos se cumplen con margen amplio.

## 8. Compatibilidad con A-470

A-470 (`R22 5 0 470`) es la solución de drenaje recomendada en `propuestas_de_solucion.md` §10 y el caso de referencia medido. Contraste con los límites recomendados en §5.5:

| Magnitud | Valor de A-470 | Límite propuesto | Margen | % del límite | `cumple` |
| --- | ---: | ---: | ---: | ---: | --- |
| Corriente de la rama | 6.511 mA | 17.90 mA | 11.39 mA (factor 2,75) | 36.4 % | `true` |
| Potencia de la rama | 19.926 mW | 125 mW | 105.07 mW (factor 6,27) | 15.9 % | `true` |
| ΔV entre vecinos | 0.49989 V | `null` | no aplica | — | `null` |
| Residual | 2.79e-11 A | 2,27e-8 A (`1e-6 · max\|b\|`) | factor 8,1e2 | — | `true` |
| Convergencia | sí, 40 iteraciones | obligatoria | — | — | `true` |
| Nodos en alerta o peligro | 0 (9 seguros) | 0 | — | — | `true` |
| Potencial máximo | 3.0603 V | 3.2 V (80 % de 4 V) | 0.1397 V | 95.6 % de 3.2 V | (vía criterio 3) |

**A-470 sigue aceptada y la recomendación no cambia.** Lo confirma la evidencia medida del documento de cierre: con límites de **16.3 mA / 125 mW / ΔV null** la candidata sigue aceptada y la recomendada sigue siendo A-470. Con los valores de esta ficha el resultado es el mismo y con más margen en corriente, porque 17.90 mA > 16.3 mA: A-470 pasaría del 39,9 % al 36,4 % del límite de corriente.

**Diferencia entre 16.3 mA y 17.90 mA, y qué implica.** Los dos números salen de la misma ecuación, `I_max = √(0.125/R)`, con distinto `R`:

- **16.3 mA** es `I_max(470 Ω)`: está calibrado sobre el valor recomendado, es decir sobre una única resistencia del conjunto. Es correcto para A-470, pero deja fuera de cobertura a 390 Ω, que admite hasta 17,90 mA: si se enviara sólo ese valor, el criterio de corriente se volvería más estricto que la física para la candidata de 390 Ω y podría rechazar una rama válida.
- **17.90 mA** es `I_max(390 Ω)`, la resistencia más chica del conjunto generado, y por eso es la constante que cubre a las tres.

La consecuencia práctica es nula para el resultado de la demostración: las dos constantes aceptan A-470 y ninguna cambia la recomendación. Lo que cambia es la robustez del criterio frente a las otras candidatas del conjunto y la claridad del supuesto: 17.90 mA se deriva del conjunto, 16.3 mA del valor recomendado.

Ninguna de las dos constantes se activa por defecto: si el cliente no envía `limites`, `corriente_rama` responde `cumple: null` como en la evidencia (junto con `potencia_rama` y `delta_v_vecinos`).

## 9. Qué queda por confirmar

1. **Potencia nominal real de las resistencias del montaje.** Toda la aritmética de §5 supone 1/4 W. Si el montaje usa 1/2 W o 1/8 W, `potencia_max_W` y `corriente_max_A` se recalculan con `P_max = 0,5 · P_nom` y `I_max = √(P_max/R)`.
2. **Criterio de ΔV.** Si se quiere un límite normativo de tensión de paso o de contacto, hace falta definir la norma aplicable, el terreno y la geometría: es un trabajo fuera del alcance del proyecto (§6). Mientras tanto, `delta_v_max_V` sigue en `null`.
3. **Límites propios del montaje físico.** Resistencia de contacto de los electrodos, resistividad del terreno, longitud y sección de los conductores, y la corriente de falla real: son datos del montaje que el modelo no representa y que ninguna cifra de esta ficha puede sustituir.
4. **Validez del conjunto E12 generado** para otros tamaños de malla: las constantes de §5.5 se calibraron sobre 390–560 Ω, el conjunto que produce la malla 3×3. Con otra malla, la Capa 5 propone otros valores y hay que volver a verificar la cobertura.

## 10. Advertencia final

El semáforo clasifica el **potencial nodal absoluto** contra un límite didáctico y configurable. Un veredicto «9 seguros / 0 alerta / 0 peligro» significa que ningún nodo supera el 80 % de ese límite arbitrario; **no** significa que la instalación sea segura.

En particular:

- **No certifica seguridad eléctrica** ni reemplaza una evaluación normativa.
- **No evalúa tensión de paso ni de contacto**, que son las magnitudes que las normas de puesta a tierra limitan.
- Las candidatas son simulaciones académicas de una grilla resistiva; **no son instrucciones para intervenir instalaciones reales**.
- Aceptar una candidata sólo indica que cumple los criterios numéricos y los límites configurados que se hayan enviado. Los límites que quedan en `null` no se evaluaron, y la respuesta lo informa en `advertencias`.

## 11. Documentos relacionados

- [`contrato_api.md`](contrato_api.md): §7.2 petición y `limites.*`, §7.3 respuesta, §7.5 reglas de aceptación y selección, §7.6 decisiones acordadas.
- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): §10 ejemplo numérico de referencia y §11 limitaciones.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): semáforo, umbrales y veredicto global.
- [`modelo_matematico.md`](modelo_matematico.md): sistema nodal, residual y equivalentes de Thévenin/Norton.
- [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md): tensión de paso y de contacto, y otras tareas fuera de alcance.

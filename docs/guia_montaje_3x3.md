# Guía de montaje y medición de la malla 3×3

Guía reproducible para obtener las nueve mediciones de potencial de la malla 3×3
de puesta a tierra: el circuito exacto, los componentes, el cableado, la
correspondencia entre la numeración de la netlist y la de la interfaz, el
procedimiento en Tinkercad y en el protoboard, el formato del CSV y los valores
teóricos con los que se comprueba que el conexionado está bien.

> **Esta guía no contiene lecturas.** Ningún valor de este documento es una
> medición. Los valores teóricos de §9 son una **predicción del modelo** y el CSV
> de §8 queda **vacío** hasta que alguien mida. Tampoco se declara instrumento,
> fecha ni incertidumbre: los completa quien mida.

| Pieza | Archivo |
| --- | --- |
| Plantilla de mediciones físicas (vacía) | `datos/mediciones_3x3.csv` || Plantilla de lecturas de Tinkercad (vacía) | `datos/mediciones_tinkercad_3x3.csv` |
| Formato del CSV | `docs/formato_mediciones.md` |
| Lector y validador del CSV | `backend/capa3_traduccion/mediciones.py` |
| Endpoint que compara simulación y medición | `POST /validacion` (`docs/contrato_api.md`) |
| Vista que muestra la comparación | `frontend/src/views/Validacion/Validacion.tsx` |

Convenciones de esta guía: los valores eléctricos usan punto decimal, igual que
la netlist y el CSV. La **referencia de potencial es el nodo 0** (tierra
profunda, `V = 0`), que no es una incógnita.

---

## 1. Netlist exacta

Es la netlist canónica de la malla 3×3: la devuelve `POST /malla` con
`{"filas": 3, "columnas": 3, "nodo_falla": 4}` y es la misma que guarda
`datos/malla_3x3.json`. Se reproduce textualmente.

```text
# Malla 3x3, enlaces de 1000 ohm, fuga de 10000 ohm por nodo, fuente de 5 V con 220 ohm en serie en el nodo 5
.malla 3 3
R1 1 2 1000
R2 2 3 1000
R3 4 5 1000
R4 5 6 1000
R5 7 8 1000
R6 8 9 1000
R7 1 4 1000
R8 2 5 1000
R9 3 6 1000
R10 4 7 1000
R11 5 8 1000
R12 6 9 1000
R13 1 0 10000
R14 2 0 10000
R15 3 0 10000
R16 4 0 10000
R17 5 0 10000
R18 6 0 10000
R19 7 0 10000
R20 8 0 10000
R21 9 0 10000
V1 5 0 5 220
```

La grilla de la directiva `.malla 3 3` y sus conexiones:

```text
 1 ── 2 ── 3
 │    │    │
 4 ── 5 ── 6        cada nodo, además, con una R de 10 kΩ al nodo 0 (GND)
 │    │    │        V1: 5 V entre el nodo 5 y GND, con 220 Ω en serie
 7 ── 8 ── 9
```

Detalles que no conviene pasar por alto:

- `.malla 3 3` ubica el nodo `k` en la fila `(k-1)//3` y la columna `(k-1)%3`,
  con la fila 0 arriba (`docs/formato_netlist.md` §2.3).
- `V1 5 0 5 220` es una fuente de **5 V** entre el nodo positivo `5` y el nodo
  negativo `0`, con **220 Ω en serie**. Físicamente: borne + de la fuente → 220 Ω
  → nodo central; borne − → GND.
- Las fugas `R13…R21` son obligatorias: sin un camino resistivo a GND la matriz
  de conductancias es singular.

---

## 2. Componentes

| Cantidad | Componente | Función en la red |
| --- | --- | --- |
| 12 | Resistencia de 1 kΩ | Enlaces entre nodos vecinos (`R1…R12`) |
| 9 | Resistencia de 10 kΩ | Fugas a GND, una por nodo (`R13…R21`) |
| 1 | Resistencia de 220 Ω | Serie de la fuente (`V1`) |
| 1 | Fuente DC de 5 V | Alimenta el nodo central a través de los 220 Ω |
| 1 | Protoboard y cable de conexión | Montaje físico |
| 1 | Multímetro digital (escala de tensión DC) | Lectura de los nueve potenciales |

- **Total de resistencias: 22** (12 enlaces + 9 fugas + 1 serie). La red que ve
  el solver tiene 21 resistores entre nodos más la rama de la fuente.
- **Tinkercad no necesita ningún componente físico**: todo el circuito (§5) se
  arma con los componentes virtuales del simulador. Las resistencias y la fuente
  del protoboard no se usan en §5.

---

## 3. Tabla de conexiones

Numeración de la netlist (§1). El **nodo 0 es GND**, la referencia de potencial.

| Elemento | Valor | Nodo A | Nodo B | Tramo de la grilla |
| --- | --- | --- | --- | --- |
| R1 | 1 kΩ | 1 | 2 | fila superior, izquierda → centro |
| R2 | 1 kΩ | 2 | 3 | fila superior, centro → derecha |
| R3 | 1 kΩ | 4 | 5 | fila media, izquierda → centro |
| R4 | 1 kΩ | 5 | 6 | fila media, centro → derecha |
| R5 | 1 kΩ | 7 | 8 | fila inferior, izquierda → centro |
| R6 | 1 kΩ | 8 | 9 | fila inferior, centro → derecha |
| R7 | 1 kΩ | 1 | 4 | columna izquierda, arriba → medio |
| R8 | 1 kΩ | 2 | 5 | columna central, arriba → medio |
| R9 | 1 kΩ | 3 | 6 | columna derecha, arriba → medio |
| R10 | 1 kΩ | 4 | 7 | columna izquierda, medio → abajo |
| R11 | 1 kΩ | 5 | 8 | columna central, medio → abajo |
| R12 | 1 kΩ | 6 | 9 | columna derecha, medio → abajo |
| R13 | 10 kΩ | 1 | 0 | fuga del nodo 1 a GND |
| R14 | 10 kΩ | 2 | 0 | fuga del nodo 2 a GND |
| R15 | 10 kΩ | 3 | 0 | fuga del nodo 3 a GND |
| R16 | 10 kΩ | 4 | 0 | fuga del nodo 4 a GND |
| R17 | 10 kΩ | 5 | 0 | fuga del nodo 5 a GND |
| R18 | 10 kΩ | 6 | 0 | fuga del nodo 6 a GND |
| R19 | 10 kΩ | 7 | 0 | fuga del nodo 7 a GND |
| R20 | 10 kΩ | 8 | 0 | fuga del nodo 8 a GND |
| R21 | 10 kΩ | 9 | 0 | fuga del nodo 9 a GND |
| V1 | 5 V + 220 Ω | borne − a **0 (GND)** | 220 Ω en serie con el borne + al nodo **5** | fuente |

Cuidado con dos confusiones frecuentes:

- **El nodo 0 no es el nodo 1.** Todos los retornos y la punta negra del
  multímetro van a una barra común que representa el nodo 0; esa barra **no** se
  cablea a ningún nodo 1…9 salvo a través de las fugas de 10 kΩ y de la fuente.
- **La fuente no alimenta al nodo 1 ni al 9.** Va al nodo **5** (netlist), que en
  la interfaz es el índice **4**, el centro de la grilla.

---

## 4. Correspondencia de numeración

La netlist numera los nodos desde 1; la API y la interfaz usan índices
**0-based**: `índice = nodo − 1`. La directiva `.malla 3 3` asigna
`fila = (índice)//3` y `columna = (índice)%3`, con la fila 0 arriba.

| Nodo netlist | Índice 0-based (API e interfaz) | Posición (fila, columna) | Zona |
| ---: | ---: | --- | --- |
| 1 | 0 | (0, 0) | esquina |
| 2 | 1 | (0, 1) | borde |
| 3 | 2 | (0, 2) | esquina |
| 4 | 3 | (1, 0) | borde |
| 5 | **4** | (1, 1) | **centro (nodo de falla)** |
| 6 | 5 | (1, 2) | borde |
| 7 | 6 | (2, 0) | esquina |
| 8 | 7 | (2, 1) | borde |
| 9 | 8 | (2, 2) | esquina |

> **Esta tabla decide todo.** El CSV, la vista Validación, el mapa de calor y la
> tabla de potenciales usan el índice 0-based. Si se anota en el CSV la
> numeración de la netlist (1…9), las nueve lecturas quedan corridas un nodo y
> la comparación resulta inútil: el error aparece como un desajuste grande y
> sistemático, no como un error de medición.

---

## 5. Procedimiento en Tinkercad

**Tinkercad es un simulador externo.** Sus lecturas son la predicción de otro
motor de cálculo, no mediciones físicas: sirven para comprobar que el
conexionado se armó como dice la netlist, no para validar el modelo contra la
realidad.

1. **Crear el circuito.** Tinkercad → *Circuits* → *Create new Circuit*. Ponerle
   un nombre que incluya `3x3` (por ejemplo `malla_3x3_tinkercad`).
2. **Colocar un protoboard** (*Breadboard Small*) como placa de trabajo: da filas
   cómodas para los nodos. Una fila del protoboard es un nodo.
3. **Colocar las 12 resistencias de enlace.** Reproducir la grilla 3×3: los
   enlaces horizontales (`R1`, `R2`, `R3`, `R4`, `R5`, `R6`) y los verticales
   (`R7`…`R12`), según la tabla de §3.
4. **Asignar los valores.** Clic en cada resistencia → desplegable de valor →
   `1 kΩ`. Tinkercad admite el valor como texto (`1k`); usar `1 kΩ` en las 12 de
   enlace, `10 kΩ` en las 9 de fuga y `220 Ω` en la serie.
5. **Colocar las 9 fugas a GND.** Una resistencia de `10 kΩ` desde cada nodo
   (`1`…`9`) hasta el riel de tierra del protoboard, que representa el nodo 0.
6. **Colocar la fuente.** *Power Supply* (o *Battery*) configurada en **5 V**.
   Borne positivo → resistencia de `220 Ω` → nodo central (netlist `5`,
   índice `4`). Borne negativo → riel de tierra (nodo 0).
7. **Cablear con colores por función** para poder auditar el montaje: un color
   para los enlaces, otro para las fugas y otro para la fuente. Tinkercad colorea
   los cables al pasar el cursor por el extremo.
8. **Fijar la fuente en 5 V.** Comprobar que el valor quedó en `5 V` y que la
   serie de `220 Ω` está realmente en la rama de la fuente, no en un enlace: si
   se coloca en otro lado cambia todos los potenciales.
9. **Colocar el multímetro.** Componente *Multimeter*. Punta **negra** al riel de
   tierra (nodo 0) y punta **roja** al nodo que se mide. Seleccionar la función
   *Voltage* (DC).
10. **Simular.** *Start Simulation*. El multímetro muestra la tensión del nodo
    respecto de GND; se puede pausar la simulación para anotar con comodidad.
    Mover la punta roja nodo por nodo (§6) sin detener la simulación.
11. **Anotar las nueve lecturas** en `datos/mediciones_tinkercad_3x3.csv` (§8),
    sin copiarlas a `datos/mediciones_3x3.csv`: esa plantilla es para el montaje
    físico y se mantiene vacía.

El multímetro de Tinkercad es **ideal**, de impedancia de entrada infinita: no
reproduce el efecto de carga de un instrumento real (§7).

---

## 6. Procedimiento de medición de los nueve potenciales

Vale tanto para el protoboard como para Tinkercad:

1. **Verificar la fuente** antes de medir: 5 V entre los extremos de la fuente y
   los 220 Ω en serie con el nodo central.
2. **Punta negra fija en GND (nodo 0)** durante toda la serie de mediciones. No
   moverla entre nodos: es la referencia de los nueve potenciales.
3. **Punta roja nodo por nodo.** Poner la punta en el cuerpo del nodo (el punto
   donde se unen los enlaces y la fuga), no sobre el terminal de una resistencia:
   el terminal es el mismo nodo, pero el contacto es menos firme.
4. **Orden sugerido** (primero la comprobación de simetría, la falla al final):

   | Orden | Nodos netlist | Índices 0-based |
   | --- | --- | --- |
   | 1 | 1, 3, 7, 9 | 0, 2, 6, 8 (esquinas) |
   | 2 | 2, 4, 6, 8 | 1, 3, 5, 7 (bordes) |
   | 3 | 5 | 4 (centro) |

5. **Esperar la lectura estable** antes de anotar. Si el número oscila, anotar el
   valor medio y consignarlo en `observacion`.
6. **Anotar en el CSV con el índice 0-based** (§4), una fila por nodo, con
   `medido_V` en voltios y punto decimal.
7. **Qué escribir en `observacion`** (columna opcional; la vista la muestra en la
   tabla por nodo): condición de la lectura o desvío observado. Ejemplos de
   contenido útil: `lectura estable`, `oscila ±0.02 V`, `punta sin contacto`,
   `nodo recableado`, `resistor de 10 kΩ medido en 9.87 kΩ`. No repetir el valor,
   que ya está en `medido_V`.
8. **Registrar metadatos** al final de la serie: `instrumento`, `fecha`,
   `incertidumbre_V`, `condiciones`, `responsable` (§8). En `condiciones`,
   anotar la **tensión real de la fuente** medida en el paso 1: la simulación
   supone 5 V exactos, y una fuente de 4.9 V baja los nueve potenciales un 2 %.
9. **Redactar la conclusión** después de cargar el CSV en la vista Validación,
   con los errores que muestra la vista, y escribirla en `# conclusion:`. La vista
   la muestra en su apartado *Conclusión*.

---

## 7. Aviso de carga del instrumento

Un multímetro real no es ideal: su impedancia de entrada típica es de
**10 MΩ** y al conectarlo entre un nodo y GND queda **en paralelo** con la red
de ese nodo. Esa resistencia adicional desvía corriente y hace que las lecturas
queden **por debajo** del potencial que hay sin instrumento.

Orden de magnitud. La resistencia equivalente vista entre cualquier nodo y GND
no puede superar la fuga de 10 kΩ de ese nodo, que es un camino a tierra en
paralelo con el resto de la red. Con `R_Th ≤ 10 kΩ` y `R_m = 10 MΩ`:

```text
ΔV / V = R_Th / (R_Th + R_m) ≤ 10 kΩ / 10.01 MΩ ≈ 0.1 %
```

Es decir, como máximo una décima de por ciento: del orden de **3.6 mV**
sobre una lectura de 3.59 V y de **4.3 mV** sobre 4.29 V. En la práctica la
desviación es menor, porque el resto de la red reduce `R_Th` por debajo de los
10 kΩ de la fuga. Un instrumento de menor impedancia (por ejemplo 1 MΩ) llevaría
el efecto a ~1 % y a decenas de milivoltios: anotar el modelo del instrumento en
`# instrumento:` permite explicar diferencias de ese tamaño.

Consecuencias para la validación:

- El **multímetro de Tinkercad es ideal**: no reproduce el efecto. Por eso
  Tinkercad y el montaje físico **no tienen por qué coincidir exactamente**, y
  una diferencia de pocos milivoltios entre ambos es esperable, no un error de
  cableado.
- El efecto de carga **baja** las lecturas respecto de la predicción del modelo,
  que no incluye el instrumento. Se espera un sesgo negativo pequeño y del mismo
  signo en los nueve nodos.
- Comparar Tinkercad contra el montaje físico es comparar un motor de cálculo con
  un instrumento; ninguna de las dos cosas reemplaza la otra.

---

## 8. Formato exacto del CSV

Las dos plantillas cumplen `docs/formato_mediciones.md` y las acepta
`leer_mediciones_csv` (`backend/capa3_traduccion/mediciones.py`):

| Regla | Detalle |
| --- | --- |
| Metadatos | Líneas `# clave: valor` **antes** de la cabecera; la clave no lleva espacios. Las demás líneas `#` son comentarios. |
| Cabecera | Obligatoria: `nodo,medido_V` y, opcional, `observacion`. Cualquier otra columna es un error. |
| `nodo` | Entero **0-based** (0…8). No puede repetirse. |
| `medido_V` | Potencial respecto de GND en voltios. **Vacío = sin medición**. |
| Separador | `,` con punto decimal, o `;` con coma decimal (hoja de cálculo en español). Se elige por la cabecera. |
| Codificación | UTF-8; se admite BOM. |
| `incertidumbre_V` | Metadato opcional; si es un número positivo eleva el umbral del error relativo. |

Plantilla **física** (`datos/mediciones_3x3.csv`), que se completa después del
montaje. Los valores van vacíos hasta que se midan; este bloque es el formato, no
una medición:

```csv
# instrumento:
# fecha:
# incertidumbre_V:
# responsable:
# condiciones: fuente de 5 V con 220 Ω en el nodo 4; enlaces de 1 kΩ; fugas de 10 kΩ
# conclusion:
nodo,medido_V,observacion
0,,
1,,
2,,
3,,
4,,
5,,
6,,
7,,
8,,
```

Plantilla de **Tinkercad** (`datos/mediciones_tinkercad_3x3.csv`), independiente
de la física. Es el mismo formato, con los metadatos que la identifican como
simulador externo:

```csv
# instrumento: Tinkercad (simulador externo, no es una medición física)
# fecha:
# incertidumbre_V:
# responsable:
# conclusion:
nodo,medido_V,observacion
0,,
1,,
2,,
3,,
4,,
5,,
6,,
7,,
8,,
```

Uso de cada archivo:

- `datos/mediciones_3x3.csv` → montaje físico. **Está vacía a propósito**: no se
  completa con lecturas de simulador.
- `datos/mediciones_tinkercad_3x3.csv` → lecturas del simulador. Si se carga en
  la vista Validación, la comparación sigue siendo **simulación frente a
  simulación externa**; no es evidencia experimental y debe informarse así.
- Los dos se pueden cargar en la vista Validación (*Cargar mediciones*) o enviar
  en `POST /validacion` como `mediciones_csv`. La respuesta trae `metadatos`,
  la tabla por nodo y el resumen de errores.

---

## 9. Valores teóricos esperados

Predicción del **modelo nodal** para esta netlist, calculada con una **solución
directa densa independiente** (`numpy.linalg.solve`), con residuo
`|G·V − b|∞ = 6.9e-18`. **No** provienen de los solvers iterativos de GroundSafe
ni de un endpoint del proyecto.

| Índice 0-based | Nodo netlist | V (V) | Zona |
| --- | --- | ---: | --- |
| 0, 2, 6, 8 | 1, 3, 7, 9 | **3.417612** | esquinas |
| 1, 3, 5, 7 | 2, 4, 6, 8 | **3.588492** | bordes |
| 4 | 5 | **4.289103** | centro (falla) |

**Esto es una predicción del modelo para verificar el conexionado, no una
referencia experimental.** No dice nada sobre el terreno real ni reemplaza una
medición: sirve para detectar un cableado equivocado antes de gastar tiempo
midiendo.

**La comprobación más rápida es el patrón de simetría:**

- las **4 esquinas** (índices 0, 2, 6, 8) deben dar el **mismo** valor;
- los **4 bordes** (índices 1, 3, 5, 7) deben dar el **mismo** valor;
- los bordes quedan **por encima** de las esquinas (≈ 0.17 V más);
- el **centro** (índice 4) es distinto y el mayor de todos: es el nodo de falla.

Si las cuatro esquinas coinciden entre sí y los cuatro bordes también, el
cableado está bien. Una tolerancia razonable para dar por buena la simetría es la
resolución del instrumento que se esté usando.

---

## 10. Qué hacer si no coinciden

Diagnóstico por el patrón de simetría, del síntoma más probable al menos
probable:

| Síntoma | Causa probable | Cómo distinguirlo |
| --- | --- | --- |
| Todas las lecturas corridas un nodo respecto de la tabla | Se anotó la numeración de la netlist (1…9) en el CSV 0-based | El valor del índice 0 es el que debería estar en el índice 1; comparar una fila del CSV con §4 |
| Las esquinas no coinciden entre sí | Un enlace que toca esa esquina falta o tiene el valor equivocado | Medir con el óhmetro los enlaces de esa esquina: todos deben dar 1 kΩ |
| Los bordes no coinciden entre sí | Enlace vertical (`R7`…`R12`) mal conectado | Revisar el cruce de la columna del borde que se desvía |
| Un solo nodo alto, por encima de lo que predice §9 para su zona | Falta la fuga de 10 kΩ de ese nodo | Medir la fuga a GND de ese nodo: debe dar 10 kΩ |
| Ninguna simetría y faltan caminos a GND | Una fuga quedó entre dos nodos en lugar de llegar al riel del nodo 0 | Verificar la continuidad de cada fuga al riel del nodo 0, una por una |
| El centro no es el mayor | La fuente está en otro nodo | Comprobar la rama de la fuente: 5 V → 220 Ω → nodo central |
| Todo un 5–10 % bajo, mismo signo en los nueve nodos | Fuente por debajo de 5 V. La red es lineal: los nueve potenciales escalan con la tensión de la fuente. La carga del instrumento (§7) no llega a ese tamaño: es ≤ 0.1 % con 10 MΩ y ~1 % con 1 MΩ | Si el cociente `medido / teórico` (§9) es el mismo en los nueve nodos, es la fuente. Medirla en vacío y anotar el valor real en `# condiciones:` |
| Simetría correcta pero valores distintos de §9 | Diferencias reales de las resistencias (tolerancia) o fuente no exacta a 5 V | Medir los valores reales de las resistencias y anotarlos en `# condiciones:` |

Si el cableado no se puede corregir en el momento, **dejar `medido_V` vacío en
los nodos dudosos** y explicarlo en `observacion`: la vista Validación trata esos
nodos como *sin medición* y no inventa un error.

---

## Evidencias

Lo que conviene conservar, con la ruta exacta donde va:

| Evidencia | Ruta | Estado |
| --- | --- | --- |
| Fotografía del montaje en protoboard | `frontend/public/validacion/montaje_3x3.jpg` | Pendiente: la vista la muestra sola si existe; si no, indica *pendiente* |
| Primer plano del conexionado y de la fuente (5 V y 220 Ω en serie) | `frontend/public/validacion/conexionado_3x3.jpg` | Propuesto |
| Captura de la pantalla de Tinkercad con el multímetro leyendo un nodo | `frontend/public/validacion/tinkercad_3x3.png` | Propuesto |
| CSV con las nueve lecturas físicas | `datos/mediciones_3x3.csv` | Pendiente: vacío a propósito |
| CSV con las lecturas de Tinkercad | `datos/mediciones_tinkercad_3x3.csv` | Pendiente: lo completa quien simule |

La vista Validación solo carga `montaje_3x3.jpg`
(`frontend/src/views/Validacion/Validacion.tsx`, constante `RUTA_FOTO`); las
demás son evidencia de respaldo y no se muestran en la aplicación. Ninguna de
estas imágenes existe todavía: esta tabla indica dónde guardarlas, no que estén
hechas.

---

## Documentos relacionados

- `docs/formato_mediciones.md`: formato del CSV, fórmulas de error y respuesta de
  `POST /validacion`.
- `docs/formato_netlist.md`: sintaxis de la netlist, nodo 0 y directiva `.malla`.
- `docs/manual_usuario.md`: qué muestra la vista Validación.
- `datos/malla_3x3.json`: netlist canónica y solución de referencia del proyecto.
- `docs/criterios_aceptacion.md`: criterios de aceptación y el estado de los
  límites físicos.

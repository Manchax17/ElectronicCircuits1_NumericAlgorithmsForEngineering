# Casos de estudio oficiales

Los tres escenarios de malla que el proyecto usa como casos de estudio quedan
**aprobados y consolidados** por L (pedido de cierre del Sprint 3, S1). Este
documento los fija y justifica la elección.

Los escenarios se declaran una sola vez en
`frontend/src/datos/casos_estudio.json` y la vista
`frontend/src/views/CasosReales/CasosReales.tsx` los resuelve con la API
(`POST /malla` + `POST /simular`). No hay escenarios escritos en el código de la
interfaz: agregar o cambiar un caso es editar ese JSON.

Todas las cifras de comportamiento de este documento provienen de la sección
«Evidencia medida» del pedido de cierre (`odd/tasks/cierre-pendientes-fabiano.md`)
o de corridas puntuales contra la API, y se identifican como tales en cada tabla.
No son mediciones físicas.

> **Aviso de método.** El `tiempo_s` de `POST /simular` mide el endpoint completo,
> incluida la trayectoria paso a paso, y por eso no es el costo del método
> numérico. Las cifras de costo de este documento son del **solver puro**
> (mediana de 5 corridas en caliente). Esa es también la razón por la que en las
> mediciones por HTTP la malla 10×10 aparece «más lenta» que la 20×20; esos
> tiempos no se usan acá.

## 1. Los tres casos oficiales

| id | escenario | filas × columnas | incógnitas | nodo de falla (0-based) | zona de la falla |
| --- | --- | --- | ---: | ---: | --- |
| `caso-1` | Malla 3×3 (validada en Tinkercad) | 3 × 3 | 9 | 4 | centro |
| `caso-2` | Malla 10×10 con falla central | 10 × 10 | 100 | 55 | centro |
| `caso-3` | Malla 20×20 con falla en la esquina | 20 × 20 | 400 | 0 | esquina (fila 0, columna 0) |

En el JSON, `nodo_falla: null` significa «nodo central»: `POST /malla` lo
resuelve en 4 para la 3×3 y en 55 para la 10×10; el `caso-3` fija el 0 explícito.

Los tres se resuelven con los **mismos parámetros físicos** del proyecto —
enlaces de 1 kΩ, fugas de 10 kΩ por nodo y fuente de falla de 5 V con 220 Ω en
serie (`contrato_api.md` §1) — y con los parámetros numéricos por defecto del
servidor: SOR con ω = 1.6, tolerancia `1e-8`, máximo 10 000 iteraciones y
`limite_v = 4.0 V`. Que los parámetros sean idénticos es lo que hace comparables
los resultados entre casos.

## 2. Justificación de la elección

### 2.1 Cantidad de incógnitas

El sistema lineal `G·V = b` tiene **9, 100 y 400 incógnitas**: un potencial por
nodo, sin contar la referencia de tierra (nodo 0 de la netlist), que no es
incógnita porque vale 0 V por definición (`modelo_matematico.md` §4.1). El
crecimiento es de 9 a 100 (×11,1) y de 100 a 400 (×4): la 3×3 es un sistema que
cabe en una hoja, la 20×20 ya no.

### 2.2 Dimensiones y estructura de la matriz de conductancias

Las dimensiones son **9×9, 100×100 y 400×400**. La matriz no se arma densa: el
proyecto la guarda como diagonal más vecinos (`modelo_matematico.md` §7), así
que el costo de memoria y de cada iteración se mide por entradas no nulas.

**Estructura.** Para una malla de `m × m` con enlaces de 1 kΩ y una fuga de
10 kΩ por nodo, cada fila de `G` tiene:

- un término diagonal `G_ii` = suma de las conductancias de los enlaces que
  inciden en el nodo **más** el aporte de su fuga a GND (`1/10 000 = 0.0001 S`);
- un acoplamiento `G_ij = G_ji = −1/1 000 = −0.001 S` por cada enlace al nodo
  vecino `j`, y nada fuera de los cuatro vecinos de la grilla.

El grado del nodo decide la diagonal: esquina 2 enlaces, borde 3, interior 4. La
tabla siguiente descompone la diagonal medida del caso 3×3 (evidencia medida):

| zona | enlaces | aporte de los enlaces | fuga a GND | diagonal `G_ii` |
| --- | ---: | ---: | ---: | ---: |
| esquina | 2 | 0.0020 S | 0.0001 S | **0.0021 S** |
| borde | 3 | 0.0030 S | 0.0001 S | **0.0031 S** |
| interior | 4 | 0.0040 S | 0.0001 S | **0.0041 S** |
| interior con la fuente de falla | 4 | 0.0040 S | 0.0001 S | **0.0086455 S** |

La fila del nodo de falla suma además la rama de la fuente: `1/220 = 0.0045455 S`
(Norton de la fuente de 5 V con 220 Ω en serie). Por eso la diagonal medida del
centro de la 3×3 es `0.008645 S` (0.0041 + 0.0045455) y el término independiente
es `b₄ = 5/220 = 0.022727 A`; el resto de `b` es cero. En el caso 3, la falla
cae en una esquina, así que su diagonal es `0.0066455 S`
(0.0021 + 0.0045455, medido como 6.645455 mS en la estructura de `POST /malla`).

La diagonal completa del caso 3×3, en la evidencia medida, es

```
[0.0021, 0.0031, 0.0021, 0.0031, 0.008645, 0.0031, 0.0021, 0.0031, 0.0021] S
```

que es la de la tabla: esquinas, bordes y centro.

**Propiedades que importan para el estudio.** `G` es simétrica, definida
positiva, dispersa y estrictamente diagonalmente dominante (la fuga de 10 kΩ
está en **todas** las filas, incluidas las esquinas), con estructura de M-matriz.
De ahí sale la garantía de convergencia de Jacobi, Gauss-Seidel, SOR y SSOR para
`0 < ω < 2` (`modelo_matematico.md` §5.1–5.4 y §6.3): los cuatro métodos son
aplicables a los tres casos, y compararlos tiene sentido.

**Entradas no nulas.** Con `diagonal` + `2 · enlaces`:

| caso | matriz | enlaces | entradas no nulas | matriz densa equivalente |
| --- | --- | ---: | ---: | ---: |
| 3×3 | 9×9 | 12 | 33 | 81 |
| 10×10 | 100×100 | 180 | 460 | 10 000 |
| 20×20 | 400×400 | 760 | 1 920 | 160 000 |

De 3×3 a 20×20 las incógnitas crecen ×44 y las entradas no nulas ×58, mientras
la matriz densa crecería ×1 975. En la 50×50 (2 500 incógnitas) el formato
disperso son 12 300 entradas contra 6 250 000 densas, el mismo orden que estima
`modelo_matematico.md` §7.

### 2.3 Cantidad de conexiones eléctricas

| caso | enlaces de 1 kΩ | fugas de 10 kΩ | enlaces por nodo |
| --- | ---: | ---: | ---: |
| 3×3 | 12 | 9 | 1,3 |
| 10×10 | 180 | 100 | 1,8 |
| 20×20 | 760 | 400 | 1,9 |

Los enlaces siguen la fórmula `2·m·(m−1)` para una grilla de `m × m`: 12, 180 y
760. La relación enlaces por nodo crece con el tamaño porque la proporción de
nodos con grado bajo disminuye: en la 3×3, 4 de 9 nodos son esquinas y 4 son
bordes, así que solo 1 de 9 es interior; en la 20×20, 324 de 400 son interiores.
El límite es 2 enlaces por nodo cuando `m → ∞`, y de ahí que la serie
1,3 → 1,8 → 1,9 se acerque sin llegar.

**Qué implica en la matriz.** Más conexiones significa **más acoplamientos no
nulos**: 24 entradas fuera de la diagonal en la 3×3, 360 en la 10×10 y 1 520 en
la 20×20. Cada iteración de cualquier método recorre esos acoplamientos, así que
el costo por iteración crece con el tamaño aunque la cantidad de incógnitas no
lo haga en la misma proporción.

### 2.4 Ubicación de la falla: centro contra esquina

La ubicación cambia el resultado por una razón **topológica**, no eléctrica:

- un nodo **central** cuelga de 4 enlaces e inyecta la corriente en cuatro
  direcciones, es decir reparte el retorno entre cuatro caminos en paralelo;
- una **esquina** cuelga de 2 enlaces y no puede repartir nada: toda la
  corriente de falla vuelve por dos ramas, así que el nodo concentra el máximo
  de la red.

Lo medido, en el caso 3×3 (evidencia medida): el centro llega a **4.289103 V** y
las esquinas a **3.417612 V**. La diferencia es 0.871491 V, un 25,5 % más sobre
la esquina.

Para separar ubicación de tamaño — porque el `caso-3` cambia las dos cosas a la
vez — se corrieron las dos ubicaciones en la misma malla con la API del proyecto
(SOR ω = 1.6, tolerancia `1e-8`, parámetros por defecto), y el efecto se
reproduce en los dos extremos:

| malla | falla en el centro | falla en la esquina | diferencia |
| --- | ---: | ---: | ---: |
| 3×3 | 4.289103 V (107,2 %, peligro) | 4.400295 V (110,0 %, peligro) | +0.111192 V (+2,6 %) |
| 20×20 | 3.370353 V (84,3 %, alerta) | 4.127477 V (103,2 %, peligro) | +0.757124 V (+22,5 %) |

En la 20×20 la misma malla pasa de 399 nodos seguros y 1 en alerta (falla
central) a 399 seguros y 1 en peligro (falla en la esquina): la única diferencia
es dónde se inyecta. Por eso el tercer caso es de falla descentrada; con falla
central habría sido un segundo caso de escala, no de topología.

### 2.5 Distribución de potenciales

Para el caso 3×3 los nueve potenciales son conocidos y simétricos. La evidencia
medida los agrupa en tres zonas:

| zona | índices 0-based | nodos de netlist | potencial | % del límite de 4 V | semáforo |
| --- | --- | --- | ---: | ---: | --- |
| esquinas | 0, 2, 6, 8 | 1, 3, 7, 9 | **3.417612 V** | 85,4 % | alerta |
| bordes | 1, 3, 5, 7 | 2, 4, 6, 8 | **3.588492 V** | 89,7 % | alerta |
| centro (falla) | 4 | 5 | **4.289103 V** | 107,2 % | peligro |

Estos valores no son una salida más del mismo solver: se obtuvieron con una
solución **directa densa** (`numpy.linalg.solve`) del sistema nodal 3×3,
calculada aparte de los métodos iterativos del proyecto, con residuo
`|G·V − b|∞ = 6.9e-18`. Que la API devuelva 4.289103 V con Jacobi, Gauss-Seidel,
SOR y SSOR confirma que los cuatro métodos llegan al mismo punto en este caso.

**La simetría** es la de la grilla con inyección central: hay cuatro esquinas
equivalentes, cuatro bordes equivalentes y un centro único, así que hay solo tres
valores distintos. El potencial crece de forma monótona desde las esquinas hacia
el centro —3.417612 V < 3.588492 V < 4.289103 V— porque cada paso hacia adentro
agrega caminos de retorno en paralelo y aleja la caída de la fuente. Los saltos
son chicos (0,171 V entre esquina y borde, 0,701 V entre borde y centro) y el
centro es el único nodo que supera el límite.

Para los otros dos casos **no hay valores por nodo**: solo se conoce el máximo,
medido con la API con los parámetros por defecto:

| caso | potencial máximo | nodo del máximo | % del límite | semáforo | nodos S / A / P |
| --- | ---: | ---: | ---: | --- | --- |
| 10×10 (falla central) | **3.427909 V** | 55 (fila 5, columna 5) | 85,7 % | alerta | 99 / 1 / 0 |
| 20×20 (falla en la esquina) | **4.127477 V** | 0 (esquina) | 103,2 % | peligro | 399 / 0 / 1 |

Con falla central, el máximo baja al crecer la malla (4.289 → 3.428 → 3.370 V
con la falla en el centro de la 20×20): más nodos y más fugas significan más
caminos de retorno en paralelo. Con la falla en la esquina, el máximo **vuelve a
superar el límite** en la malla de 400 nodos, y por eso el caso 3 no es un caso
más grande del caso 2.

### 2.6 Comportamiento y costo de los cuatro métodos

Costo del **solver puro** — mediana de 5 corridas en caliente, tolerancia `1e-8`,
SOR ω = 1.6 — en iteraciones y milisegundos (evidencia medida):

| caso | n | matriz | enlaces | fugas | Jacobi | Gauss-Seidel | SOR | SSOR |
| --- | ---: | --- | ---: | ---: | --- | --- | --- | --- |
| 3×3 | 9 | 9×9 | 12 | 9 | 138 / 1,9 ms | 71 / 0,6 ms | **40 / 0,4 ms** | 50 / 1,3 ms |
| 10×10 | 100 | 100×100 | 180 | 100 | 484 / 70,9 ms | 247 / 36,7 ms | **48 / 8,1 ms** | 63 / 19,4 ms |
| 20×20 | 400 | 400×400 | 760 | 400 | 515 / 312,2 ms | 266 / 173,6 ms | **64 / 39,4 ms** | 54 / 67,9 ms |
| 50×50 (referencia, no es caso de estudio) | 2500 | 2500×2500 | 4900 | 2500 | 481 / 680,5 ms | 249 / 357,9 ms | 76 / 112,3 ms | **41 / 117,2 ms** |

La fila de la 20×20 de esa tabla se midió con la falla **en el centro**: sus
conteos (SOR 64) coinciden exactamente con esa configuración y no con la del
`caso-3`. Los conteos de los tres casos oficiales, tal como los resuelve la API
con los parámetros por defecto, son:

| caso oficial | Jacobi | Gauss-Seidel | SOR | SSOR | convergencia |
| --- | ---: | ---: | ---: | ---: | --- |
| `caso-1` 3×3, falla central | 138 | 71 | **40** | 50 | los cuatro |
| `caso-2` 10×10, falla central | 484 | 247 | **48** | 63 | los cuatro |
| `caso-3` 20×20, falla en la esquina | 490 | 238 | **49** | 48 | los cuatro |

Qué muestran las dos tablas:

- **SOR es el más rápido en la 3×3 y en la 10×10**: 40 y 48 iteraciones, y el
  menor tiempo en las tres filas de la tabla de costo (0,4 / 8,1 / 39,4 ms).
  Con ω = 1.6 la sobre-relajación paga desde la malla más chica. En la 20×20 con
  falla en la esquina queda a una iteración del mínimo (49 contra 48 de SSOR),
  pero SSOR paga el doble por iteración.
- **Gauss-Seidel converge en aproximadamente la mitad de iteraciones que
  Jacobi**: 71 contra 138 (0,51), 247 contra 484 (0,51) y 266 contra 515 (0,52).
  Es lo esperable: Gauss-Seidel usa en cada nodo los valores ya actualizados del
  mismo barrido.
- **Jacobi es el más caro en tiempo en todos los tamaños**: 1,9 / 70,9 / 312,2 /
  680,5 ms. Es el método de referencia del estudio, no el candidato.
- **SSOR no gana en ninguna de las tres mallas pequeñas**: 50 contra 40 en la
  3×3 y 63 contra 48 en la 10×10; en la 20×20 con falla en la esquina queda
  prácticamente empatado (48 contra 49) y en la fila de costo de la 20×20
  central gana en iteraciones (54 contra 64) pero pierde en tiempo (67,9 contra
  39,4 ms), porque cada iteración de SSOR son dos barridos: 1,257 ms por
  iteración contra 0,616 ms de SOR en esa malla.
- **La ventaja de ω aparece con el tamaño.** En la 50×50, SSOR baja a 41
  iteraciones contra 76 de SOR — el único punto de la tabla donde SSOR gana en
  conteo por un margen amplio —, aunque el costo por iteración sigue siendo el
  doble y los tiempos quedan casi iguales (117,2 contra 112,3 ms). Los conteos
  de todos los métodos crecen con el tamaño porque el radio espectral de la
  matriz de Jacobi se acerca a 1: ρ(B_J) = 0,874 (3×3), 0,969 (10×10) y 0,973
  (20×20) según `modelo_matematico.md` §6.4. Esa es justamente la razón por la
  que el estudio de ω necesita una malla grande, y por la que la 50×50 existe
  como referencia numérica aunque no sea un caso de estudio (§3).

## 3. Por qué estos tres y no otros

La elección cubre tres regímenes distintos, y cada uno aporta algo que los otros
no aportan:

- **Pequeño (`caso-1`, 3×3).** Es el caso verificable a mano y contra el
  montaje: 9 incógnitas, 12 enlaces, una diagonal que se escribe entera (0.0021,
  0.0031, 0.008645 S) y nueve potenciales que se pueden contrastar con las nueve
  mediciones del laboratorio. Es también el caso donde los cuatro métodos
  llegan al mismo resultado con el costo más bajo.
- **Mediano (`caso-2`, 10×10).** Es donde el costo de los métodos ya se separa
  sin ambigüedad: Jacobi 484 iteraciones contra 48 de SOR — un factor 10 — y
  70,9 ms contra 8,1 ms. Con 100 incógnitas alcanza para que la diferencia no
  sea ruido de medición y todavía se resuelve en milisegundos, así que la vista
  puede mostrar los tres casos juntos.
- **Grande con falla descentrada (`caso-3`, 20×20).** Es donde la topología
  cambia el resultado: 4.127477 V contra 3.370353 V con la falla en el centro de
  la misma malla. Sin este caso, el estudio concluiría que agrandar la malla
  siempre baja el potencial máximo, que es falso en cuanto la falla se descentra.

La **50×50 no es un caso de estudio.** Aparece solo como referencia numérica de
dónde SSOR supera a SOR en iteraciones (41 contra 76) y como banco de prueba del
estudio de ω de `modelo_matematico.md` §6.4. No entra al estudio por tres
razones: 2 500 incógnitas están fuera del alcance de una verificación manual,
los conteos de los cuatro métodos se acercan entre sí (481 / 249 / 76 / 41) y
una petición a `POST /solucion` en esa malla cuesta del orden de 7,3 s
(`contrato_api.md` §7.7.5), tiempo que no es razonable para un caso de la vista
comparativa.

## 4. El límite de 4 V

El límite de 4 V es un **criterio didáctico configurable**, sin validez
normativa (`contrato_api.md` §1; `diagnostico_electrico.md` §3). No proviene de
ninguna norma y no se le atribuye respaldo normativo. Con la fuente de falla de
5 V, 4 V son el 80 % de la fuente nominal, la misma fracción que el semáforo usa
como borde de alerta: por debajo de 3,2 V el nodo es seguro, entre 3,2 V y 4 V
queda en alerta y por encima de 4 V, en peligro.

Aplicado a los tres casos oficiales:

| caso | potencial máximo | % del límite | semáforo | nodos S / A / P |
| --- | ---: | ---: | --- | --- |
| `caso-1` | 4.289103 V | 107,2 % | peligro | 0 / 8 / 1 |
| `caso-2` | 3.427909 V | 85,7 % | alerta | 99 / 1 / 0 |
| `caso-3` | 4.127477 V | 103,2 % | peligro | 399 / 0 / 1 |

El límite clasifica el potencial nodal absoluto respecto de tierra. Cambiarlo
—`limite_v` es configurable— cambia la clasificación, pero no los potenciales
calculados. El proyecto lo conserva como criterio de trabajo, no como umbral de
seguridad: el semáforo indica dónde mirar, no si la instalación es segura.

## 5. Qué NO demuestran estos casos

- **No demuestran que la instalación sea segura.** Un nodo en «seguro» significa
  que su potencial nodal está por debajo del 80 % de un límite didáctico, nada
  más.
- **No dicen nada sobre tensión de paso ni de contacto**, que son las magnitudes
  con las que se evalúa el riesgo de una puesta a tierra real
  (`diagnostico_electrico.md` §4.2–4.3 y §7; `modelo_matematico.md` §10 y §12).
- **No tienen validez normativa.** No certifican IEEE Std 80 ni ninguna otra
  práctica; son un modelo resistivo a escala de laboratorio.
- **No son una validación experimental.** Los nueve potenciales del `caso-1` son
  una predicción del modelo, comprobada numéricamente con una solución directa
  independiente. El equipo decidió no hacer el montaje físico: el `caso-1` se
  contrasta con las lecturas de Tinkercad (`datos/mediciones_tinkercad_3x3.csv`),
  que son una validación cruzada entre simuladores, no una medición.
  `datos/mediciones_3x3.csv` queda como plantilla física vacía.
- **El `caso-2` y el `caso-3` no existen como montaje.** Son mallas sintéticas
  generadas por `POST /malla` con los parámetros del proyecto; no hay protoboard
  de 100 ni de 400 nodos.
- **No comparan más métodos ni más parámetros que los medidos:** Jacobi,
  Gauss-Seidel, SOR con ω = 1.6 y SSOR, con tolerancia `1e-8`. Un ω distinto
  puede cambiar los conteos, aunque no la solución del sistema.

## 6. Dónde viven los casos oficiales

| Pieza | Archivo o endpoint |
| --- | --- |
| Declaración de los tres escenarios | `frontend/src/datos/casos_estudio.json` |
| Vista que los resuelve y compara | `frontend/src/views/CasosReales/CasosReales.tsx` |
| Generador de la netlist de la malla | `POST /malla` (`contrato_api.md` §2.4) |
| Resolución y semáforo | `POST /simular` (`contrato_api.md` §2.6) |

El campo `instrucciones` del JSON deja constancia de que estos tres escenarios
son los oficiales aprobados por L. Los casos tienen `filas` y `columnas` (la
netlist la genera la API) y `nodo_falla` en índices 0-based.

## 7. Documentos relacionados

- [`contrato_api.md`](contrato_api.md): convenciones, parámetros físicos, límite
  didáctico (§1) y endpoints empleados (§2.4, §2.6).
- [`modelo_matematico.md`](modelo_matematico.md): construcción de `G` y `b`,
  propiedades (§5), ω de Young (§6.4), almacenamiento disperso (§7) y la malla
  3×3 (§8).
- [`diagnostico_electrico.md`](diagnostico_electrico.md): semáforo y qué no
  evalúa.
- [`guia_montaje_3x3.md`](guia_montaje_3x3.md): el montaje del `caso-1` y las
  nueve mediciones pendientes.
- [`criterios_aceptacion.md`](criterios_aceptacion.md): criterios con los que se
  evalúa una corrección del `caso-1`.
- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): la rama de 470 Ω que
  deja la malla 3×3 en 9/0/0.

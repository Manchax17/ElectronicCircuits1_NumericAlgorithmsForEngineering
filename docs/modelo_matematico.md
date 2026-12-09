# Modelo matemático: \(G\,V = b\)

Documento de referencia teórica para las capas 3 (traducción), 4 (métodos numéricos) y 5 (servicios). Describe el problema que resuelve el sistema y los fundamentos de los equivalentes de Thévenin y Norton. Las funcionalidades marcadas como pendientes no están implementadas en el código actual.

## 1. Objetivo

Dado un circuito resistivo lineal con fuentes independientes, se busca el vector de voltajes nodales \(V\) que satisface el sistema lineal

\[
G\,V = b,
\]

donde:

- \(G \in \mathbb{R}^{n \times n}\) es la **matriz de conductancias** (admitancias) del circuito.
- \(V \in \mathbb{R}^{n}\) es el vector de **voltajes nodales** respecto al nodo de referencia.
- \(b \in \mathbb{R}^{n}\) es el vector de **corrientes independientes** inyectadas en cada nodo. En el código se llama `b`; en la teoría también se denota \(I\).
- \(n\) es el número de nodos desconocidos (todos menos el nodo de referencia/tierra).

Este sistema es la base del **análisis nodal** en su versión resistiva y es el punto de entrada de los métodos iterativos de la Capa 4.

## 2. Notación

| Símbolo | Significado | Unidad |
| --- | --- | --- |
| \(V_a\) | Voltaje del nodo \(a\) respecto a tierra | V |
| \(R_{ab}\) | Resistencia entre los nodos \(a\) y \(b\) | \(\Omega\) |
| \(G_{ab} = 1/R_{ab}\) | Conductancia de la rama \(a\)-\(b\) | S |
| \(I_s\) | Corriente de una fuente independiente | A |
| \(G\) | Matriz de conductancias nodales | S |
| \(b\) | Vector de corrientes nodales | A |

Convención de signos: las corrientes que **salen** de un nodo se consideran positivas en la ecuación de Kirchhoff; una fuente que **inyecta** corriente hacia el nodo contribuye con signo positivo en \(b\).

## 3. Leyes fundamentales

### 3.1 Ley de corrientes de Kirchhoff (KCL)

Para cada nodo \(a\), la suma algebraica de las corrientes que salen del nodo es cero:

\[
\sum_{b \neq a} I_{a \to b} + I_{a,\text{fuentes}} = 0.
\]

### 3.2 Ley de Ohm

La corriente que circula por una resistencia \(R_{ab}\) desde \(a\) hacia \(b\) es

\[
I_{a \to b} = \frac{V_a - V_b}{R_{ab}} = G_{ab}\,(V_a - V_b).
\]

Sustituyendo en KCL y agrupando por voltajes se obtiene una ecuación lineal por nodo.

## 4. Análisis nodal y construcción de \(G\) y \(b\)

Para cada resistencia \(R_{ab}\) conectada entre los nodos \(a\) y \(b\), con \(g = 1/R_{ab}\):

\[
G_{aa} \mathrel{+}= g, \qquad
G_{bb} \mathrel{+}= g, \qquad
G_{ab} \mathrel{-}= g, \qquad
G_{ba} \mathrel{-}= g.
\]

Para cada fuente de corriente independiente \(I_s\):

- si la fuente **inyecta** corriente en el nodo \(a\): \(b_a \mathrel{+}= I_s\);
- si la fuente **extrae** corriente del nodo \(a\): \(b_a \mathrel{-}= I_s\).

Las resistencias conectadas al nodo de referencia (tierra) solo aportan a su diagonal: \(G_{aa} \mathrel{+}= 1/R_{a0}\).

### 4.1 Nodo de referencia

El sistema \(G V = b\) solo tiene solución única si se fija una referencia de potencial. Se elige un nodo de tierra con \(V_0 = 0\) y se **elimina su fila y columna** de \(G\) (o se impone la condición directamente). Sin esta referencia, \(G\) es singular porque sumar una constante a todos los voltajes deja las corrientes invariantes.

En la implementación, el nodo 0 de la netlist es tierra y no aparece en el vector de incógnitas.

### 4.2 Ejemplo mínimo (solo teoría)

Circuito con nodos 1 y 2, tierra en el nodo 0, resistencia \(R_1\) entre 1 y tierra, resistencia \(R_2\) entre 1 y 2, y una fuente de corriente \(I_s\) inyectando en el nodo 1:

\[
G =
\begin{bmatrix}
\dfrac{1}{R_1} + \dfrac{1}{R_2} & -\dfrac{1}{R_2} \\[6pt]
-\dfrac{1}{R_2} & \dfrac{1}{R_2}
\end{bmatrix},
\qquad
b =
\begin{bmatrix}
I_s \\
0
\end{bmatrix}.
\]

Resolver \(G V = b\) entrega \(V_1\) y \(V_2\). Este ejemplo muestra la estructura general: diagonal con la suma de conductancias incidentes y fuera de la diagonal los acoplamientos negativos.

## 5. Propiedades de \(G\)

### 5.1 Simetría

La ley de Ohm es recíproca, por lo que

\[
G = G^{T}.
\]

La contribución de cada resistencia es simétrica: \(G_{ab} = G_{ba} = -1/R_{ab}\).

### 5.2 Definida positiva

Supónganse resistencias positivas y conductancias finitas y positivas. Forme el grafo de nodos incógnita con las ramas resistivas como aristas. \(G\) es **simétrica definida positiva** (SDP) si y solo si cada componente conexa tiene al menos un camino resistivo a tierra. En efecto,

\[
x^TGx=\sum_{(a,b)\in\mathcal E}\frac{(x_a-x_b)^2}{R_{ab}}+
\sum_a\frac{x_a^2}{R_{a0}}\ge0.
\]

La energía solo puede anularse si \(x\) es constante en cada componente y cero en cualquier componente que tenga camino a tierra. Si alguna componente carece de camino a tierra, un vector constante no nulo en esa componente da \(x^TGx=0\), por lo que \(G\) es singular. Cuando todas las componentes tienen camino a tierra, la energía es positiva para todo \(x\ne0\); entonces \(G\) es invertible, el sistema tiene solución única y sus autovalores son reales y positivos.

En este modelo resistivo pasivo, las fuentes independientes modifican el vector derecho, no la definitud de \(G\). Fuentes ideales de tensión requieren otra formulación y quedan fuera de esta matriz conductiva simple. La Capa 3 detecta las componentes sin referencia.

### 5.3 Dispersa

Cada nodo físico se conecta solo a unos pocos nodos vecinos. Por ello cada fila de \(G\) tiene a lo sumo \(d_a + 1\) entradas no nulas, donde \(d_a\) es el grado del nodo \(a\). Para circuitos grandes:

\[
\text{nnz}(G) \ll n^2.
\]

Esta dispersidad es la razón principal para preferir métodos iterativos sobre una inversión directa de \(G\).

### 5.4 Dominancia diagonal y estructura de M-matriz

En un circuito resistivo típico:

\[
G_{aa}=\sum_{b\ne a}|G_{ab}|+G_{a0},\qquad
G_{ab}\le0\quad(a\ne b).
\]

Así, \(G\) es una **M-matriz** débilmente dominante por filas. Cada componente conexa de la malla incógnita produce un bloque irreducible; si tiene camino a tierra, al menos una fila del bloque es estrictamente dominante. Bajo estas hipótesis Jacobi y Gauss-Seidel convergen. Para varias componentes, la condición debe cumplirse bloque a bloque. La dominancia débil por sí sola no garantiza convergencia.

## 6. Métodos iterativos

La Capa 4 resuelve \(GV=b\). Sea \(d_i=G_{ii}\), \(\mathcal N_i=\texttt{vecinos}[i]\), y cada \((j,g_{ij})\in\mathcal N_i\) el término fuera de diagonal \(G_{ij}\). La fila es

\[
d_iV_i+\sum_{(j,g_{ij})\in\mathcal N_i}g_{ij}V_j=b_i.
\]

Se supone \(d_i\ne0\). Todas las sumas recorren solo vecinos almacenados.

### 6.1 Fórmulas de actualización

**Jacobi** (usa solo la iteración anterior):

\[
V_i^{(k+1)}=\frac{b_i-\sum_{(j,g_{ij})\in\mathcal N_i}g_{ij}V_j^{(k)}}{d_i}.
\]

**Gauss-Seidel** en recorrido creciente (valores nuevos para \(j<i\), anteriores para \(j>i\)):

\[
V_i^{(k+1)}=\frac{b_i-\sum_{\substack{(j,g_{ij})\in\mathcal N_i\\j<i}}g_{ij}V_j^{(k+1)}-\sum_{\substack{(j,g_{ij})\in\mathcal N_i\\j>i}}g_{ij}V_j^{(k)}}{d_i}.
\]

**SOR**:

\[
V_i^{(k+1)}=(1-\omega)V_i^{(k)}+\frac{\omega}{d_i}\left(b_i-\sum_{\substack{(j,g_{ij})\in\mathcal N_i\\j<i}}g_{ij}V_j^{(k+1)}-\sum_{\substack{(j,g_{ij})\in\mathcal N_i\\j>i}}g_{ij}V_j^{(k)}\right).
\]

**SSOR** aplica una barrida hacia adelante y otra hacia atrás, ambas con \(\omega\). Para \(i=0,\ldots,n-1\):

\[
Y_i=(1-\omega)V_i^{(k)}+\frac{\omega}{d_i}\left(b_i-\sum_{\substack{j<i\\(j,g_{ij})\in\mathcal N_i}}g_{ij}Y_j-\sum_{\substack{j>i\\(j,g_{ij})\in\mathcal N_i}}g_{ij}V_j^{(k)}\right),
\]

y luego, para \(i=n-1,\ldots,0\):

\[
V_i^{(k+1)}=(1-\omega)Y_i+\frac{\omega}{d_i}\left(b_i-\sum_{\substack{j<i\\(j,g_{ij})\in\mathcal N_i}}g_{ij}Y_j-\sum_{\substack{j>i\\(j,g_{ij})\in\mathcal N_i}}g_{ij}V_j^{(k+1)}\right).
\]

Jacobi y Gauss-Seidel reciben \(\omega\) por la firma común, pero no lo usan. La Capa 2 valida siempre \(0<\omega<2\).

Con la representación diagonal más vecinos, cada iteración recorre las entradas no nulas de la matriz; su costo es \(O(\mathrm{nnz})\). SSOR realiza dos barridos, que mantienen ese mismo orden asintótico por iteración. El trabajo equivalente de SSOR es \(2\times\) sus iteraciones.

### 6.2 Criterio de parada, residual y error

Se parte de \(V^{(0)}=0\). Después de cada iteración se calcula la variación máxima entre los potenciales nuevos y anteriores:

\[
\Delta^{(k)}=\max_i\left|V_i^{(k+1)}-V_i^{(k)}\right|.
\]

El método se detiene cuando \(\Delta^{(k)}<\text{tolerancia}\) o cuando llega a `max_iteraciones`. Si alcanza el máximo sin cumplir el criterio, `convergio = False`. El campo `historial` guarda \(\Delta^{(k)}\) en cada iteración.

Al terminar, se calcula una sola vez el residual absoluto máximo:

\[
r_i=b_i-d_iV_i-\sum_{(j,g_{ij})\in\mathcal N_i}g_{ij}V_j,
\qquad
\texttt{residual\_max}=\lVert b-GV\rVert_\infty=\max_i|r_i|.
\]

Por tanto, `historial` mide el cambio entre iteraciones y `residual_max` mide el error de la solución final en la ecuación \(GV=b\). El residual no es el criterio de parada. Como el criterio no divide por \(\lVert b\rVert_\infty\), el caso \(b=0\) no necesita una regla especial.

Con tolerancia \(10^{-8}\), el fixture ideal de 1 mA da 435 iteraciones para Jacobi, 219 para Gauss-Seidel y 38 para SOR con \(\omega=1.6\). En la malla física de 5 V con 220 \(\Omega\) en serie da 138, 71 y 40, respectivamente. Con el residual relativo como criterio, el fixture ideal daba 465, 228 y 37 iteraciones.

### 6.3 Hipótesis de convergencia

Para la iteración estacionaria \(V^{(k+1)}=TV^{(k)}+c\), la condición necesaria y suficiente para converger desde todo vector inicial es \(\rho(T)<1\).

- **Jacobi:** suficiente que \(G\) sea estrictamente dominante por filas en todas sus filas. También basta que sea irreducible, débilmente dominante por filas y estricta en al menos una fila. Si es reducible, este segundo resultado se aplica a cada bloque irreducible y cada bloque debe satisfacer ambas propiedades. SDP por sí sola no es una garantía suficiente para Jacobi.
- **Gauss-Seidel:** las mismas condiciones de dominancia son suficientes; además, cualquier matriz SDP da convergencia.
- **SOR (teorema de Ostrowski-Reich):** si \(G\) es simétrica definida positiva, converge si y solo si \(0<\omega<2\). El intervalo de \(\omega\) sin la hipótesis SDP no da esa garantía.
- **SSOR:** para la iteración estándar de dos barridas definida arriba y \(G\) SDP, converge si y solo si \(0<\omega<2\).

Las afirmaciones presuponen diagonal no nula. Resistencias positivas y un camino a tierra por componente dan SDP; cada bloque es además irreducible, débilmente dominante y estricto en al menos una fila, por lo que las garantías de Jacobi y Gauss-Seidel también aplican.

> La convergencia depende de las propiedades espectrales de \(G\) y del valor de \(\omega\). La Capa 2 valida los parámetros; la Capa 4 aplica el criterio de parada; la Capa 5 compara y exporta los resultados.

### 6.4 Parámetro \(\omega\) óptimo (fórmula de Young)

Para matrices con ordenamiento consistente y propiedad A, cuyos valores propios de \(B_J\) son reales y con \(\rho(B_J)<1\), la fórmula de Young para el parámetro asintóticamente óptimo de SOR es

\[
\omega_{\mathrm{Young}}=\frac{2}{1+\sqrt{1-\rho^2}},
\qquad \rho=\rho(B_J),
\]

donde \(B_J=I-D^{-1}G\) es la matriz de iteración de Jacobi. La malla de cinco puntos con recorrido natural cumple estas hipótesis. Para una netlist arbitraria, el valor calculado es una heurística; si \(G\) es SDP, la convergencia de SOR y SSOR sigue garantizada para \(0<\omega<2\).

El radio se estima mediante iteración de potencias sobre \(B_J^2\), aplicando dos veces \(B_Jv=-D^{-1}(L+U)v\). En una malla, los valores propios aparecen en pares \(+\lambda\) y \(-\lambda\); iterar sobre \(B_J\) puede oscilar entre ambos signos, mientras que \(B_J^2\) elimina esa oscilación. La estimación por potencias queda ligeramente por debajo del radio real y produce un \(\omega\) algo menor. Es el lado seguro: excederse en \(\omega\) penaliza más que quedarse corto. El resultado se limita al intervalo \([1.0,1.95]\).

Se usa el mismo \(\omega_{\mathrm{Young}}\) para SOR y SSOR, sin amortiguarlo. Se midieron los conteos de la tabla en la malla física 3×3 y en mallas sintéticas de 10×10 y 20×20 con los mismos valores (enlaces de 1 kΩ, fugas de 10 kΩ y fuente de 5 V con 220 Ω en el centro), con tolerancia \(10^{-8}\):

| Malla | \(\rho(B_J)\) | \(\omega\) Young | SOR \(\omega=1.6\) | SOR \(\omega\) Young | SSOR \(0.9\,\omega\) | SSOR \(\omega\) Young |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3×3 | 0.874 | 1.346 | 40 | 24 | 38 | 37 |
| 10×10 | 0.969 | 1.602 | 48 | 46 | 69 | 63 |
| 20×20 | 0.973 | 1.628 | 64 | 52 | 63 | 54 |

En el fixture ideal de 1 mA, \(\rho=0.9639\) y \(\omega_{\mathrm{Young}}=1.5796\). Allí SOR necesita 40 iteraciones con Young frente a 38 con \(\omega=1.6\): el óptimo asintótico no necesariamente minimiza las iteraciones para una tolerancia finita. Para SSOR en ese fixture, amortiguar mejora algo: 110 iteraciones con \(\omega=1.4\), frente a 117 con \(\omega=1.5\) y 134 con \(\omega=1.6\). Ese fixture ideal no es el sistema que usa la aplicación.

La búsqueda en cuadrícula con tolerancia relajada \(10^{-2}\) se descartó porque la curva es plana entre 1.2 y 1.5 y selecciona mal el mínimo.

Se implementa en `backend/capa4_metodos/omega.py` (`omega_optimo(matriz)`); la Capa 2 puede llamarla cuando el usuario elija ω automático.

**Selección de ω.** El módulo `backend/capa4_metodos/seleccion_omega.py` usa Young solo si se justifican sus hipótesis: matriz simétrica con diagonal positiva, ordenación consistente y \(\rho(B_J)<1\). La ordenación consistente se comprueba recorriendo el grafo y asignando un nivel \(\gamma\) a cada nodo (\(+1\) hacia un índice mayor y \(-1\) hacia uno menor); se detectan contradicciones entre niveles. La malla recorrida por filas cumple \(\gamma=\text{fila} + \text{columna}\); un enlace diagonal o salteado rompe esa ordenación. Si las hipótesis no se justifican, se barre \(0<\omega<2\) con una rejilla de 1.0 a 1.9 y tres rondas de refinamiento, evaluadas con tolerancia \(10^{-6}\). Para SSOR se usa la semilla \(1+0.5(\omega_{SOR}-1)\) y una rejilla común que incluye 1.0 y el \(\omega\) de Young. La semilla no es un óptimo demostrado: con tolerancia \(10^{-8}\), SSOR requiere 39, 83 y 80 iteraciones en mallas de 3×3, 10×10 y 20×20, respectivamente, frente a 37, 63 y 54 con el \(\omega\) de Young. Los barridos se cuentan como una pasada por iteración en SOR y dos en SSOR. La selección registra el \(\omega\) sugerido, el efectivo (se admite un valor manual) y su tiempo aparte del tiempo de resolución.

### 6.5 Ejemplo de una actualización SOR (caso sintético)

El fixture `backend/tests/fixtures/esqueleto_sprint3.json` contiene un caso de dos nodos, tres resistencias de 1 kΩ y una fuente de 1 mA, sin `.malla`, con \(\omega=1.2\) y máximo dos iteraciones. Las filas, en mS, V y mA, son

\[
2V_0 - V_1 = 1,
\qquad
2V_1 - V_0 = 0.
\]

Partiendo de \(V^{(0)}=[0,0]\), en la primera iteración:

1. **Nodo 0.** El punto Gauss-Seidel es
   \[
   \frac{1-0}{2}=0.5\ \text{V},
   \]
   y SOR da
   \[
   (1-1.2)\cdot 0 + 1.2\cdot 0.5 = 0.6\ \text{V}.
   \]
2. **Nodo 1.** El nodo 0 ya vale 0.6 V en el barrido actual. El punto Gauss-Seidel es
   \[
   \frac{0-(-1)\cdot 0.6}{2}=0.3\ \text{V},
   \]
   y SOR da
   \[
   (1-1.2)\cdot 0 + 1.2\cdot 0.3 = 0.36\ \text{V}.
   \]

La instantánea después de la primera iteración es \([0.6, 0.36]\) V. Después de la segunda es \([0.696, 0.3456]\) V. Esta explicación es manual: la API actual solo devuelve esas instantáneas en `trayectoria`, no el detalle de cada actualización por fila. La variación de un nodo es \(V_{\text{después}}-V_{\text{antes}}\); no es el residual \(b-GV\) ni el máximo cambio registrado al final de una iteración.

## 7. Almacenamiento disperso

El sistema se guarda como diagonal más vecinos:

- `diagonal[i]` = \(G_{ii}\);
- `vecinos[i]` = pares \([j, G_{ij}]\) con \(j\ne i\);
- `b[i]` = \(b_i\).

No se almacenan los ceros. Para una malla de 50×50 (2500 incógnitas), la matriz densa tendría 6 250 000 entradas; el formato disperso ronda las 12 500 entradas contando la diagonal. Esta representación permite que cada iteración cueste \(O(\mathrm{nnz})\).

## 8. Ejemplo: malla 3×3

La malla del fixture tiene nodos del netlist 1 a 9 (índices 0 a 8), resistencias de \(1\,\Omega\) entre vecinos horizontales y verticales, fugas de \(10\,\Omega\) a tierra en todos los nodos e inyección de \(1\,A\) en el nodo 5 (índice 4). El fixture `backend/tests/fixtures/malla_3x3.json` contiene la netlist y la matriz dispersa. La diagonal es \([2.1,3.1,2.1,3.1,4.1,3.1,2.1,3.1,2.1]\), los acoplamientos entre vecinos son \(-1\,S\), y \(b=[0,0,0,0,1,0,0,0,0]^T\,A\).

La solución generada con `numpy.linalg.solve`, en voltios, es

\[
V\approx[1.05764146,\ 1.11052353,\ 1.05764146,\ 1.11052353,\ 1.32734003,\ 1.11052353,\ 1.05764146,\ 1.11052353,\ 1.05764146]^T.
\]

Para la malla nominal de `datos/malla_3x3.json` (enlaces de 1 kΩ, fugas de 10 kΩ y fuente de 5 V con 220 Ω), la solución calculada es aproximadamente:

| Zona | Potencial respecto a tierra |
| --- | ---: |
| Esquinas | 3.418 V |
| Bordes | 3.588 V |
| Centro (nodo de falla) | 4.289 V |

Con tolerancia `1e-8` y \(\omega=1.6\), las iteraciones son Jacobi 138, Gauss-Seidel 71, SOR 40 y SSOR 50 (100 barridos equivalentes).

## 9. Equivalentes de Thévenin y Norton

### 9.1 Teorema de Thévenin

Cualquier red lineal de dos terminales compuesta por resistencias y fuentes independientes puede sustituirse, vista desde esos terminales, por:

- una fuente de tensión \(V_{Th}\) igual a la tensión en circuito abierto entre los terminales;
- una resistencia \(R_{Th}\) igual a la resistencia equivalente vista desde los terminales, con las fuentes independientes desactivadas.

La representación es:

\[
V_{ab}=V_{Th}-I\,R_{Th},
\]

donde \(I\) es la corriente que sale del terminal positivo hacia la carga.

### 9.2 Teorema de Norton

La misma red puede representarse por:

- una fuente de corriente \(I_N\) igual a la corriente de cortocircuito entre los terminales;
- una resistencia \(R_N\) en paralelo con la fuente.

La relación con Thévenin es:

\[
I_N=\frac{V_{Th}}{R_{Th}},
\qquad
R_N=R_{Th}.
\]

### 9.3 Relación entre ambas representaciones

Thévenin y Norton son dos formas equivalentes de describir la misma red lineal desde dos terminales. No cambian la red física ni reducen por sí solas los potenciales de la malla. Convertir una representación en otra es un cambio de modelo, no una modificación del circuito.

### 9.4 Operación A: transformación de una fuente con resistencia en serie (implementada)

La Capa 3 implementa una transformación **local** para cada fuente de tensión con resistencia en serie:

\[
V_s \text{ en serie con } R_s
\quad\longleftrightarrow\quad
I_N=\frac{V_s}{R_s} \text{ en paralelo con } R_s.
\]

En el sistema nodal:

- la conductancia \(1/R_s\) se estampa entre los dos bornes de la fuente;
- la corriente \(I_N\) se inyecta desde el borne negativo hacia el positivo.

Esta operación es la que permite escribir `V1 5 0 5 220` en la netlist y construir `G·V = b` sin fuentes de tensión ideales. Está implementada en `backend/capa3_traduccion/constructor_sistema.py` y descrita en `backend/capa3_traduccion/netlist_reader.py`.

### 9.5 Operación B: equivalente de una red completa desde dos terminales

Obtener el equivalente de Thévenin o Norton de **toda la red** vista desde dos terminales seleccionados es una funcionalidad distinta y **no implementada**.

Para un par de terminales \(a\) y \(b\):

1. **Tensión de circuito abierto:** resolver la red original con los métodos existentes y calcular \(V_{Th}=V_a-V_b\). No se agrega una carga entre los terminales.
2. **Resistencia equivalente:** desactivar las fuentes independientes (fuentes de tensión a 0 V conservando su resistencia serie; fuentes de corriente a 0 A), inyectar una corriente de prueba \(I_{test}\) entre \(a\) y \(b\), resolver el sistema con la misma matriz de conductancias y calcular
   \[
   R_{Th}=\frac{V_a-V_b}{I_{test}}.
   \]
3. **Norton:** calcular \(I_N=V_{Th}/R_{Th}\) y \(R_N=R_{Th}\).

Para un sistema resistivo lineal, estos cálculos pueden aprovechar la matriz de conductancias y los métodos numéricos existentes. **No es necesario calcular explícitamente la inversa completa de \(G\)**: basta con resolver sistemas lineales adicionales con el mismo solver.

**Implementación.** `backend/capa4_metodos/equivalentes.py` implementa `equivalente_thevenin` y `equivalente_norton`. \(V_{Th}\) se obtiene resolviendo \(G\cdot V=b\) con SOR y el \(\omega\) de Young. Para calcular \(R_{Th}\), se desactivan las fuentes poniendo \(b=0\) y conservando \(G\), porque la resistencia serie de la fuente ya está en la diagonal; se inyecta una corriente de prueba de 1 en el terminal \(a\) (y \(-1\) en \(b\), si existe), por lo que \(R_{Th}=V_a-V_b\) para esa solución. Luego \(I_N=V_{Th}/R_{Th}\) y \(R_N=R_{Th}\). Se validan los terminales fuera de rango o iguales, la convergencia de las resoluciones y que \(R_{Th}\) sea finita y positiva. Las unidades de salida son las de \(G\) y \(b\); con \(G\) en S y \(b\) en A, los resultados se expresan en V, ohmios y A. En la malla física, para el terminal de índice 4 respecto de GND se obtiene \(V_{Th}=4.2891\) V, \(R_{Th}=188.72\) ohm e \(I_N=0.0227273\) A, que coincide con \(b[4]\). Entre los nodos 3 y 4 se obtiene \(V_{Th}=-0.7006\) V y \(R_{Th}=527.66\) ohm.

### 9.6 Diferencia entre A y B

| Operación | Qué transforma | Estado |
| --- | --- | --- |
| A. Fuente \(V\) con \(R\) en serie → Norton local | Una sola fuente y su resistencia | Implementada |
| B. Red completa desde dos terminales → Thévenin/Norton | Toda la red vista desde un par de terminales | Implementada en `capa4_metodos/equivalentes.py` (PR #19). Falta exponerla por `POST /solucion`. |

No deben confundirse. La operación A es parte de la construcción del sistema; la operación B es una herramienta de análisis para estudiar propuestas correctivas. Convertir una fuente a Norton no reduce el potencial de un nodo; para reducir potenciales hay que modificar el circuito (por ejemplo, añadir un camino resistivo a tierra).

### 9.7 Limitaciones de los equivalentes

- Solo son válidos para redes lineales resistivas con fuentes independientes.
- No se aplican a fuentes dependientes ni a elementos no lineales.
- La desactivación de fuentes debe conservar las resistencias internas.
- La orientación de los terminales define el signo de \(V_{Th}\) e \(I_N\).
- El equivalente es una representación matemática; no constituye una solución física ni una certificación de seguridad.

### 9.8 Estimación de una rama resistiva

El módulo `backend/capa4_metodos/modificaciones.py` estima el voltaje de una rama resistiva \(R_d\) añadida entre los terminales de un equivalente:

\[
V_{nuevo}=V_{Th}\frac{R_d}{R_{Th}+R_d},\qquad
I_d=\frac{V_{nuevo}}{R_d},\qquad
P_d=\frac{V_{nuevo}^{2}}{R_d},\qquad
\text{reducción porcentual}=100\frac{|V_{Th}|-|V_{nuevo}|}{|V_{Th}|}.
\]

Como la red es lineal, la fórmula es exacta para el voltaje de los terminales, pero no determina los potenciales de los demás nodos. Por eso `verificar_rama` estampa la rama en una copia de \(G\): suma \(1/R_d\) a la diagonal del terminal y, entre dos nodos, resta \(1/R_d\) a los pares de vecinos, acumulándolo si ya existen. Después resuelve la malla completa con \(\omega\) automático y devuelve el máximo potencial y la mayor diferencia entre vecinos.

Resultados sobre la malla física, con la falla en el índice 4 y el límite didáctico de 4 V:

| Variante | Máx. (V) | Corriente de la fuente (mA) | Potencia del drenaje (mW) | Mayor ΔV entre vecinos (V) |
| --- | ---: | ---: | ---: | ---: |
| Original | 4.289 | 3.23 | - | 0.701 |
| Rd 1 kΩ | 3.608 | 6.33 | 13.02 | 0.589 |
| Rd 560 Ω | 3.208 | 8.15 | 18.38 | 0.524 |
| Rd 470 Ω | 3.060 | 8.82 | 19.93 | 0.500 |

Con 470 Ω el máximo baja 28.7 %. La corriente de la fuente se obtiene como \((V_s-V_4)/R_s\) y no la calcula la Capa 4. Cumplir el semáforo no garantiza seguridad ni cumplimiento de IEEE Std 80.

## 10. Tensión de paso y de contacto

Cada nodo de la malla representa un punto discretizado del terreno y cada componente \(V_i\) es el potencial del terreno en ese punto. La **tensión de paso** entre nodos vecinos \(i\) y \(j\) es

\[
E_{\mathrm{paso}}=|V_i-V_j|,
\]

donde la distancia de paso debe definirse explícitamente; la directiva `.malla` puede declarar `separacion_m`, pero el código no la usa todavía para este cálculo. La **tensión de toque** es la diferencia entre el potencial del nodo que representa la estructura y el potencial del terreno en el punto \(i\):

\[
E_{\mathrm{toque}}=|V_{\mathrm{estructura}}-V_i|,
\]

con la identificación del nodo de estructura y el punto \(i\) de evaluación pendiente.

El código actual **no** calcula ni certifica estas magnitudes. El semáforo clasifica el potencial nodal absoluto, no la tensión de paso o de contacto. No se fijan límites normativos de IEEE Std 80.

## 11. Flujo completo del sistema

1. **Capa 3:** lee la netlist, identifica nodos y componentes, elige la referencia y construye \(G\) y \(b\) mediante estampado nodal.
2. **Capa 2:** valida parámetros y solicita la resolución del sistema.
3. **Capa 4:** recibe la matriz dispersa \((n,\text{diagonal},\text{vecinos},b)\) y ejecuta Jacobi, Gauss-Seidel, SOR o SSOR.
4. **Capa 5:** clasifica los potenciales, calcula el veredicto, prepara las series y exporta los resultados.
5. **Frontend:** consume únicamente la API de la Capa 2 y presenta los resultados.

## 12. Alcance y limitaciones del modelo

- Es un modelo resistivo, lineal y de estado estacionario.
- No incluye régimen transitorio, capacitancias, inductancias ni fuentes dependientes.
- Los nodos son una discretización del terreno; no se modela la resistividad del suelo ni la geometría tridimensional.
- Los umbrales del semáforo son didácticos y configurables; no son límites normativos.
- El modelo no sustituye un estudio de puesta a tierra conforme a IEEE Std 80.
- Los equivalentes de Thévenin/Norton y la estimación y verificación de ramas están implementados en la Capa 4. La generación automática de netlists candidatas y la selección de alternativas corresponden a las capas 3, 5 y 2.

## 13. Referencias

- R. L. Burden y J. D. Faires, *Análisis Numérico*.
- G. Strang, *Introduction to Linear Algebra*.
- C. A. Desoer y E. S. Kuh, *Basic Circuit Theory*.
- D. M. Young, *Iterative Solution of Large Linear Systems*.
- Y. Saad, *Iterative Methods for Sparse Linear Systems*.
- J. Demmel, *Applied Numerical Linear Algebra*, cap. 6.5.5, [material del autor](https://www.stat.uchicago.edu/~lekheng/courses/302/demmel/demmch6.pdf).
- N. Hu, *Linear stationary iterative methods*, [notas de UCLA](https://www.math.ucla.edu/~njhu/notes/nla/lin-iter/lsiter/).

## 14. Preguntas abiertas

1. ¿Qué modelo, distancias y ubicaciones se usarán para obtener potenciales de superficie en los cálculos de paso y toque?
2. ¿Se admitirán equivalentes Norton entre dos nodos no conectados a tierra y qué convención de orientación tendrá la netlist?
3. ¿Qué criterio de aceptación se usará para validar una propuesta correctiva y compararla con la malla original?

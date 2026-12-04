# Diagnóstico eléctrico

## 1. Alcance

Este documento describe el diagnóstico que el sistema realiza **actualmente**. El diagnóstico consiste en calcular los potenciales nodales de una malla resistiva, compararlos con un límite configurable y clasificar cada nodo con un semáforo. No es una certificación de seguridad eléctrica ni una evaluación normativa de tensiones de paso y contacto.

## 2. Flujo del diagnóstico

1. **Interpretación de la netlist.** La Capa 3 lee el texto, valida la sintaxis, la numeración de nodos y la existencia de un camino resistivo a tierra para cada componente conexa.
2. **Construcción del sistema matricial.** La Capa 3 aplica el estampado nodal y construye `G·V = b` en formato disperso. Las fuentes de tensión con resistencia en serie se transforman a su equivalente Norton local.
3. **Cálculo de potenciales nodales.** La Capa 2 selecciona el método y la Capa 4 resuelve el sistema con Jacobi, Gauss-Seidel, SOR o SSOR.
4. **Comparación con el límite.** La Capa 5 calcula, para cada nodo,
   \[
   \text{porcentaje} = \frac{|V_i|}{\text{limite\_v}}\times 100.
   \]
5. **Clasificación de nodos.** Cada nodo recibe un estado `seguro`, `alerta` o `peligro` y un color.
6. **Veredicto global.** La Capa 5 resume el peor estado de la malla, el conteo por estado y un mensaje en español.
7. **Representación visual.** El frontend muestra el mapa de calor, el visor de netlist, la ecuación del nodo, el paso a paso, la comparación de métodos, el banco virtual y la descarga CSV.

## 3. Semáforo implementado

El semáforo compara el **potencial nodal absoluto** con el límite `limite_v`:

| Estado | Condición | Color |
| --- | --- | --- |
| Seguro | \(\lvert V_i\rvert < 0.8\cdot L\) | `#22C55E` |
| Alerta | \(0.8\cdot L \le \lvert V_i\rvert \le L\) | `#EAB308` |
| Peligro | \(\lvert V_i\rvert > L\) | `#EF4444` |

Donde \(L\) es `limite_v`. Los bordes se comportan así:

- exactamente el 80 % del límite → **alerta**;
- exactamente el 100 % del límite → **alerta**;
- por encima del 100 % → **peligro**.

El límite por defecto es `4.0 V` y es configurable en la interfaz. Es un valor didáctico, no un umbral normativo.

### 3.1 Veredicto global

La Capa 5 calcula el veredicto con la siguiente prioridad:

1. Si hay al menos un nodo en `peligro`, el veredicto es `peligro`.
2. Si no hay peligro pero hay al menos un nodo en `alerta`, el veredicto es `alerta`.
3. Si todos los nodos están en `seguro`, el veredicto es `seguro`.

El mensaje indica cuántos nodos superan el límite o cuántos están entre el 80 % y el 100 %.

## 4. Qué calcula y qué no calcula el sistema

### 4.1 Potencial nodal elevado

Es lo que el sistema **sí** calcula. Cada nodo tiene un potencial respecto a tierra y el semáforo indica si su magnitud supera el 80 % o el 100 % del límite elegido.

### 4.2 Tensión de paso

La tensión de paso es la diferencia de potencial entre dos puntos del terreno separados por una distancia de paso. El modelo matemático la define teóricamente como

\[
E_{\mathrm{paso}}=|V_i-V_j|.
\]

El código actual **no** la calcula, no la clasifica y no la incluye en el veredicto. La directiva `.malla` puede declarar `separacion_m`, pero esa distancia no se usa para calcular tensiones de paso ni límites normativos.

### 4.3 Tensión de contacto

La tensión de contacto es la diferencia entre el potencial de una estructura conductora accesible y el terreno donde se encuentra una persona. El modelo matemático la define teóricamente como

\[
E_{\mathrm{toque}}=|V_{\mathrm{estructura}}-V_i|.
\]

El código actual **no** identifica un nodo de estructura, no calcula esta magnitud y no la clasifica. El semáforo no la representa.

### 4.4 Problemas de convergencia numérica

Son problemas del método iterativo, no del circuito:

- `convergio = false` cuando no se alcanzó la tolerancia antes de `max_iteraciones`;
- `residual_max` alto indica que la solución final no satisface bien `G·V = b`;
- `historial` muestra la variación por iteración;
- el tiempo y el trabajo equivalente permiten comparar métodos.

La API devuelve potenciales aun cuando no haya convergencia. Esos valores no deben interpretarse como un resultado validado. El diagnóstico de seguridad debe considerar `convergio` y `residual_max` antes de aceptar la clasificación.

### 4.5 Problemas estructurales del circuito

Son problemas de la netlist o del sistema, detectados antes o durante la construcción:

- nodos sin camino resistivo a tierra (matriz singular);
- huecos en la numeración de nodos;
- fuentes de corriente en nodos sin resistencias;
- resistencias no positivas;
- fuentes de tensión sin resistencia en serie positiva;
- `.malla` incoherente con el número de nodos;
- netlist vacía o con formato inválido.

La Capa 3 los rechaza con `ErrorNetlist` y la API responde 422 con el mensaje y, cuando aplica, la línea.

## 5. Representación visual

### 5.1 Mapa de calor

`frontend/src/components/MapaCalor.tsx` dibuja la malla como una cuadrícula SVG:

- cada nodo se colorea según el semáforo;
- en mallas con geometría declarada, las celdas intermedias usan el promedio de las magnitudes de sus cuatro esquinas;
- el nodo de falla se marca con un símbolo;
- al pasar el cursor por un nodo se resaltan sus enlaces y se muestra su ecuación nodal;
- en mallas grandes se reduce el tamaño de los nodos y se omite la etiqueta numérica.

### 5.2 Visor de netlist

`frontend/src/components/VisorNetlist.tsx` lista enlaces, fugas y fuentes en 0-based. Para una fuente de tensión muestra el valor nominal, la resistencia en serie y la corriente Norton equivalente. El hover sincroniza el resaltado con el mapa.

### 5.3 Paso a paso

`frontend/src/components/PasoAPaso.tsx` recorre las instantáneas de `trayectoria`:

- disponible solo para mallas de hasta 100 nodos;
- muestra los potenciales de la iteración seleccionada;
- el mapa de riesgo y el banco virtual siguen la iteración elegida;
- no muestra la actualización interna de cada fila ni los vecinos usados.

### 5.4 Comparación de métodos

`frontend/src/views/Comparacion.tsx` muestra la tabla de los cuatro métodos con iteraciones, `residual_max`, tiempo y trabajo equivalente; la curva de convergencia en escala logarítmica; y la conclusión automática de la Capa 4.

### 5.5 Banco virtual

`frontend/src/components/CircuitoVirtual.tsx` representa la netlist cargada como una placa con resistencias, fugas y fuentes. En la vista de simulación añade LED por nodo cuyo brillo depende de la magnitud del potencial respecto a tierra. Es una representación visual, no una medición.

### 5.6 Exportación CSV

`POST /exportar` genera una fila por nodo con potencial, porcentaje del límite, estado del semáforo y métricas del método. Es un archivo de resultados calculados, no de mediciones físicas.

## 6. Limitaciones del diagnóstico actual

- El semáforo clasifica **potencial nodal absoluto**, no tensión de paso ni tensión de contacto.
- No se modela la resistividad del terreno, la estratificación del suelo ni la geometría tridimensional.
- No se identifican estructuras metálicas ni puntos de contacto.
- No se aplican límites de IEEE Std 80 ni de otra norma.
- El límite es didáctico y configurable; cambiarlo cambia la clasificación sin cambiar el circuito.
- Un nodo en `seguro` no garantiza que la instalación sea segura: solo indica que su potencial calculado está por debajo del 80 % del límite elegido.
- Una reducción del potencial nodal no garantiza automáticamente una reducción suficiente de las tensiones de paso y contacto.
- El modelo es resistivo, lineal y de estado estacionario.

## 7. Relación con una certificación de seguridad

El semáforo actual es un **indicador de potencial nodal**. No constituye por sí mismo una certificación de seguridad eléctrica conforme a IEEE Std 80. Para una evaluación normativa serían necesarios, como mínimo:

- un modelo de terreno con resistividad y geometría;
- la definición de tensiones de paso y contacto admisibles;
- la identificación de estructuras y puntos de contacto;
- la consideración de corrientes de falla y tiempos de despeje;
- una validación experimental del modelo.

Estos aspectos quedan fuera del alcance del código actual y se registran como pendientes en [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md).

## 8. Documentos relacionados

- [`arquitectura.md`](arquitectura.md): flujo y componentes.
- [`contrato_api.md`](contrato_api.md): estructura de `nodos` y `veredicto`.
- [`modelo_matematico.md`](modelo_matematico.md): potenciales, paso y contacto.
- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): futura comparación original/modificada.

# Manual de usuario — GroundSafe Analytics

GroundSafe Analytics calcula los potenciales de una malla de puesta a tierra, modelada como una red de
resistencias. Resuelve `G·V = I` con Jacobi, Gauss-Seidel, SOR o SSOR y clasifica cada nodo con un semáforo
de seguridad. Además propone modificaciones resistivas cuando la malla supera el límite, y compara la
simulación de la malla 3×3 con las lecturas del mismo circuito en Tinkercad.

Este manual explica cómo:

1. poner en marcha la demo;
2. preparar o importar un circuito;
3. leer la simulación;
4. pedir una solución;
5. consultar la validación y los casos de estudio.

Al final hay una sección de problemas frecuentes y la lista de pruebas de interfaz.

> **Versión:** entrega del Sprint 3. Las secciones 6, 7 y 8, la importación de netlists y la descarga en
> PNG requieren que estén fusionados en `develop` los PR #25 a #30. Si algún botón de este manual no aparece
> en su copia, revise ese punto primero.

---

## 1. Requisitos

| Programa | Versión |
| --- | --- |
| Python | 3.10 o superior |
| Node.js | 18 o superior (con `npm`) |
| Navegador | Chrome, Edge o Firefox actuales |

Los comandos están escritos para una terminal bash (Linux, macOS o WSL). En PowerShell de Windows, el entorno
virtual se activa con `.venv\Scripts\Activate.ps1` en lugar de `source .venv/bin/activate`.

## 2. Poner en marcha la demo

### 2.1 Instalación (solo la primera vez)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd ../frontend
npm install
```

### 2.2 Arranque

Se necesitan **dos terminales**.

**Terminal 1: backend (API)**

```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload
```

**Terminal 2: frontend (interfaz)**

```bash
cd frontend
npm run dev
```

Abra `http://localhost:5173`.

Para comprobar el backend, abra `http://127.0.0.1:8000/health`: debe responder `{"status": "ok"}`. La
documentación interactiva de la API está en `http://127.0.0.1:8000/docs`.

### 2.3 Si el puerto 8000 está ocupado

Si otro programa usa el puerto 8000, la interfaz mostrará errores de conexión. Pasa, por ejemplo, con otro
servidor web de desarrollo. En ese caso, arranque el backend en otro puerto y avise a la interfaz:

```bash
# Terminal 1
uvicorn main:app --reload --port 8010

# Terminal 2
VITE_API_URL=http://127.0.0.1:8010 npm run dev
```

La interfaz debe seguir abierta en el puerto 5173: es el único origen que el backend acepta.

---

## 3. Recorrido general

La barra amarilla superior da acceso a las vistas:

| Enlace | Para qué sirve |
| --- | --- |
| **Contexto** | Explica el problema físico (tensión de paso y de toque), la norma IEEE Std 80 y el enfoque del proyecto. |
| **Inicio** | Prepara el circuito y los parámetros del método, y lanza la simulación. |
| **Validación** | Compara la malla 3×3 simulada con las lecturas del mismo circuito en Tinkercad (validación cruzada entre simuladores). |
| **Casos** | Muestra los escenarios de estudio con su mapa de calor y su veredicto. |

Durante una simulación, la barra muestra **Volver al Inicio**.

**Convención de nodos:** la interfaz numera los nodos desde **0**. En la netlist, en cambio, los nodos van de
1 a N y el 0 es tierra (GND). La conversión es automática.

---

## 4. Inicio: preparar el circuito

### 4.1 Generar una malla

1. En **Malla** elija el tamaño: 3×3 (la validada en Tinkercad), 10×10, 20×20 o 50×50.
2. Opcional: en **Nodo de falla** escriba el nodo donde se inyecta la corriente. Si lo deja vacío, se usa el nodo central.
3. Pulse **Generar netlist**.

La tarjeta **Malla de Puesta a Tierra** muestra la vista previa y un resumen: nodos, enlaces, fugas a tierra y
fuente.

### 4.2 Escribir o editar una netlist

Edite el texto del cuadro **Netlist** y pulse **Cargar Malla**. El formato básico es:

```text
R1 1 2 1000        # resistencia entre los nodos 1 y 2, en ohmios
R13 1 0 10000      # fuga a tierra (nodo 0)
V1 5 0 5 220       # fuente de 5 V con 220 Ω en serie, entre el nodo 5 y tierra
```

El formato completo está en [`formato_netlist.md`](formato_netlist.md).

- Si la netlist tiene un error, el mensaje indica la línea, por ejemplo: «Línea 3: …».
- Si cambia el texto sin pulsar **Cargar Malla**, aparece el aviso «La netlist cambió: pulse «Cargar Malla»
  para actualizar la vista previa», y no se puede iniciar la simulación.

### 4.3 Importar y guardar archivos

- **Importar .net / .txt**:
  - carga una netlist desde un archivo de hasta 1 MB;
  - el archivo se valida antes de reemplazar el circuito: si no es válido, se conserva el circuito actual y se muestra el motivo con su número de línea;
  - si es válido, aparece «Se importó «archivo»: N nodos.».
- **Guardar .net**: descarga la netlist vigente. Está desactivado mientras haya cambios sin cargar.

En `datos/red_irregular.net` hay una red de ejemplo que no es una malla rectangular.

### 4.4 Parámetros del método

| Parámetro | Significado |
| --- | --- |
| Método iterativo | Jacobi, Gauss-Seidel, SOR o SSOR. |
| Factor de relajación ω | Solo para SOR y SSOR. **Automático** (por defecto): lo elige la heurística de la Capa 4 sobre la matriz del circuito, y se informa como ω sugerido, ω efectivo y estrategia. **Manual**: un valor entre 0 y 2 que se usa tal cual. En Jacobi y Gauss-Seidel el control no aparece. |
| Tolerancia | Criterio de parada sobre el residual, por ejemplo `1e-8`. |
| Máx. iteraciones | Corte de seguridad si el método no converge. |
| Límite de tensión del semáforo (V) | Tensión que define el 100 % del semáforo. Por defecto, 4 V. |

Los valores inválidos se marcan en rojo junto al campo.

### 4.5 Iniciar

Pulse **Iniciar Simulación**. El botón solo se activa si hay una malla cargada, la netlist no tiene cambios
pendientes y los parámetros son válidos.

---

## 5. Simulación: leer los resultados

### 5.1 Mapa de riesgo y veredicto

Cada zona de la malla se colorea según el potencial de sus nodos, en porcentaje del límite:

| Color | Estado | Criterio |
| --- | --- | --- |
| Verde | Seguro | menos del 80 % del límite |
| Amarillo | Alerta | del 80 % al 100 % |
| Rojo | Peligro | más del 100 % |

El **veredicto** resume la malla completa. Al pasar el cursor sobre un nodo se muestran su potencial, su
porcentaje del límite y su ecuación nodal (G en mS, I en mA).

Con la 3×3 por defecto (SOR, ω automático ≈ 1,346, límite de 4 V), el nodo 4 llega a **4,289 V**. El veredicto es
**Peligro**, con 0 nodos seguros, 8 en alerta y 1 en peligro. En la configuración deshabilitada se ven el ω sugerido
por la heurística, el ω efectivo con el que se resolvió y la estrategia (hipótesis de Young, barrido, semilla SSOR,
manual o Modo Demo).

### 5.2 Circuito virtual

**Ver circuito** dibuja la netlist como un montaje en protoboard, con los potenciales calculados:

- las bandas de color de cada resistencia indican su valor;
- con el cursor o la tecla Tab se ve la lectura de cada componente.

Es una representación de la netlist: no mide nada ni modifica el circuito.

### 5.3 Análisis del método iterativo

- **Tabla comparativa** de los cuatro métodos, con iteraciones, barridos equivalentes (trabajo equivalente), `residual_max`,
  tiempo mediano y el tiempo de selección de ω informado aparte del de resolución. SOR y SSOR muestran el ω que
  eligieron (pueden ser distintos en la misma corrida).
- **Mejor método**: el que decide el criterio del comparador — converge, cumple el residual admisible `1e-6 · max|b|`
  y suma menos barridos; en empate, menor tiempo mediano. La razón numérica se muestra en la conclusión.
- **Gráfica de convergencia** del residual en escala logarítmica. **Descargar PNG** guarda la gráfica con su título.
- **Paso a paso**: muestra los potenciales iteración por iteración. Está disponible para mallas de hasta 100 nodos.

**Descargar CSV** exporta los potenciales y las métricas de la simulación. **Nueva Simulación** vuelve al Inicio.

---

## 6. Pedir una solución

Cuando la malla supera el límite, la tarjeta **Solución propuesta** de la vista Simulación busca la
modificación resistiva más sencilla que la vuelva segura.

1. Espere a que la simulación termine y converja.
2. Pulse **Proponer solución**. Si la simulación no convergió, el botón queda desactivado: no se proponen
   cambios sobre un resultado que no es válido.

La respuesta se organiza así:

| Sección | Contenido |
| --- | --- |
| Resultado | Si se encontró una solución, cuál se recomienda y por qué. |
| Problema detectado | Nodos críticos con su potencial y su porcentaje del límite. |
| Equivalentes de la red | Thévenin (V<sub>th</sub>, R<sub>th</sub>) y Norton vistos desde los terminales críticos. |
| Malla original y modificada | Los dos mapas con la misma escala. La rama nueva se dibuja en morado y con trazo discontinuo. |
| Banco virtual | El circuito de la alternativa elegida, con la rama nueva resaltada. |
| Comparación | Potencial máximo, conteo S/A/P, corriente y potencia de la fuente, ΔV máximo entre vecinos, iteraciones y residual. |
| Alternativas evaluadas | Todas las candidatas: si cumplen o por qué no. **Ver** muestra cualquiera; **.net** descarga su netlist modificada. |
| Criterios de aceptación | Cada criterio con su valor medido y su umbral. |

**Referencia, malla 3×3:** se evalúan drenajes de 560, 470 y 390 Ω a tierra en el nodo 4. La alternativa de
560 Ω no cumple: deja un nodo en alerta (máximo 3,208 V). Las de 470 y 390 Ω cumplen, y se recomienda
**470 Ω**: entre las que cumplen con el mismo número de cambios, se elige la de mayor resistencia. Con ella el
máximo baja a **3,060 V** y todos los nodos quedan seguros (9/0/0).

Si el backend todavía no ofrece este servicio, aparece «El backend todavía no expone POST /solucion». En modo
de desarrollo puede pulsar **Ver ejemplo 3×3 (solo desarrollo)**, que muestra una respuesta calculada con el
código real y marcada como ejemplo.

---

## 7. Consultar la validación

La vista **Validación** compara la malla 3×3 calculada por GroundSafe con las lecturas del mismo circuito armado
en **Tinkercad**, un simulador de circuitos externo.

> **Es una validación cruzada entre simuladores, no una validación experimental.** El equipo decidió no hacer
> el montaje físico. Tinkercad resuelve el mismo circuito con componentes ideales, así que la comparación
> comprueba que la netlist y el solver de GroundSafe reproducen ese circuito; no demuestra que el modelo
> coincida con mediciones reales. Se esperan diferencias muy pequeñas, del orden de la resolución con la que se
> anotan las lecturas. La vista lo indica con un aviso arriba.

### 7.1 Preparar las lecturas

1. Arme la malla 3×3 en Tinkercad y lea los nueve potenciales con su multímetro virtual. El circuito, la
   numeración de nodos y el procedimiento están en [`guia_montaje_3x3.md`](guia_montaje_3x3.md) §3–§6.
2. Pulse **Plantilla CSV** para descargar el archivo vacío (`mediciones_tinkercad_3x3.csv`). También está en
   `datos/mediciones_tinkercad_3x3.csv`.
3. Rellénelo con las lecturas, en voltios respecto a GND:

```csv
# instrumento: Tinkercad (simulador externo, no es una medición física)
# fecha: 2026-12-09
# incertidumbre_V: 0.001
# responsable: …
# condiciones: fuente de 5 V con 220 Ω en el nodo 4
# conclusion: …
nodo,medido_V,observacion
0,<lectura>,
1,<lectura>,
…
```

- Los nodos van de 0 a 8.
- Si deja vacío `medido_V`, ese nodo cuenta como **sin lectura**.
- `incertidumbre_V` es la resolución con la que se anotan las lecturas (0.001 si se copian tres decimales).
- Se acepta `,` como separador, o `;` con coma decimal (lo que exporta una hoja de cálculo en español).
- El formato completo está en [`formato_mediciones.md`](formato_mediciones.md).

4. Guarde el archivo como `datos/mediciones_tinkercad_3x3.csv`. **La vista lo carga sola al abrirse**: no hace
   falta ningún botón durante la presentación. Para probar otro archivo sin tocar el repositorio, pulse
   **Cargar lecturas** y elíjalo; ese archivo reemplaza al del repositorio hasta que se recargue la página.

### 7.2 Leer la comparación

- **Estado:** **Pendiente** si no hay lecturas, **Parcial** si faltan algunas y **Completa** si están las nueve.
- **Ficha:** instrumento, fecha, incertidumbre, responsable y condiciones, tomados del CSV.
- **Captura de Tinkercad:** se muestra si existe `frontend/public/validacion/tinkercad_3x3.png`.
- **Tabla por nodo:**

| Columna | Significado |
| --- | --- |
| V simulado | Potencial calculado por el método. |
| V Tinkercad | Lectura del CSV, o *pendiente*. |
| Error | V simulado − V Tinkercad. Positivo: GroundSafe queda por encima. |
| \|Error\| | Error absoluto. |
| Error relativo | 100·\|error\| / \|V Tinkercad\|. Aparece como *omitido* cuando la lectura es menor que 0,01 V o que la incertidumbre declarada, porque ese porcentaje no tendría significado. |

- **Resumen:** error absoluto medio y máximo, sesgo, error relativo medio y máximo, y nodos sin lectura.
- **Conclusión:** el texto de la línea `# conclusion:` del CSV.

Todos los errores los calcula el backend. Si el CSV tiene un problema, por ejemplo un nodo repetido, se muestra
con su línea: «Línea 3: El nodo 0 ya aparece en la línea 2.». Si el backend aún no ofrece la validación, la
vista lo avisa y los errores quedan pendientes. **La interfaz nunca muestra valores inventados.**

---

## 8. Casos de estudio

La vista **Casos** presenta los escenarios del proyecto. Para cada uno muestra:

- el tamaño, la ubicación de la falla y la densidad;
- el mapa de calor y el veredicto;
- en una tabla comparativa: V máximo y su nodo, porcentaje del límite, conteo S/A/P, iteraciones, residual y el **ω
efectivo** con el que se resolvió cada caso.

Todos los casos comparten método, estrategia de selección de ω, tolerancia y criterios, así que los resultados son
reproducibles y comparables; aun así, cada caso calcula su ω sobre su propia matriz y los factores de relajación pueden
diferir. La tarjeta **Criterio y parámetros** muestra el límite usado, su justificación y la estrategia de selección de ω.

- **.net** descarga la netlist del caso.
- **Abrir en Simulación** abre el caso en la vista completa, con comparación de métodos, paso a paso y solución.

Los escenarios se definen en `frontend/src/datos/casos_estudio.json`, sin tocar código:

| Campo | Uso |
| --- | --- |
| `filas`, `columnas` | Malla rectangular generada por la API. |
| `netlist` | Alternativa a `filas` y `columnas`: el texto completo de una red. |
| `nodo_falla` | Nodo de la falla. `null` usa el nodo central. |
| `titulo`, `descripcion`, `densidad` | Textos de la ficha. |
| `justificacion_limite` | Por qué se usa ese límite (un único campo para todos los casos). |

Un caso sin `filas`/`columnas` ni `netlist` se muestra como *pendiente*.

---

## 9. Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| «No se pudo conectar con el backend…» | El backend no está arrancado. Siga la sección 2.2. |
| Errores 404 en `/api/parametros`, o una página «Page not found» en el puerto 8000 | Otro programa ocupa el puerto 8000. Siga la sección 2.3. |
| **Iniciar Simulación** está desactivado | Hay cambios sin cargar en la netlist (pulse **Cargar Malla**) o un parámetro inválido (aparece en rojo). |
| **Guardar .net** está desactivado | El texto cambió y aún no se ha cargado. |
| «… no es válido; se conserva el circuito actual» al importar | El archivo tiene un error en la línea indicada. Corríjalo y vuelva a importarlo. |
| No aparece el paso a paso | La malla tiene más de 100 nodos. |
| **Proponer solución** está desactivado | La simulación aún corre o no convergió. |
| «El backend todavía no expone POST /solucion» o «… POST /validacion» | Esa parte del backend aún no está disponible. La vista muestra *pendiente* en lugar de valores. |
| La captura de Tinkercad dice *pendiente* | Falta el archivo `frontend/public/validacion/tinkercad_3x3.png`. |

---

## 10. Pruebas de interfaz

### 10.1 Pruebas automáticas

```bash
cd frontend
npm run build                         # verifica los tipos (tsc) y compila
node --test tests/circuito.test.mjs   # pruebas unitarias del circuito virtual
PLAYWRIGHT_MODULE=/ruta/a/playwright-core node tests/circuito.browser.mjs
```

- Las pruebas unitarias importan archivos `.ts` directamente, así que necesitan Node 22.18 o superior.
- Las pruebas de navegador simulan las respuestas de `/api/*`, así que no necesitan el backend.

### 10.2 Lista de verificación manual

Use la malla 3×3 por defecto (SOR con ω automático, tolerancia 1e-8, límite 4 V), con el backend y el frontend
arrancados. Marque cada prueba antes de la demo.

| ID | Pasos | Resultado esperado |
| --- | --- | --- |
| UI-01 | Abrir `http://localhost:5173`. | Inicio con la malla 3×3 cargada: 9 nodos, fuente de 5 V + 220 Ω en el nodo 4. |
| UI-02 | Pulsar **Iniciar Simulación**. | Mapa de riesgo, veredicto **Peligro**, nodo 4 = 4,289 V, conteo 0/8/1. |
| UI-03 | Pasar el cursor sobre el nodo 4. | Se muestran su potencial, el 107,2 % del límite y su ecuación nodal. |
| UI-04 | Abrir **Ver circuito**. | Banco virtual con 9 fugas a GND y la fuente V1 en el nodo 4. |
| UI-05 | Revisar **Análisis del método** y pulsar **Descargar PNG**. | Tabla de los 4 métodos. El PNG incluye el título y la gráfica sobre fondo blanco. |
| UI-06 | Pulsar **Descargar CSV**. | Archivo `resultados_sor.csv` con los 9 potenciales. |
| UI-07 | Pulsar **Proponer solución**. | Se recomienda A-470 (470 Ω del nodo 4 a GND): máximo 3,060 V, 9/0/0. A-560 aparece como «No cumple» y A-390 como «Cumple». |
| UI-08 | En las alternativas, pulsar **Ver** en otra candidata y luego **.net**. | Cambian el mapa y el banco virtual. Se descarga `netlist_<id>.net` con la rama nueva al final. |
| UI-09 | En Inicio, **Importar .net / .txt** con `datos/red_irregular.net`. | «Se importó «red_irregular.net»: 5 nodos.» y la vista previa de la red. |
| UI-10 | Importar un archivo con una línea inválida. | Mensaje con el número de línea; el circuito anterior se conserva. |
| UI-11 | Editar la netlist sin cargarla. | Aviso «La netlist cambió…»; **Iniciar Simulación** y **Guardar .net** desactivados. |
| UI-12 | **Guardar .net** y volver a importar ese archivo. | El texto importado es idéntico al guardado. |
| UI-13 | Elegir **Manual** en la selección de ω y poner 2,5 en SOR. | Error «ω debe estar en (0, 2).» y simulación bloqueada. Con **Automático** el slider se oculta y ω lo elige el backend. |
| UI-14 | Abrir **Validación** con la plantilla del repositorio sin lecturas. | Aviso de validación cruzada con Tinkercad. Archivo `datos/mediciones_tinkercad_3x3.csv (repositorio)`, 0 de 9 nodos con lectura. Estado **Pendiente**: 9 filas con V simulado y el resto *pendiente*. Ficha con instrumento y condiciones de la plantilla. La captura aparece como pendiente si no existe. |
| UI-15 | **Plantilla CSV**, rellenarla y **Cargar lecturas**. | Estado **Parcial** o **Completa**, errores por nodo, resumen y conclusión. |
| UI-16 | Cargar un CSV con un nodo repetido. | «Línea N: El nodo X ya aparece en la línea M.» y se conservan los datos anteriores. |
| UI-17 | Abrir **Casos**. | Un caso por escenario: definidos con mapa y veredicto; los no definidos, *pendiente*. |
| UI-18 | En un caso, pulsar **Abrir en Simulación**. | La vista Simulación muestra la red del caso. |
| UI-19 | Detener el backend y recargar la página. | Mensaje «No se pudo conectar con el backend…» sin errores en blanco. |
| UI-20 | Reducir la ventana a menos de 900 px de ancho. | Las tarjetas pasan a una columna. Las tablas anchas se desplazan en horizontal. |

---

## 11. Documentos relacionados

- [`arquitectura.md`](arquitectura.md): las cinco capas del sistema.
- [`contrato_api.md`](contrato_api.md): endpoints y formatos de la API.
- [`formato_netlist.md`](formato_netlist.md): sintaxis de la netlist.
- [`formato_mediciones.md`](formato_mediciones.md): CSV de mediciones y validación.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): semáforo, veredicto y límites.
- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): módulo de soluciones.

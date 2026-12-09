# Arquitectura de GroundSafe Analytics

## 1. Descripción general

**GroundSafe Analytics** es una aplicación para el análisis nodal de mallas de puesta a tierra. A partir de una netlist que describe resistencias, fugas a tierra y fuentes de falla, el sistema construye un sistema lineal disperso `G·V = b`, lo resuelve con métodos iterativos y presenta los potenciales nodales como un mapa de riesgo.

El repositorio se denomina `ElectronicCircuits1_NumericAlgorithmsForEngineering` y conserva el código Java/Spring Boot original únicamente en el historial de Git. El árbol de trabajo actual contiene un backend Python/FastAPI y un frontend React/TypeScript.

## 2. Objetivo del sistema

El objetivo es apoyar el estudio académico de mallas de puesta a tierra mediante:

- la traducción validada de una netlist a un sistema de ecuaciones nodales;
- la resolución numérica con Jacobi, Gauss-Seidel, SOR y SSOR;
- la comparación de convergencia, residual y costo entre métodos;
- la clasificación de cada nodo según un límite de tensión configurable;
- la visualización de la malla, las ecuaciones y los resultados;
- la exportación de resultados calculados a CSV.

El sistema **no** certifica seguridad eléctrica ni sustituye un estudio normativo de puesta a tierra. El semáforo es un indicador de potencial nodal frente a un límite didáctico.

## 3. Arquitectura de cinco capas

La aplicación se organiza en cinco capas con dependencias unidireccionales. La Capa 2 es la única que conoce a las demás y el frontend solo se comunica con ella por HTTP.

| Capa | Directorio | Responsabilidad principal | Estado |
| --- | --- | --- | --- |
| 1. Presentación | `frontend/` | Vistas, controles, mapa de calor, visor de netlist, paso a paso, comparación y banco virtual. Consume la API HTTP. | Implementada |
| 2. Control | `backend/capa2_control/`, `backend/main.py` | Validación de entrada, orquestación, rutas FastAPI, Modo Demo y traducción de errores a HTTP 422. | Implementada |
| 3. Traducción | `backend/capa3_traduccion/` | Lectura y validación de netlists, generación de mallas, construcción del sistema disperso y estructura 0-based para la interfaz. | Implementada |
| 4. Métodos | `backend/capa4_metodos/` | Jacobi, Gauss-Seidel, SOR y SSOR; métricas, residual y conclusión automática. Solo biblioteca estándar. | Implementada |
| 5. Servicios | `backend/capa5_servicios/` | Semáforo y veredicto, series logarítmicas de convergencia y exportación CSV. | Implementada |

## 4. Responsabilidades de cada capa

### Capa 1 — Presentación

Ubicada en `frontend/src/`. No importa código Python ni accede directamente a las capas 3, 4 o 5. Sus vistas principales son:

- `views/Contexto.tsx`: explicación del fenómeno físico y del problema.
- `views/Inicio.tsx`: generación o carga de la netlist, parámetros del método, vista previa y banco virtual.
- `views/Simulacion.tsx`: mapa de riesgo, veredicto, visor de netlist, comparación, paso a paso y descarga CSV.
- `views/Comparacion.tsx`: tabla de los cuatro métodos, curva de convergencia y conclusión.

Componentes relevantes: `MapaCalor.tsx`, `VisorNetlist.tsx`, `PasoAPaso.tsx`, `GraficaConvergencia.tsx`, `CircuitoVirtual.tsx`, `PanelControl.tsx`.

### Capa 2 — Control

Ubicada en `backend/capa2_control/` y `backend/main.py`. Responsabilidades:

- definir y exponer las rutas HTTP;
- validar parámetros y netlists;
- solicitar a la Capa 3 el sistema disperso y la estructura;
- ejecutar el método elegido de la Capa 4;
- solicitar a la Capa 5 la clasificación, las series y el CSV;
- reconocer la malla 50×50 precalculada y servir el Modo Demo;
- convertir errores de dominio en respuestas HTTP 422.

Archivos principales: `rutas.py` (endpoints), `validadores.py` (reglas de entrada), `controlador.py` (orquestación), `demo.py` (dataset precalculado), `contrato_traza.py` (propuesta de transporte, **no conectada**).

### Capa 3 — Traducción

Ubicada en `backend/capa3_traduccion/`. Responsabilidades:

- `netlist_reader.py`: analiza la sintaxis, valida nodos, componentes y caminos resistivos a tierra.
- `constructor_sistema.py`: aplica el estampado nodal y construye `{n, diagonal, vecinos, b}`.
- `estructura.py`: traduce la netlist a la estructura 0-based que consume la interfaz y genera las ecuaciones nodales.
- `generador_mallas.py`: escribe netlists sintéticas rectangulares.
- `conversion_resultados.py`: convierte entre vector de potenciales, tabla por nodo y grilla.

### Capa 4 — Métodos numéricos

Ubicada en `backend/capa4_metodos/`. Es matemática pura: no importa FastAPI, NumPy ni las otras capas. Implementa:

- `jacobi.py`, `gauss_seidel.py`, `sor.py`, `ssor.py`;
- `tipos.py`: `MatrizDispersa` y `ResultadoSolucion`;
- `utilidades.py`: validaciones y cálculo de `residual_max`;
- `analizador.py`: trabajo equivalente y conclusión automática en español.

### Capa 5 — Servicios

Ubicada en `backend/capa5_servicios/`. Responsabilidades:

- `semaforo.py`: porcentaje del límite, estado por nodo y veredicto global.
- `series.py`: preparación de historiales para escala logarítmica.
- `exportador.py`: CSV de resultados calculados.

## 5. Módulos y archivos principales

| Componente | Archivo(s) | Función |
| --- | --- | --- |
| Punto de entrada API | `backend/main.py` | Instancia FastAPI, CORS, manejadores de error y ruta `/health`. |
| Rutas | `backend/capa2_control/rutas.py` | `/parametros`, `/malla`, `/netlist`, `/simular`, `/comparar`, `/exportar`. |
| Validaciones | `backend/capa2_control/validadores.py` | Reglas de método, tolerancia, ω, iteraciones, límite, dimensiones y nodo de falla. |
| Orquestación | `backend/capa2_control/controlador.py` | Flujo netlist → sistema → solver → servicios. |
| Modo Demo | `backend/capa2_control/demo.py` | Reconoce la 50×50 canónica y responde desde `datos/demo_50x50.json`. |
| Lector de netlist | `backend/capa3_traduccion/netlist_reader.py` | Sintaxis, validaciones y representación intermedia. |
| Sistema disperso | `backend/capa3_traduccion/constructor_sistema.py` | Estampado nodal y equivalente Norton de fuentes `V`. |
| Estructura visual | `backend/capa3_traduccion/estructura.py` | Enlaces, fugas, fuentes, ecuaciones y huella de netlist. |
| Generador de mallas | `backend/capa3_traduccion/generador_mallas.py` | Mallas rectangulares sintéticas. |
| Solvers | `backend/capa4_metodos/*.py` | Cuatro métodos iterativos y métricas. |
| Semáforo | `backend/capa5_servicios/semaforo.py` | Clasificación y veredicto. |
| Series | `backend/capa5_servicios/series.py` | Series `x`/`y` para la gráfica logarítmica. |
| CSV | `backend/capa5_servicios/exportador.py` | Exportación de resultados. |
| Cliente HTTP | `frontend/src/services/api.ts` | Llamadas a la API y manejo de errores. |
| Tipos del contrato | `frontend/src/tipos.ts` | Tipos TypeScript de las respuestas. |
| Parámetros físicos | `datos/generador.py`, `datos/malla_3x3.json` | Malla nominal y dataset de demostración. |

## 6. Comunicación entre frontend y backend

- El frontend usa `fetch` desde `frontend/src/services/api.ts`.
- En desarrollo, Vite reenvía `/api/*` al backend. La URL base se puede cambiar con `VITE_API_URL`.
- El backend permite CORS para `http://localhost:5173` y `http://127.0.0.1:5173`.
- El intercambio es JSON, salvo `POST /exportar`, que devuelve `text/csv`.
- Los índices de nodo son **0-based** en todos los payloads.
- Los errores de validación usan HTTP 422 con `detail` y `errores`.

## 7. Flujo de datos desde la netlist hasta la visualización

1. **Entrada.** El usuario genera una malla (`POST /malla`) o escribe/carga una netlist (`POST /netlist`). También puede editar la netlist y simular directamente (`POST /simular`).
2. **Validación de control.** La Capa 2 comprueba que la netlist no esté vacía y que los parámetros del solver sean válidos.
3. **Traducción.** La Capa 3 lee la netlist, valida la numeración y el camino a tierra, y construye el sistema disperso `G·V = b`. Las fuentes `V` con resistencia en serie se convierten a su equivalente Norton local.
4. **Resolución.** La Capa 2 convierte el diccionario disperso en `MatrizDispersa` y llama al solver elegido de la Capa 4.
5. **Servicios.** La Capa 5 clasifica cada potencial respecto del límite, calcula el veredicto global, prepara las series de convergencia y, si se solicita, el CSV.
6. **Respuesta.** La Capa 2 devuelve potenciales, nodos clasificados, veredicto, métricas, estructura y, cuando aplica, `trayectoria`.
7. **Visualización.** El frontend pinta el mapa de calor, el visor de netlist, la ecuación del nodo bajo el cursor, la comparación de métodos, el paso a paso y el banco virtual.

```text
Netlist / malla sintética
        │
        ▼
Capa 3: lectura, validación y G·V = b disperso
        │
        ▼
Capa 4: Jacobi · Gauss-Seidel · SOR · SSOR
        │
        ▼
Capa 5: semáforo · veredicto · series · CSV
        │
        ▼
Capa 2: respuesta JSON / CSV
        │
        ▼
Capa 1: mapa, netlist, ecuaciones, comparación y paso a paso
```

## 8. Reglas de desacoplamiento

Reglas verificadas por `backend/tests/test_desacoplamiento.py`:

1. `capa4_metodos` no importa FastAPI ni las capas 2, 3 o 5. Solo usa la biblioteca estándar.
2. `capa3_traduccion` y `capa5_servicios` no se conocen entre sí.
3. `capa2_control` es la única capa que orquesta y conoce a las demás.
4. El frontend solo habla con la Capa 2 por HTTP; no importa código Python ni accede directamente a las capas 3, 4 o 5.

Reglas adicionales:

- Las capas 3, 4 y 5 no crean rutas FastAPI.
- Ninguna capa depende del código Java legado.
- Los contratos entre capas se mantienen estables; cualquier cambio debe coordinarse y probarse.

## 9. Representación dispersa del sistema matricial

El contrato interno entre la Capa 3 y la Capa 4 es un diccionario serializable:

```json
{
  "n": 9,
  "diagonal": [2.1, 3.1, 2.1, 3.1, 4.1, 3.1, 2.1, 3.1, 2.1],
  "vecinos": [[[1, -1.0], [3, -1.0]], [[0, -1.0], [2, -1.0], [4, -1.0]], "..."],
  "b": [0, 0, 0, 0, 1.0, 0, 0, 0, 0]
}
```

- `n`: número de incógnitas (nodos distintos de tierra).
- `diagonal[i]`: elemento `G_ii`.
- `vecinos[i]`: pares `[j, G_ij]` con `j ≠ i`.
- `b[i]`: corriente neta inyectada en el nodo.
- El nodo 0 de la netlist es tierra y no es incógnita.
- La matriz es simétrica en este modelo resistivo.
- El costo de una iteración es `O(nnz)`, no `O(n²)`.

## 10. Responsabilidad de cada componente en la simulación

| Etapa | Componente | Qué recibe | Qué produce |
| --- | --- | --- | --- |
| Lectura | `leer_netlist` | Texto de netlist | `Netlist` validada |
| Construcción | `construir_sistema` | `Netlist` | `{n, diagonal, vecinos, b}` |
| Descripción | `describir_netlist` | `Netlist` o texto | Estructura 0-based, ecuaciones, fuentes y huella |
| Resolución | `jacobi`, `gauss_seidel`, `sor`, `ssor` | `MatrizDispersa`, tolerancia, ω, máximo | `ResultadoSolucion` |
| Clasificación | `clasificar_nodos` | Potenciales y límite | Nodos con porcentaje, estado y color |
| Veredicto | `veredicto` | Nodos clasificados | Peor estado, mensaje y conteo |
| Series | `series_convergencia` | Historiales | Series `x`/`y` para escala logarítmica |
| Exportación | `exportar_csv` | Potenciales, límite y métricas | Texto CSV |
| Presentación | Componentes React | Respuestas de la API | Mapa, tablas, gráficas y banco virtual |

## 11. Componentes existentes y componentes preliminares

### Implementados y conectados

- Las cinco capas y sus módulos principales.
- Los endpoints `GET /health`, `GET /parametros`, `POST /malla`, `POST /netlist`, `POST /simular`, `POST /comparar` y `POST /exportar`.
- Los cuatro métodos iterativos y la conclusión automática.
- El semáforo por porcentaje del límite y el veredicto global.
- La estructura 0-based con ecuaciones nodales.
- La `trayectoria` de instantáneas para mallas de hasta 100 nodos.
- El mapa de calor, el visor de netlist, la comparación, el paso a paso y el CSV.
- El banco virtual que representa la netlist cargada.
- El Modo Demo de la malla 50×50 precalculada.
- Los mockups de `docs/mockups/`.
- Sprint 3: importar y guardar `.net`/`.txt` y exportar en PNG la curva de convergencia (PR #26 y #27).
- Sprint 3, Capa 4: equivalentes de Thévenin y Norton de la red, `estimar_rama`/`verificar_rama` y la selección de ω (PR #17–#21).
- Sprint 3, Capa 3: netlists candidatas (`candidatas.py`) y lectura del CSV de mediciones (`mediciones.py`) (PR #23 y #28).
- Sprint 3, Capa 5: nodos críticos, evaluación y selección de candidatas (`solucion.py`), y comparación entre simulación y medición (`validacion.py`) (PR #24 y #28).
- Sprint 3, Capa 1: las vistas Solución, Validación y Casos de estudio (PR #25, #29 y #30), y el manual de usuario (PR #31).
- Sprint 3, Capa 2: `POST /solucion` (contrato en [`contrato_api.md`](contrato_api.md) §7) y `POST /validacion` (contrato en [`formato_mediciones.md`](formato_mediciones.md) §4), que orquestan las capas 3, 4 y 5 (commit `2a41ce3`). Las vistas Solución y Validación ya reciben datos reales de esas rutas.

### Definidos solo por contrato o estructura preliminar

- `backend/capa2_control/contrato_traza.py`: tipos `PasoSOR` y `VecinoUsado` para una futura traza detallada. **No está conectado a la API ni al solver.**
- `frontend/src/contratoTraza.ts`: espejo TypeScript del contrato anterior.
- `frontend/src/components/EsqueletoTraza.tsx`: ranura de interfaz deliberadamente no montada.
- El endpoint `/veredicto`: **no existe**. El veredicto se calcula dentro de `/simular`.
- El montaje físico, sus mediciones y su foto: **pendientes**. Los tres escenarios de `frontend/src/datos/casos_estudio.json`: **propuestos**, a falta de confirmación.
- La integración con Tinkercad más allá de un enlace externo opcional: **no implementada**.

## 12. Diagrama de comunicación entre las cinco capas

```mermaid
flowchart TB
    subgraph C1["Capa 1 · Presentación (React + Vite)"]
        UI["Vistas: Contexto, Inicio, Simulación<br/>Mapa de calor · netlist · comparación · paso a paso"]
    end

    subgraph C2["Capa 2 · Control (FastAPI)"]
        API["Rutas HTTP<br/>/parametros · /malla · /netlist<br/>/simular · /comparar · /exportar"]
        CTRL["Validación y orquestación"]
    end

    subgraph C3["Capa 3 · Traducción"]
        NL["Lector y validador de netlist"]
        SYS["Constructor G·V = b disperso"]
        EST["Estructura 0-based y ecuaciones"]
        GEN["Generador de mallas"]
    end

    subgraph C4["Capa 4 · Métodos numéricos"]
        MET["Jacobi · Gauss-Seidel<br/>SOR · SSOR"]
    end

    subgraph C5["Capa 5 · Servicios"]
        SEM["Semáforo y veredicto"]
        SER["Series de convergencia"]
        EXP["Exportador CSV"]
    end

    DATA[("datos/<br/>malla_3x3.json · demo_50x50.json")]

    UI -->|"HTTP JSON"| API
    API --> CTRL
    CTRL --> NL
    CTRL --> SYS
    CTRL --> EST
    CTRL --> GEN
    CTRL -->|"matriz dispersa"| MET
    MET -->|"potenciales y métricas"| CTRL
    CTRL --> SEM
    CTRL --> SER
    CTRL --> EXP
    CTRL <--> DATA
```

## 13. Documentos relacionados

- [`contrato_api.md`](contrato_api.md): endpoints, payloads, errores y formato disperso.
- [`formato_netlist.md`](formato_netlist.md): sintaxis y validaciones de la netlist.
- [`modelo_matematico.md`](modelo_matematico.md): fundamentos de `G·V = b`, métodos y equivalentes.
- [`diagnostico_electrico.md`](diagnostico_electrico.md): funcionamiento del diagnóstico y del semáforo.
- [`propuestas_de_solucion.md`](propuestas_de_solucion.md): módulo de propuestas correctivas y su estado.
- [`funcionalidades_pendientes.md`](funcionalidades_pendientes.md): inventario de tareas pendientes.

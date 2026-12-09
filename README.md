# GroundSafe Analytics

Aplicación para el análisis nodal de mallas de puesta a tierra mediante métodos numéricos iterativos, organizada en cinco capas desacopladas. El backend está implementado en **Python + FastAPI** y el frontend en **React + Vite**.

> **Nota de migración**
> El repositorio fue migrado de Spring Boot (Java) a Python/FastAPI. El código Java original se conservó en `_legacy_java/` y se retiró del árbol de trabajo en el commit `8e50ea7`; permanece disponible en el historial de Git como referencia histórica.

## 1. Descripción general

GroundSafe Analytics recibe una netlist que describe una malla resistiva de puesta a tierra, construye el sistema lineal disperso `G·V = b`, lo resuelve con Jacobi, Gauss-Seidel, SOR o SSOR y presenta los potenciales nodales como un mapa de riesgo. El semáforo clasifica cada nodo según un porcentaje de un límite configurable.

El sistema es una herramienta académica de análisis. **No certifica seguridad eléctrica conforme a IEEE Std 80** ni sustituye un estudio de puesta a tierra.

## 2. Objetivo del software

- Traducir una netlist validada a un sistema de ecuaciones nodales.
- Resolver el sistema con cuatro métodos iterativos y comparar su convergencia.
- Calcular potenciales nodales, residuales y métricas de costo.
- Clasificar los nodos y generar un veredicto global.
- Visualizar la malla, las ecuaciones, el paso a paso y el banco virtual.
- Exportar resultados calculados a CSV.
- Servir como base para un futuro módulo de propuestas correctivas con equivalentes de Thévenin/Norton.

## 3. Estado actual de las funcionalidades

| Área | Estado | Detalle |
| --- | --- | --- |
| Capa 1: Contexto, Inicio y Simulación | ✅ Implementada | Mapa de calor, visor de netlist, comparación, paso a paso, banco virtual y CSV. |
| Capa 2: API y control | ✅ Implementada | `/health`, `/parametros`, `/malla`, `/netlist`, `/simular`, `/comparar`, `/exportar`, `/solucion` y `/validacion`; errores 422 y Modo Demo. |
| Capa 3: traducción | ✅ Implementada | Netlist, fuente `V` con R en serie, sistema disperso, estructura 0-based y ecuaciones. |
| Capa 4: métodos numéricos | ✅ Implementada | Jacobi, Gauss-Seidel, SOR, SSOR y conclusión automática; solo biblioteca estándar. |
| Capa 5: servicios | ✅ Implementada | Semáforo, veredicto, series logarítmicas y CSV. |
| Datos sintéticos | ✅ Implementados | `datos/malla_3x3.json`, `datos/demo_50x50.json` y `datos/generador.py`. |
| Trayectoria paso a paso | ⚠️ Parcial | Instantáneas por iteración para mallas de hasta 100 nodos; no es una traza por nodo. |
| Banco virtual | ✅ Implementado | Representación de la netlist; no es una medición. |
| Modo Demo 50×50 | ✅ Implementado | Resultados precalculados solo con la netlist y parámetros canónicos. |
| Montaje físico y mediciones | ⛔ Pendiente | No hay evidencia de montaje ni CSV de mediciones reales. |
| Thévenin/Norton de una red | ✅ Implementados | Capa 4 (`equivalentes.py`), expuestos por `POST /solucion`. |
| Propuestas correctivas y comparación original/modificada | ✅ Implementadas | Netlists candidatas, simulación de cada candidata y comparación en la Capa 5, orquestadas por `POST /solucion`. |
| Traza detallada de SOR por nodo | ⛔ Pendiente | Solo hay contrato preliminar no conectado. |
| Vistas de Casos, Validación y Solución | ✅ Implementadas | `CasosReales/`, `Validacion/` y `Solucion.tsx` consumen la API. Validación sigue pendiente de las mediciones reales; los tres escenarios de Casos están propuestos en `casos_estudio.json`, a falta de confirmación. |

## 4. Arquitectura resumida

La aplicación se organiza en cinco capas:

| Capa | Directorio | Responsabilidad |
| --- | --- | --- |
| 1. Presentación | `frontend/` | Vistas, controles y visualización; solo consume HTTP. |
| 2. Control | `backend/capa2_control/`, `backend/main.py` | Validación, orquestación, rutas FastAPI y Modo Demo. |
| 3. Traducción | `backend/capa3_traduccion/` | Netlist → sistema disperso y estructura 0-based. |
| 4. Métodos | `backend/capa4_metodos/` | Jacobi, Gauss-Seidel, SOR y SSOR. |
| 5. Servicios | `backend/capa5_servicios/` | Semáforo, series y CSV. |

Reglas de desacoplamiento:

1. La Capa 4 no importa FastAPI ni las otras capas; solo usa la biblioteca estándar.
2. Las capas 3 y 5 no se conocen entre sí.
3. La Capa 2 es la única que orquesta.
4. El frontend solo habla con la Capa 2 por HTTP.

El detalle está en [`docs/arquitectura.md`](docs/arquitectura.md).

## 5. Tecnologías utilizadas

| Capa técnica | Tecnología |
| --- | --- |
| Backend / API | Python 3.11+, FastAPI, Uvicorn |
| Validación de datos | Pydantic v2 |
| Álgebra numérica | NumPy (solo como referencia en pruebas; los solvers de producción usan biblioteca estándar) |
| Frontend | React 18 + TypeScript, Vite 5 |
| Gráficas | Chart.js (convergencia), SVG (mapa de calor) |
| Pruebas | pytest y pruebas de frontend en `frontend/tests/` |

## 6. Estructura del repositorio

```text
ElectronicCircuits1_NumericAlgorithmsForEngineering/
├── backend/
│   ├── main.py                     # FastAPI: rutas y errores 422
│   ├── capa2_control/              # validadores, controlador, rutas, demo, contrato de traza
│   ├── capa3_traduccion/           # netlist, sistema disperso, estructura, generador
│   ├── capa4_metodos/              # jacobi, gauss_seidel, sor, ssor, analizador
│   ├── capa5_servicios/            # semáforo, exportador, series
│   └── tests/                      # pruebas y fixtures
├── datos/
│   ├── generador.py                # escribe malla_3x3.json y demo_50x50.json
│   ├── malla_3x3.json              # malla nominal, índices 0–8
│   └── demo_50x50.json             # resultados precalculados del Modo Demo
├── frontend/
│   └── src/                        # App, vistas, componentes, servicios y tipos
├── docs/                           # documentación técnica
└── odd/tasks/                      # notas de trabajo
```

## 7. Instalación

### 7.1 Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Para pruebas:

```bash
pip install -r requirements-dev.txt
```

### 7.2 Frontend

```bash
cd frontend
npm install
```

## 8. Ejecución

### 8.1 Backend

```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload
```

- API: `http://127.0.0.1:8000`
- Salud: `GET http://127.0.0.1:8000/health` → `{"status": "ok"}`
- Documentación automática: `http://127.0.0.1:8000/docs`

### 8.2 Frontend

```bash
cd frontend
npm run dev
```

- Aplicación: `http://localhost:5173` con el backend en el puerto 8000.
- Vite reenvía `/api/*` al backend. Para otra URL: `VITE_API_URL=http://… npm run dev`.
- `npm run build` verifica los tipos (`tsc`) y genera `dist/`.

### 8.3 Uso básico

La guía completa, con la solución, la validación, los casos y la lista de pruebas de interfaz, está en [`docs/manual_usuario.md`](docs/manual_usuario.md).

1. En **Contexto** se explica el problema físico.
2. En **Inicio** elija una plantilla (3×3, 10×10, 20×20 o 50×50) o edite/cargue una netlist.
3. Configure método, tolerancia, máximo de iteraciones y, cuando corresponda, ω.
4. Pulse **Iniciar Simulación**.
5. En **Simulación** consulte el mapa de riesgo, el veredicto, la ecuación del nodo, la comparación de métodos, el paso a paso y el CSV.

Notas de la interfaz:

- El banco virtual representa la netlist; no mide ni altera el circuito.
- Los LED de simulación son indicadores visuales del potencial respecto a GND; no reemplazan el semáforo.
- El paso a paso está disponible para mallas de hasta 100 nodos.
- El enlace externo de Tinkercad es opcional y solo aparece para la 3×3 canónica si se configura `VITE_TINKERCAD_3X3_URL`.

### 8.4 Datos

```bash
backend/.venv/bin/python datos/generador.py   # regenera malla_3x3.json y demo_50x50.json
```

## 9. Pruebas

### 9.1 Backend

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

En el entorno de esta reorganización pasaron **136 pruebas**. Cubren las capas 2 a 5, la API (incluidos los 422 y el Modo Demo), los datos, las firmas de la Capa 4, el contrato disperso y las reglas de desacoplamiento.

> Con las versiones actuales de FastAPI/Starlette, `TestClient` requiere además el paquete `httpx2`. Si `pytest` falla con el mensaje `requires the httpx2 package`, instálelo con `pip install httpx2`.

### 9.2 Frontend

```bash
cd frontend
npm run build
```

Las pruebas del frontend están en `frontend/tests/` (`.mjs`): las unitarias usan `node:test` y las de navegador requieren Playwright (`PLAYWRIGHT_MODULE`) y una instancia de Vite. Las pruebas de navegador interceptan `/api/*` con datos de prueba, así que no necesitan el backend activo. No hay un script `test` definido en `package.json`.

## 10. Flujo de trabajo con Git

```text
main                  # versiones estables
└── develop           # integración
    ├── feature/capa2-control
    ├── feature/capa3-traduccion
    ├── feature/capa4-metodos
    ├── feature/capa5-servicios
    ├── feature/frontend-vistas
    └── docs/descripcion
```

- Cada integrante crea su rama desde `develop`.
- El trabajo se integra mediante Pull Request.
- `main` solo recibe versiones estables desde `develop`.
- Commits atómicos en estilo Conventional Commits: `feat(capa4): ...`, `fix(capa2): ...`, `docs: ...`, `test: ...`, `chore: ...`, `refactor: ...`.

## 11. Índice de documentación

| Documento | Contenido |
| --- | --- |
| [`docs/manual_usuario.md`](docs/manual_usuario.md) | Manual de usuario: puesta en marcha, uso de cada vista, problemas frecuentes y pruebas de interfaz. |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Arquitectura de cinco capas, módulos, flujo de datos, desacoplamiento y representación dispersa. |
| [`docs/contrato_api.md`](docs/contrato_api.md) | Endpoints, payloads, errores 422, formato disperso, ecuaciones y trayectorias. |
| [`docs/formato_netlist.md`](docs/formato_netlist.md) | Sintaxis de netlist, fuentes, `.malla`, validaciones y mallas sintéticas. |
| [`docs/modelo_matematico.md`](docs/modelo_matematico.md) | `G·V = b`, propiedades de la matriz, métodos iterativos, Thévenin y Norton. |
| [`docs/diagnostico_electrico.md`](docs/diagnostico_electrico.md) | Diagnóstico actual, semáforo, veredicto y límites. |
| [`docs/propuestas_de_solucion.md`](docs/propuestas_de_solucion.md) | Módulo futuro de propuestas correctivas (pendiente). |
| [`docs/funcionalidades_pendientes.md`](docs/funcionalidades_pendientes.md) | Inventario de funcionalidades pendientes por prioridad. |
| [`docs/mockups/README.md`](docs/mockups/README.md) | Diseños de la interfaz y ajustes aplicados. |

## 12. Resumen de funcionalidades pendientes

**Prioridad alta:** elección manual de terminales en la interfaz, alternativas B (interconexión) y C (topología) de las propuestas correctivas (contrato §7.6 punto 4) y límites físicos de la ficha de aceptación (contrato §7.6 punto 2, hoy `null`).

**Prioridad media:** traza detallada de SOR por nodo, asociación con ecuaciones, voltaje anterior/posterior, vecinos usados por iteración, evaluación y ajuste de ω.

**Validación y casos:** montaje físico, mediciones reales, comparación teórico/numérico/experimental, casos de estudio y evaluación de las limitaciones del modelo resistivo.

El detalle, dependencias y criterios de aceptación están en [`docs/funcionalidades_pendientes.md`](docs/funcionalidades_pendientes.md).

## 13. Limitaciones del proyecto

- El modelo es resistivo, lineal y de estado estacionario.
- Los nodos son una discretización del terreno; no se modela resistividad ni geometría tridimensional.
- El semáforo clasifica potencial nodal absoluto; no calcula ni certifica tensiones de paso o de contacto.
- El límite de tensión es didáctico y configurable.
- No hay montaje físico ni mediciones reales versionadas.
- GroundSafe Analytics no sustituye un estudio de puesta a tierra conforme a IEEE Std 80.

## 14. Código legado

El código Java/Spring Boot original se retiró del árbol actual en el commit `8e50ea7` y no se ejecuta ni se importa. Se puede consultar en el historial:

```bash
git log --oneline --all -- _legacy_java
git show 8e50ea7^:_legacy_java/pom.xml
```

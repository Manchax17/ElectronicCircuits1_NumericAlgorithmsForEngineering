# ElectronicCircuits1 — Análisis de circuitos con métodos numéricos

Aplicación para el análisis de circuitos electrónicos mediante métodos numéricos iterativos, organizada en cinco capas desacopladas. El backend está migrado a **Python + FastAPI** y el frontend a **React + Vite**.

> **Nota de migración**
> Este repositorio fue migrado de Spring Boot (Java) a Python/FastAPI. El código Java original se conservó en `_legacy_java/` y se retiró del árbol de trabajo en el commit `8e50ea7`; permanece disponible en el historial de Git como referencia histórica.

## Estado actual — Sprint 2

| Elemento | Estado |
| --- | --- |
| Capa 1: vistas Contexto, Inicio y Simulación (mapa de calor, visor de netlist, comparación, paso a paso, CSV) | ✅ Conectadas a la API real |
| Capa 2: `POST /malla`, `/netlist`, `/simular`, `/comparar`, `/exportar`, validaciones 422 y Modo Demo 50×50 | ✅ Implementada |
| Capa 3: netlist (incluida la fuente `V` con R en serie), sistema disperso, estructura 0-based y ecuaciones nodales | ✅ Implementada |
| Capa 4: Jacobi, Gauss-Seidel, SOR, SSOR y conclusión automática | ✅ Python puro |
| Capa 5: semáforo, exportación CSV y series logarítmicas | ✅ Implementada |
| Datos: `datos/malla_3x3.json` (1 kΩ, 10 kΩ, 5 V + 220 Ω) y `datos/demo_50x50.json` | ✅ Generados con `datos/generador.py` |
| Montaje físico y `datos/mediciones_montaje_v1.csv` | ⛔ Pendiente (D6–D7) |
| Pruebas | ✅ 134 pruebas pasan |

## Stack

| Capa técnica | Tecnología |
| --- | --- |
| Backend / API | Python 3.11+, FastAPI, Uvicorn |
| Validación de datos | Pydantic v2 |
| Álgebra numérica | NumPy |
| Frontend | React 18 + TypeScript, Vite 5 |
| Gráficas | Chart.js (convergencia), SVG (mapa de calor) |
| Pruebas | pytest |

## Estructura

```text
ElectronicCircuits1_NumericAlgorithmsForEngineering/
├── backend/
│   ├── main.py                     # FastAPI: rutas de la Capa 2 y errores 422
│   ├── capa2_control/              # validadores, controlador (orquestación), rutas, demo
│   ├── capa3_traduccion/           # netlist_reader, constructor_sistema, estructura,
│   │                               # conversion_resultados, generador_mallas
│   ├── capa4_metodos/              # jacobi, gauss_seidel, sor, ssor, analizador, tipos
│   ├── capa5_servicios/            # semaforo, exportador (CSV), series
│   └── tests/
├── datos/
│   ├── generador.py                # Escribe malla_3x3.json y demo_50x50.json
│   ├── malla_3x3.json              # Malla del montaje, índices 0–8
│   └── demo_50x50.json             # Resultados precalculados del Modo Demo
├── frontend/src/
│   ├── App.tsx                     # Navegación (#/contexto, #/, #/simulacion)
│   ├── services/api.ts             # Cliente HTTP de la Capa 2
│   ├── components/                 # PanelControl, MapaCalor, VisorNetlist,
│   │                               # GraficaConvergencia, PasoAPaso, …
│   └── views/                      # Contexto, Inicio, Simulacion, Comparacion
└── docs/
    ├── modelo_matematico.md
    ├── formato_netlist.md
    ├── contrato_api.md             # Formato disperso y endpoints
    └── mockups/                    # Diseños del Sprint 2
```

## Las 5 capas

| Capa | Directorio | Responsable | Estado |
| --- | --- | --- | --- |
| 1. Presentación | `frontend/` | Diseñador UI | Vistas conectadas; solo consume HTTP de la Capa 2 |
| 2. Control | `backend/capa2_control/` | Líder / responsable Capa 2 | Validaciones 422, orquestación y Modo Demo |
| 3. Traducción | `backend/capa3_traduccion/` | Especialista de datos | Netlist → sistema disperso y estructura 0-based |
| 4. Métodos | `backend/capa4_metodos/` | Ingeniero numérico | 4 métodos y conclusión, solo biblioteca estándar |
| 5. Servicios | `backend/capa5_servicios/` | Datos y servicios | Semáforo, CSV y series de convergencia |

### Flujo de datos previsto

```text
Netlist
   │
   ▼
Capa 3: G·V = b (formato disperso)
   │
   ▼
Capa 4: Jacobi / Gauss-Seidel / SOR / SSOR
   │
   ▼
Capa 2: valida, orquesta y expone la API
   │                         │
   ▼                         ▼
Frontend (HTTP)          Capa 5: CSV / TXT
```

## Reglas de desacoplamiento

Obligatorias y verificadas por `backend/tests/test_desacoplamiento.py`:

1. **`capa4_metodos` no importa FastAPI ni las otras capas.** Es matemática pura: recibe la matriz y el vector, y devuelve resultados.
2. **`capa3_traduccion` y `capa5_servicios` no se conocen entre sí.** La traducción no exporta y la exportación no parsea netlists.
3. **`capa2_control` es la única que conoce a las demás.** Orquesta el flujo y es el único punto de entrada de la aplicación.
4. **El frontend solo habla con `capa2_control` por HTTP.** No importa código Python ni accede directamente a las capas 3, 4 o 5.

Reglas adicionales:

- La Capa 2 puede importar las capas 3, 4 y 5; lo contrario está prohibido.
- Las capas 3, 4 y 5 no crean rutas FastAPI.
- Ninguna capa depende del código Java legado; este solo vive en el historial de Git.
- Si una tarea cruza responsabilidades, se coordina con el líder antes de implementarla.

## Documentación

| Documento | Contenido |
| --- | --- |
| [`docs/esqueleto-sprint-3.md`](docs/esqueleto-sprint-3.md) | Acuerdo de colaboración para ecuaciones y futura traza SOR (sin activar) |
| [`docs/modelo_matematico.md`](docs/modelo_matematico.md) | Obtención de `G` desde KCL y la ley de Ohm, propiedades de la matriz y convergencia |
| [`docs/formato_netlist.md`](docs/formato_netlist.md) | Sintaxis de netlist, componentes y reglas de error |
| [`docs/contrato_api.md`](docs/contrato_api.md) | Formato disperso entre las capas 3 y 4 y endpoints de la API |
| [`docs/mockups/README.md`](docs/mockups/README.md) | Diseños del Sprint 2 y ajustes aplicados al implementarlos |

## Ejecución

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

- API: `http://127.0.0.1:8000`
- Salud: `GET http://127.0.0.1:8000/health` → `{"status": "ok"}`
- Documentación automática: `http://127.0.0.1:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

- Aplicación: `http://localhost:5173` (con el backend corriendo en el puerto 8000).
- Vite reenvía `/api/*` al backend, así que no hace falta configurar CORS. Para otra URL: `VITE_API_URL=http://… npm run dev`.
- `npm run build` verifica los tipos (`tsc`) y genera `dist/`.
- En Inicio, abra «Circuito virtual» → «Ver circuito». La vista usa la estructura cargada por la API, permite desplazarse y ajustar el zoom; al editar la netlist se oculta hasta volver a cargarla. Es una representación, no una medición. Las bandas indican dos cifras y multiplicador cuando representan exactamente el valor; no se presupone tolerancia.
- Las marcas identifican los terminales de cada fuente; las tarjetas distinguen el valor nominal de ΔV calculado. La flecha de una fuente de corriente apunta desde el terminal «desde» al indicado por →. Pase el cursor, enfoque con Tab o toque una fuente, una resistencia o un LED para inspeccionar sus datos; Escape o un toque fuera cierra la lectura. Los enlaces muestran ΔV = V(a) − V(b), en el orden indicado y para la iteración seleccionada; antes de simular no hay potenciales calculados.
- En Simulación, abra «Circuito virtual · potenciales por nodo» → «Ver circuito». Los LED rojos indican el voltaje calculado respecto a tierra (GND), visible al inspeccionarlos, y siguen la iteración seleccionada. Su brillo va de apagado a máximo entre 0 y 5 V de magnitud; por encima de 5 V solo cambia el valor numérico. Los LED son indicadores visuales: no alteran el circuito ni reemplazan el semáforo de riesgo.
- Opcionalmente, el mantenedor puede configurar `VITE_TINKERCAD_3X3_URL=https://www.tinkercad.com/things/IDENTIFICADOR` antes de iniciar o compilar el frontend. Solo se muestra un enlace externo para la topología y valores canónicos de la 3×3 con falla en el nodo 4. Sin URL válida no aparece ningún enlace; la aplicación no crea ni publica proyectos.

### Datos

```bash
backend/.venv/bin/python datos/generador.py   # regenera malla_3x3.json y demo_50x50.json
```

### Pruebas

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

Cubren las capas 2 a 5, la API (incluidos los 422 y el Modo Demo en menos de 150 ms), los datos del Sprint 2 contra `numpy.linalg.solve` y las reglas de desacoplamiento.

## Ramas y flujo de trabajo

```text
main                  # producción / entregas estables
└── develop           # integración del sprint (rama por defecto)
    ├── feature/capa2-control
    ├── feature/capa3-traduccion
    ├── feature/capa4-jacobi
    ├── feature/capa5-exportacion
    ├── feature/frontend-vistas
    └── feature/docs
```

- Cada integrante crea su rama desde `develop`: `feature/capaX-descripcion` o `feature/integrante-descripcion`.
- El trabajo se integra a `develop` mediante Pull Request.
- `main` solo recibe versiones estables desde `develop`.
- Commits atómicos en estilo Conventional Commits: `feat(capa4): ...`, `fix(capa2): ...`, `docs: ...`, `test: ...`, `chore: ...`, `refactor: ...`.

## Próximos pasos (Sprint 2, D6–D7)

| Rol | Tarea | Archivo(s) |
| --- | --- | --- |
| L + D | Montaje físico 3×3 y medición de los 9 nodos | `datos/mediciones_montaje_v1.csv`, fotos en `docs/` |
| L | Auditoría de commits (≥ 3 días por integrante) | `tests/test_arquitectura.py` |
| Todos | QA final y demostración | — |

## Código legado

El código Java/Spring Boot original se retiró del árbol actual en el commit `8e50ea7` y no se ejecuta ni se importa. Se puede consultar en el historial:

```bash
git log --oneline --all -- _legacy_java
git show 8e50ea7^:_legacy_java/pom.xml
```

# Diseños de la interfaz

La interfaz sigue estos tres diseños ("GroundSafe Analytics"). La aplicación React (`frontend/src/views/`) los implementa; las vistas de simulación usan datos reales de la API.

| # | Vista | Diseño | Implementación |
| --- | --- | --- | --- |
| 1 | **Contexto**: el fenómeno, IEEE Std 80, la industria y el enfoque | [1_contexto.png](1_contexto.png) | `views/Contexto.tsx` |
| 2 | **Inicio**: entrada de netlist, parámetros y vista previa de la malla | [2_inicio.png](2_inicio.png) | `views/Inicio.tsx`, `components/PanelControl.tsx` |
| 3 | **Simulación en curso**: mapa de riesgo, análisis de los métodos y paso a paso | [3_simulacion.png](3_simulacion.png) | `views/Simulacion.tsx`, `views/Comparacion.tsx`, `components/MapaCalor.tsx`, `components/VisorNetlist.tsx` |

## Ajustes aplicados al implementar los diseños

Los diseños son la referencia visual (barra amarilla, tarjetas con cabecera gris, botones amarillos). Donde contradecían las decisiones técnicas del proyecto, se aplicó la implementación:

| En el diseño | En la aplicación | Motivo |
| --- | --- | --- |
| Panel "Simulación Tinkercad" | Eliminado; en su lugar va el panel **Parámetros del Método** (método, ω, tolerancia, máx. iteraciones, límite) | Fuera de alcance; se requieren los controles de simulación |
| Leyenda en voltios fijos (< 10 V, 10–20 V, > 20 V) y degradado | Semáforo por **% del límite**: verde < 80 %, amarillo 80–100 %, rojo > 100 %, solo `#22C55E`, `#EAB308`, `#EF4444`; la leyenda muestra también los voltios equivalentes | Clasificación por porcentaje del límite |
| Tabla Método / Iteraciones / Tiempo | Se agrega **`residual_max`** | Contrato de la API |
| "Nodo 1 … Nodo 6" | Nodos **0 … n−1** | Indexación 0-based |
| Netlist de ejemplo genérica (`V1 1 0 5`, `I1 2 0 1.0`, R de 10 Ω) | Malla 3×3 real: 1 kΩ, 10 kΩ y `V1 5 0 5 220` | Parámetros físicos unificados |
| Mapa de 5×10 fijo | La malla cargada (3×3 por defecto, hasta 50×50) | Datos reales |
| "Curva de Convergencia (SOR)" | Las **4 curvas** superpuestas en escala log, resaltando el método elegido, con la tolerancia como referencia | Comparación de métodos |
| "Detener Simulación" | **Nueva Simulación** (vuelve al Inicio) y **Descargar CSV** | El cálculo es una sola petición; el CSV es entregable |
| "Paso a paso: Iteración N" | Se conserva para mallas de hasta 100 nodos; el mapa de riesgo muestra el estado de la iteración elegida | La Capa 2 reconstruye cada iteración reejecutando el método con `max_iteraciones = k` |
| Fórmula `E_toque ≈ (1000 + 1.5·Cs·ρs)^0.116 · ts` | `E_toque = (1000 + 1.5·Cs·ρs) · 0.116/√ts` y `E_paso = (1000 + 6·Cs·ρs) · 0.116/√ts` | La fórmula del diseño era incorrecta (IEEE Std 80, persona de 50 kg) |
| "Jacobi, SOR y SSOR" | "Jacobi, Gauss-Seidel, SOR y SSOR" | Son cuatro métodos |
| — | **Hover** sobre un nodo: ecuación nodal y resaltado de sus enlaces en el mapa y en el visor de netlist (con las fugas de 10 kΩ) | Asociación ecuación-nodo |
| Fotografía de la industria | Ilustración SVG (malla enterrada y telurómetro) | Sin imágenes de terceros en el repositorio |

> Los mockups son referencias visuales. No representan datos calculados ni mediciones físicas.

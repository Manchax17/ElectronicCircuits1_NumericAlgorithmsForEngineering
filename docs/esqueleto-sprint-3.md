# Esqueleto de ecuaciones y traza — Sprint 3

Este es un acuerdo de colaboración, no una vista activada ni un resultado nuevo.
`POST /netlist` ya entrega estructura y ecuaciones nodales por índice 0-based:
`diagonal_mS`, `terminos`, `b_mA` y texto. `POST /simular` entrega la misma
estructura y `trayectoria`: instantáneas **después** de iteraciones completas,
no los cálculos por fila. Hoy se limita a 100 nodos y hasta 60 muestras; puede
ser `null`, por ejemplo en modo demo. Si hay muestreo no se interpolan pasos ni
se infiere qué voltaje de vecino se usó. Aunque la trayectoria actual se obtiene
repitiendo resoluciones, no se debe resolver dos veces para generar la nueva traza.

## Entregas y responsables

1. El especialista combinado de **Frontend + Análisis de Datos** prepara la
   visualización y el ensamblaje de datos de API: asociar cada ecuación al nodo,
   presentar muestras como muestras y reservar un detalle que distinga ausencia
   de observación. `frontend/src/components/EsqueletoTraza.tsx` es una ranura no
   montada; `frontend/src/contratoTraza.ts` solo define tipos.
2. El ingeniero numérico que ya mantiene **SOR y SSOR** instrumentará, si se
   aprueba, la actualización real de SOR durante su único recorrido y coordinará
   por separado su trabajo de SOR-ω. El contrato propuesto en
   `backend/capa2_control/contrato_traza.py` no instrumenta ni altera el solver.
3. El líder controla el acuerdo entre capas, límites, activación e integración.
   Antes de conectar nada se deben acordar versión de transporte, disponibilidad,
   límites de nodos/pasos y política explícita de muestreo y truncamiento, con
   pruebas de coste y fidelidad. La ausencia de paso o de vecinos es desconocida,
   no un cero ni una lista vacía fabricada; `vecinos: null` indica no observado.
   El contrato de un paso usa índice de iteración desde 1, nodo desde 0, ω
   suministrado/efectivo, voltajes antes/después, punto Gauss-Seidel sin relajar,
   diagonal en S, b en A y, cuando se observan, vecinos con coeficiente en S,
   voltaje usado y origen `actual` (actualizado antes en el barrido) o `anterior`.
   El nodo identifica la fila de ecuación; se convierten unidades al cotejar con
   las ecuaciones de la API en mS/mA. No se promete traza completa si se limita.

## Caso sintético de prueba, no recomendación

`backend/tests/fixtures/esqueleto_sprint3.json` contiene exclusivamente una
entrada y referencias manuales de prueba: dos nodos, tres resistencias de 1 kΩ,
una fuente de 1 mA, sin `.malla`, con ω=1.2 y máximo dos iteraciones. Las filas
son `2 V0 − V1 = 1` y `2 V1 − V0 = 0` en mS, V y mA. Las instantáneas son
[0.6, 0.36] y [0.696, 0.3456] V. No son un resultado para un circuito real.

En la primera iteración, al actualizar el nodo 1 (0-based), el nodo 0 ya vale
0.6 V en el barrido actual. Para esa fila, el punto Gauss-Seidel es
`(0 − (−0.001 × 0.6)) / 0.002 = 0.3 V`; desde 0 V, SOR da
`(1 − 1.2) × 0 + 1.2 × 0.3 = 0.36 V`. Esta explicación es manual, no una
traza suministrada por la API. En la vista futura, la variación de un nodo es
`V_despues − V_antes`; no es el residual del sistema `G·V − b`, ni equivale
al máximo cambio que se registra al terminar una iteración.

Desde `backend/`, con las dependencias de desarrollo del README instaladas,
`python -m pytest -q tests/test_esqueleto_sprint3.py` verifica ecuaciones e
instantáneas mediante la API y coteja los campos del contrato propuesto.

## Fuera de alcance

No hay conversión ni remediación de Thévenin para circuitos en warning/peligro,
heurísticas de SOR o SSOR, ajuste de ω, sugerencias de circuito, rutas nuevas,
ni cambios al flujo de producción. Esas tareas corresponden a otros integrantes
o a acuerdos posteriores; este esqueleto no las anticipa ni las sustituye.

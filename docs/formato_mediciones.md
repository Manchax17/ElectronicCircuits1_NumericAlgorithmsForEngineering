# Formato del CSV de mediciones y validación simulación–medición

Sprint 3, guía 2.7: procesar las nueve mediciones reales de la malla 3×3 en un
CSV separado, calcular el error de cada nodo y resumirlo. Este documento fija
el formato del archivo, las fórmulas y lo que devuelve el código.

| Pieza | Archivo | Capa |
|---|---|---|
| Lectura y validación del CSV | `backend/capa3_traduccion/mediciones.py` | 3 |
| Comparación, resumen y exportación | `backend/capa5_servicios/validacion.py` | 5 |
| Plantilla vacía de la 3×3 | `datos/mediciones_3x3.csv` | datos |
| Pruebas | `backend/tests/test_capa3_mediciones.py`, `test_capa5_validacion.py` | — |

> La plantilla del repositorio **no contiene lecturas**. Se completa con las
> mediciones del montaje. Ningún valor medido se inventa en el código ni en la
> documentación.

---

## 1. Formato del archivo

```csv
# instrumento: Multímetro digital, escala 20 V DC
# fecha: 2026-12-07
# incertidumbre_V: 0.01
# condiciones: fuente de 5 V con 220 Ω en el nodo 4
nodo,medido_V,observacion
0,<lectura>,
1,<lectura>,
4,,punta sin contacto
...
```

| Regla | Detalle |
|---|---|
| Metadatos | Líneas `# clave: valor` antes de la cabecera. La clave no lleva espacios. Las demás líneas con `#` son comentarios. |
| Cabecera | Obligatoria. Lleva las columnas `nodo` y `medido_V`, y opcionalmente `observacion`. Cualquier otra columna es un error. |
| `nodo` | Entero **0-based**, igual que en la API. En la 3×3 va de 0 a 8. No puede repetirse. |
| `medido_V` | Potencial respecto a GND, en voltios. **Vacío = sin medición**: así el mismo archivo sirve de plantilla. |
| Separador | `,` con punto decimal, o `;` con coma decimal (hojas de cálculo en español). Se elige por la cabecera. |
| Codificación | UTF-8. Se acepta BOM. |
| `incertidumbre_V` | Metadato opcional. Si es un número positivo, eleva el umbral del error relativo (§2). |

Metadatos sugeridos: `instrumento`, `fecha`, `incertidumbre_V`, `condiciones`,
`responsable`. Solo `incertidumbre_V` interviene en los cálculos.

### Errores

`leer_mediciones_csv(texto, num_nodos=None)` lanza `ErrorMediciones`
(subclase de `ValueError`). Su atributo `linea` va desde 1, o es `None` si el
error no depende de una línea:

| Caso | Mensaje (resumen) |
|---|---|
| Falta cabecera | `El archivo no tiene la cabecera 'nodo,medido_V'.` |
| Columna obligatoria ausente | `La cabecera debe incluir nodo, medido_V; falta …` |
| Columna desconocida | `Columna desconocida: …` |
| Nodo no entero / negativo / fuera de la red | `El nodo 'A' no es un entero.` · `… es negativo …` · `… no existe: la red tiene nodos de 0 a 8.` |
| Nodo repetido | `El nodo 0 ya aparece en la línea 2.` |
| Voltaje no numérico o infinito | `El voltaje 'abc' no es un número.` · `… no es finito.` |
| Más valores que columnas | `Hay 3 valores y la cabecera declara 2 columnas.` Pasa, por ejemplo, con coma decimal y separador `,`. |
| Sin filas | `El archivo no tiene filas de nodos.` |

## 2. Fórmulas

Para cada nodo medido *i*:

| Magnitud | Fórmula |
|---|---|
| Error firmado | `e_i = V_sim,i − V_med,i` |
| Error absoluto | `|e_i|` |
| Error relativo | `100 · |e_i| / |V_med,i|` (%) |

El error relativo **se omite** cuando `|V_med,i| < umbral`, con
`umbral = max(0.01 V, incertidumbre_V)`. Una lectura nula o del orden de la
resolución del instrumento daría un porcentaje sin significado. El error
absoluto se reporta siempre.

Resumen sobre los nodos medidos:

- media y máximo del error absoluto, con el nodo del máximo;
- media del error firmado, que indica sesgo: si es positivo, la simulación queda por encima;
- media y máximo del error relativo, solo de los nodos donde se calculó;
- cuántos nodos tienen el relativo omitido, y el umbral usado.

## 3. Resultado de `comparar_mediciones`

```python
comparar_mediciones(potenciales, mediciones, incertidumbre_V=None, minimo_relativo_V=0.01)
```

`mediciones` es la lista `a_dict()["mediciones"]` del lector (o cualquier
lista de `{nodo, medido_V, observacion?}`). Devuelve:

```json
{
  "estado": "pendiente | parcial | completa",
  "filas": [
    {"nodo": 0, "simulado_V": 0.0, "medido_V": null, "error_V": null,
     "error_abs_V": null, "error_rel_pct": null, "relativo_omitido": false,
     "observacion": ""}
  ],
  "resumen": {
    "n_nodos": 9, "n_medidos": 0, "nodos_sin_medicion": [0, 1, 2, 3, 4, 5, 6, 7, 8],
    "media_abs_V": null, "max_abs_V": null, "nodo_max_abs": null,
    "media_error_firmado_V": null,
    "media_rel_pct": null, "max_rel_pct": null, "nodo_max_rel": null,
    "n_relativos_omitidos": 0, "umbral_relativo_V": 0.01
  }
}
```

- Hay **una fila por nodo** de la red. Los nodos sin medición llevan `null` en
  los campos medidos, para que la vista Validación muestre la tabla completa.
- `estado` vale `pendiente` si no hay ninguna medición, `parcial` si faltan
  algunas y `completa` si están todas. Con `pendiente`, todos los valores del
  resumen son `null`: no se muestran ceros que parezcan resultados.
- `exportar_validacion_csv(comparacion)` produce un CSV con las columnas
  `nodo_0based, simulado_V, medido_V, error_V, error_abs_V, error_rel_pct, observacion`.
  Las celdas vacías corresponden a valores `null`.

## 4. Controlador (Capa 2): `POST /validacion`

**Estado: implementado** en `backend/capa2_control/` (controlador, rutas y `main`, commit `2a41ce3`), con las pruebas de la API en `backend/tests/test_api_solucion_validacion.py`. La ruta recibe `{netlist, mediciones_csv, metodo?, omega?, tolerancia?, max_iteraciones?}` y hace:

1. lee la netlist y resuelve con el método indicado (por defecto SOR);
2. ejecuta `leer_mediciones_csv(mediciones_csv, num_nodos=N)`;
3. ejecuta `comparar_mediciones(V, m.a_dict()["mediciones"], m.incertidumbre_V)`;
4. responde `{metadatos, comparacion}`.

- **Errores**: el manejador de `ErrorMediciones` responde 422 con
  `{campo: "mediciones", linea, mensaje}`, igual que el de `ErrorNetlist`.
- La Capa 3 y la Capa 5 no se importan entre sí: el controlador pasa la lista
  de diccionarios de una a otra.

## 5. Documentos relacionados

- `docs/contrato_api.md`: contrato de los endpoints.
- `docs/formato_netlist.md`: formato de la red simulada.
- `docs/propuestas_de_solucion.md`: uso de la validación en la propuesta.

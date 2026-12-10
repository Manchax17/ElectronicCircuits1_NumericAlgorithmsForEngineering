import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  UMBRAL_MATRIZ_DENSA,
  admiteMatrizDensa,
  aplicacionNodo,
  construirSistema,
  contarNoNulos,
  derivarEcuacion,
  dispersion,
  etiquetaSimbolica,
  formulaFila,
  formulaMetodo,
  formulaNodal,
  formatearMili,
  formatearMiliamperios,
  formatearNumero,
  formatearOhmios,
  paginaDeNodos,
} from '../src/ecuacionNodo.ts'

// Datos reales del backend para la malla 3×3 (POST /simular · estructura):
// enlaces R1..R12, fugas R13..R21 y la fuente V1 en el nodo 4.
const enlaces = [
  { nombre: 'R1', a: 0, b: 1, ohmios: 1000, linea: 3 },
  { nombre: 'R2', a: 1, b: 2, ohmios: 1000, linea: 4 },
  { nombre: 'R3', a: 3, b: 4, ohmios: 1000, linea: 5 },
  { nombre: 'R4', a: 4, b: 5, ohmios: 1000, linea: 6 },
  { nombre: 'R5', a: 6, b: 7, ohmios: 1000, linea: 7 },
  { nombre: 'R6', a: 7, b: 8, ohmios: 1000, linea: 8 },
  { nombre: 'R7', a: 0, b: 3, ohmios: 1000, linea: 9 },
  { nombre: 'R8', a: 1, b: 4, ohmios: 1000, linea: 10 },
  { nombre: 'R9', a: 2, b: 5, ohmios: 1000, linea: 11 },
  { nombre: 'R10', a: 3, b: 6, ohmios: 1000, linea: 12 },
  { nombre: 'R11', a: 4, b: 7, ohmios: 1000, linea: 13 },
  { nombre: 'R12', a: 5, b: 8, ohmios: 1000, linea: 14 },
]
const fugas = Array.from({ length: 9 }, (_, nodo) => ({
  nombre: `R${13 + nodo}`,
  nodo,
  ohmios: 10000,
  linea: 15 + nodo,
}))
const fuentes = [
  {
    nombre: 'V1',
    tipo: 'V',
    nodo: 4,
    nodo_negativo: null,
    voltios: 5,
    ohmios_serie: 220,
    amperios: 5 / 220,
    linea: 24,
  },
]
const ecuaciones = [
  { nodo: 0, diagonal_mS: 2.1, terminos: [{ nodo: 1, g_mS: -1 }, { nodo: 3, g_mS: -1 }], b_mA: 0 },
  { nodo: 1, diagonal_mS: 3.1, terminos: [{ nodo: 0, g_mS: -1 }, { nodo: 2, g_mS: -1 }, { nodo: 4, g_mS: -1 }], b_mA: 0 },
  { nodo: 2, diagonal_mS: 2.1, terminos: [{ nodo: 1, g_mS: -1 }, { nodo: 5, g_mS: -1 }], b_mA: 0 },
  { nodo: 3, diagonal_mS: 3.1, terminos: [{ nodo: 0, g_mS: -1 }, { nodo: 4, g_mS: -1 }, { nodo: 6, g_mS: -1 }], b_mA: 0 },
  {
    nodo: 4,
    diagonal_mS: 8.645454545454546,
    terminos: [
      { nodo: 1, g_mS: -1 },
      { nodo: 3, g_mS: -1 },
      { nodo: 5, g_mS: -1 },
      { nodo: 7, g_mS: -1 },
    ],
    b_mA: 22.727272727272727,
  },
  { nodo: 5, diagonal_mS: 3.1, terminos: [{ nodo: 2, g_mS: -1 }, { nodo: 4, g_mS: -1 }, { nodo: 8, g_mS: -1 }], b_mA: 0 },
  { nodo: 6, diagonal_mS: 2.1, terminos: [{ nodo: 3, g_mS: -1 }, { nodo: 7, g_mS: -1 }], b_mA: 0 },
  { nodo: 7, diagonal_mS: 3.1, terminos: [{ nodo: 4, g_mS: -1 }, { nodo: 6, g_mS: -1 }, { nodo: 8, g_mS: -1 }], b_mA: 0 },
  { nodo: 8, diagonal_mS: 2.1, terminos: [{ nodo: 5, g_mS: -1 }, { nodo: 7, g_mS: -1 }], b_mA: 0 },
]
const estructura3x3 = {
  n: 9,
  filas: 3,
  columnas: 3,
  separacion_m: null,
  nodo_falla: 4,
  enlaces,
  fugas,
  fuentes,
  ecuaciones,
}

test('la dispersión se calcula con la fórmula exacta y sin redondear', () => {
  assert.equal(dispersion(33, 9), 100 * (1 - 33 / 81))
  assert.equal(Number(dispersion(33, 9).toFixed(4)), 59.2593)
  assert.equal(Number(dispersion(12300, 2500).toFixed(4)), 99.8032)
  assert.equal(Number(dispersion(460, 100).toFixed(4)), 95.4)
  assert.throws(() => dispersion(0, 0), RangeError)
})

test('el conteo de no nulos suma la diagonal y los acoplamientos', () => {
  assert.equal(contarNoNulos(estructura3x3.ecuaciones), 33)
  assert.equal(contarNoNulos([]), 0)
  assert.equal(contarNoNulos([{ nodo: 0, diagonal_mS: 1, terminos: [{ nodo: 1, g_mS: -1 }], b_mA: 0 }]), 2)
})

test('la derivación del nodo 4 usa los números del backend', () => {
  const derivacion = derivarEcuacion(estructura3x3, 4)
  assert.equal(derivacion.nodo, 4)
  assert.equal(derivacion.diagonal_mS, 8.645454545454546)
  assert.equal(derivacion.b_mA, 22.727272727272727)
  assert.equal(derivacion.conductancias.length, 5)
  assert.deepEqual(derivacion.conductancias[0], { nodo: null, g_mS: 8.645454545454546, nombres: [], agrupado: false })
  assert.deepEqual(derivacion.fila, [1, 3, 5, 7])
  assert.deepEqual(
    derivacion.conductancias.slice(1).map((c) => [c.nodo, c.g_mS]),
    [[1, -1], [3, -1], [5, -1], [7, -1]],
  )
  assert.deepEqual(
    derivacion.elementos.map((e) => [e.tipo, e.nombre, e.vecino, e.ohmios, e.linea]),
    [
      ['enlace', 'R3', 3, 1000, 5],
      ['enlace', 'R4', 5, 1000, 6],
      ['enlace', 'R8', 1, 1000, 10],
      ['enlace', 'R11', 7, 1000, 13],
      ['fuga', 'R17', null, 10000, 19],
      ['fuente', 'V1', null, 220, 24],
    ],
  )
  assert.equal(formulaNodal(derivacion), '8.6455·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA')
})

test('dos enlaces entre el mismo par de nodos se agrupan y se informa', () => {
  const paralela = {
    n: 2,
    filas: null,
    columnas: null,
    separacion_m: null,
    nodo_falla: null,
    enlaces: [
      { nombre: 'R1', a: 0, b: 1, ohmios: 1000, linea: 3 },
      { nombre: 'R2', a: 1, b: 0, ohmios: 1000, linea: 4 },
    ],
    fugas: [{ nombre: 'R3', nodo: 0, ohmios: 10000, linea: 5 }],
    fuentes: [],
    ecuaciones: [
      { nodo: 0, diagonal_mS: 2.1, terminos: [{ nodo: 1, g_mS: -2 }], b_mA: 0 },
      { nodo: 1, diagonal_mS: 2.1, terminos: [{ nodo: 0, g_mS: -2 }], b_mA: 0 },
    ],
  }
  const derivacion = derivarEcuacion(paralela, 0)
  assert.deepEqual(derivacion.conductancias[1], { nodo: 1, g_mS: -2, nombres: ['R1', 'R2'], agrupado: true })
  assert.equal(derivacion.elementos.length, 3)
  assert.throws(() => derivarEcuacion(paralela, 2), RangeError)
  assert.throws(() => derivarEcuacion(paralela, -1), RangeError)
})

test('el selector de nodos pagina y acota la página en los bordes', () => {
  const primera = paginaDeNodos(2500, 0, 20)
  assert.equal(primera.totalPaginas, 125)
  assert.equal(primera.desde, 0)
  assert.equal(primera.hasta, 20)
  assert.deepEqual(primera.indices, Array.from({ length: 20 }, (_, i) => i))

  const negativa = paginaDeNodos(2500, -3, 20)
  assert.equal(negativa.pagina, 0)
  assert.deepEqual(negativa.indices.slice(0, 2), [0, 1])

  const ultima = paginaDeNodos(2500, 999, 20)
  assert.equal(ultima.pagina, 124)
  assert.equal(ultima.indices.length, 20)
  assert.deepEqual([ultima.indices[0], ultima.indices.at(-1)], [2480, 2499])

  const unaSola = paginaDeNodos(9, 0, 20)
  assert.equal(unaSola.totalPaginas, 1)
  assert.deepEqual(unaSola.indices, Array.from({ length: 9 }, (_, i) => i))

  const vacia = paginaDeNodos(0, 0, 20)
  assert.deepEqual(vacia.indices, [])
  assert.equal(vacia.totalPaginas, 1)

  assert.throws(() => paginaDeNodos(9, 0, 0), RangeError)
  assert.throws(() => paginaDeNodos(-1, 0, 20), RangeError)
})

test('el formateo redondea sólo al presentar y no altera el valor crudo', () => {
  const crudo = 8.645454545454546
  assert.equal(formatearMili(crudo), '8.6455 mS')
  assert.equal(crudo, 8.645454545454546)
  assert.equal(formatearMiliamperios(22.727272727272727), '22.7273 mA')
  assert.equal(formatearNumero(-1), '-1')
  assert.equal(formatearNumero(0), '0')
  assert.equal(formatearOhmios(10000), '10000 Ω')
  assert.equal(formatearOhmios(null), '—')
})

test('cada método declara su fórmula de actualización con el ω efectivo', () => {
  assert.match(formulaMetodo('jacobi', null), /V_j\^\(k\)/)
  assert.match(formulaMetodo('gauss_seidel', null), /V_j\^\(k\+1\)/)
  assert.match(formulaMetodo('sor', 1.2), /ω = 1\.2$/)
  assert.match(formulaMetodo('ssor', 1.35), /barrido directo[\s\S]*barrido inverso[\s\S]*ω = 1\.35$/)
})

test('el sistema completo se arma desde los campos estructurados', () => {
  const sistema = construirSistema(estructura3x3)
  assert.equal(sistema.n, 9)
  assert.equal(sistema.nnz, 33)
  assert.equal(Number(sistema.dispersion.toFixed(4)), 59.2593)
  assert.equal(sistema.ecuaciones.length, 9)
  assert.equal(
    sistema.ecuaciones.reduce((total, fila) => total + 1 + fila.terminos.length, 0),
    sistema.nnz,
  )

  const fila4 = sistema.ecuaciones[4]
  assert.deepEqual(fila4, {
    nodo: 4,
    diagonal_mS: 8.645454545454546,
    terminos: [
      { nodo: 1, g_mS: -1 },
      { nodo: 3, g_mS: -1 },
      { nodo: 5, g_mS: -1 },
      { nodo: 7, g_mS: -1 },
    ],
    b_mA: 22.727272727272727,
  })
  assert.equal(fila4.diagonal_mS, 8.645454545454546)
  assert.equal(fila4.terminos.length, 4)
  assert.equal(fila4.b_mA, 22.727272727272727)
  assert.equal(formulaFila(fila4), '8.6455·V4 − 1·V1 − 1·V3 − 1·V5 − 1·V7 = 22.7273 mA')
  assert.deepEqual(Object.keys(fila4).sort(), ['b_mA', 'diagonal_mS', 'nodo', 'terminos'])

  // El texto de la netlist no entra al sistema (S3).
  const conTexto = {
    ...estructura3x3,
    ecuaciones: ecuaciones.map((ecuacion) => ({ ...ecuacion, texto: 'TEXTO PROHIBIDO' })),
  }
  assert.deepEqual(construirSistema(conTexto), sistema)
  assert.ok(!JSON.stringify(construirSistema(conTexto)).includes('TEXTO PROHIBIDO'))
})

test('la matriz densa se admite sólo hasta el umbral', () => {
  assert.ok(UMBRAL_MATRIZ_DENSA >= 9 && UMBRAL_MATRIZ_DENSA < 100)
  assert.equal(admiteMatrizDensa(9), true)
  assert.equal(admiteMatrizDensa(UMBRAL_MATRIZ_DENSA), true)
  assert.equal(admiteMatrizDensa(UMBRAL_MATRIZ_DENSA + 1), false)
  assert.equal(admiteMatrizDensa(100), false)
  assert.equal(admiteMatrizDensa(400), false)
  assert.equal(admiteMatrizDensa(2500), false)
})

test('la incógnita del nodo se etiqueta como Vn', () => {
  assert.equal(etiquetaSimbolica(0), 'V0')
  assert.equal(etiquetaSimbolica(4), 'V4')
  assert.equal(etiquetaSimbolica(2499), 'V2499')
})

/** Malla 50×50 con la forma real del backend: 2 500 nodos y 12 300 coeficientes no nulos. */
function estructura50x50() {
  const lado = 50
  const n = lado * lado
  const ecuaciones = []
  for (let nodo = 0; nodo < n; nodo++) {
    const fila = Math.floor(nodo / lado)
    const columna = nodo % lado
    const terminos = []
    if (columna > 0) terminos.push({ nodo: nodo - 1, g_mS: -1 })
    if (columna < lado - 1) terminos.push({ nodo: nodo + 1, g_mS: -1 })
    if (fila > 0) terminos.push({ nodo: nodo - lado, g_mS: -1 })
    if (fila < lado - 1) terminos.push({ nodo: nodo + lado, g_mS: -1 })
    ecuaciones.push({ nodo, diagonal_mS: 1 + terminos.length, terminos, b_mA: 0 })
  }
  return {
    n,
    filas: lado,
    columnas: lado,
    separacion_m: null,
    nodo_falla: 0,
    enlaces: [],
    fugas: [],
    fuentes: [],
    ecuaciones,
  }
}

test('la malla de 50×50 se consulta por filas y no se materializa la matriz densa', () => {
  const sistema = construirSistema(estructura50x50())
  assert.equal(sistema.n, 2500)
  assert.equal(sistema.nnz, 12300)
  assert.equal(Number(sistema.dispersion.toFixed(4)), 99.8032)
  assert.equal(admiteMatrizDensa(sistema.n), false)

  const primera = paginaDeNodos(sistema.n, 0, 20)
  assert.equal(primera.indices.length, 20)
  assert.equal(sistema.ecuaciones[primera.indices[0]].nodo, 0)
  assert.equal(sistema.ecuaciones[primera.indices[0]].terminos.length, 2)

  const ultima = paginaDeNodos(sistema.n, 999, 20)
  assert.equal(ultima.pagina, 124)
  assert.deepEqual([ultima.desde, ultima.hasta], [2480, 2500])
  assert.equal(ultima.indices.length, 20)
  assert.equal(sistema.ecuaciones[ultima.indices.at(-1)].nodo, 2499)

  const fueraDeRango = paginaDeNodos(sistema.n, 5000, 20)
  assert.equal(fueraDeRango.pagina, 124)
  assert.equal(fueraDeRango.indices.length, 20)
})

test('la fórmula se aplica al nodo con el vector mostrado', () => {
  const derivacion = derivarEcuacion(estructura3x3, 4)
  const potenciales = [2.1, 2.2, 2.3, 3.1, 3.05, 2.9, 3.4, 3.5, 3.6]
  const aplicacion = aplicacionNodo(derivacion, potenciales, 'gauss_seidel', null)
  const suma = -1 * (2.2 + 3.1 + 2.9 + 3.5)
  assert.equal(aplicacion.residuo, 22.727272727272727 - suma)
  assert.ok(Math.abs(aplicacion.valorNuevo - (22.727272727272727 - suma) / 8.645454545454546) < 1e-12)
  assert.equal(aplicacion.valorActual, 3.05)
  assert.match(aplicacion.expresion, /^V4 = \( 22\.7273 − \(−1·2\.2\)/)

  const relajado = aplicacionNodo(derivacion, potenciales, 'sor', 1.2)
  assert.ok(Math.abs(relajado.valorNuevo - ((1 - 1.2) * 3.05 + 1.2 * aplicacion.valorNuevo)) < 1e-12)
  assert.match(relajado.expresion, /^V4 = \(1 − 1\.2\)·3\.05 \+ 1\.2·\[/)

  assert.equal(aplicacionNodo(derivacion, potenciales.slice(0, 4), 'jacobi', null), null)
  assert.equal(aplicacionNodo(derivacion, potenciales, 'sor', null), null)
})

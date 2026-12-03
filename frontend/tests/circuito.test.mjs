import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bandas, esMontaje3x3, enlaceTinkercad } from '../src/circuito.ts'

const enlaces = []
for (let i = 0; i < 9; i++) {
  if (i % 3 < 2) enlaces.push({ a: i, b: i + 1, ohmios: 1000 })
  if (i < 6) enlaces.push({ a: i, b: i + 3, ohmios: 1000 })
}
const montaje = { n: 9, filas: 3, columnas: 3, nodo_falla: 4, enlaces,
  fugas: Array.from({ length: 9 }, (_, nodo) => ({ nodo, ohmios: 10000 })),
  fuentes: [{ tipo: 'V', nodo: 4, nodo_negativo: null, voltios: 5, ohmios_serie: 220 }] }

test('bandas representan exactamente el valor o indican que no es representable', () => {
  assert.deepEqual(bandas(1000), ['marrón', 'negro', 'rojo'])
  assert.deepEqual(bandas(10000), ['marrón', 'negro', 'naranja'])
  assert.deepEqual(bandas(220), ['rojo', 'rojo', 'marrón'])
  assert.deepEqual(bandas(4.7), ['amarillo', 'violeta', 'oro'])
  assert.equal(bandas(123.456), null)
})

test('solo la topología eléctrica canónica habilita el ejemplo', () => {
  assert.equal(esMontaje3x3(montaje), true)
  assert.equal(esMontaje3x3({ ...montaje, nodo_falla: 3 }), false)
  assert.equal(esMontaje3x3({ ...montaje, enlaces: [...enlaces.slice(1), enlaces[0]] }), true)
  assert.equal(esMontaje3x3({ ...montaje, enlaces: [...enlaces.slice(1), enlaces[1]] }), false)
  assert.equal(esMontaje3x3({ ...montaje, fuentes: [{ ...montaje.fuentes[0], ohmios_serie: 221 }] }), false)
  assert.equal(esMontaje3x3({ ...montaje, fugas: montaje.fugas.slice(1) }), false)
})

test('solo URL https del host exacto y ruta things', () => {
  assert.equal(enlaceTinkercad('https://www.tinkercad.com/things/test-slug'), 'https://www.tinkercad.com/things/test-slug')
  for (const url of ['', 'http://www.tinkercad.com/things/test', 'https://www.tinkercad.com.evil.test/things/test', 'https://user@www.tinkercad.com/things/test', 'https://www.tinkercad.com/dashboard']) assert.equal(enlaceTinkercad(url), null)
})

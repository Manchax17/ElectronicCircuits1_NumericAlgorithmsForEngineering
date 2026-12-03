import assert from 'node:assert/strict'
import { createServer } from 'vite'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE)

const enlaces = []
for (let i = 0; i < 9; i++) {
  if (i % 3 < 2) enlaces.push({ nombre: `H${i}`, a: i, b: i + 1, ohmios: 1000 })
  if (i < 6) enlaces.push({ nombre: `V${i}`, a: i, b: i + 3, ohmios: 1000 })
}
const estructura = { n: 9, filas: 3, columnas: 3, nodo_falla: 4, enlaces, fugas: Array.from({ length: 9 }, (_, nodo) => ({ nombre: `F${nodo}`, nodo, ohmios: 10000 })), fuentes: [{ nombre: 'V1', tipo: 'V', nodo: 4, nodo_negativo: null, voltios: 5, ohmios_serie: 220, amperios: 5 / 220 }], ecuaciones: [] }
const server = await createServer({ server: { host: '127.0.0.1', port: 0 }, logLevel: 'error' })
let browser
try {
  await server.listen()
  browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } })
  await page.route('**/api/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    const cambiada = { ...estructura, fuentes: [{ nombre: 'I2', tipo: 'I', nodo: 1, nodo_negativo: 2, voltios: null, ohmios_serie: null, amperios: 0.01 }] }
    const datos = path.endsWith('/parametros') ? { metodo: 'sor', omega: 1.6, tolerancia: 1e-8, max_iteraciones: 10000, limite_v: 4, mallas: [{ filas: 3, columnas: 3, etiqueta: '3×3' }, { filas: 4, columnas: 4, etiqueta: '4×4' }] } : path.endsWith('/malla') ? { netlist: 'netlist original', estructura } : cambiada
    await route.fulfill({ json: datos })
  })
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}`)
  await page.getByText('Ver circuito', { exact: true }).click()
  const circuito = page.getByRole('group', { name: 'Circuito virtual de 9 nodos' })
  await circuito.waitFor()
  assert.equal(await circuito.getByText('GND', { exact: true }).count(), 9)
  assert.equal(await circuito.getByText('Nodo 8', { exact: true }).count(), 1)
  const fuga = circuito.locator('[data-fuga="F0"]')
  assert.equal(await fuga.getAttribute('data-nodo-x'), '120')
  assert.notEqual(await fuga.getAttribute('data-resistencia-x'), '120', 'fuga separada del enlace vertical')
  assert.equal(await fuga.locator('[data-terminal="GND"]').count(), 1)
  const colisiones = await circuito.evaluate((svg) => {
    const solapan = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top
    return [...svg.querySelectorAll('[data-fuga]')].filter((f) => {
      const nodoX = f.getAttribute('data-nodo-x')
      const cuerpo = f.querySelector('rect').getBoundingClientRect()
      return [...svg.querySelectorAll('[data-enlace]')].some((e) => {
        const linea = e.querySelector('line').getBoundingClientRect()
        return Math.abs(linea.left - linea.right) < 5 && Math.abs(linea.left - svg.getBoundingClientRect().left - Number(nodoX)) < 5 && solapan(cuerpo, e.querySelector('rect').getBoundingClientRect())
      })
    }).length
  })
  assert.equal(colisiones, 0, 'ningún cuerpo de fuga colisiona con un enlace vertical')
  assert.equal(await circuito.locator('[data-fuga]').count(), 9)
  const idsSvg = await page.locator('.circuito svg defs [id]').evaluateAll((defs) => defs.map((d) => d.id))
  assert.equal(new Set(idsSvg).size, idsSvg.length, 'los materiales de cada dibujo tienen ids únicos')
  const instrumento = page.getByRole('group', { name: 'Fuente V1' })
  assert.equal(await instrumento.getByText('+ Nodo 4', { exact: true }).count(), 1)
  assert.equal(await instrumento.getByText('− GND', { exact: true }).count(), 1)
  assert.equal(await instrumento.locator('svg text').filter({ hasText: 'Serie' }).count(), 1)
  await instrumento.getByRole('button', { name: 'Inspeccionar Serie' }).focus()
  assert.match(await page.getByRole('tooltip').textContent(), /220 Ω.*bandas/)
  assert.equal(await circuito.locator('[data-fuente="V1"]').count(), 1)
  await fuga.getByRole('button', { name: 'Inspeccionar F0' }).focus()
  assert.match(await page.getByRole('tooltip').textContent(), /10 kΩ.*bandas/)
  assert.equal(await circuito.locator('text.circuito__valor').evaluateAll((textos) => textos.filter((t) => t.parentElement.hasAttribute('transform')).length), 0)
  assert.equal(await page.getByRole('link', { name: /Tinkercad/ }).count(), 0)
  await page.locator('.plantilla select').selectOption('4x4')
  assert.equal(await circuito.count(), 1)
  await page.screenshot({ path: process.env.CIRCUITO_SCREENSHOT, fullPage: true })
  await page.getByLabel('Netlist').fill('modificada')
  assert.equal(await circuito.count(), 0)
  await page.getByRole('button', { name: 'Cargar Malla' }).click()
  await circuito.waitFor()
  const corriente = page.getByRole('group', { name: 'Fuente I2' })
  assert.equal(await corriente.getByText('→ Nodo 1', { exact: true }).count(), 1)
  assert.equal(await corriente.getByText('desde Nodo 2', { exact: true }).count(), 1)
  assert.equal(await circuito.locator('[data-fuente="I2"]').count(), 2)
  console.log('PASS: fugas separadas, terminales de fuentes, selector, edición y recarga (1 prueba de navegador)')
} finally {
  await browser?.close()
  await server.close()
}

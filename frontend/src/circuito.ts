import type { Estructura } from './tipos'

const colores = ['negro', 'marrón', 'rojo', 'naranja', 'amarillo', 'verde', 'azul', 'violeta', 'gris', 'blanco']

/** Dos cifras significativas y multiplicador: no inventar una tolerancia ni redondear el valor. */
export function bandas(ohmios: number): string[] | null {
  if (!Number.isFinite(ohmios) || ohmios <= 0) return null
  for (let exp = -2; exp <= 9; exp++) {
    const cifra = ohmios / 10 ** exp
    const entero = Math.round(cifra)
    if (entero >= 10 && entero <= 99 && Math.abs(cifra - entero) < 1e-9) {
      return [colores[Math.floor(entero / 10)], colores[entero % 10], exp === -2 ? 'plata' : exp === -1 ? 'oro' : colores[exp]]
    }
  }
  return null
}

export function esMontaje3x3(e: Estructura): boolean {
  if (e.n !== 9 || e.filas !== 3 || e.columnas !== 3 || e.nodo_falla !== 4 || e.enlaces.length !== 12 || e.fugas.length !== 9 || e.fuentes.length !== 1) return false
  const esperados = new Set<string>()
  for (let i = 0; i < 9; i++) {
    if (i % 3 < 2) esperados.add(`${i}-${i + 1}`)
    if (i < 6) esperados.add(`${i}-${i + 3}`)
  }
  for (const r of e.enlaces) {
    const clave = `${Math.min(r.a, r.b)}-${Math.max(r.a, r.b)}`
    if (r.ohmios !== 1000 || !esperados.delete(clave)) return false
  }
  const nodos = new Set(e.fugas.filter((f) => f.ohmios === 10000).map((f) => f.nodo))
  const f = e.fuentes[0]
  return nodos.size === 9 && Array.from({ length: 9 }, (_, i) => i).every((i) => nodos.has(i)) &&
    f.tipo === 'V' && f.nodo === 4 && f.nodo_negativo === null && f.voltios === 5 && f.ohmios_serie === 220
}

export function enlaceTinkercad(valor: string | undefined): string | null {
  if (!valor) return null
  try {
    const url = new URL(valor)
    return url.protocol === 'https:' && url.host === 'www.tinkercad.com' && !url.username && !url.password && /^\/things\/[^/]+\/?$/.test(url.pathname) ? url.href : null
  } catch { return null }
}

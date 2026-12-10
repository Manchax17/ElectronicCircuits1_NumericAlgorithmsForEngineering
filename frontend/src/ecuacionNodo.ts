// Derivación de la ecuación nodal de un nodo (S1–S4) a partir de los campos
// estructurados de `estructura`. No rehace la física: las conductancias salen
// de `diagonal_mS` y `g_mS` del backend; acá sólo se ordenan, se agrupan y se
// formatean para mostrar. El redondeo ocurre únicamente al presentar.

import type { ClaveMetodo, Ecuacion, Estructura } from './tipos'

/** Tipo de elemento de la netlist que aporta a la ecuación de un nodo. */
export type TipoElemento = 'enlace' | 'fuga' | 'fuente'

export interface ElementoNodo {
  tipo: TipoElemento
  nombre: string
  /** Nodo vecino del enlace; `null` en una fuga a tierra o una fuente. */
  vecino: number | null
  ohmios: number | null
  linea: number
  /** Sólo fuentes: valor de la fuente y su resistencia en serie. */
  voltios: number | null
  ohmiosSerie: number | null
  amperios: number | null
}

export interface TerminoConductancia {
  /** Nodo vecino del acoplamiento; `null` en la diagonal de la fila. */
  nodo: number | null
  g_mS: number
  /** Enlaces que forman el término (vacío en la diagonal). */
  nombres: string[]
  /** `true` si el término agrupa dos o más enlaces entre el mismo par de nodos. */
  agrupado: boolean
}

export interface DerivacionNodal {
  nodo: number
  ecuacion: Ecuacion
  /** Resistencias y fuentes que tocan el nodo, en el orden de la netlist. */
  elementos: ElementoNodo[]
  diagonal_mS: number
  /** Diagonal primero, después un término por nodo vecino. */
  conductancias: TerminoConductancia[]
  b_mA: number
  /** Nodos de los términos: la fila de A, sin materializar la matriz. */
  fila: number[]
}

/** Página del selector de nodos, con la página acotada a los bordes. */
export interface PaginaNodos {
  pagina: number
  tamano: number
  totalPaginas: number
  total: number
  /** Primer índice incluido (0-based). */
  desde: number
  /** Primer índice excluido (0-based). */
  hasta: number
  indices: number[]
}

export interface AplicacionNodo {
  valorActual: number
  acoplamientos: { nodo: number; g_mS: number; potencial: number; producto: number }[]
  /** `b − Σ g_ij·V_j` con el vector mostrado. */
  residuo: number
  /** Valor que entrega la fórmula de actualización del método con ese vector. */
  valorNuevo: number
  expresion: string
}

/** Fila del sistema A·x = b armada desde los campos estructurados, sin `texto`. */
export interface FilaSistema {
  nodo: number
  diagonal_mS: number
  terminos: { nodo: number; g_mS: number }[]
  b_mA: number
}

export interface SistemaNodal {
  n: number
  /** Coeficientes no nulos de A: la diagonal más los acoplamientos. */
  nnz: number
  /** Porcentaje de ceros: 100·(1 − nnz/n²). */
  dispersion: number
  ecuaciones: FilaSistema[]
}

/** Hasta este tamaño la matriz n×n se puede mostrar entera; más arriba se consulta por filas. */
export const UMBRAL_MATRIZ_DENSA = 25

/** Coeficientes no nulos de la matriz dispersa: la diagonal más los acoplamientos. */
export function contarNoNulos(ecuaciones: Ecuacion[]): number {
  return ecuaciones.reduce((total, ecuacion) => total + 1 + ecuacion.terminos.length, 0)
}

/** Porcentaje de ceros de una matriz n×n con `nnz` coeficientes no nulos, sin construirla. */
export function dispersion(nnz: number, n: number): number {
  if (!Number.isInteger(n) || n <= 0) {
    throw new RangeError(`n debe ser un entero positivo (recibido ${n}).`)
  }
  if (!Number.isFinite(nnz) || nnz < 0) {
    throw new RangeError(`nnz debe ser un número no negativo (recibido ${nnz}).`)
  }
  return 100 * (1 - nnz / n ** 2)
}

/** `true` si el sistema cabe como matriz densa en pantalla. */
export function admiteMatrizDensa(n: number): boolean {
  return n <= UMBRAL_MATRIZ_DENSA
}

/** Nombre de la incógnita del nodo en el vector x. */
export function etiquetaSimbolica(nodo: number): string {
  return `V${nodo}`
}

/**
 * Sistema completo armado desde los campos estructurados de `estructura`.
 * No lee `ecuaciones[i].texto` (S3) ni materializa la matriz: `nnz` y la
 * dispersión salen de los coeficientes que el backend ya entrega.
 */
export function construirSistema(estructura: Estructura): SistemaNodal {
  const ecuaciones: FilaSistema[] = estructura.ecuaciones.map((ecuacion) => ({
    nodo: ecuacion.nodo,
    diagonal_mS: ecuacion.diagonal_mS,
    terminos: ecuacion.terminos.map((termino) => ({ nodo: termino.nodo, g_mS: termino.g_mS })),
    b_mA: ecuacion.b_mA,
  }))
  const nnz = contarNoNulos(estructura.ecuaciones)
  return { n: estructura.n, nnz, dispersion: dispersion(nnz, estructura.n), ecuaciones }
}

/**
 * Ecuación del nodo armada desde `estructura`.
 *
 * Los enlaces se asocian a su término por nodo vecino; si dos enlaces unen el
 * mismo par de nodos, el término los agrupa y lo informa en `agrupado`.
 */
export function derivarEcuacion(estructura: Estructura, nodo: number): DerivacionNodal {
  if (!Number.isInteger(nodo) || nodo < 0 || nodo >= estructura.n) {
    throw new RangeError(`El nodo ${nodo} está fuera de rango (n = ${estructura.n}).`)
  }
  const ecuacion = estructura.ecuaciones[nodo]
  if (!ecuacion) {
    throw new RangeError(`La estructura no trae la ecuación del nodo ${nodo}.`)
  }

  const elementos: ElementoNodo[] = []
  const nombresPorVecino = new Map<number, string[]>()

  for (const enlace of estructura.enlaces) {
    if (enlace.a !== nodo && enlace.b !== nodo) continue
    const vecino = enlace.a === nodo ? enlace.b : enlace.a
    elementos.push({
      tipo: 'enlace',
      nombre: enlace.nombre,
      vecino,
      ohmios: enlace.ohmios,
      linea: enlace.linea,
      voltios: null,
      ohmiosSerie: null,
      amperios: null,
    })
    nombresPorVecino.set(vecino, [...(nombresPorVecino.get(vecino) ?? []), enlace.nombre])
  }

  for (const fuga of estructura.fugas) {
    if (fuga.nodo !== nodo) continue
    elementos.push({
      tipo: 'fuga',
      nombre: fuga.nombre,
      vecino: null,
      ohmios: fuga.ohmios,
      linea: fuga.linea,
      voltios: null,
      ohmiosSerie: null,
      amperios: null,
    })
  }

  for (const fuente of estructura.fuentes) {
    if (fuente.nodo !== nodo && fuente.nodo_negativo !== nodo) continue
    elementos.push({
      tipo: 'fuente',
      nombre: fuente.nombre,
      vecino: fuente.nodo === nodo ? fuente.nodo_negativo : fuente.nodo,
      ohmios: fuente.ohmios_serie,
      linea: fuente.linea,
      voltios: fuente.voltios,
      ohmiosSerie: fuente.ohmios_serie,
      amperios: fuente.amperios,
    })
  }

  const conductancias: TerminoConductancia[] = [
    { nodo: null, g_mS: ecuacion.diagonal_mS, nombres: [], agrupado: false },
  ]
  for (const termino of ecuacion.terminos) {
    const nombres = nombresPorVecino.get(termino.nodo) ?? []
    conductancias.push({
      nodo: termino.nodo,
      g_mS: termino.g_mS,
      nombres,
      agrupado: nombres.length > 1,
    })
  }

  return {
    nodo,
    ecuacion,
    elementos,
    diagonal_mS: ecuacion.diagonal_mS,
    conductancias,
    b_mA: ecuacion.b_mA,
    fila: ecuacion.terminos.map((termino) => termino.nodo),
  }
}

/** Fórmula de actualización del método, con el ω efectivo del resultado. */
export function formulaMetodo(metodo: ClaveMetodo, omega: number | null): string {
  const w = omega === null ? 'automático' : formatearNumero(omega)
  if (metodo === 'jacobi') {
    return 'V_i^(k+1) = ( b_i − Σ_j≠i G_ij·V_j^(k) ) / G_ii'
  }
  if (metodo === 'gauss_seidel') {
    return 'V_i^(k+1) = ( b_i − Σ_j<i G_ij·V_j^(k+1) − Σ_j>i G_ij·V_j^(k) ) / G_ii'
  }
  if (metodo === 'sor') {
    return (
      'V_i^(k+1) = (1 − ω)·V_i^(k) + ω·( b_i − Σ_j<i G_ij·V_j^(k+1) − Σ_j>i G_ij·V_j^(k) ) / G_ii' +
      `, con ω = ${w}`
    )
  }
  return [
    'barrido directo  V_i^(k+1/2) = (1 − ω)·V_i^(k) + ω·( b_i − Σ_j<i G_ij·V_j^(k+1/2) − Σ_j>i G_ij·V_j^(k) ) / G_ii',
    `barrido inverso  V_i^(k+1) = (1 − ω)·V_i^(k+1/2) + ω·( b_i − Σ_j<i G_ij·V_j^(k+1) − Σ_j>i G_ij·V_j^(k+1/2) ) / G_ii, con ω = ${w}`,
  ].join('\n')
}

/** Página de índices de nodo; `pagina` se acota a [0, totalPaginas − 1]. */
export function paginaDeNodos(n: number, pagina: number, tamano: number): PaginaNodos {
  if (!Number.isInteger(n) || n < 0) {
    throw new RangeError(`n debe ser un entero no negativo (recibido ${n}).`)
  }
  if (!Number.isInteger(tamano) || tamano < 1) {
    throw new RangeError(`El tamaño de página debe ser un entero positivo (recibido ${tamano}).`)
  }
  const totalPaginas = Math.max(1, Math.ceil(n / tamano))
  const pedida = Number.isFinite(pagina) ? Math.trunc(pagina) : 0
  const acotada = Math.min(Math.max(pedida, 0), totalPaginas - 1)
  const desde = acotada * tamano
  const hasta = Math.min(desde + tamano, n)
  return {
    pagina: acotada,
    tamano,
    totalPaginas,
    total: n,
    desde,
    hasta,
    indices: Array.from({ length: Math.max(0, hasta - desde) }, (_, i) => desde + i),
  }
}

/**
 * Aplicación de la fórmula del método sobre el nodo, con el vector x mostrado.
 * `null` si falta algún potencial o el método con ω no trae un ω utilizable.
 */
export function aplicacionNodo(
  derivacion: DerivacionNodal,
  potenciales: number[],
  metodo: ClaveMetodo,
  omega: number | null,
): AplicacionNodo | null {
  const valorActual = potenciales[derivacion.nodo]
  if (!Number.isFinite(valorActual)) return null
  const relajado = metodo === 'sor' || metodo === 'ssor'
  if (relajado && (omega === null || !Number.isFinite(omega))) return null

  const acoplamientos = []
  for (const conductancia of derivacion.conductancias) {
    if (conductancia.nodo === null) continue
    const potencial = potenciales[conductancia.nodo]
    if (!Number.isFinite(potencial)) return null
    acoplamientos.push({
      nodo: conductancia.nodo,
      g_mS: conductancia.g_mS,
      potencial,
      producto: conductancia.g_mS * potencial,
    })
  }

  const suma = acoplamientos.reduce((total, a) => total + a.producto, 0)
  const residuo = derivacion.b_mA - suma
  const gaussSeidel = residuo / derivacion.diagonal_mS
  const factor = relajado ? (omega as number) : 1
  const valorNuevo = (1 - factor) * valorActual + factor * gaussSeidel

  const sumandos = acoplamientos.map(
    (a) => `(${menos(formatearNumero(a.g_mS))}·${formatearNumero(a.potencial)})`,
  )
  const cociente = `( ${formatearNumero(derivacion.b_mA)} − ${sumandos.join(' − ')} ) / ${formatearNumero(derivacion.diagonal_mS)}`
  const expresion = relajado
    ? `V${derivacion.nodo} = (1 − ${formatearNumero(factor)})·${formatearNumero(valorActual)} + ${formatearNumero(factor)}·[ ${cociente} ] = ${formatearNumero(valorNuevo)} V`
    : `V${derivacion.nodo} = ${cociente} = ${formatearNumero(valorNuevo)} V`

  return { valorActual, acoplamientos, residuo, valorNuevo, expresion }
}

/** Ecuación completa de una fila `G_ii·V_i − … = b_i` con los números del backend. */
export function formulaFila(fila: FilaSistema): string {
  const izquierda = [
    `${formatearNumero(fila.diagonal_mS)}·${etiquetaSimbolica(fila.nodo)}`,
    ...fila.terminos.map(
      (termino) =>
        ` ${termino.g_mS < 0 ? '−' : '+'} ${formatearNumero(Math.abs(termino.g_mS))}·${etiquetaSimbolica(termino.nodo)}`,
    ),
  ].join('')
  return `${izquierda} = ${formatearMiliamperios(fila.b_mA)}`
}

/** Ecuación completa `G_ii·V_i − … = b_i` con los números crudos del backend. */
export function formulaNodal(derivacion: DerivacionNodal): string {
  return formulaFila({
    nodo: derivacion.nodo,
    diagonal_mS: derivacion.diagonal_mS,
    terminos: derivacion.conductancias.flatMap((conductancia) =>
      conductancia.nodo === null ? [] : [{ nodo: conductancia.nodo, g_mS: conductancia.g_mS }],
    ),
    b_mA: derivacion.b_mA,
  })
}

/** Signo menos tipográfico para presentar (no cambia el número). */
function menos(texto: string): string {
  return texto.replace('-', '−')
}

/** Número con decimales fijos y ceros sobrantes quitados; el valor recibido no se altera. */
export function formatearNumero(valor: number, decimales = 4): string {
  if (!Number.isFinite(valor)) return '—'
  const texto = valor.toFixed(decimales).replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '')
  return texto === '-0' ? '0' : texto
}

export function formatearMili(valor: number): string {
  return `${formatearNumero(valor)} mS`
}

export function formatearMiliamperios(valor: number): string {
  return `${formatearNumero(valor)} mA`
}

export function formatearOhmios(valor: number | null): string {
  return valor === null ? '—' : `${formatearNumero(valor, 1)} Ω`
}

export function formatearVoltios(valor: number | null): string {
  return valor === null ? '—' : `${formatearNumero(valor)} V`
}

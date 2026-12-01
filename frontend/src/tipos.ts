// Tipos del contrato de la API (docs/contrato_api.md). Todos los índices de nodo son 0-based.

export type ClaveMetodo = 'jacobi' | 'gauss_seidel' | 'sor' | 'ssor'
export type EstadoSemaforo = 'seguro' | 'alerta' | 'peligro'

export interface Enlace {
  nombre: string
  a: number
  b: number
  ohmios: number
  linea: number
}

export interface Fuga {
  nombre: string
  nodo: number
  ohmios: number
  linea: number
}

export interface Fuente {
  nombre: string
  tipo: 'V' | 'I'
  nodo: number | null
  nodo_negativo: number | null
  voltios: number | null
  ohmios_serie: number | null
  amperios: number
  linea: number
}

export interface Ecuacion {
  nodo: number
  diagonal_mS: number
  terminos: { nodo: number; g_mS: number }[]
  b_mA: number
  texto: string
}

export interface Estructura {
  n: number
  filas: number | null
  columnas: number | null
  separacion_m: number | null
  nodo_falla: number | null
  enlaces: Enlace[]
  fugas: Fuga[]
  fuentes: Fuente[]
  ecuaciones: Ecuacion[]
}

export interface MallaGenerada {
  netlist: string
  estructura: Estructura
}

export interface NodoClasificado {
  nodo: number
  potencial_V: number
  porcentaje_limite: number
  estado: EstadoSemaforo
  color: string
}

export interface Veredicto {
  estado: EstadoSemaforo
  color: string
  etiqueta: string
  mensaje: string
  conteo: Record<EstadoSemaforo, number>
}

export interface MetricasMetodo {
  metodo: ClaveMetodo
  nombre: string
  omega: number | null
  convergio: boolean
  iteraciones: number
  trabajo_equivalente: number
  residual_max: number
  tiempo_s: number
  historial: number[]
}

export interface ResultadoSimulacion extends MetricasMetodo {
  tolerancia: number
  max_iteraciones: number
  limite_v: number
  potenciales: number[]
  nodos: NodoClasificado[]
  veredicto: Veredicto
  estructura: Estructura
  trayectoria: { iteracion: number; potenciales: number[] }[] | null
  modo_demo: boolean
}

export interface ResultadoComparacion {
  n: number
  omega: number
  tolerancia: number
  max_iteraciones: number
  resultados: MetricasMetodo[]
  series: Record<ClaveMetodo, { x: number[]; y: number[] }>
  mejor: ClaveMetodo | null
  conclusion: string
  modo_demo: boolean
}

export interface ParametrosServidor {
  metodos: { clave: ClaveMetodo; nombre: string; usa_omega: boolean }[]
  metodo: ClaveMetodo
  tolerancia: number
  omega: number
  max_iteraciones: number
  limite_v: number
  fisicos: { r_enlace_ohm: number; r_fuga_ohm: number; fuente_v: number; r_serie_ohm: number }
  mallas: { filas: number; columnas: number; etiqueta: string }[]
}

/** Parámetros del solver tal como los edita el usuario (texto, para validar sin perder lo escrito). */
export interface ParametrosSolver {
  metodo: ClaveMetodo
  omega: number
  tolerancia: string
  max_iteraciones: string
  limite_v: string
}

export interface ErrorCampo {
  campo: string
  mensaje: string
  linea?: number | null
}

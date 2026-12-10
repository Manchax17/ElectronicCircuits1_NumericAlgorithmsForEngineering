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
  omega_sugerido: number | null
  omega_efectivo: number | null
  estrategia_omega: string | null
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

/** Fila de `POST /comparar`: métricas del método más los campos propios del comparador. */
export interface FilaComparacion extends MetricasMetodo {
  barridos: number
  tiempo_mediano_s: number
  tiempo_seleccion_omega_s: number | null
}

export interface ResultadoComparacion {
  n: number
  omega: number | null
  tolerancia: number
  max_iteraciones: number
  residual_admisible: number
  resultados: FilaComparacion[]
  series: Record<ClaveMetodo, { x: number[]; y: number[] }>
  mejor: ClaveMetodo | null
  razon: string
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
  /** `null` = selección automática de ω (heurística de la Capa 4); un número = factor manual. */
  omega: number | null
  tolerancia: string
  max_iteraciones: string
  limite_v: string
}

// --- Validación física (POST /validacion, docs/formato_mediciones.md) ---

export type EstadoValidacion = 'pendiente' | 'parcial' | 'completa'

export interface FilaValidacion {
  nodo: number
  simulado_V: number
  medido_V: number | null
  error_V: number | null
  error_abs_V: number | null
  error_rel_pct: number | null
  relativo_omitido: boolean
  observacion: string
}

export interface ResumenValidacion {
  n_nodos: number
  n_medidos: number
  nodos_sin_medicion: number[]
  media_abs_V: number | null
  max_abs_V: number | null
  nodo_max_abs: number | null
  media_error_firmado_V: number | null
  media_rel_pct: number | null
  max_rel_pct: number | null
  nodo_max_rel: number | null
  n_relativos_omitidos: number
  umbral_relativo_V: number
}

export interface ComparacionMediciones {
  estado: EstadoValidacion
  filas: FilaValidacion[]
  resumen: ResumenValidacion
}

export interface RespuestaValidacion {
  metadatos: Record<string, string>
  comparacion: ComparacionMediciones
}

// ---------------------------------------------------------------------------
// POST /solucion (borrador, docs/contrato_api.md §7). La interfaz no calcula
// equivalentes, omega ni veredictos: solo muestra lo que devuelve la API.
// ---------------------------------------------------------------------------

export type TipoAlternativa = 'drenaje' | 'interconexion' | 'topologia'

export interface LimitesFisicos {
  corriente_max_A: number | null
  potencia_max_W: number | null
  delta_v_max_V: number | null
}

export interface PeticionSolucion {
  netlist: string
  metodo: ClaveMetodo
  omega: number | null
  tolerancia: number
  max_iteraciones: number
  limite_v: number
  terminales?: { a: number; b: number | null }
  alternativas?: TipoAlternativa[]
  valores_ohm?: number[]
  limites?: LimitesFisicos
}

/** Bloque común a la malla original y a cada candidata (§7.4). */
export interface SimulacionSolucion {
  potenciales: number[]
  nodos: NodoClasificado[]
  veredicto: Veredicto
  max_potencial_V: number
  max_diferencia_vecinos_V: number
  corriente_fuente_A: number | null
  convergio: boolean
  iteraciones: number
  trabajo_equivalente?: number
  residual_max: number
  tiempo_s?: number
  omega_sugerido?: number | null
  omega_efectivo?: number | null
}

export interface NodoCritico {
  nodo: number
  nodo_netlist: number
  fila: number | null
  columna: number | null
  potencial_V: number
  porcentaje_limite: number
  estado: EstadoSemaforo
  color: string
  vecinos: { nodo: number; elemento: string; ohmios: number; delta_V: number }[]
  fugas: { elemento: string; ohmios: number }[]
  fuentes: string[]
}

export interface EquivalenteRed {
  valido: boolean
  vth_V: number | null
  rth_ohm: number | null
  i_norton_A: number | null
  r_norton_ohm: number | null
  convergio: boolean
  residual_max: number | null
  motivo: string | null
}

export interface CambioNetlist {
  accion: string
  elemento: string
  linea: string
  a: number
  b: number | null
  ohmios_nominal: number
}

export interface CriterioAceptacion {
  criterio: string
  cumple: boolean | null
  valor: number | boolean
  limite: number | null
}

export interface CandidataEvaluada {
  id: string
  tipo: TipoAlternativa
  netlist: string
  cambios: CambioNetlist[]
  estimacion?: { rd: number; vnuevo: number; corriente_rd: number; potencia_rd: number; reduccion_porcentual: number | null }
  simulacion: SimulacionSolucion
  rama: {
    corriente_A: number
    potencia_W: number
    por_elemento?: { elemento: string; corriente_A: number; potencia_W: number }[]
  }
  comparacion: { reduccion_max_porcentual: number | null; delta_max_potencial_V: number }
  criterios: CriterioAceptacion[]
  aceptada: boolean
  motivo_rechazo: string | null
}

export interface RespuestaSolucion {
  parametros: { metodo: ClaveMetodo; tolerancia: number; max_iteraciones: number; limite_v: number; limites: LimitesFisicos }
  original: { netlist: string; simulacion: SimulacionSolucion }
  nodos_criticos: NodoCritico[]
  terminales: { a: number; b: number | null; a_netlist: number; b_netlist: number; orientacion: string }
  equivalente: EquivalenteRed
  candidatas: CandidataEvaluada[]
  recomendada: string | null
  resultado: 'solucion_encontrada' | 'sin_solucion'
  razon_seleccion: string
  advertencias: string[]
}

export interface ErrorCampo {
  campo: string
  mensaje: string
  linea?: number | null
}

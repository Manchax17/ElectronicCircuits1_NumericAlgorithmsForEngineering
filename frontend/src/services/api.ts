// Cliente HTTP de la API (Capa 2). En desarrollo, Vite reenvía /api al backend.
import type {
  ClaveMetodo,
  ErrorCampo,
  Estructura,
  MallaGenerada,
  ParametrosServidor,
  PeticionSolucion,
  RespuestaSolucion,
  RespuestaValidacion,
  ResultadoComparacion,
  ResultadoSimulacion,
} from '../tipos'

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? '/api'

const SIN_BACKEND =
  'No se pudo conectar con el backend. Arránquelo en otra terminal: cd backend && source .venv/bin/activate && uvicorn main:app --reload'

/** Error de la API: un 422 trae un mensaje por campo, en español. */
export class ErrorApi extends Error {
  constructor(
    mensaje: string,
    readonly estado: number,
    readonly errores: ErrorCampo[] = [],
  ) {
    super(mensaje)
  }
}

async function pedir<T>(ruta: string, cuerpo?: unknown): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(BASE + ruta, {
      method: cuerpo === undefined ? 'GET' : 'POST',
      headers: cuerpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi(SIN_BACKEND, 0)
  }
  // Con el backend apagado, el proxy de Vite responde 500 en texto plano, sin el JSON de la API.
  const esJson = respuesta.headers.get('content-type')?.includes('application/json')
  if (respuesta.status >= 500 && !esJson) throw new ErrorApi(SIN_BACKEND, respuesta.status)
  if (!respuesta.ok) {
    let mensaje = `El servidor respondió ${respuesta.status}.`
    let errores: ErrorCampo[] = []
    try {
      const datos = await respuesta.json()
      if (typeof datos.detail === 'string') mensaje = datos.detail
      if (Array.isArray(datos.errores)) errores = datos.errores
    } catch {
      /* respuesta sin JSON */
    }
    throw new ErrorApi(mensaje, respuesta.status, errores)
  }
  return esJson
    ? ((await respuesta.json()) as T)
    : ((await respuesta.text()) as T)
}

export interface CuerpoSolver {
  netlist: string
  /** ``null`` pide la selección automática de ω (SOR y SSOR); un número es selección manual. */
  omega: number | null
  tolerancia: number
  max_iteraciones: number
}

export const api = {
  parametros: () => pedir<ParametrosServidor>('/parametros'),
  malla: (filas: number, columnas: number, nodo_falla: number | null) =>
    pedir<MallaGenerada>('/malla', { filas, columnas, nodo_falla }),
  netlist: (netlist: string) => pedir<Estructura>('/netlist', { netlist }),
  simular: (cuerpo: CuerpoSolver & { metodo: ClaveMetodo; limite_v: number }) =>
    pedir<ResultadoSimulacion>('/simular', cuerpo),
  comparar: (cuerpo: CuerpoSolver) => pedir<ResultadoComparacion>('/comparar', cuerpo),
  /** Borrador del contrato (§7): mientras Capa 2 no lo exponga, responde 404. */
  solucion: (cuerpo: PeticionSolucion) => pedir<RespuestaSolucion>('/solucion', cuerpo),
  validacion: (cuerpo: CuerpoSolver & { metodo: ClaveMetodo; mediciones_csv: string }) =>
    pedir<RespuestaValidacion>('/validacion', cuerpo),
  exportarCsv: (r: ResultadoSimulacion) =>
    pedir<string>('/exportar', {
      potenciales: r.potenciales,
      limite_v: r.limite_v,
      metodo: r.metodo,
      omega: r.omega,
      iteraciones: r.iteraciones,
      convergio: r.convergio,
      residual_max: r.residual_max,
      tiempo_s: r.tiempo_s,
    }),
}

/** Descarga un texto como archivo desde el navegador. */
export function descargarTexto(texto: string, nombre: string, tipo = 'text/csv;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([texto], { type: tipo }))
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  enlace.click()
  URL.revokeObjectURL(url)
}

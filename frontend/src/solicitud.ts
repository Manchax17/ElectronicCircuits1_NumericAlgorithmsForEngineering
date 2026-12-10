import type { Estructura, ParametrosSolver } from './tipos'

/** Configuración congelada con la que se lanzó una simulación. */
export interface Solicitud {
  id: number
  netlist: string
  estructura: Estructura
  parametros: ParametrosSolver
}

/** Cuerpo de `POST /simular`, `/comparar` y `/validacion`: `omega: null` pide la heurística de la Capa 4. */
export function cuerpoSolver(s: Solicitud) {
  return {
    netlist: s.netlist,
    omega: s.parametros.omega,
    tolerancia: Number(s.parametros.tolerancia),
    max_iteraciones: Number(s.parametros.max_iteraciones),
  }
}

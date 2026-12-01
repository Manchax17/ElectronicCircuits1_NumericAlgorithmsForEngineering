// Estándar [FIJO] del Sprint 2: el mismo en el mapa de calor y en los veredictos.
import type { ClaveMetodo, EstadoSemaforo } from './tipos'

export const UMBRAL_ALERTA = 80
export const UMBRAL_PELIGRO = 100

export const COLORES: Record<EstadoSemaforo, string> = {
  seguro: '#22C55E',
  alerta: '#EAB308',
  peligro: '#EF4444',
}

export const ETIQUETAS: Record<EstadoSemaforo, string> = {
  seguro: 'Seguro',
  alerta: 'Alerta',
  peligro: 'Peligro',
}

export function porcentajeLimite(potencial: number, limite: number): number {
  return (Math.abs(potencial) / limite) * 100
}

export function estadoSemaforo(porcentaje: number): EstadoSemaforo {
  if (porcentaje < UMBRAL_ALERTA) return 'seguro'
  if (porcentaje <= UMBRAL_PELIGRO) return 'alerta'
  return 'peligro'
}

// Colores de las series de métodos: nunca verde ni rojo, que están reservados al semáforo.
export const COLOR_METODO: Record<ClaveMetodo, string> = {
  jacobi: '#3B82F6',
  gauss_seidel: '#8B5CF6',
  sor: '#CA8A04',
  ssor: '#0F766E',
}

export const NOMBRE_METODO: Record<ClaveMetodo, string> = {
  jacobi: 'Jacobi',
  gauss_seidel: 'Gauss-Seidel',
  sor: 'SOR',
  ssor: 'SSOR',
}

export const USA_OMEGA: Record<ClaveMetodo, boolean> = {
  jacobi: false,
  gauss_seidel: false,
  sor: true,
  ssor: true,
}

export function formatoV(v: number): string {
  return `${v.toFixed(Math.abs(v) >= 10 ? 2 : 3)} V`
}

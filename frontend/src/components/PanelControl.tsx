import { useState } from 'react'
import { NOMBRE_METODO, USA_OMEGA } from '../semaforo'
import type { ClaveMetodo, ParametrosSolver } from '../tipos'

const METODOS: ClaveMetodo[] = ['jacobi', 'gauss_seidel', 'sor', 'ssor']

/**
 * ω con el que arranca el slider al pasar de «Automático» a «Manual»: el valor por
 * defecto de la Capa 2 (`OMEGA_POR_DEFECTO`), el mismo de la malla de referencia.
 */
const OMEGA_MANUAL_INICIAL = 1.6

/** Mismas reglas que la Capa 2 (validadores.py); el backend responde 422 si algo se escapa. */
export function validarParametros(p: ParametrosSolver): Partial<Record<keyof ParametrosSolver, string>> {
  const errores: Partial<Record<keyof ParametrosSolver, string>> = {}
  const iteraciones = Number(p.max_iteraciones)
  if (p.max_iteraciones.trim() === '' || !Number.isInteger(iteraciones) || iteraciones < 1) {
    errores.max_iteraciones = 'Debe ser un entero mayor o igual a 1.'
  } else if (iteraciones > 100000) {
    errores.max_iteraciones = 'No puede superar 100000.'
  }
  const tolerancia = Number(p.tolerancia)
  if (p.tolerancia.trim() === '' || !Number.isFinite(tolerancia) || tolerancia <= 0) {
    errores.tolerancia = 'Debe ser un número mayor que 0 (p. ej. 1e-8).'
  }
  // En modo automático no hay valor que validar: lo elige la Capa 4 sobre la matriz.
  if (p.omega !== null && !(p.omega > 0 && p.omega < 2)) errores.omega = 'ω debe estar en (0, 2).'
  const limite = Number(p.limite_v)
  if (p.limite_v.trim() === '' || !Number.isFinite(limite) || limite <= 0) {
    errores.limite_v = 'Debe ser un número mayor que 0 V.'
  }
  return errores
}

interface Props {
  parametros: ParametrosSolver
  onChange: (p: ParametrosSolver) => void
  /** Errores 422 devueltos por el servidor, por campo. */
  erroresServidor?: Record<string, string>
  deshabilitado?: boolean
}

/** Controles del solver. Arranca limpio: un error solo aparece después de tocar el campo. */
export default function PanelControl({ parametros, onChange, erroresServidor = {}, deshabilitado = false }: Props) {
  const [tocados, setTocados] = useState<Partial<Record<keyof ParametrosSolver, boolean>>>({})
  // Último ω manual elegido: al volver de «Automático» a «Manual» el slider parte de un valor válido.
  const [ultimoManual, setUltimoManual] = useState(OMEGA_MANUAL_INICIAL)
  const errores = validarParametros(parametros)
  const usaOmega = USA_OMEGA[parametros.metodo]
  const omegaManual = parametros.omega

  const cambiar = <K extends keyof ParametrosSolver>(campo: K, valor: ParametrosSolver[K]) => {
    setTocados((t) => ({ ...t, [campo]: true }))
    onChange({ ...parametros, [campo]: valor })
  }
  const cambiarModalidad = (modalidad: 'automatico' | 'manual') => {
    if (modalidad === 'automatico') {
      cambiar('omega', null)
      return
    }
    cambiar('omega', ultimoManual)
  }
  const cambiarOmegaManual = (valor: number) => {
    setUltimoManual(valor)
    cambiar('omega', valor)
  }
  const error = (campo: keyof ParametrosSolver) =>
    (tocados[campo] && errores[campo]) || erroresServidor[campo] || null

  return (
    <fieldset className="panel-control" disabled={deshabilitado}>
      <div className="campo">
        <label htmlFor="metodo">Método iterativo</label>
        <select id="metodo" value={parametros.metodo} onChange={(e) => cambiar('metodo', e.target.value as ClaveMetodo)}>
          {METODOS.map((m) => (
            <option key={m} value={m}>
              {NOMBRE_METODO[m]}
            </option>
          ))}
        </select>
      </div>

      {/* Jacobi y Gauss-Seidel no usan ω: no se muestra ningún parámetro de relajación. */}
      {usaOmega && (
        <>
          <div className="campo">
            <label htmlFor="modo-omega">Selección de ω</label>
            <select
              id="modo-omega"
              value={omegaManual === null ? 'automatico' : 'manual'}
              onChange={(e) => cambiarModalidad(e.target.value as 'automatico' | 'manual')}
            >
              <option value="automatico">Automático (heurística de la Capa 4)</option>
              <option value="manual">Manual</option>
            </select>
            <small>
              {omegaManual === null
                ? 'Automático: SOR y SSOR eligen ω sobre la matriz del circuito (sugerido, no óptimo garantizado).'
                : 'Manual: se usa el factor indicado sin ejecutar la heurística.'}
            </small>
          </div>

          {omegaManual !== null && (
            <div className="campo">
              <label htmlFor="omega">
                Factor de relajación ω <strong>{omegaManual.toFixed(2)}</strong>
              </label>
              <input
                id="omega"
                type="range"
                min={0.05}
                max={1.95}
                step={0.05}
                value={omegaManual}
                disabled={deshabilitado}
                onChange={(e) => cambiarOmegaManual(Number(e.target.value))}
              />
              <small>Usado por SOR y SSOR.</small>
              {error('omega') && <span className="campo__error">{error('omega')}</span>}
            </div>
          )}
        </>
      )}

      <div className="campo-fila">
        <div className="campo">
          <label htmlFor="tolerancia">Tolerancia</label>
          <input
            id="tolerancia"
            inputMode="decimal"
            value={parametros.tolerancia}
            aria-invalid={!!error('tolerancia')}
            onChange={(e) => cambiar('tolerancia', e.target.value)}
          />
          {error('tolerancia') && <span className="campo__error">{error('tolerancia')}</span>}
        </div>
        <div className="campo">
          <label htmlFor="max_iteraciones">Máx. iteraciones</label>
          <input
            id="max_iteraciones"
            type="number"
            min={1}
            step={1}
            value={parametros.max_iteraciones}
            aria-invalid={!!error('max_iteraciones')}
            onChange={(e) => cambiar('max_iteraciones', e.target.value)}
          />
          {error('max_iteraciones') && <span className="campo__error">{error('max_iteraciones')}</span>}
        </div>
      </div>

      <div className="campo">
        <label htmlFor="limite_v">Límite de tensión del semáforo (V)</label>
        <input
          id="limite_v"
          inputMode="decimal"
          value={parametros.limite_v}
          aria-invalid={!!error('limite_v')}
          onChange={(e) => cambiar('limite_v', e.target.value)}
        />
        <small>Verde &lt; 80 % · Amarillo 80–100 % · Rojo &gt; 100 % del límite.</small>
        {error('limite_v') && <span className="campo__error">{error('limite_v')}</span>}
      </div>
    </fieldset>
  )
}

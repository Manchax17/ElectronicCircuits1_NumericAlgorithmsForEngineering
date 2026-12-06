import { useEffect, useState } from 'react'
import GraficaConvergencia from '../components/GraficaConvergencia'
import Spinner from '../components/Spinner'
import { COLOR_METODO } from '../semaforo'
import { api, ErrorApi } from '../services/api'
import { cuerpoSolver, type Solicitud } from '../solicitud'
import type { ResultadoComparacion } from '../tipos'

interface Props {
  solicitud: Solicitud
}

function nombreMalla({ estructura: e }: Solicitud): string {
  return e.filas ? `${e.filas}x${e.columnas}` : `${e.n}nodos`
}

/** Título del PNG: malla, falla y parámetros comunes de la comparación. */
function tituloPng(solicitud: Solicitud, d: ResultadoComparacion): string {
  const e = solicitud.estructura
  const malla = e.filas ? `Malla ${e.filas}×${e.columnas}` : `Red de ${e.n} nodos`
  const falla = e.nodo_falla !== null ? ` · falla en nodo ${e.nodo_falla}` : ''
  const demo = d.modo_demo ? ' · Modo Demo' : ''
  return `Convergencia · ${malla}${falla} · ω = ${d.omega} · tolerancia ${d.tolerancia.toExponential(0)}${demo}`
}

/** Tabla de los 4 métodos (POST /comparar), curva de convergencia y conclusión automática. */
export default function Comparacion({ solicitud }: Props) {
  const [datos, setDatos] = useState<ResultadoComparacion | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [cargando, setCargando] = useState(true)
  const seleccionado = solicitud.parametros.metodo

  useEffect(() => {
    let vigente = true
    setCargando(true)
    setError(null)
    api
      .comparar(cuerpoSolver(solicitud))
      .then((d) => vigente && setDatos(d))
      .catch((e: unknown) => vigente && setError(e instanceof ErrorApi ? e.message : String(e)))
      .finally(() => vigente && setCargando(false))
    return () => {
      vigente = false
    }
  }, [solicitud])

  if (cargando) {
    return (
      <div className="cargando">
        <Spinner texto="Comparando Jacobi, Gauss-Seidel, SOR y SSOR…" />
      </div>
    )
  }
  if (error || !datos) return <p className="aviso aviso--error">{error ?? 'Sin resultados.'}</p>

  return (
    <div className="comparacion">
      <div className="comparacion__tabla">
        <table className="tabla">
          <thead>
            <tr>
              <th>Método</th>
              <th>Iteraciones</th>
              <th>Barridos</th>
              <th>residual_max</th>
              <th>Tiempo (s)</th>
            </tr>
          </thead>
          <tbody>
            {datos.resultados.map((r) => (
              <tr key={r.metodo} className={r.metodo === seleccionado ? 'es-seleccionado' : ''}>
                <td>
                  <span className="punto" style={{ background: COLOR_METODO[r.metodo] }} />
                  {r.nombre}
                  {r.omega !== null && <small> ω={r.omega}</small>}
                  {r.metodo === datos.mejor && <span className="insignia">más óptimo</span>}
                </td>
                <td>
                  {r.iteraciones}
                  {!r.convergio && <span className="insignia insignia--alerta">no convergió</span>}
                </td>
                <td>
                  {r.trabajo_equivalente}
                  {r.metodo === 'ssor' && <small> (2 por iteración)</small>}
                </td>
                <td>{r.residual_max.toExponential(2)}</td>
                <td>{r.tiempo_s.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {datos.modo_demo && (
          <p className="aviso aviso--info">
            Modo Demo: resultados precalculados de la malla 50×50 (los tiempos son los medidos al generarlos).
          </p>
        )}
      </div>

      <div className="comparacion__grafica">
        <h3>Curva de Convergencia</h3>
        <GraficaConvergencia
          series={datos.series}
          seleccionado={seleccionado}
          tolerancia={datos.tolerancia}
          tituloPng={tituloPng(solicitud, datos)}
          nombrePng={`convergencia_${nombreMalla(solicitud)}.png`}
        />
      </div>

      <div className="conclusion">
        <h3>Conclusión</h3>
        <p>{datos.conclusion}</p>
      </div>
    </div>
  )
}

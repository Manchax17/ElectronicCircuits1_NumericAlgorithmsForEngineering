import { useEffect, useState } from 'react'
import {
  IconoBarras,
  IconoCalculadora,
  IconoCandado,
  IconoCheck,
  IconoDescarga,
  IconoReiniciar,
} from '../components/Iconos'
import CircuitoVirtual from '../components/CircuitoVirtual'
import EcuacionNodo from '../components/EcuacionNodo'
import MapaCalor from '../components/MapaCalor'
import PasoAPaso from '../components/PasoAPaso'
import SistemaEcuaciones from '../components/SistemaEcuaciones'
import Spinner from '../components/Spinner'
import Tarjeta from '../components/Tarjeta'
import VisorNetlist from '../components/VisorNetlist'
import { derivarEcuacion, formulaNodal } from '../ecuacionNodo'
import { COLORES, ETIQUETAS, NOMBRE_METODO, USA_OMEGA, estadoSemaforo, formatoV, porcentajeLimite } from '../semaforo'
import { api, descargarTexto, ErrorApi } from '../services/api'
import { cuerpoSolver, type Solicitud } from '../solicitud'
import type { EstadoSemaforo, ResultadoSimulacion } from '../tipos'
import Comparacion from './Comparacion'
import Solucion from './Solucion'

interface Props {
  solicitud: Solicitud
  onNueva: () => void
}

/** Texto legible de `estrategia_omega` (la clave la decide la Capa 4, no el navegador). */
const ESTRATEGIA_OMEGA: Record<string, string> = {
  young: 'hipótesis de Young',
  barrido: 'barrido',
  semilla_ssor: 'semilla SSOR',
  manual: 'manual',
  demo: 'Modo Demo (dataset)',
}

function textoEstrategia(estrategia: string | null): string {
  return estrategia === null ? '—' : (ESTRATEGIA_OMEGA[estrategia] ?? estrategia)
}

/** Vista "Simulación en curso": consume POST /simular (mapa, netlist, ecuaciones, CSV) y POST /comparar. */
export default function Simulacion({ solicitud, onNueva }: Props) {
  const [resultado, setResultado] = useState<ResultadoSimulacion | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [cargando, setCargando] = useState(true)
  const [nodoHover, setNodoHover] = useState<number | null>(null)
  const [paso, setPaso] = useState(0)
  const [exportando, setExportando] = useState(false)
  const [circuitoAbierto, setCircuitoAbierto] = useState(false)
  const { parametros, estructura } = solicitud
  const limite = Number(parametros.limite_v)

  useEffect(() => {
    let vigente = true
    setCargando(true)
    setError(null)
    setResultado(null)
    api
      .simular({ ...cuerpoSolver(solicitud), metodo: parametros.metodo, limite_v: limite })
      .then((r) => {
        if (!vigente) return
        setResultado(r)
        setPaso(r.trayectoria ? r.trayectoria.length - 1 : 0)
      })
      .catch((e: unknown) => vigente && setError(e instanceof ErrorApi ? e.message : String(e)))
      .finally(() => vigente && setCargando(false))
    return () => {
      vigente = false
    }
  }, [solicitud, parametros.metodo, limite])

  const trayectoria = resultado?.trayectoria ?? null
  const potencialesMostrados = trayectoria ? trayectoria[paso].potenciales : resultado?.potenciales ?? null
  const iteracionMostrada = trayectoria ? trayectoria[paso].iteracion : resultado?.iteraciones

  const exportar = async () => {
    if (!resultado) return
    setExportando(true)
    try {
      descargarTexto(await api.exportarCsv(resultado), `resultados_${resultado.metodo}.csv`)
    } catch (e) {
      setError(e instanceof ErrorApi ? e.message : String(e))
    } finally {
      setExportando(false)
    }
  }

  return (
    <main className="pagina">
      <Tarjeta titulo="Configuración de Simulación (Deshabilitado)" icono={<IconoCandado />} className="tarjeta--bloqueada">
        <div className="configuracion">
          <div>
            <h3 className="subtitulo">Entrada de Netlist</h3>
            <VisorNetlist estructura={estructura} nodoHover={nodoHover} onHover={setNodoHover} />
          </div>
          <div>
            <h3 className="subtitulo">Parámetros</h3>
            <dl className="resumen">
              <dt>Método</dt>
              <dd>{NOMBRE_METODO[parametros.metodo]}</dd>
              <dt>ω</dt>
              <dd>
                {USA_OMEGA[parametros.metodo]
                  ? parametros.omega === null
                    ? 'automático'
                    : `manual (${parametros.omega.toFixed(2)})`
                  : 'no aplica'}
              </dd>
              {USA_OMEGA[parametros.metodo] && (
                <>
                  <dt>ω sugerido</dt>
                  <dd>{resultado?.omega_sugerido?.toFixed(4) ?? '—'}</dd>
                  <dt>ω efectivo</dt>
                  <dd>{resultado?.omega_efectivo?.toFixed(4) ?? '—'}</dd>
                  <dt>Estrategia de ω</dt>
                  <dd>{textoEstrategia(resultado?.estrategia_omega ?? null)}</dd>
                </>
              )}
              <dt>Tolerancia</dt>
              <dd>{Number(parametros.tolerancia).toExponential(0)}</dd>
              <dt>Máx. iteraciones</dt>
              <dd>{parametros.max_iteraciones}</dd>
              <dt>Límite</dt>
              <dd>{formatoV(limite)}</dd>
              <dt>Nodos</dt>
              <dd>
                {estructura.n}
                {estructura.filas && ` (${estructura.filas}×${estructura.columnas})`}
              </dd>
            </dl>
          </div>
          <div className="configuracion__acciones">
            <button className="boton boton--oscuro" onClick={onNueva}>
              <IconoReiniciar /> Nueva Simulación
            </button>
            <button className="boton" onClick={exportar} disabled={!resultado || exportando}>
              {exportando ? <Spinner /> : <IconoDescarga />} Descargar CSV
            </button>
          </div>
        </div>
      </Tarjeta>

      <Tarjeta
        titulo="Mapa de Riesgo de la Malla"
        icono={<IconoBarras />}
        acciones={
          resultado && (
            <span className="etiqueta-iteracion">
              {NOMBRE_METODO[resultado.metodo]} · iteración {iteracionMostrada} de {resultado.iteraciones}
              {resultado.modo_demo && ' · Modo Demo'}
            </span>
          )
        }
      >
        {cargando && (
          <div className="cargando">
            <Spinner texto="Resolviendo G·V = I…" />
          </div>
        )}
        {error && <p className="aviso aviso--error">{error}</p>}
        {resultado && potencialesMostrados && (
          <div className="riesgo">
            <div className="riesgo__mapa">
              <MapaCalor
                estructura={estructura}
                potenciales={potencialesMostrados}
                limite={limite}
                nodoHover={nodoHover}
                onHover={setNodoHover}
                etiqueta="Mapa de riesgo: color de cada zona según el semáforo"
              />
            </div>
            <aside className="riesgo__lateral">
              <div className="leyenda">
                <div className="leyenda__titulo">Leyenda</div>
                {(['seguro', 'alerta', 'peligro'] as EstadoSemaforo[]).map((estado) => (
                  <div key={estado} className="leyenda__fila">
                    <span className="leyenda__color" style={{ background: COLORES[estado] }} />
                    <span>
                      {ETIQUETAS[estado]}
                      <small>
                        {estado === 'seguro' && `< 80 % (V < ${formatoV(0.8 * limite)})`}
                        {estado === 'alerta' && `80–100 % (${formatoV(0.8 * limite)} – ${formatoV(limite)})`}
                        {estado === 'peligro' && `> 100 % (V > ${formatoV(limite)})`}
                      </small>
                    </span>
                  </div>
                ))}
              </div>
              <div className="veredicto" style={{ borderColor: resultado.veredicto.color }}>
                <strong style={{ color: resultado.veredicto.color }}>{resultado.veredicto.etiqueta}</strong>
                <span>{resultado.veredicto.mensaje}</span>
              </div>
              <InfoNodo
                solicitud={solicitud}
                nodo={nodoHover}
                potenciales={potencialesMostrados}
                limite={limite}
              />
            </aside>
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Solución propuesta" icono={<IconoCheck />}>
        <Solucion key={solicitud.id} solicitud={solicitud} resultado={resultado} />
      </Tarjeta>

      <Tarjeta titulo="Circuito virtual · potenciales por nodo">
        <details onToggle={(evento) => setCircuitoAbierto(evento.currentTarget.open)}>
          <summary>Ver circuito</summary>
          {circuitoAbierto && <CircuitoVirtual estructura={estructura} potenciales={potencialesMostrados} />}
        </details>
      </Tarjeta>

      <Tarjeta titulo="Análisis del Método Iterativo" icono={<IconoCalculadora />}>
        <Comparacion solicitud={solicitud} />
        {resultado && (
          <>
            {trayectoria ? (
              <PasoAPaso trayectoria={trayectoria} indice={paso} onCambiar={setPaso} limite={limite} />
            ) : (
              <p className="aviso aviso--info">
                El paso a paso por iteración está disponible para mallas de hasta 100 nodos (10×10).
              </p>
            )}
            <EcuacionNodo
              estructura={estructura}
              metodo={resultado.metodo}
              omega={resultado.omega}
              potenciales={potencialesMostrados}
              iteracion={trayectoria ? trayectoria[paso].iteracion : null}
              hayTrayectoria={trayectoria !== null}
            />
            <SistemaEcuaciones
              estructura={estructura}
              potenciales={potencialesMostrados}
              iteracion={trayectoria ? trayectoria[paso].iteracion : null}
            />
          </>
        )}
      </Tarjeta>
    </main>
  )
}

function InfoNodo({
  solicitud,
  nodo,
  potenciales,
  limite,
}: {
  solicitud: Solicitud
  nodo: number | null
  potenciales: number[]
  limite: number
}) {
  if (nodo === null) {
    return <p className="info-nodo info-nodo--vacio">Pase el cursor sobre un nodo para ver su ecuación nodal.</p>
  }
  const v = potenciales[nodo]
  const porcentaje = porcentajeLimite(v, limite)
  const estado = estadoSemaforo(porcentaje)
  const derivacion = derivarEcuacion(solicitud.estructura, nodo)
  return (
    <div className="info-nodo">
      <div className="info-nodo__titulo">
        Nodo {nodo}
        {nodo === solicitud.estructura.nodo_falla && <span className="insignia">falla</span>}
      </div>
      <div>
        V = <strong>{formatoV(v)}</strong> · {porcentaje.toFixed(1)} % del límite ·{' '}
        <span style={{ color: COLORES[estado], fontWeight: 700 }}>{ETIQUETAS[estado]}</span>
      </div>
      <div className="info-nodo__ecuacion">
        <span>Ecuación nodal (G en mS, I en mA):</span>
        <code>{formulaNodal(derivacion)}</code>
      </div>
    </div>
  )
}

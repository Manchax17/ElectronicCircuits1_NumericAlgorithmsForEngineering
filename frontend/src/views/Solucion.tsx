import { useState } from 'react'
import CircuitoVirtual from '../components/CircuitoVirtual'
import { IconoDescarga } from '../components/Iconos'
import MapaCalor from '../components/MapaCalor'
import Spinner from '../components/Spinner'
import { formatoOhm } from '../components/VisorNetlist'
import { COLORES, ETIQUETAS, USA_OMEGA, formatoV } from '../semaforo'
import { api, descargarTexto, ErrorApi } from '../services/api'
import type { Solicitud } from '../solicitud'
import type {
  CambioNetlist,
  CandidataEvaluada,
  EstadoSemaforo,
  Estructura,
  RespuestaSolucion,
  ResultadoSimulacion,
  SimulacionSolucion,
} from '../tipos'

interface Props {
  solicitud: Solicitud
  resultado: ResultadoSimulacion | null
}

type Origen = 'api' | 'ejemplo'

const ESTADOS: EstadoSemaforo[] = ['seguro', 'alerta', 'peligro']

const NOMBRE_CRITERIO: Record<string, string> = {
  convergencia: 'Convergencia',
  residual: 'Residual ‖b − G·V‖∞',
  sin_alerta_ni_peligro: 'Nodos en alerta o peligro',
  corriente_rama: 'Corriente de la rama nueva',
  potencia_rama: 'Potencia de la rama nueva',
  delta_v_vecinos: 'ΔV máximo entre vecinos',
}

const mA = (a: number | null | undefined) => (a == null ? '—' : `${(a * 1000).toFixed(2)} mA`)
const mW = (w: number | null | undefined) => (w == null ? '—' : `${(w * 1000).toFixed(2)} mW`)
const pct = (p: number | null | undefined) => (p == null ? '—' : `${p.toFixed(1)} %`)
const conteo = (s: SimulacionSolucion) => ESTADOS.map((e) => s.veredicto.conteo[e]).join(' / ')

/**
 * Estructura de la candidata para dibujarla: la original más las ramas de `cambios`
 * (a GND → fuga, entre nodos → enlace). Solo reorganiza datos de la API; no calcula nada.
 */
function estructuraConCambios(original: Estructura, cambios: CambioNetlist[]): Estructura {
  const agregados = cambios.filter((c) => c.accion === 'agregar')
  return {
    ...original,
    enlaces: [
      ...original.enlaces,
      ...agregados
        .filter((c) => c.b !== null)
        .map((c) => ({ nombre: c.elemento, a: c.a, b: c.b as number, ohmios: c.ohmios_nominal, linea: 0 })),
    ],
    fugas: [
      ...original.fugas,
      ...agregados
        .filter((c) => c.b === null)
        .map((c) => ({ nombre: c.elemento, nodo: c.a, ohmios: c.ohmios_nominal, linea: 0 })),
    ],
  }
}

/**
 * Vista Solución (guía Sprint 3, 3.2): pide alternativas a POST /solucion y muestra
 * equivalentes, candidatas, la recomendación y la comparación de mapas. No calcula
 * equivalentes, omega ni veredictos: todo viene de la API.
 */
export default function Solucion({ solicitud, resultado }: Props) {
  const [respuesta, setRespuesta] = useState<RespuestaSolucion | null>(null)
  const [origen, setOrigen] = useState<Origen>('api')
  const [seleccion, setSeleccion] = useState<string | null>(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<{ mensaje: string; sinEndpoint: boolean } | null>(null)
  const { parametros } = solicitud

  const mostrar = (r: RespuestaSolucion, o: Origen) => {
    setRespuesta(r)
    setOrigen(o)
    setSeleccion(r.recomendada ?? r.candidatas[0]?.id ?? null)
  }

  const solicitar = async () => {
    setCargando(true)
    setError(null)
    try {
      const r = await api.solucion({
        netlist: solicitud.netlist,
        metodo: parametros.metodo,
        omega: USA_OMEGA[parametros.metodo] ? parametros.omega : null,
        tolerancia: Number(parametros.tolerancia),
        max_iteraciones: Number(parametros.max_iteraciones),
        limite_v: Number(parametros.limite_v),
      })
      mostrar(r, 'api')
    } catch (e) {
      const sinEndpoint = e instanceof ErrorApi && (e.estado === 404 || e.estado === 405)
      setError({
        mensaje: sinEndpoint
          ? 'El backend todavía no expone POST /solucion (pendiente de la Capa 2).'
          : e instanceof ErrorApi
            ? e.message
            : String(e),
        sinEndpoint,
      })
    } finally {
      setCargando(false)
    }
  }

  const cargarEjemplo = async () => {
    if (!import.meta.env.DEV) return // el ejemplo nunca se incluye en el build de producción
    const ejemplo = (await import('../datos/solucion_ejemplo.json')).default as unknown as RespuestaSolucion
    setError(null)
    mostrar(ejemplo, 'ejemplo')
  }

  const puedeSolicitar = !!resultado && resultado.convergio && !cargando
  const candidata = respuesta?.candidatas.find((c) => c.id === seleccion) ?? null

  return (
    <div className="solucion">
      <div className="solucion__accion">
        <button className="boton boton--oscuro" onClick={solicitar} disabled={!puedeSolicitar}>
          {cargando && <Spinner />} Proponer solución
        </button>
        <span className="ayuda">
          {!resultado
            ? 'Espere a que termine la simulación.'
            : !resultado.convergio
              ? 'La simulación no convergió: no se pueden proponer modificaciones sobre un resultado no válido.'
              : resultado.veredicto.estado === 'seguro'
                ? 'La malla ya está por debajo del 80 % del límite; aun así puede pedir el análisis.'
                : 'Genera alternativas resistivas, las simula completas y recomienda la más sencilla que cumpla.'}
        </span>
      </div>

      {error && (
        <div className="aviso aviso--error">
          {error.mensaje}
          {error.sinEndpoint && import.meta.env.DEV && (
            <>
              {' '}
              <button className="boton boton--contorno boton--pequeno" onClick={cargarEjemplo}>
                Ver ejemplo 3×3 (solo desarrollo)
              </button>
            </>
          )}
        </div>
      )}

      {respuesta && (
        <>
          {origen === 'ejemplo' && (
            <p className="aviso aviso--ejemplo">
              <strong>Ejemplo de desarrollo.</strong> Respuesta calculada con el código de las capas 3, 4 y 5 sobre la
              malla 3×3 de referencia (5 V + 220 Ω en el nodo 4, SOR ω = 1,6, tolerancia 1e-8, límite 4 V). No
              corresponde a la netlist cargada ni es una respuesta del endpoint.
            </p>
          )}

          <Resultado respuesta={respuesta} />
          <Diagnostico respuesta={respuesta} />
          <Equivalentes respuesta={respuesta} />
          <Mapas solicitud={solicitud} respuesta={respuesta} candidata={candidata} />
          {candidata && <BancoCandidata solicitud={solicitud} candidata={candidata} />}
          {candidata && <TablaComparacion respuesta={respuesta} candidata={candidata} />}
          <Candidatas respuesta={respuesta} seleccion={seleccion} onSeleccionar={setSeleccion} />
          {candidata && <Criterios candidata={candidata} />}

          <ul className="solucion__advertencias">
            {respuesta.advertencias.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

function Resultado({ respuesta }: { respuesta: RespuestaSolucion }) {
  const encontrada = respuesta.resultado === 'solucion_encontrada'
  return (
    <div className={`aviso ${encontrada ? 'aviso--exito' : 'aviso--error'}`}>
      <strong>{encontrada ? `Recomendada: ${respuesta.recomendada}` : 'Ninguna alternativa cumple los criterios'}</strong>
      <p>{respuesta.razon_seleccion}</p>
    </div>
  )
}

function Diagnostico({ respuesta }: { respuesta: RespuestaSolucion }) {
  const { nodos_criticos: criticos, terminales } = respuesta
  const peor = criticos[0]
  return (
    <section>
      <h3 className="subtitulo">Problema detectado</h3>
      {peor ? (
        <p>
          {criticos.length} nodo(s) en alerta o peligro. El más alto es el <strong>nodo {peor.nodo}</strong>
          {peor.fila !== null && ` (fila ${peor.fila}, columna ${peor.columna})`}:{' '}
          <strong>{formatoV(peor.potencial_V)}</strong>, {peor.porcentaje_limite.toFixed(1)} % del límite,{' '}
          <span style={{ color: COLORES[peor.estado], fontWeight: 700 }}>{ETIQUETAS[peor.estado]}</span>. Mayor ΔV con un
          vecino: {formatoV(Math.max(...peor.vecinos.map((v) => Math.abs(v.delta_V)), 0))}.
        </p>
      ) : (
        <p>Ningún nodo está en alerta o peligro.</p>
      )}
      <p className="ayuda">
        Terminales analizados: a = nodo {terminales.a}, b = {terminales.b === null ? 'GND' : `nodo ${terminales.b}`} (
        {terminales.orientacion}).
      </p>
    </section>
  )
}

function Equivalentes({ respuesta }: { respuesta: RespuestaSolucion }) {
  const eq = respuesta.equivalente
  return (
    <section>
      <h3 className="subtitulo">Equivalentes de la red vista desde los terminales</h3>
      {eq.valido ? (
        <div className="equivalentes">
          <dl className="equivalentes__caja">
            <dt>Thévenin</dt>
            <dd>
              V<sub>th</sub> = {formatoV(eq.vth_V!)}
            </dd>
            <dd>
              R<sub>th</sub> = {formatoOhm(eq.rth_ohm!)}
            </dd>
          </dl>
          <dl className="equivalentes__caja">
            <dt>Norton</dt>
            <dd>
              I<sub>N</sub> = {mA(eq.i_norton_A)}
            </dd>
            <dd>
              R<sub>N</sub> = {formatoOhm(eq.r_norton_ohm!)}
            </dd>
          </dl>
          <p className="ayuda">
            Son herramientas de análisis para estimar el efecto de una rama nueva; no son una modificación física de la
            malla. Residual del cálculo: {eq.residual_max?.toExponential(1) ?? '—'}.
          </p>
        </div>
      ) : (
        <p className="aviso aviso--info">No se pudo obtener un equivalente válido: {eq.motivo}</p>
      )}
    </section>
  )
}

function Leyenda({ limite }: { limite: number }) {
  return (
    <div className="solucion__leyenda">
      {ESTADOS.map((e) => (
        <span key={e}>
          <span className="leyenda__color" style={{ background: COLORES[e] }} /> {ETIQUETAS[e]}{' '}
          <small>
            {e === 'seguro' && `< ${formatoV(0.8 * limite)}`}
            {e === 'alerta' && `${formatoV(0.8 * limite)} – ${formatoV(limite)}`}
            {e === 'peligro' && `> ${formatoV(limite)}`}
          </small>
        </span>
      ))}
      <span>
        <span className="leyenda__rama" /> Rama nueva
      </span>
    </div>
  )
}

function Mapas({
  solicitud,
  respuesta,
  candidata,
}: {
  solicitud: Solicitud
  respuesta: RespuestaSolucion
  candidata: CandidataEvaluada | null
}) {
  const limite = respuesta.parametros.limite_v
  const original = respuesta.original.simulacion
  // Las candidatas comparten nodos con la original; solo se dibujan si la estructura cargada coincide.
  const estructura = solicitud.estructura.n === original.potenciales.length ? solicitud.estructura : null
  if (!estructura) {
    return <p className="aviso aviso--info">La netlist cargada no coincide con la respuesta; no se dibujan los mapas.</p>
  }
  return (
    <section>
      <h3 className="subtitulo">Malla original y modificada (misma escala: límite {formatoV(limite)})</h3>
      <Leyenda limite={limite} />
      <div className="solucion__mapas">
        <figure>
          <figcaption>
            <strong>Original</strong> · máximo {formatoV(original.max_potencial_V)} · {conteo(original)}
          </figcaption>
          <MapaCalor estructura={estructura} potenciales={original.potenciales} limite={limite} etiqueta="Malla original" />
        </figure>
        <figure>
          {candidata ? (
            <>
              <figcaption>
                <strong>{candidata.id}</strong>
                {candidata.id === respuesta.recomendada && <span className="insignia">recomendada</span>} · máximo{' '}
                {formatoV(candidata.simulacion.max_potencial_V)} · {conteo(candidata.simulacion)}
              </figcaption>
              {candidata.simulacion.convergio ? (
                <MapaCalor
                  estructura={estructura}
                  potenciales={candidata.simulacion.potenciales}
                  limite={limite}
                  etiqueta={`Malla modificada ${candidata.id}`}
                  ramasNuevas={candidata.cambios.map((c) => ({ elemento: c.elemento, a: c.a, b: c.b }))}
                />
              ) : (
                <p className="aviso aviso--error">Esta candidata no convergió: su mapa no es válido y no se muestra.</p>
              )}
            </>
          ) : (
            <figcaption>No hay candidatas evaluadas.</figcaption>
          )}
        </figure>
      </div>
    </section>
  )
}

function BancoCandidata({ solicitud, candidata }: { solicitud: Solicitud; candidata: CandidataEvaluada }) {
  const [abierto, setAbierto] = useState(false)
  const n = candidata.simulacion.potenciales.length
  if (solicitud.estructura.n !== n) return null
  const estructura = estructuraConCambios(solicitud.estructura, candidata.cambios)
  return (
    <section>
      <h3 className="subtitulo">Banco virtual · {candidata.id}</h3>
      <details onToggle={(e) => setAbierto(e.currentTarget.open)}>
        <summary>Ver el circuito modificado ({candidata.cambios.map((c) => c.linea).join(', ')})</summary>
        {abierto && (
          <CircuitoVirtual
            estructura={estructura}
            potenciales={candidata.simulacion.convergio ? candidata.simulacion.potenciales : null}
            resaltados={candidata.cambios.map((c) => c.elemento)}
          />
        )}
      </details>
    </section>
  )
}

function TablaComparacion({ respuesta, candidata }: { respuesta: RespuestaSolucion; candidata: CandidataEvaluada }) {
  const o = respuesta.original.simulacion
  const c = candidata.simulacion
  const filas: [string, string, string][] = [
    ['Potencial máximo', formatoV(o.max_potencial_V), formatoV(c.max_potencial_V)],
    ['Seguro / alerta / peligro', conteo(o), conteo(c)],
    ['Reducción del máximo', '—', pct(candidata.comparacion.reduccion_max_porcentual)],
    ['Corriente de la fuente', mA(o.corriente_fuente_A), mA(c.corriente_fuente_A)],
    ['Corriente en la rama nueva', '—', mA(candidata.rama.corriente_A)],
    ['Potencia en la rama nueva', '—', mW(candidata.rama.potencia_W)],
    ['ΔV máximo entre vecinos', formatoV(o.max_diferencia_vecinos_V), formatoV(c.max_diferencia_vecinos_V)],
    ['ω efectivo', o.omega_efectivo?.toFixed(3) ?? '—', c.omega_efectivo?.toFixed(3) ?? '—'],
    ['Iteraciones', String(o.iteraciones), String(c.iteraciones)],
    ['Residual ‖b − G·V‖∞', o.residual_max.toExponential(1), c.residual_max.toExponential(1)],
    ['Convergió', o.convergio ? 'Sí' : 'No', c.convergio ? 'Sí' : 'No'],
  ]
  return (
    <section>
      <h3 className="subtitulo">Comparación (valores calculados)</h3>
      <table className="tabla">
        <thead>
          <tr>
            <th>Indicador</th>
            <th>Original</th>
            <th>{candidata.id}</th>
          </tr>
        </thead>
        <tbody>
          {filas.map(([nombre, a, b]) => (
            <tr key={nombre}>
              <td>{nombre}</td>
              <td>{a}</td>
              <td>{b}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

function Candidatas({
  respuesta,
  seleccion,
  onSeleccionar,
}: {
  respuesta: RespuestaSolucion
  seleccion: string | null
  onSeleccionar: (id: string) => void
}) {
  return (
    <section>
      <h3 className="subtitulo">Alternativas evaluadas</h3>
      <table className="tabla">
        <thead>
          <tr>
            <th>Candidata</th>
            <th>Cambio (nominal)</th>
            <th>
              V terminal estimado <small>(Thévenin)</small>
            </th>
            <th>
              Máximo calculado <small>(malla completa)</small>
            </th>
            <th className="solucion__nowrap">S / A / P</th>
            <th>Resultado</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {respuesta.candidatas.map((c) => (
            <tr key={c.id} className={c.id === seleccion ? 'es-seleccionado' : ''}>
              <td>
                {c.id}
                {c.id === respuesta.recomendada && <span className="insignia">recomendada</span>}
              </td>
              <td>
                {c.cambios.map((k) => (
                  <code key={k.elemento}>{k.linea}</code>
                ))}
              </td>
              <td>{c.estimacion ? formatoV(c.estimacion.vnuevo) : '—'}</td>
              <td>{formatoV(c.simulacion.max_potencial_V)}</td>
              <td className="solucion__nowrap">{conteo(c.simulacion)}</td>
              <td>{c.aceptada ? 'Cumple' : <span className="solucion__rechazo">No cumple: {c.motivo_rechazo}</span>}</td>
              <td>
                <div className="solucion__botones">
                <button className="boton boton--contorno boton--pequeno" onClick={() => onSeleccionar(c.id)}>
                  Ver
                </button>
                <button
                  className="boton boton--contorno boton--pequeno"
                  onClick={() => descargarTexto(c.netlist, `netlist_${c.id}.net`, 'text/plain;charset=utf-8')}
                  title="Descargar la netlist modificada (.net)"
                >
                  <IconoDescarga /> .net
                </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="ayuda">
        El voltaje estimado con Thévenin es local y no decide la aceptación: cada candidata se acepta o rechaza con la
        simulación de la malla completa.
      </p>
    </section>
  )
}

/** Formato con unidades por criterio; los valores llegan en SI desde la API. */
function formatoCriterio(criterio: string, v: number | boolean | null): string {
  if (v === null) return 'no definido'
  if (typeof v === 'boolean') return v ? 'Sí' : 'No'
  switch (criterio) {
    case 'residual':
      return v.toExponential(1)
    case 'corriente_rama':
      return mA(v)
    case 'potencia_rama':
      return mW(v)
    case 'delta_v_vecinos':
      return formatoV(v)
    case 'sin_alerta_ni_peligro':
      return `${v} nodo(s)`
    default:
      return String(+v.toPrecision(4))
  }
}

function Criterios({ candidata }: { candidata: CandidataEvaluada }) {
  return (
    <section>
      <h3 className="subtitulo">Criterios de aceptación · {candidata.id}</h3>
      <table className="tabla">
        <thead>
          <tr>
            <th>Criterio</th>
            <th>Valor</th>
            <th>Límite</th>
            <th>Cumple</th>
          </tr>
        </thead>
        <tbody>
          {candidata.criterios.map((c) => (
            <tr key={c.criterio}>
              <td>{NOMBRE_CRITERIO[c.criterio] ?? c.criterio}</td>
              <td>{formatoCriterio(c.criterio, c.valor)}</td>
              <td>{c.criterio === 'convergencia' ? '—' : formatoCriterio(c.criterio, c.limite)}</td>
              <td>{c.cumple === null ? 'no evaluado' : c.cumple ? 'Sí' : 'No'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

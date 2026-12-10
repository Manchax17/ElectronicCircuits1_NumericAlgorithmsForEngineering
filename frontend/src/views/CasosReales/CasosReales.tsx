import { useEffect, useState } from 'react'
import { IconoDescarga } from '../../components/Iconos'
import MapaCalor from '../../components/MapaCalor'
import Spinner from '../../components/Spinner'
import Tarjeta from '../../components/Tarjeta'
import datosCasos from '../../datos/casos_estudio.json'
import { COLORES, ETIQUETAS, NOMBRE_METODO, formatoV } from '../../semaforo'
import { api, descargarTexto, ErrorApi } from '../../services/api'
import type { EstadoSemaforo, Estructura, ParametrosServidor, ResultadoSimulacion } from '../../tipos'

/** Un escenario de `src/datos/casos_estudio.json` (los define L). */
export interface CasoEstudio {
  id: string
  titulo: string
  descripcion: string
  filas: number | null
  columnas: number | null
  nodo_falla: number | null
  densidad: string
  netlist: string | null
}

interface ArchivoCasos {
  justificacion_limite: string
  casos: CasoEstudio[]
}

type EstadoCaso =
  | { tipo: 'pendiente' }
  | { tipo: 'cargando' }
  | { tipo: 'error'; mensaje: string }
  | { tipo: 'listo'; netlist: string; estructura: Estructura; resultado: ResultadoSimulacion }

const ARCHIVO = datosCasos as ArchivoCasos
const ESTADOS: EstadoSemaforo[] = ['seguro', 'alerta', 'peligro']

interface Props {
  servidor: ParametrosServidor | null
  errorConexion: string | null
  onSimular: (netlist: string, estructura: Estructura) => void
}

/**
 * Vista Casos de estudio (Sprint 3, guía 3.6): los escenarios de L con el mapa de calor y el veredicto de la API.
 * Un escenario sin definir se muestra como "pendiente"; el navegador no inventa escenarios ni calcula veredictos.
 */
export default function CasosReales({ servidor, errorConexion, onSimular }: Props) {
  const casos = ARCHIVO.casos
  const [estados, setEstados] = useState<Record<string, EstadoCaso>>({})

  useEffect(() => {
    if (!servidor) return
    let vigente = true
    for (const caso of casos) {
      if (!definido(caso)) {
        setEstados((e) => ({ ...e, [caso.id]: { tipo: 'pendiente' } }))
        continue
      }
      setEstados((e) => ({ ...e, [caso.id]: { tipo: 'cargando' } }))
      resolverCaso(caso, servidor)
        .then((listo) => vigente && setEstados((e) => ({ ...e, [caso.id]: listo })))
        .catch(
          (err: unknown) =>
            vigente && setEstados((e) => ({ ...e, [caso.id]: { tipo: 'error', mensaje: mensajeError(err) } })),
        )
    }
    return () => {
      vigente = false
    }
  }, [servidor, casos])

  if (!servidor) {
    return (
      <main className="pagina">
        <h1 className="titulo-principal">Casos de estudio</h1>
        {errorConexion ? (
          <p className="aviso aviso--error">{errorConexion}</p>
        ) : (
          <Spinner texto="Conectando con el servidor…" />
        )}
      </main>
    )
  }

  const nDefinidos = casos.filter(definido).length
  const limite = servidor.limite_v

  return (
    <main className="pagina casos">
      <header className="casos__titulo">
        <h1 className="titulo-principal">Casos de estudio</h1>
        <span className={`casos__estado ${nDefinidos === casos.length ? 'casos__estado--listo' : ''}`}>
          {nDefinidos} de {casos.length} escenarios definidos
        </span>
      </header>

      <Tarjeta titulo="Criterio y parámetros">
        <div className="casos__criterio">
          <dl className="resumen">
            <dt>Límite</dt>
            <dd>{formatoV(limite)}</dd>
            <dt>Método</dt>
            <dd>
              {NOMBRE_METODO[servidor.metodo]}
              {servidor.metodo === 'sor' || servidor.metodo === 'ssor' ? ' (ω automático por matriz)' : ''}
            </dd>
            <dt>Selección de ω</dt>
            <dd>
              {servidor.metodo === 'sor' || servidor.metodo === 'ssor'
                ? 'Automática (heurística de la Capa 4) sobre la matriz de cada caso'
                : 'No aplica: el método no usa relajación'}
            </dd>
            <dt>Tolerancia</dt>
            <dd>{servidor.tolerancia.toExponential(0)}</dd>
            <dt>Máx. iteraciones</dt>
            <dd>{servidor.max_iteraciones}</dd>
          </dl>
          <div>
            <div className="leyenda casos__leyenda">
              {ESTADOS.map((estado) => (
                <div key={estado} className="leyenda__fila">
                  <span className="leyenda__color" style={{ background: COLORES[estado] }} />
                  <span>
                    {ETIQUETAS[estado]}
                    <small>
                      {estado === 'seguro' && `< 80 % del límite (V < ${formatoV(0.8 * limite)})`}
                      {estado === 'alerta' && `80–100 % (${formatoV(0.8 * limite)} – ${formatoV(limite)})`}
                      {estado === 'peligro' && `> 100 % (V > ${formatoV(limite)})`}
                    </small>
                  </span>
                </div>
              ))}
            </div>
            <p className="casos__justificacion">
              <strong>Por qué este límite: </strong>
              {ARCHIVO.justificacion_limite || <Pendiente />}
            </p>
          </div>
        </div>
        <p className="casos__nota">
          Todos los casos comparten método, estrategia de selección de ω, tolerancia y criterios, así que son reproducibles
          y comparables; aun así, cada caso calcula su ω sobre su propia matriz y los factores de relajación pueden
          diferir. Es un modelo resistivo a escala de laboratorio, no certifica IEEE Std 80.
        </p>
      </Tarjeta>

      {nDefinidos > 0 && <TablaCasos casos={casos} estados={estados} />}

      {casos.map((caso, i) => (
        <TarjetaCaso
          key={caso.id}
          numero={i + 1}
          caso={caso}
          estado={estados[caso.id] ?? { tipo: definido(caso) ? 'cargando' : 'pendiente' }}
          limite={limite}
          onSimular={onSimular}
        />
      ))}
    </main>
  )
}

function TarjetaCaso({
  numero,
  caso,
  estado,
  limite,
  onSimular,
}: {
  numero: number
  caso: CasoEstudio
  estado: EstadoCaso
  limite: number
  onSimular: Props['onSimular']
}) {
  const [nodoHover, setNodoHover] = useState<number | null>(null)
  const listo = estado.tipo === 'listo' ? estado : null
  return (
    <Tarjeta
      titulo={`Caso ${numero}${caso.titulo ? ` · ${caso.titulo}` : ''}`}
      acciones={
        listo && (
          <div className="casos__acciones">
            <button
              className="boton boton--contorno"
              onClick={() => descargarTexto(listo.netlist, `${caso.id}.net`, 'text/plain;charset=utf-8')}
            >
              <IconoDescarga /> .net
            </button>
            <button className="boton" onClick={() => onSimular(listo.netlist, listo.estructura)}>
              Abrir en Simulación
            </button>
          </div>
        )
      }
    >
      <div className="casos__caso">
        <dl className="resumen casos__ficha">
          <dt>Tamaño</dt>
          <dd>{tamano(caso, listo?.estructura) ?? <Pendiente />}</dd>
          <dt>Ubicación de la falla</dt>
          <dd>{falla(caso, listo?.estructura) ?? <Pendiente />}</dd>
          <dt>Densidad</dt>
          <dd>{caso.densidad || <Pendiente />}</dd>
          <dt>Descripción</dt>
          <dd>{caso.descripcion || <Pendiente />}</dd>
        </dl>

        <div className="casos__resultado">
          {estado.tipo === 'pendiente' && (
            <div className="casos__vacio">
              <Pendiente />
              <span>
                L define este escenario en <code>frontend/src/datos/casos_estudio.json</code>
              </span>
            </div>
          )}
          {estado.tipo === 'cargando' && (
            <div className="cargando">
              <Spinner texto="Resolviendo G·V = I…" />
            </div>
          )}
          {estado.tipo === 'error' && <p className="aviso aviso--error">{estado.mensaje}</p>}
          {listo && (
            <>
              <div className="casos__mapa">
                <MapaCalor
                  estructura={listo.estructura}
                  potenciales={listo.resultado.potenciales}
                  limite={limite}
                  nodoHover={nodoHover}
                  onHover={setNodoHover}
                  etiqueta={`Mapa de riesgo del caso ${numero}`}
                />
              </div>
              <div className="veredicto" style={{ borderColor: listo.resultado.veredicto.color }}>
                <strong style={{ color: listo.resultado.veredicto.color }}>{listo.resultado.veredicto.etiqueta}</strong>
                <span>{listo.resultado.veredicto.mensaje}</span>
              </div>
              <p className="casos__hover">
                {nodoHover !== null
                  ? `Nodo ${nodoHover}: ${formatoV(listo.resultado.potenciales[nodoHover])} · ${listo.resultado.nodos[nodoHover].porcentaje_limite.toFixed(1)} % del límite`
                  : 'Pase el cursor sobre un nodo para ver su potencial.'}
              </p>
            </>
          )}
        </div>
      </div>
    </Tarjeta>
  )
}

function TablaCasos({ casos, estados }: { casos: CasoEstudio[]; estados: Record<string, EstadoCaso> }) {
  return (
    <Tarjeta titulo="Comparación de escenarios">
      <div className="casos__tabla-contenedor">
        <table className="tabla casos__tabla">
          <thead>
            <tr>
              <th>Caso</th>
              <th>Tamaño</th>
              <th>Falla</th>
              <th>V máximo</th>
              <th>% del límite</th>
              <th>Veredicto</th>
              <th title="Nodos seguros / en alerta / en peligro">S / A / P</th>
              <th>Iteraciones</th>
              <th>Residual</th>
              <th title="ω con el que se resolvió cada caso, elegido sobre su propia matriz">ω efectivo</th>
            </tr>
          </thead>
          <tbody>
            {casos.map((caso, i) => {
              const estado = estados[caso.id]
              const r = estado?.tipo === 'listo' ? estado.resultado : null
              const critico = r ? r.nodos.reduce((a, b) => (b.potencial_V > a.potencial_V ? b : a)) : null
              const vacio = estado?.tipo === 'error' ? 'error' : estado?.tipo === 'cargando' ? '…' : null
              return (
                <tr key={caso.id}>
                  <td>
                    {i + 1}
                    {caso.titulo && <small> · {caso.titulo}</small>}
                  </td>
                  <td>{tamano(caso, estado?.tipo === 'listo' ? estado.estructura : undefined) ?? <Pendiente />}</td>
                  <td>{falla(caso, estado?.tipo === 'listo' ? estado.estructura : undefined) ?? <Pendiente />}</td>
                  {r && critico ? (
                    <>
                      <td>
                        {formatoV(critico.potencial_V)} <small>nodo {critico.nodo}</small>
                      </td>
                      <td>{critico.porcentaje_limite.toFixed(1)} %</td>
                      <td style={{ color: r.veredicto.color, fontWeight: 700 }}>{r.veredicto.etiqueta}</td>
                      <td>
                        {r.veredicto.conteo.seguro} / {r.veredicto.conteo.alerta} / {r.veredicto.conteo.peligro}
                      </td>
                      <td>
                        {r.iteraciones}
                        {!r.convergio && <small> (no convergió)</small>}
                      </td>
                      <td>{r.residual_max.toExponential(1)}</td>
                      <td>{r.omega_efectivo === null ? '—' : r.omega_efectivo.toFixed(4)}</td>
                    </>
                  ) : (
                    <td colSpan={7}>{vacio ?? <Pendiente />}</td>
                  )}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Tarjeta>
  )
}

function Pendiente() {
  return <span className="casos__pendiente">pendiente</span>
}

export function definido(caso: CasoEstudio): boolean {
  return Boolean(caso.netlist?.trim()) || (Boolean(caso.filas) && Boolean(caso.columnas))
}

async function resolverCaso(caso: CasoEstudio, s: ParametrosServidor): Promise<EstadoCaso> {
  let netlist: string
  let estructura: Estructura
  if (caso.netlist?.trim()) {
    netlist = caso.netlist
    estructura = await api.netlist(netlist)
  } else {
    const malla = await api.malla(caso.filas!, caso.columnas!, caso.nodo_falla)
    netlist = malla.netlist
    estructura = malla.estructura
  }
  const resultado = await api.simular({
    netlist,
    metodo: s.metodo,
    // ω automático: cada caso lo calcula la heurística sobre su propia matriz.
    omega: null,
    tolerancia: s.tolerancia,
    max_iteraciones: s.max_iteraciones,
    limite_v: s.limite_v,
  })
  return { tipo: 'listo', netlist, estructura, resultado }
}

function tamano(caso: CasoEstudio, estructura?: Estructura): string | null {
  const filas = estructura?.filas ?? caso.filas
  const columnas = estructura?.columnas ?? caso.columnas
  if (filas && columnas) return `${filas}×${columnas} (${filas * columnas} nodos)`
  return estructura ? `${estructura.n} nodos` : null
}

function falla(caso: CasoEstudio, estructura?: Estructura): string | null {
  const nodo = estructura?.nodo_falla ?? caso.nodo_falla
  if (nodo !== null && nodo !== undefined) return `nodo ${nodo}`
  if (definido(caso) && !caso.netlist) return 'nodo central'
  return null
}

function mensajeError(e: unknown): string {
  if (e instanceof ErrorApi) {
    const d = e.errores[0]
    return d ? (d.linea && !d.mensaje.startsWith('Línea') ? `Línea ${d.linea}: ${d.mensaje}` : d.mensaje) : e.message
  }
  return String(e)
}

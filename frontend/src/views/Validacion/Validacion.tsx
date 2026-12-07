import { useEffect, useRef, useState, type ReactNode } from 'react'
import CircuitoVirtual from '../../components/CircuitoVirtual'
import { IconoDescarga } from '../../components/Iconos'
import Spinner from '../../components/Spinner'
import Tarjeta from '../../components/Tarjeta'
import { NOMBRE_METODO, formatoV } from '../../semaforo'
import { api, descargarTexto, ErrorApi } from '../../services/api'
import type {
  EstadoValidacion,
  MallaGenerada,
  ParametrosServidor,
  RespuestaValidacion,
  ResultadoSimulacion,
} from '../../tipos'

/** Foto del montaje: se coloca en frontend/public/validacion/ y aparece sola. */
const RUTA_FOTO = `${import.meta.env.BASE_URL}validacion/montaje_3x3.jpg`
const MAX_BYTES = 1024 * 1024

const ESTADOS: Record<EstadoValidacion, { etiqueta: string; clase: string }> = {
  pendiente: { etiqueta: 'Pendiente', clase: 'validacion__estado--pendiente' },
  parcial: { etiqueta: 'Parcial', clase: 'validacion__estado--parcial' },
  completa: { etiqueta: 'Completa', clase: 'validacion__estado--completa' },
}

const FICHA: { clave: string; titulo: string }[] = [
  { clave: 'instrumento', titulo: 'Instrumento' },
  { clave: 'fecha', titulo: 'Fecha' },
  { clave: 'incertidumbre_V', titulo: 'Incertidumbre' },
  { clave: 'responsable', titulo: 'Responsable' },
  { clave: 'condiciones', titulo: 'Condiciones' },
]

interface Props {
  servidor: ParametrosServidor | null
  errorConexion: string | null
}

/**
 * Vista Validación (Sprint 3, guía 3.5): malla 3×3 del montaje frente a las mediciones físicas.
 * La simulación llega de POST /simular y la comparación de POST /validacion; el navegador no calcula
 * errores ni inventa lecturas: lo que falta se muestra como "pendiente".
 */
export default function Validacion({ servidor, errorConexion }: Props) {
  const [malla, setMalla] = useState<MallaGenerada | null>(null)
  const [simulacion, setSimulacion] = useState<ResultadoSimulacion | null>(null)
  const [errorCarga, setErrorCarga] = useState<string | null>(null)
  const [archivo, setArchivo] = useState<string | null>(null)
  const [respuesta, setRespuesta] = useState<RespuestaValidacion | null>(null)
  const [errorArchivo, setErrorArchivo] = useState<string | null>(null)
  const [sinEndpoint, setSinEndpoint] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const entrada = useRef<HTMLInputElement>(null)

  // Malla 3×3 del montaje (sin nodo de falla) y su simulación con los parámetros por defecto del servidor.
  useEffect(() => {
    if (!servidor) return
    let vigente = true
    api
      .malla(3, 3, null)
      .then(async (m) => {
        if (!vigente) return
        setMalla(m)
        const r = await api.simular({ ...cuerpoSolver(m, servidor), metodo: servidor.metodo, limite_v: servidor.limite_v })
        if (vigente) setSimulacion(r)
      })
      .catch((e: unknown) => vigente && setErrorCarga(mensaje(e)))
    return () => {
      vigente = false
    }
  }, [servidor])

  const importar = async (elegido: File) => {
    setErrorArchivo(null)
    setSinEndpoint(false)
    if (!/\.(csv|txt)$/i.test(elegido.name)) {
      setErrorArchivo('El archivo debe ser .csv o .txt.')
      return
    }
    if (elegido.size > MAX_BYTES) {
      setErrorArchivo('El archivo supera 1 MB.')
      return
    }
    if (!malla || !servidor) return
    setEnviando(true)
    try {
      const texto = (await elegido.text()).replace(/^﻿/, '')
      const r = await api.validacion({ ...cuerpoSolver(malla, servidor), metodo: servidor.metodo, mediciones_csv: texto })
      setArchivo(elegido.name)
      setRespuesta(r)
    } catch (e) {
      if (e instanceof ErrorApi && (e.estado === 404 || e.estado === 405)) {
        setArchivo(elegido.name)
        setRespuesta(null)
        setSinEndpoint(true)
      } else {
        setErrorArchivo(mensaje(e))
      }
    } finally {
      setEnviando(false)
    }
  }

  const descargarPlantilla = () => {
    if (malla) descargarTexto(plantillaCsv(malla.estructura.n), 'mediciones_3x3.csv')
  }

  if (!servidor || errorCarga) {
    const falla = errorCarga ?? errorConexion
    return (
      <main className="pagina">
        <h1 className="titulo-principal">Validación física de la malla 3×3</h1>
        {falla ? <p className="aviso aviso--error">{falla}</p> : <Spinner texto="Conectando con el servidor…" />}
      </main>
    )
  }

  const comparacion = respuesta?.comparacion ?? null
  const metadatos = respuesta?.metadatos ?? {}
  const estado: EstadoValidacion = comparacion?.estado ?? 'pendiente'
  const potenciales = comparacion ? comparacion.filas.map((f) => f.simulado_V) : simulacion?.potenciales ?? null

  return (
    <main className="pagina validacion">
      <header className="validacion__titulo">
        <h1 className="titulo-principal">Validación física de la malla 3×3</h1>
        <span className={`validacion__estado ${ESTADOS[estado].clase}`}>{ESTADOS[estado].etiqueta}</span>
      </header>

      <Tarjeta
        titulo="Mediciones del montaje"
        acciones={
          <div className="validacion__acciones">
            <button className="boton boton--contorno" onClick={descargarPlantilla} disabled={!malla}>
              <IconoDescarga /> Plantilla CSV
            </button>
            <button className="boton" onClick={() => entrada.current?.click()} disabled={!malla || enviando}>
              {enviando ? <Spinner /> : null} Cargar mediciones
            </button>
            <input
              ref={entrada}
              type="file"
              accept=".csv,.txt,text/csv"
              aria-label="Archivo de mediciones"
              hidden
              onChange={(evento) => {
                const elegido = evento.target.files?.[0]
                evento.target.value = ''
                if (elegido) void importar(elegido)
              }}
            />
          </div>
        }
      >
        {errorArchivo && <p className="aviso aviso--error">{errorArchivo}</p>}
        {sinEndpoint && (
          <p className="aviso aviso--info validacion__aviso">
            Se eligió <strong>{archivo}</strong>, pero el servidor aún no ofrece <code>POST /validacion</code>. Los errores
            los calcula el backend, así que siguen pendientes.
          </p>
        )}
        {respuesta && archivo && (
          <p className="validacion__archivo">
            Archivo: <strong>{archivo}</strong> · {comparacion?.resumen.n_medidos} de {comparacion?.resumen.n_nodos} nodos
            medidos
          </p>
        )}
        <div className="validacion__montaje">
          <FotoMontaje />
          <dl className="resumen validacion__ficha">
            {FICHA.map(({ clave, titulo }) => (
              <Dato key={clave} titulo={titulo}>
                {metadatos[clave] ? formatoMetadato(clave, metadatos[clave]) : <Pendiente />}
              </Dato>
            ))}
            <Dato titulo="Simulación">
              {simulacion ? (
                <>
                  {NOMBRE_METODO[simulacion.metodo]}
                  {simulacion.omega !== null && ` (ω = ${simulacion.omega})`} · tolerancia{' '}
                  {simulacion.tolerancia.toExponential(0)}
                </>
              ) : (
                <Spinner />
              )}
            </Dato>
          </dl>
        </div>
      </Tarjeta>

      <Tarjeta titulo="Circuito equivalente">
        {malla ? (
          <CircuitoVirtual estructura={malla.estructura} potenciales={potenciales} />
        ) : (
          <div className="cargando">
            <Spinner texto="Cargando la malla…" />
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Simulación frente a medición">
        {potenciales ? (
          <TablaNodos potenciales={potenciales} respuesta={respuesta} />
        ) : (
          <div className="cargando">
            <Spinner texto="Resolviendo G·V = I…" />
          </div>
        )}
        {comparacion && comparacion.resumen.n_medidos > 0 && <Resumen comparacion={comparacion} />}
      </Tarjeta>

      <Tarjeta titulo="Conclusión">
        {metadatos.conclusion ? (
          <div className="conclusion">
            <p>{metadatos.conclusion}</p>
          </div>
        ) : (
          <p className="validacion__pendiente-texto">
            <Pendiente /> El equipo la redacta tras medir y la escribe en el CSV como <code># conclusion: …</code>
          </p>
        )}
      </Tarjeta>
    </main>
  )
}

function TablaNodos({ potenciales, respuesta }: { potenciales: number[]; respuesta: RespuestaValidacion | null }) {
  const filas = respuesta?.comparacion.filas
  const umbral = respuesta?.comparacion.resumen.umbral_relativo_V
  return (
    <div className="validacion__tabla-contenedor">
      <table className="tabla validacion__tabla">
        <thead>
          <tr>
            <th>Nodo</th>
            <th>V simulado</th>
            <th>V medido</th>
            <th title="V simulado − V medido">Error</th>
            <th>|Error|</th>
            <th>Error relativo</th>
            <th>Observación</th>
          </tr>
        </thead>
        <tbody>
          {potenciales.map((v, nodo) => {
            const f = filas?.[nodo]
            const medido = f && f.medido_V !== null
            return (
              <tr key={nodo}>
                <td>{nodo}</td>
                <td>{formatoV(v)}</td>
                <td>{medido ? formatoV(f.medido_V!) : <Pendiente />}</td>
                <td>{medido ? formatoFirmado(f.error_V!) : <Pendiente />}</td>
                <td>{medido ? formatoV(f.error_abs_V!) : <Pendiente />}</td>
                <td>
                  {!medido ? (
                    <Pendiente />
                  ) : f.relativo_omitido ? (
                    <span
                      className="validacion__omitido"
                      title={`|V medido| < ${umbral} V: el porcentaje no tendría significado`}
                    >
                      omitido
                    </span>
                  ) : (
                    `${f.error_rel_pct!.toFixed(2)} %`
                  )}
                </td>
                <td>{f?.observacion || ''}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function Resumen({ comparacion }: { comparacion: NonNullable<RespuestaValidacion['comparacion']> }) {
  const r = comparacion.resumen
  return (
    <dl className="validacion__resumen">
      <Indicador titulo="Error absoluto medio" valor={r.media_abs_V !== null ? formatoV(r.media_abs_V) : '—'} />
      <Indicador
        titulo="Error absoluto máximo"
        valor={r.max_abs_V !== null ? formatoV(r.max_abs_V) : '—'}
        detalle={r.nodo_max_abs !== null ? `nodo ${r.nodo_max_abs}` : undefined}
      />
      <Indicador
        titulo="Sesgo (error firmado medio)"
        valor={r.media_error_firmado_V !== null ? formatoFirmado(r.media_error_firmado_V) : '—'}
        detalle="positivo: la simulación queda por encima"
      />
      <Indicador titulo="Error relativo medio" valor={r.media_rel_pct !== null ? `${r.media_rel_pct.toFixed(2)} %` : '—'} />
      <Indicador
        titulo="Error relativo máximo"
        valor={r.max_rel_pct !== null ? `${r.max_rel_pct.toFixed(2)} %` : '—'}
        detalle={r.nodo_max_rel !== null ? `nodo ${r.nodo_max_rel}` : undefined}
      />
      <Indicador
        titulo="Relativos omitidos"
        valor={String(r.n_relativos_omitidos)}
        detalle={`|V medido| < ${r.umbral_relativo_V} V`}
      />
      {r.nodos_sin_medicion.length > 0 && (
        <Indicador
          titulo="Nodos sin medición"
          valor={`${r.nodos_sin_medicion.length === 1 ? 'nodo' : 'nodos'} ${r.nodos_sin_medicion.join(', ')}`}
          detalle="excluidos del resumen"
        />
      )}
    </dl>
  )
}

function FotoMontaje() {
  const [falta, setFalta] = useState(false)
  return (
    <figure className="validacion__foto">
      {falta ? (
        <div className="validacion__foto-vacia">
          <Pendiente />
          <span>
            Foto del montaje: guardarla como <code>frontend/public/validacion/montaje_3x3.jpg</code>
          </span>
        </div>
      ) : (
        <img src={RUTA_FOTO} alt="Montaje de la malla 3×3 en protoboard" onError={() => setFalta(true)} />
      )}
      <figcaption>Montaje físico de la malla 3×3</figcaption>
    </figure>
  )
}

function Dato({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <>
      <dt>{titulo}</dt>
      <dd>{children}</dd>
    </>
  )
}

function Indicador({ titulo, valor, detalle }: { titulo: string; valor: string; detalle?: string }) {
  return (
    <div>
      <dt>{titulo}</dt>
      <dd>
        {valor}
        {detalle && <small>{detalle}</small>}
      </dd>
    </div>
  )
}

function Pendiente() {
  return <span className="validacion__pendiente">pendiente</span>
}

function cuerpoSolver(malla: MallaGenerada, s: ParametrosServidor) {
  return { netlist: malla.netlist, omega: s.omega, tolerancia: s.tolerancia, max_iteraciones: s.max_iteraciones }
}

function mensaje(e: unknown): string {
  if (e instanceof ErrorApi) {
    const detalle = e.errores[0]
    if (detalle) {
      const conLinea = detalle.linea && !detalle.mensaje.startsWith('Línea')
      return conLinea ? `Línea ${detalle.linea}: ${detalle.mensaje}` : detalle.mensaje
    }
    return e.message
  }
  return String(e)
}

function formatoFirmado(v: number): string {
  return `${v > 0 ? '+' : v < 0 ? '−' : ''}${formatoV(Math.abs(v))}`
}

function formatoMetadato(clave: string, valor: string): string {
  return clave === 'incertidumbre_V' && !/v\s*$/i.test(valor) ? `± ${valor} V` : valor
}

/** Plantilla vacía para el montaje: solo encabezados y nodos, nunca lecturas. */
function plantillaCsv(n: number): string {
  const cabecera = [
    '# Mediciones físicas de la malla 3×3 (formato: docs/formato_mediciones.md). Nodos 0-based, voltios respecto a GND.',
    '# instrumento:',
    '# fecha:',
    '# incertidumbre_V:',
    '# responsable:',
    '# condiciones:',
    '# conclusion:',
    'nodo,medido_V,observacion',
  ]
  return [...cabecera, ...Array.from({ length: n }, (_, i) => `${i},,`)].join('\n') + '\n'
}

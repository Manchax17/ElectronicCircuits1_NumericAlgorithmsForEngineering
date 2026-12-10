import { useRef, useState } from 'react'
import CircuitoVirtual from '../components/CircuitoVirtual'
import { IconoAjustes, IconoDescarga, IconoDocumento, IconoMalla } from '../components/Iconos'
import MapaCalor from '../components/MapaCalor'
import PanelControl, { validarParametros } from '../components/PanelControl'
import Spinner from '../components/Spinner'
import Tarjeta from '../components/Tarjeta'
import { formatoOhm } from '../components/VisorNetlist'
import { api, descargarTexto, ErrorApi } from '../services/api'
import type { ErrorCampo, Estructura, ParametrosServidor, ParametrosSolver } from '../tipos'

/** Tamaño máximo de un archivo de netlist importado (una 50×50 ocupa unos 120 kB). */
const MAX_BYTES_NETLIST = 1_000_000

/** Nombre sugerido al guardar: el del archivo importado o uno según la malla. */
function nombreArchivo(estructura: Estructura, importado: string | null): string {
  if (importado) return importado.replace(/\.(txt|net)$/i, '') + '.net'
  const malla = estructura.filas ? `${estructura.filas}x${estructura.columnas}` : `${estructura.n}nodos`
  return `malla_${malla}.net`
}

/** Mensaje de error con la línea cuando el backend la informa y el texto no la incluye ya. */
function mensajeConLinea(error: ErrorCampo): string {
  if (error.linea == null || /^L[ií]nea \d+/.test(error.mensaje)) return error.mensaje
  return `Línea ${error.linea}: ${error.mensaje}`
}

export interface EstadoInicio {
  netlist: string
  /** Netlist con la que se obtuvo `estructura`; si el texto cambió, hay que volver a cargar. */
  netlistCargada: string | null
  estructura: Estructura | null
  plantilla: string
  nodoFalla: string
  parametros: ParametrosSolver
}

interface Props {
  estado: EstadoInicio
  setEstado: (cambio: Partial<EstadoInicio>) => void
  servidor: ParametrosServidor | null
  errorConexion: string | null
  onIniciar: () => void
}

export default function Inicio({ estado, setEstado, servidor, errorConexion, onIniciar }: Props) {
  const [cargando, setCargando] = useState<'generar' | 'cargar' | 'importar' | null>(null)
  const [errorNetlist, setErrorNetlist] = useState<ErrorCampo | null>(null)
  const [archivoImportado, setArchivoImportado] = useState<string | null>(null)
  const [avisoImportacion, setAvisoImportacion] = useState<string | null>(null)
  const entradaArchivo = useRef<HTMLInputElement>(null)
  const [erroresServidor, setErroresServidor] = useState<Record<string, string>>({})
  const [circuitoAbierto, setCircuitoAbierto] = useState(false)

  const { estructura, parametros } = estado
  const desactualizada = estructura !== null && estado.netlist !== estado.netlistCargada
  const parametrosValidos = Object.keys(validarParametros(parametros)).length === 0
  const puedeIniciar = estructura !== null && !desactualizada && parametrosValidos && cargando === null

  const manejarError = (e: unknown) => {
    if (e instanceof ErrorApi && e.estado === 422) {
      const porCampo = Object.fromEntries(e.errores.map((x) => [x.campo, x.mensaje]))
      setErroresServidor(porCampo)
      setErrorNetlist(e.errores.find((x) => x.campo === 'netlist' || x.campo === 'nodo_falla') ?? null)
    } else {
      setErrorNetlist({ campo: 'conexion', mensaje: e instanceof Error ? e.message : String(e) })
    }
  }

  const generar = async () => {
    const [filas, columnas] = estado.plantilla.split('x').map(Number)
    const nodo = estado.nodoFalla.trim() === '' ? null : Number(estado.nodoFalla)
    if (nodo !== null && !Number.isInteger(nodo)) {
      setErrorNetlist({ campo: 'nodo_falla', mensaje: 'El nodo de falla debe ser un entero (0-based).' })
      return
    }
    setCargando('generar')
    setErrorNetlist(null)
    setErroresServidor({})
    try {
      const malla = await api.malla(filas, columnas, nodo)
      setEstado({ netlist: malla.netlist, netlistCargada: malla.netlist, estructura: malla.estructura })
      setArchivoImportado(null)
      setAvisoImportacion(null)
    } catch (e) {
      manejarError(e)
    } finally {
      setCargando(null)
    }
  }

  const cargar = async () => {
    setCargando('cargar')
    setErrorNetlist(null)
    setErroresServidor({})
    try {
      const nueva = await api.netlist(estado.netlist)
      setEstado({ estructura: nueva, netlistCargada: estado.netlist })
    } catch (e) {
      manejarError(e)
    } finally {
      setCargando(null)
    }
  }

  /** Lee el archivo, lo valida con POST /netlist y solo entonces reemplaza el circuito activo. */
  const importar = async (archivo: File) => {
    setErrorNetlist(null)
    setErroresServidor({})
    setAvisoImportacion(null)
    if (!/\.(net|txt)$/i.test(archivo.name)) {
      setErrorNetlist({ campo: 'archivo', mensaje: `«${archivo.name}» no es un archivo .net ni .txt.` })
      return
    }
    if (archivo.size > MAX_BYTES_NETLIST) {
      setErrorNetlist({ campo: 'archivo', mensaje: `«${archivo.name}» supera 1 MB; no parece una netlist.` })
      return
    }
    setCargando('importar')
    try {
      const texto = (await archivo.text()).replace(/^﻿/, '')
      if (!texto.trim()) {
        setErrorNetlist({ campo: 'archivo', mensaje: `«${archivo.name}» está vacío.` })
        return
      }
      const nueva = await api.netlist(texto)
      setEstado({ netlist: texto, netlistCargada: texto, estructura: nueva })
      setArchivoImportado(archivo.name)
      setAvisoImportacion(`Se importó «${archivo.name}»: ${nueva.n} nodos.`)
    } catch (e) {
      if (e instanceof ErrorApi && e.estado === 422) {
        const error = e.errores.find((x) => x.campo === 'netlist') ?? { campo: 'netlist', mensaje: e.message }
        setErrorNetlist({
          campo: 'archivo', // el texto activo sigue siendo válido: no se marca el textarea
          linea: null, // la línea ya va dentro del mensaje
          mensaje: `«${archivo.name}» no es válido; se conserva el circuito actual. ${mensajeConLinea(error)}`,
        })
      } else {
        manejarError(e)
      }
    } finally {
      setCargando(null)
    }
  }

  const guardar = () => {
    if (!estructura || !estado.netlistCargada) return
    const texto = estado.netlistCargada.endsWith('\n') ? estado.netlistCargada : estado.netlistCargada + '\n'
    descargarTexto(texto, nombreArchivo(estructura, archivoImportado), 'text/plain;charset=utf-8')
  }

  const fuente = estructura?.fuentes[0]
  const totalNodos = (() => {
    const [f, c] = estado.plantilla.split('x').map(Number)
    return f * c
  })()

  return (
    <main className="pagina">
      <h1 className="titulo-principal">
        Simulación de seguridad eléctrica:
        <br />
        convirtiendo ecuaciones en vidas salvadas
      </h1>

      {errorConexion && <p className="aviso aviso--error">{errorConexion}</p>}

      <div className="rejilla-inicio">
        <Tarjeta titulo="Entrada de Netlist" icono={<IconoDocumento />}>
          <div className="plantilla">
            <label>
              Malla
              <select value={estado.plantilla} onChange={(e) => setEstado({ plantilla: e.target.value, nodoFalla: '' })}>
                {(servidor?.mallas ?? [{ filas: 3, columnas: 3, etiqueta: '3×3 (validada en Tinkercad)' }]).map((m) => (
                  <option key={m.etiqueta} value={`${m.filas}x${m.columnas}`}>
                    {m.etiqueta}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Nodo de falla
              <input
                type="number"
                min={0}
                max={totalNodos - 1}
                placeholder={`centro (0–${totalNodos - 1})`}
                value={estado.nodoFalla}
                onChange={(e) => setEstado({ nodoFalla: e.target.value })}
              />
            </label>
            <button className="boton boton--secundario" onClick={generar} disabled={cargando !== null}>
              {cargando === 'generar' ? <Spinner /> : null} Generar netlist
            </button>
          </div>
          <div className="entrada-netlist">
            <textarea
              value={estado.netlist}
              onChange={(e) => setEstado({ netlist: e.target.value })}
              spellCheck={false}
              aria-label="Netlist"
              aria-invalid={errorNetlist?.campo === 'netlist'}
              placeholder={'R1 1 2 1000\nR13 1 0 10000\nV1 5 0 5 220'}
            />
            <button className="boton boton--grande" onClick={cargar} disabled={cargando !== null || !estado.netlist.trim()}>
              {cargando === 'cargar' ? <Spinner /> : null} Cargar Malla
            </button>
          </div>
          <div className="archivo-netlist">
            <input
              ref={entradaArchivo}
              type="file"
              accept=".net,.txt,text/plain"
              hidden
              aria-label="Archivo de netlist"
              onChange={(e) => {
                const archivo = e.target.files?.[0]
                e.target.value = '' // permite volver a importar el mismo archivo
                if (archivo) void importar(archivo)
              }}
            />
            <button
              className="boton boton--secundario"
              onClick={() => entradaArchivo.current?.click()}
              disabled={cargando !== null}
            >
              {cargando === 'importar' ? <Spinner /> : <IconoDocumento />} Importar .net / .txt
            </button>
            <button
              className="boton boton--secundario"
              onClick={guardar}
              disabled={!estructura || desactualizada || cargando !== null}
              title={desactualizada ? 'Cargue la netlist actual antes de guardarla' : 'Guardar la netlist vigente (.net)'}
            >
              <IconoDescarga /> Guardar .net
            </button>
          </div>
          {errorNetlist && <p className="campo__error">{mensajeConLinea(errorNetlist)}</p>}
          {avisoImportacion && !errorNetlist && <p className="ayuda">{avisoImportacion}</p>}
          <p className="ayuda">
            Formato: <code>R&lt;id&gt; a b ohmios</code>, <code>V&lt;id&gt; + − voltios ohmios_serie</code>, nodo 0 =
            tierra. La netlist numera los nodos desde 1; la aplicación los muestra en 0-based.
          </p>
        </Tarjeta>

        <Tarjeta titulo="Parámetros del Método" icono={<IconoAjustes />}>
          <PanelControl
            parametros={parametros}
            onChange={(p) => {
              setErroresServidor({})
              setEstado({ parametros: p })
            }}
            erroresServidor={erroresServidor}
          />
        </Tarjeta>
      </div>

      <Tarjeta titulo="Malla de Puesta a Tierra" icono={<IconoMalla />}>
        {estructura ? (
          <>
            <div className="vista-previa">
              <MapaCalor estructura={estructura} etiqueta="Vista previa de la malla cargada" />
            </div>
            <p className="resumen-malla">
              {estructura.n} nodos{estructura.filas && ` (${estructura.filas}×${estructura.columnas})`} ·{' '}
              {estructura.enlaces.length} enlaces
              {estructura.enlaces[0] && ` de ${formatoOhm(estructura.enlaces[0].ohmios)}`} · {estructura.fugas.length} fugas a
              tierra{estructura.fugas[0] && ` de ${formatoOhm(estructura.fugas[0].ohmios)}`}
              {fuente &&
                ` · fuente ${fuente.tipo === 'V' ? `${fuente.voltios} V + ${formatoOhm(fuente.ohmios_serie ?? 0)}` : `${(fuente.amperios * 1000).toFixed(1)} mA`} en el nodo ${fuente.nodo}`}
            </p>
            {desactualizada && (
              <p className="aviso aviso--info">La netlist cambió: pulse «Cargar Malla» para actualizar la vista previa.</p>
            )}
          </>
        ) : (
          <div className="cargando">
            {cargando ? <Spinner texto="Cargando malla…" /> : <span>Genere o cargue una netlist para ver la malla.</span>}
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Circuito virtual" icono={<IconoMalla />}>
        <details onToggle={(evento) => setCircuitoAbierto(evento.currentTarget.open)}>
          <summary>Ver circuito</summary>
          {circuitoAbierto && (estructura && !desactualizada
            ? <CircuitoVirtual estructura={estructura} />
            : <p>Cargue la netlist actual para ver el circuito.</p>)}
        </details>
      </Tarjeta>

      <button className="boton boton--iniciar" onClick={onIniciar} disabled={!puedeIniciar}>
        Iniciar Simulación
      </button>
    </main>
  )
}

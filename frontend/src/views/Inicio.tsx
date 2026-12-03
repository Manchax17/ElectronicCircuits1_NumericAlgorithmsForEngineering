import { useState } from 'react'
import CircuitoVirtual from '../components/CircuitoVirtual'
import { IconoAjustes, IconoDocumento, IconoMalla } from '../components/Iconos'
import MapaCalor from '../components/MapaCalor'
import PanelControl, { validarParametros } from '../components/PanelControl'
import Spinner from '../components/Spinner'
import Tarjeta from '../components/Tarjeta'
import { formatoOhm } from '../components/VisorNetlist'
import { api, ErrorApi } from '../services/api'
import type { ErrorCampo, Estructura, ParametrosServidor, ParametrosSolver } from '../tipos'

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
  const [cargando, setCargando] = useState<'generar' | 'cargar' | null>(null)
  const [errorNetlist, setErrorNetlist] = useState<ErrorCampo | null>(null)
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
                {(servidor?.mallas ?? [{ filas: 3, columnas: 3, etiqueta: '3×3 (montaje físico)' }]).map((m) => (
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
          {errorNetlist && <p className="campo__error">{errorNetlist.mensaje}</p>}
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

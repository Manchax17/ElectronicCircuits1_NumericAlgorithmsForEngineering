import { useCallback, useEffect, useState } from 'react'
import Encabezado, { type Vista } from './components/Encabezado'
import { api, ErrorApi } from './services/api'
import type { Solicitud } from './solicitud'
import type { Estructura, ParametrosServidor } from './tipos'
import CasosReales from './views/CasosReales/CasosReales'
import Contexto from './views/Contexto'
import Inicio, { type EstadoInicio } from './views/Inicio'
import Simulacion from './views/Simulacion'
import Validacion from './views/Validacion/Validacion'

const RUTAS: Record<string, Vista> = {
  '#/contexto': 'contexto',
  '#/simulacion': 'simulacion',
  '#/validacion': 'validacion',
  '#/casos': 'casos',
}

function vistaDesdeHash(): Vista {
  return RUTAS[window.location.hash] ?? 'inicio'
}

const ESTADO_INICIAL: EstadoInicio = {
  netlist: '',
  netlistCargada: null,
  estructura: null,
  plantilla: '3x3',
  nodoFalla: '',
  parametros: { metodo: 'sor', omega: 1.6, tolerancia: '1e-8', max_iteraciones: '10000', limite_v: '4' },
}

export default function App() {
  const [vista, setVista] = useState<Vista>(vistaDesdeHash)
  const [servidor, setServidor] = useState<ParametrosServidor | null>(null)
  const [errorConexion, setErrorConexion] = useState<string | null>(null)
  const [inicio, setInicio] = useState<EstadoInicio>(ESTADO_INICIAL)
  const [solicitud, setSolicitud] = useState<Solicitud | null>(null)

  const irA = useCallback((v: Vista) => {
    window.location.hash = v === 'inicio' ? '#/' : `#/${v}`
  }, [])

  useEffect(() => {
    const alCambiar = () => setVista(vistaDesdeHash())
    window.addEventListener('hashchange', alCambiar)
    return () => window.removeEventListener('hashchange', alCambiar)
  }, [])

  // Al abrir: parámetros por defecto del servidor y la malla 3×3 de referencia, sin mostrar errores de validación.
  useEffect(() => {
    Promise.all([api.parametros(), api.malla(3, 3, null)])
      .then(([p, malla]) => {
        setServidor(p)
        setInicio((e) => ({
          ...e,
          netlist: malla.netlist,
          netlistCargada: malla.netlist,
          estructura: malla.estructura,
          parametros: {
            metodo: p.metodo,
            omega: p.omega,
            tolerancia: String(p.tolerancia),
            max_iteraciones: String(p.max_iteraciones),
            limite_v: String(p.limite_v),
          },
        }))
      })
      .catch((e: unknown) => setErrorConexion(e instanceof ErrorApi ? e.message : String(e)))
  }, [])

  // Sin una simulación lanzada no hay nada que mostrar en #/simulacion.
  const vistaEfectiva: Vista = vista === 'simulacion' && !solicitud ? 'inicio' : vista

  const iniciar = () => {
    if (!inicio.estructura) return
    setSolicitud({ id: Date.now(), netlist: inicio.netlist, estructura: inicio.estructura, parametros: inicio.parametros })
    irA('simulacion')
  }

  // Un caso de estudio se abre en Simulación con su netlist y los parámetros actuales del Inicio
  // (el circuito del Inicio no cambia).
  const simularCaso = (netlist: string, estructura: Estructura) => {
    setSolicitud({ id: Date.now(), netlist, estructura, parametros: inicio.parametros })
    irA('simulacion')
  }

  return (
    <>
      <Encabezado vista={vistaEfectiva} irA={irA} />
      {vistaEfectiva === 'contexto' && <Contexto onComenzar={() => irA('inicio')} />}
      {vistaEfectiva === 'inicio' && (
        <Inicio
          estado={inicio}
          setEstado={(cambio) => setInicio((e) => ({ ...e, ...cambio }))}
          servidor={servidor}
          errorConexion={errorConexion}
          onIniciar={iniciar}
        />
      )}
      {vistaEfectiva === 'simulacion' && solicitud && <Simulacion solicitud={solicitud} onNueva={() => irA('inicio')} />}
      {vistaEfectiva === 'validacion' && <Validacion servidor={servidor} errorConexion={errorConexion} />}
      {vistaEfectiva === 'casos' && (
        <CasosReales servidor={servidor} errorConexion={errorConexion} onSimular={simularCaso} />
      )}
    </>
  )
}

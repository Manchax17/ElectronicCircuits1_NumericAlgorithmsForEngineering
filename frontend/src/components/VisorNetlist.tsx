import { useEffect, useRef } from 'react'
import type { Estructura } from '../tipos'

export function formatoOhm(ohm: number): string {
  if (ohm >= 1e6) return `${+(ohm / 1e6).toPrecision(4)} MΩ`
  if (ohm >= 1e3) return `${+(ohm / 1e3).toPrecision(4)} kΩ`
  return `${+ohm.toPrecision(4)} Ω`
}

interface Props {
  estructura: Estructura
  nodoHover: number | null
  onHover: (nodo: number | null) => void
}

interface Fila {
  clave: string
  grupo: 'enlace' | 'fuga' | 'fuente'
  nombre: string
  conexion: string
  valor: string
  nodos: number[]
}

/** Netlist completa en 0-based: enlaces, fugas a tierra y fuente, resaltando lo que toca el nodo bajo el cursor. */
export default function VisorNetlist({ estructura, nodoHover, onHover }: Props) {
  const contenedor = useRef<HTMLDivElement>(null)

  const filas: Fila[] = [
    ...estructura.enlaces.map((e) => ({
      clave: e.nombre,
      grupo: 'enlace' as const,
      nombre: e.nombre,
      conexion: `${e.a} ─ ${e.b}`,
      valor: formatoOhm(e.ohmios),
      nodos: [e.a, e.b],
    })),
    ...estructura.fugas.map((f) => ({
      clave: f.nombre,
      grupo: 'fuga' as const,
      nombre: f.nombre,
      conexion: `${f.nodo} ─ tierra`,
      valor: formatoOhm(f.ohmios),
      nodos: [f.nodo],
    })),
    ...estructura.fuentes.map((f) => ({
      clave: f.nombre,
      grupo: 'fuente' as const,
      nombre: f.nombre,
      conexion: `${f.nodo ?? 'tierra'} ─ ${f.nodo_negativo ?? 'tierra'}`,
      valor:
        f.tipo === 'V'
          ? `${f.voltios} V + ${formatoOhm(f.ohmios_serie ?? 0)} (Norton ${(f.amperios * 1000).toFixed(2)} mA)`
          : `${(f.amperios * 1000).toFixed(2)} mA`,
      nodos: [f.nodo, f.nodo_negativo].filter((n): n is number => n !== null),
    })),
  ]

  // Solo se desplaza cuando el hover viene del mapa, no mientras el cursor recorre la lista.
  const cursorDentro = useRef(false)

  useEffect(() => {
    if (nodoHover === null || !contenedor.current || cursorDentro.current) return
    const primera = contenedor.current.querySelector<HTMLElement>('.visor__fila.es-resaltado')
    // .visor tiene position: relative, así offsetTop es relativo al contenedor con scroll.
    if (primera) contenedor.current.scrollTop = primera.offsetTop - contenedor.current.clientHeight / 3
  }, [nodoHover])

  const titulos = { enlace: 'Enlaces entre nodos', fuga: 'Fugas a tierra', fuente: 'Fuente de falla' }
  let grupoAnterior: Fila['grupo'] | null = null

  return (
    <div
      className="visor"
      ref={contenedor}
      onMouseEnter={() => (cursorDentro.current = true)}
      onMouseLeave={() => {
        cursorDentro.current = false
        onHover(null)
      }}
    >
      {filas.map((f) => {
        const encabezado = f.grupo !== grupoAnterior
        grupoAnterior = f.grupo
        const resaltado = nodoHover !== null && f.nodos.includes(nodoHover)
        return (
          <div key={f.clave}>
            {encabezado && (
              <div className="visor__grupo">
                {titulos[f.grupo]} ({filas.filter((x) => x.grupo === f.grupo).length})
              </div>
            )}
            <div
              className={`visor__fila visor__fila--${f.grupo} ${resaltado ? 'es-resaltado' : ''}`}
              onMouseEnter={() => onHover(f.nodos[0] ?? null)}
            >
              <span className="visor__nombre">{f.nombre}</span>
              <span className="visor__conexion">{f.conexion}</span>
              <span className="visor__valor">{f.valor}</span>
            </div>
          </div>
        )
      })}
    </div>
  )
}

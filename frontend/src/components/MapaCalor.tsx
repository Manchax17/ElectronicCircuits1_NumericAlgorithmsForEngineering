import { useMemo } from 'react'
import { COLORES, estadoSemaforo, porcentajeLimite } from '../semaforo'
import type { Estructura } from '../tipos'

const PASO = 60
const MARGEN = 34

/** Posición de cada nodo: la cuadrícula de .malla o, si no hay, una cuadrícula automática. */
export function disposicion(e: Estructura) {
  const columnas = e.columnas ?? Math.ceil(Math.sqrt(e.n))
  const filas = e.filas ?? Math.ceil(e.n / columnas)
  const pos = Array.from({ length: e.n }, (_, i) => ({
    x: MARGEN + (i % columnas) * PASO,
    y: MARGEN + Math.floor(i / columnas) * PASO,
  }))
  return { filas, columnas, pos, esMalla: e.filas !== null && e.columnas !== null }
}

interface Props {
  estructura: Estructura
  /** Potenciales por nodo (0-based). Sin ellos se dibuja solo la geometría (vista previa). */
  potenciales?: number[] | null
  limite?: number
  nodoHover?: number | null
  onHover?: (nodo: number | null) => void
  etiqueta?: string
}

export default function MapaCalor({ estructura, potenciales, limite = 1, nodoHover = null, onHover, etiqueta }: Props) {
  const { filas, columnas, pos, esMalla } = useMemo(() => disposicion(estructura), [estructura])
  const n = estructura.n
  const grande = n > 400
  const radio = grande ? 6 : n > 100 ? 11 : 9
  const conColor = !!potenciales && potenciales.length === n

  const colorDe = (v: number) => COLORES[estadoSemaforo(porcentajeLimite(v, limite))]

  const vecinos = useMemo(() => {
    if (nodoHover === null) return new Set<number>()
    return new Set(estructura.ecuaciones[nodoHover]?.terminos.map((t) => t.nodo) ?? [])
  }, [estructura, nodoHover])

  const ancho = MARGEN * 2 + (columnas - 1) * PASO
  const alto = MARGEN * 2 + (filas - 1) * PASO

  const celdas = []
  if (conColor && esMalla && filas > 1 && columnas > 1) {
    for (let f = 0; f < filas - 1; f++) {
      for (let c = 0; c < columnas - 1; c++) {
        const esquinas = [f * columnas + c, f * columnas + c + 1, (f + 1) * columnas + c, (f + 1) * columnas + c + 1]
        const media = esquinas.reduce((s, i) => s + Math.abs(potenciales![i]), 0) / 4
        celdas.push(
          <rect
            key={`c${f}-${c}`}
            x={MARGEN + c * PASO}
            y={MARGEN + f * PASO}
            width={PASO}
            height={PASO}
            fill={colorDe(media)}
            opacity={0.82}
          />,
        )
      }
    }
  }

  const falla = estructura.nodo_falla
  // El marcador de falla escala con el dibujo para que se vea igual en 3×3 y en 50×50.
  const escalaFalla = Math.max(1, Math.max(ancho, alto) / 400)
  const colorFalla = falla !== null && conColor ? colorDe(potenciales![falla]) : '#FACC15'

  return (
    <svg
      className={`mapa ${grande ? 'mapa--grande' : ''}`}
      viewBox={`0 0 ${ancho} ${alto}`}
      role="img"
      aria-label={etiqueta ?? `Malla de ${n} nodos`}
      onMouseLeave={() => onHover?.(null)}
    >
      <g>{celdas}</g>
      <g className="mapa__enlaces">
        {estructura.enlaces.map((e) => {
          const resaltado = nodoHover !== null && (e.a === nodoHover || e.b === nodoHover)
          return (
            <line
              key={e.nombre}
              x1={pos[e.a].x}
              y1={pos[e.a].y}
              x2={pos[e.b].x}
              y2={pos[e.b].y}
              className={resaltado ? 'es-resaltado' : ''}
            />
          )
        })}
      </g>
      <g>
        {pos.map((p, i) => {
          const esHover = i === nodoHover
          const esVecino = vecinos.has(i)
          return (
            <g key={i} onMouseEnter={() => onHover?.(i)} className="mapa__nodo">
              <circle cx={p.x} cy={p.y} r={PASO * 0.42} fill="transparent" />
              <circle
                cx={p.x}
                cy={p.y}
                r={esHover ? radio * 1.6 : radio}
                fill={conColor && !grande ? colorDe(potenciales![i]) : '#111827'}
                stroke={esHover ? '#111827' : esVecino ? '#2563EB' : '#111827'}
                strokeWidth={esHover ? 4 : esVecino ? 4 : 2}
              />
              {n <= 100 && (
                <text x={p.x + radio + 3} y={p.y - radio - 3} className="mapa__indice">
                  {i}
                </text>
              )}
            </g>
          )
        })}
      </g>
      {falla !== null && pos[falla] && (
        <g
          className="mapa__falla"
          transform={`translate(${pos[falla].x} ${pos[falla].y}) scale(${escalaFalla})`}
          pointerEvents="none"
        >
          <circle r="17" fill={colorFalla} stroke="#111827" strokeWidth="3" />
          <path d="M2-11l-9 13h6l-3 9 10-14h-6z" fill="#111827" />
        </g>
      )}
    </svg>
  )
}

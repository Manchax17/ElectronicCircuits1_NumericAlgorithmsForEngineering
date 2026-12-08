import { useEffect, useId, useState } from 'react'
import type { DOMAttributes, SVGProps } from 'react'
import { bandas, enlaceTinkercad, esMontaje3x3 } from '../circuito'
import type { Estructura } from '../tipos'
import { formatoOhm } from './VisorNetlist'
import './CircuitoVirtual.css'

const tintas: Record<string, string> = {
  negro: '#171717', marrón: '#754224', rojo: '#d22d26', naranja: '#ed8525',
  amarillo: '#ebc43d', verde: '#288a4e', azul: '#2869b2', violeta: '#843baa',
  gris: '#858585', blanco: '#f8f8f8', oro: '#c7a83c', plata: '#b8bfc2',
}
type Punto = { x: number; y: number }

function Materiales({ id }: { id: string }) {
  return (
    <defs>
      <pattern id={`${id}-perforaciones`} width="16" height="16" patternUnits="userSpaceOnUse">
        <rect width="16" height="16" fill="#ffffff" />
        <circle cx="8" cy="8" r="2.7" fill="#cbd2d3" />
        <circle cx="8" cy="8" r="1.2" fill="#788588" />
      </pattern>
      <linearGradient id={`${id}-cuerpo`} x1="0" x2="0" y1="0" y2="1">
        <stop stopColor="#fff0c5" />
        <stop offset=".5" stopColor="#d4b884" />
        <stop offset="1" stopColor="#9c774d" />
      </linearGradient>
      <linearGradient id={`${id}-pata`} gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="-2" y2="2">
        <stop stopColor="#fafafa" />
        <stop offset=".5" stopColor="#a8b3b0" />
        <stop offset="1" stopColor="#66706e" />
      </linearGradient>
    </defs>
  )
}

function Resistencia({ a, b, nombre, ohmios, material, inspeccion }: { a: Punto; b: Punto; nombre: string; ohmios: number; material: string; inspeccion: SVGProps<SVGGElement> }) {
  const longitud = Math.hypot(b.x - a.x, b.y - a.y)
  const angulo = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI
  const codigo = bandas(ohmios)
  const vertical = Math.abs(b.y - a.y) > Math.abs(b.x - a.x)
  return (
    <g {...inspeccion} role="button" tabIndex={0} aria-label={`Inspeccionar ${nombre}`}>
      <g transform={`translate(${a.x} ${a.y}) rotate(${angulo})`}>
        <line x2={longitud} stroke={`url(#${material}-pata)`} strokeWidth="4" />
        <g transform={`translate(${longitud / 2} 0)`}>
          <rect x="-24" y="-9" width="48" height="18" rx="7" fill={`url(#${material}-cuerpo)`} stroke="#876944" />
          {codigo?.map((color, i) => (
            <rect key={i} x={-14 + i * 8} y="-8" width="4" height="16" fill={tintas[color]} />
          ))}
        </g>
      </g>
      <text
        x={(a.x + b.x) / 2 - (vertical ? 11 : 0)}
        y={(a.y + b.y) / 2 - (vertical ? 15 : 14)}
        textAnchor={vertical ? 'end' : 'middle'}
        className="circuito__valor"
      >
        {nombre}
      </text>
    </g>
  )
}

function Pad({ x, y }: Punto) {
  return (
    <g>
      <circle cx={x} cy={y} r="9" fill="#a65b2c" stroke="#71421f" strokeWidth="2" />
      <circle cx={x} cy={y} r="5" fill="#e2aa62" />
      <circle cx={x} cy={y} r="2" fill="#523925" />
    </g>
  )
}

/** Separación horizontal entre fugas a GND de un mismo nodo, para que no se superpongan. */
const PASO_FUGA = 46

export default function CircuitoVirtual({
  estructura,
  potenciales,
  resaltados = [],
}: {
  estructura: Estructura
  potenciales?: number[] | null
  /** Nombres de las ramas añadidas por una candidata (vista Solución); se marcan en morado. */
  resaltados?: string[]
}) {
  const nuevas = new Set(resaltados.map((n) => n.toUpperCase()))
  const esNueva = (nombre: string) => nuevas.has(nombre.toUpperCase())
  const [zoom, setZoom] = useState(100)
  const [activo, setActivo] = useState<{ clave: string; x: number; y: number; elemento: Element } | null>(null)
  const tooltipId = useId()
  useEffect(() => {
    const cerrar = (e: KeyboardEvent) => { if (e.key === 'Escape') setActivo(null) }
    const fuera = (e: PointerEvent) => { if (!(e.target as Element).closest('[data-inspeccion]')) setActivo(null) }
    const desplazar = () => setActivo(actual => {
      if (!actual) return null
      const r = actual.elemento.getBoundingClientRect()
      return { ...actual, x: Math.max(8, Math.min(r.left, window.innerWidth - 260)), y: Math.max(8, Math.min(r.bottom + 6, window.innerHeight - 90)) }
    })
    window.addEventListener('keydown', cerrar)
    window.addEventListener('pointerdown', fuera)
    window.addEventListener('scroll', desplazar, true)
    return () => { window.removeEventListener('keydown', cerrar); window.removeEventListener('pointerdown', fuera); window.removeEventListener('scroll', desplazar, true) }
  }, [])
  const inspeccion = <T extends Element>(clave: string): DOMAttributes<T> & { 'data-inspeccion': string; 'aria-describedby'?: string } => {
    const abrir = (elemento: T) => {
      const r = elemento.getBoundingClientRect()
      setActivo({ clave, elemento, x: Math.max(8, Math.min(r.left, window.innerWidth - 260)), y: Math.max(8, Math.min(r.bottom + 6, window.innerHeight - 90)) })
    }
    const cerrar = () => setActivo(actual => actual?.clave === clave ? null : actual)
    return {
      'data-inspeccion': clave,
      'aria-describedby': activo?.clave === clave ? tooltipId : undefined,
      onPointerEnter: e => abrir(e.currentTarget),
      onFocus: e => abrir(e.currentTarget),
      onClick: e => abrir(e.currentTarget),
      onKeyDown: e => {
        if (e.key !== 'Enter' && e.key !== ' ') return
        e.preventDefault()
        abrir(e.currentTarget)
      },
      onPointerLeave: cerrar,
      onBlur: cerrar,
    }
  }
  const voltaje = (n: number | null) => n === null ? 0 : potenciales?.[n]
  const firmado = (v: number) => `${v > 0 ? '+' : ''}${v.toFixed(3)} V`
  const detalleResistencia = (nombre: string, ohmios: number) => {
    const codigo = bandas(ohmios)
    return `${nombre}: ${formatoOhm(ohmios)}; ${codigo ? `bandas ${codigo.join(', ')}` : 'sin código de dos cifras exacto'}`
  }
  const material = `circuito-${useId()}`
  const columnas = estructura.columnas ?? Math.ceil(Math.sqrt(estructura.n))
  const filas = Math.ceil(estructura.n / columnas)
  const pos = Array.from({ length: estructura.n }, (_, i) => ({
    x: 120 + (i % columnas) * 220,
    y: 64 + Math.floor(i / columnas) * 190,
  }))
  const ancho = 240 + (columnas - 1) * 220
  const alto = 194 + (filas - 1) * 190
  const link = esMontaje3x3(estructura) ? enlaceTinkercad(import.meta.env.VITE_TINKERCAD_3X3_URL) : null
  const terminal = (nodo: number | null) => nodo === null ? 'GND' : `Nodo ${nodo}`
  const detalles: Record<string, string> = {}
  const marcaNueva = (nombre: string) => (esNueva(nombre) ? ' · rama nueva de la candidata' : '')
  estructura.enlaces.forEach((r, i) => {
    const a = voltaje(r.a), b = voltaje(r.b)
    detalles[`e${i}`] = detalleResistencia(r.nombre, r.ohmios) + (a !== undefined && b !== undefined ? ` · ΔV = V(${r.a}) − V(${r.b}) = ${firmado(a - b)}` : '') + marcaNueva(r.nombre)
  })
  estructura.fugas.forEach((r, i) => {
    const v = voltaje(r.nodo)
    detalles[`f${i}`] = detalleResistencia(r.nombre, r.ohmios) + (v !== undefined ? ` · ΔV = V(${r.nodo}) − V(GND) = ${firmado(v)}` : '') + marcaNueva(r.nombre)
  })
  estructura.fuentes.forEach((f, i) => {
    if (f.ohmios_serie !== null) detalles[`s${i}`] = detalleResistencia('Serie', f.ohmios_serie)
    const a = voltaje(f.nodo), b = voltaje(f.nodo_negativo)
    const nominal = f.tipo === 'V' ? `${f.voltios} V` : `${f.amperios} A`
    detalles[`v${i}`] = `${f.nombre}: ${nominal} nominal` + (a !== undefined && b !== undefined
      ? ` · ΔV = V(${terminal(f.nodo)}) − V(${terminal(f.nodo_negativo)}) = ${firmado(a - b)} calculado` : '')
  })
  potenciales?.forEach((v, i) => { detalles[`l${i}`] = `Nodo ${i}: ${firmado(v)} respecto a GND` })

  return (
    <section className="circuito">
      <header className="circuito__cabecera">
        <strong>BANCO VIRTUAL / MONTAJE</strong>
        <span>Vista de conexiones · {potenciales ? 'potenciales calculados' : 'sin mediciones'}</span>
      </header>
      <p>
        Representación virtual de las conexiones cargadas; no es una medición ni un montaje físico.
        Las bandas muestran dos cifras exactas y multiplicador, sin tolerancia supuesta; los demás valores se muestran solo en texto.
      </p>
      <p className="circuito__leyenda">● Contacto de cobre &nbsp; · &nbsp; GND: terminales de tierra comunes &nbsp; · &nbsp; Nodos 0-based</p>
      <p className="circuito__leyenda">Pase el cursor, use Tab o toque un componente para ver su lectura.</p>
      {nuevas.size > 0 && (
        <p className="circuito__leyenda">
          <span className="circuito__muestra-nueva" /> Rama nueva de la candidata: {resaltados.join(', ')}.
        </p>
      )}
      {potenciales && <p className="circuito__leyenda">LED rojos visuales: potencial calculado relativo a GND; brillo según |V| de 0 a 5 V, no indica riesgo. Consulte el mapa de riesgo.</p>}
      {link && <p><a href={link} target="_blank" rel="noopener noreferrer">Abrir ejemplo 3×3 en Tinkercad (pestaña nueva)</a></p>}
      <div className="circuito__instrumentos" aria-label="Fuentes conectadas">
        {estructura.fuentes.map((f, i) => (
            <div className="circuito__instrumento" role="group" aria-label={`Fuente ${f.nombre}`} key={i}>
              <strong>{f.nombre} · Fuente de {f.tipo === 'V' ? 'tensión' : 'corriente'}</strong>
              <button type="button" className="circuito__lectura" aria-label={`Inspeccionar fuente ${f.nombre}`} {...inspeccion<HTMLButtonElement>(`v${i}`)}>Ver valores</button>
              <div className="circuito__bornes">
                <span>{f.tipo === 'V' ? '+' : '→'} {terminal(f.nodo)}</span>
                <span>{f.tipo === 'V' ? '−' : 'desde'} {terminal(f.nodo_negativo)}</span>
              </div>
              {f.tipo === 'V' && f.ohmios_serie !== null && (
                <>
                  <svg width="220" height="52" viewBox="0 0 220 52" role="group" aria-label="Resistencia serie">
                    <Materiales id={`${material}-v${i}`} />
                    <Resistencia a={{ x: 20, y: 35 }} b={{ x: 200, y: 35 }} nombre="Serie" ohmios={f.ohmios_serie} material={`${material}-v${i}`} inspeccion={inspeccion(`s${i}`)} />
                  </svg>
                </>
              )}
            </div>
        ))}
      </div>
      <label>Zoom <select value={zoom} onChange={(e) => setZoom(Number(e.target.value))}>
        <option value="75">75 %</option><option value="100">100 %</option><option value="125">125 %</option>
      </select></label>
      <div className="circuito__scroll" role="region" aria-label="Banco de circuito virtual desplazable" tabIndex={0}>
        <svg width={ancho * zoom / 100} height={alto * zoom / 100} viewBox={`0 0 ${ancho} ${alto}`} role="group" aria-label={`Circuito virtual de ${estructura.n} nodos`}>
          <Materiales id={material} />
          <rect width={ancho} height={alto} rx="12" fill={`url(#${material}-perforaciones)`} />
          {estructura.enlaces.map((r, i) => pos[r.a] && pos[r.b] && (
            <g key={`e${i}`} data-enlace={r.nombre} data-a={r.a} data-b={r.b} data-nueva={esNueva(r.nombre) || undefined}>
              {esNueva(r.nombre) && (
                <line x1={pos[r.a].x} y1={pos[r.a].y} x2={pos[r.b].x} y2={pos[r.b].y} className="circuito__halo" />
              )}
              <Resistencia a={pos[r.a]} b={pos[r.b]} nombre={r.nombre} ohmios={r.ohmios} material={material} inspeccion={inspeccion(`e${i}`)} />
            </g>
          ))}
          {estructura.fugas.map((r, i) => {
            const p = pos[r.nodo]
            if (!p) return null
            // Varias fugas en el mismo nodo (p. ej. la fuga original y un drenaje nuevo) se dibujan en paralelo.
            const orden = estructura.fugas.slice(0, i).filter((f) => f.nodo === r.nodo).length
            const inicio = { x: p.x + 52 + orden * PASO_FUGA, y: p.y + 20 }
            const fin = { x: inicio.x, y: p.y + 90 }
            return (
              <g key={`f${i}`} data-fuga={r.nombre} data-nodo-x={p.x} data-resistencia-x={inicio.x} data-nueva={esNueva(r.nombre) || undefined}>
                {esNueva(r.nombre) && (
                  <path d={`M ${p.x} ${p.y} l 20 20 H ${inicio.x} V ${fin.y}`} className="circuito__halo" />
                )}
                <path d={`M ${p.x} ${p.y} l 20 20 H ${inicio.x}`} fill="none" stroke={`url(#${material}-pata)`} strokeWidth="4" />
                <Pad {...inicio} />
                <Resistencia a={inicio} b={fin} nombre={r.nombre} ohmios={r.ohmios} material={material} inspeccion={inspeccion(`f${i}`)} />
                <g data-terminal="GND">
                  <Pad {...fin} />
                  <text x={fin.x} y={fin.y + 19} textAnchor="middle" className="circuito__terminal">GND</text>
                </g>
              </g>
            )
          })}
          {estructura.fuentes.flatMap((f, i) => [f.nodo, f.nodo_negativo].map((n, lado) => {
            if (n === null || !pos[n]) return null
            const anteriores = estructura.fuentes.slice(0, i).reduce((s, fuente) => s + Number(fuente.nodo === n) + Number(fuente.nodo_negativo === n), 0) + (lado === 1 && f.nodo === n ? 1 : 0)
            return <text key={`${i}-${lado}`} data-fuente={f.nombre} x={pos[n].x + 12} y={pos[n].y - 24 - anteriores * 14} className="circuito__fuente">{f.nombre} {f.tipo === 'V' ? (lado ? '−' : '+') : (lado ? 'desde' : '→')}</text>
          }))}
          {pos.map((p, i) => (
            <g key={i}>
              <Pad {...p} />
              <text x={p.x + 12} y={p.y - 8} className="circuito__terminal">Nodo {i}</text>
              {potenciales && (() => {
                const voltios = potenciales[i]
                const intensidad = Math.min(Math.abs(voltios) / 5, 1)
                return (
                  <g {...inspeccion(`l${i}`)} role="button" tabIndex={0} aria-label={`Inspeccionar LED nodo ${i}`} data-led={i} data-intensidad={intensidad} transform={`translate(${p.x - 86} ${p.y + 25})`}>
                    <circle r="9" fill={`hsl(0 90% ${12 + intensidad * 38}%)`} stroke="#631616" strokeWidth="2" />
                    <ellipse cx="-3" cy="-3" rx="2.5" ry="1.5" fill="#fff" opacity={0.15 + intensidad * 0.65} />
                  </g>
                )
              })()}
            </g>
          ))}
        </svg>
      </div>
      {activo && detalles[activo.clave] && <div id={tooltipId} role="tooltip" className="circuito__detalle" style={{ left: activo.x, top: activo.y }}>{detalles[activo.clave]}</div>}
    </section>
  )
}

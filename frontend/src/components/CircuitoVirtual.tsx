import { useId, useState } from 'react'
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
        <rect width="16" height="16" fill="#a57442" />
        <circle cx="8" cy="8" r="2.7" fill="#533723" />
        <circle cx="8" cy="8" r="1.2" fill="#2d251e" />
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

function Resistencia({ a, b, nombre, ohmios, material }: { a: Punto; b: Punto; nombre: string; ohmios: number; material: string }) {
  const longitud = Math.hypot(b.x - a.x, b.y - a.y)
  const angulo = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI
  const codigo = bandas(ohmios)
  const vertical = Math.abs(b.y - a.y) > Math.abs(b.x - a.x)
  return (
    <g>
      <title>{nombre}: {formatoOhm(ohmios)}; {codigo ? `bandas ${codigo.join(', ')}` : 'valor sin código de dos cifras exacto'}</title>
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
        {nombre} · {formatoOhm(ohmios)}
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

export default function CircuitoVirtual({ estructura }: { estructura: Estructura }) {
  const [zoom, setZoom] = useState(100)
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

  return (
    <section className="circuito">
      <header className="circuito__cabecera">
        <strong>BANCO VIRTUAL / MONTAJE</strong>
        <span>Vista de conexiones · sin mediciones</span>
      </header>
      <p>
        Representación virtual de las conexiones cargadas; no es una medición ni un montaje físico.
        Las bandas muestran dos cifras exactas y multiplicador, sin tolerancia supuesta; los demás valores se muestran solo en texto.
      </p>
      <p className="circuito__leyenda">● Contacto de cobre &nbsp; · &nbsp; GND: terminales de tierra comunes &nbsp; · &nbsp; Nodos 0-based</p>
      {link && <p><a href={link} target="_blank" rel="noopener noreferrer">Abrir ejemplo 3×3 en Tinkercad (pestaña nueva)</a></p>}
      <div className="circuito__instrumentos" aria-label="Fuentes conectadas">
        {estructura.fuentes.map((f, i) => {
          const codigo = f.ohmios_serie === null ? null : bandas(f.ohmios_serie)
          return (
            <div className="circuito__instrumento" role="group" aria-label={`Fuente ${f.nombre}`} key={i}>
              <strong>{f.nombre} · Fuente de {f.tipo === 'V' ? 'tensión' : 'corriente'}</strong>
              <span className="circuito__lectura">{f.tipo === 'V' ? `${f.voltios} V` : `${f.amperios} A`} nominal</span>
              <div className="circuito__bornes">
                <span>+ {terminal(f.nodo)}</span>
                <span>− {terminal(f.nodo_negativo)}</span>
              </div>
              {f.tipo === 'V' && f.ohmios_serie !== null && (
                <>
                  <svg width="220" height="52" viewBox="0 0 220 52" role="img" aria-label={`Resistencia serie ${formatoOhm(f.ohmios_serie)}`}>
                    <Materiales id={`${material}-v${i}`} />
                    <Resistencia a={{ x: 20, y: 35 }} b={{ x: 200, y: 35 }} nombre="Serie" ohmios={f.ohmios_serie} material={`${material}-v${i}`} />
                  </svg>
                  <small>{codigo ? `Bandas: ${codigo.map((color, j) => `${j + 1}. ${color}`).join(' · ')}` : 'Sin código de dos cifras exacto'}</small>
                </>
              )}
            </div>
          )
        })}
      </div>
      <label>Zoom <select value={zoom} onChange={(e) => setZoom(Number(e.target.value))}>
        <option value="75">75 %</option><option value="100">100 %</option><option value="125">125 %</option>
      </select></label>
      <div className="circuito__scroll" role="region" aria-label="Banco de circuito virtual desplazable" tabIndex={0}>
        <svg width={ancho * zoom / 100} height={alto * zoom / 100} viewBox={`0 0 ${ancho} ${alto}`} role="img" aria-label={`Circuito virtual de ${estructura.n} nodos`}>
          <Materiales id={material} />
          <rect width={ancho} height={alto} rx="12" fill={`url(#${material}-perforaciones)`} />
          {estructura.enlaces.map((r, i) => pos[r.a] && pos[r.b] && (
            <g key={`e${i}`} data-enlace={r.nombre} data-a={r.a} data-b={r.b}>
              <Resistencia a={pos[r.a]} b={pos[r.b]} nombre={r.nombre} ohmios={r.ohmios} material={material} />
            </g>
          ))}
          {estructura.fugas.map((r, i) => {
            const p = pos[r.nodo]
            if (!p) return null
            const inicio = { x: p.x + 52, y: p.y + 20 }
            const fin = { x: inicio.x, y: p.y + 90 }
            return (
              <g key={`f${i}`} data-fuga={r.nombre} data-nodo-x={p.x} data-resistencia-x={inicio.x}>
                <path d={`M ${p.x} ${p.y} l 20 20 H ${inicio.x}`} fill="none" stroke={`url(#${material}-pata)`} strokeWidth="4" />
                <Pad {...inicio} />
                <Resistencia a={inicio} b={fin} nombre={r.nombre} ohmios={r.ohmios} material={material} />
                <g data-terminal="GND">
                  <Pad {...fin} />
                  <text x={fin.x} y={fin.y + 19} textAnchor="middle" className="circuito__terminal">GND</text>
                </g>
              </g>
            )
          })}
          {pos.map((p, i) => (
            <g key={i}>
              <Pad {...p} />
              <text x={p.x + 12} y={p.y - 8} className="circuito__terminal">Nodo {i}</text>
            </g>
          ))}
        </svg>
      </div>
    </section>
  )
}

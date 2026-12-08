import { useEffect, useRef } from 'react'
import {
  Chart,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  LogarithmicScale,
  PointElement,
  Tooltip,
} from 'chart.js'
import { COLOR_METODO, NOMBRE_METODO } from '../semaforo'
import { IconoDescarga } from './Iconos'
import type { ClaveMetodo, ResultadoComparacion } from '../tipos'

Chart.register(LineController, LineElement, PointElement, LinearScale, LogarithmicScale, Legend, Tooltip)

interface Props {
  series: ResultadoComparacion['series']
  seleccionado: ClaveMetodo
  tolerancia: number
  /** Título que se dibuja encima de la gráfica en el PNG exportado. */
  tituloPng?: string
  /** Nombre del archivo PNG; sin él no se muestra el botón de descarga. */
  nombrePng?: string
}

const ESCALA_PNG = 2

/**
 * Copia la gráfica sobre fondo blanco (el canvas de Chart.js es transparente),
 * con un título opcional, y la descarga como PNG.
 */
function descargarPng(grafica: Chart, nombre: string, titulo?: string) {
  const origen = grafica.canvas
  const margen = titulo ? 36 * ESCALA_PNG : 0
  const destino = document.createElement('canvas')
  destino.width = origen.width
  destino.height = origen.height + margen
  const ctx = destino.getContext('2d')
  if (!ctx) return
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, destino.width, destino.height)
  if (titulo) {
    ctx.fillStyle = '#111827'
    ctx.font = `600 ${15 * ESCALA_PNG}px system-ui, sans-serif`
    ctx.textBaseline = 'middle'
    ctx.fillText(titulo, 12 * ESCALA_PNG, margen / 2, destino.width - 24 * ESCALA_PNG)
  }
  ctx.drawImage(origen, 0, margen)
  const enlace = document.createElement('a')
  enlace.href = destino.toDataURL('image/png')
  enlace.download = nombre
  enlace.click()
}

/** Historial de cada método (máx |V^(k+1) − V^k|) en escala logarítmica; resalta el método elegido. */
export default function GraficaConvergencia({ series, seleccionado, tolerancia, tituloPng, nombrePng }: Props) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const grafica = useRef<Chart | null>(null)

  useEffect(() => {
    if (!lienzo.current) return
    const metodos = (Object.keys(series) as ClaveMetodo[]).sort((a, b) =>
      a === seleccionado ? 1 : b === seleccionado ? -1 : 0,
    )
    const maxX = Math.max(...metodos.map((m) => series[m].x.at(-1) ?? 1))
    const nueva = new Chart(lienzo.current, {
      type: 'line',
      data: {
        datasets: [
          ...metodos.map((m) => ({
            label: NOMBRE_METODO[m],
            data: series[m].x.map((x, i) => ({ x, y: series[m].y[i] })),
            borderColor: COLOR_METODO[m],
            backgroundColor: COLOR_METODO[m],
            borderWidth: m === seleccionado ? 3 : 1.6,
            pointRadius: m === seleccionado && series[m].x.length <= 80 ? 2.5 : 0,
            tension: 0,
          })),
          {
            label: `Tolerancia (${tolerancia.toExponential(0)})`,
            data: [
              { x: 1, y: tolerancia },
              { x: maxX, y: tolerancia },
            ],
            borderColor: '#6B7280',
            backgroundColor: '#6B7280',
            borderDash: [6, 4],
            borderWidth: 1.2,
            pointRadius: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        parsing: false,
        // Resolución mínima 2× para que el PNG exportado sea nítido en pantallas normales.
        devicePixelRatio: Math.max(window.devicePixelRatio || 1, ESCALA_PNG),
        interaction: { mode: 'nearest', intersect: false },
        scales: {
          x: { type: 'linear', min: 0, title: { display: true, text: 'Iteraciones' } },
          y: {
            type: 'logarithmic',
            title: { display: true, text: 'Variación máx. |ΔV| (V)' },
            ticks: { callback: (v) => Number(v).toExponential(0) },
          },
        },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 14 } },
          tooltip: {
            callbacks: {
              label: (c) => `${c.dataset.label}: ${Number(c.parsed.y).toExponential(2)} (it. ${c.parsed.x})`,
            },
          },
        },
      },
    })
    grafica.current = nueva
    return () => {
      nueva.destroy()
      grafica.current = null
    }
  }, [series, seleccionado, tolerancia])

  return (
    <>
      <div className="grafica">
        <canvas ref={lienzo} aria-label="Curvas de convergencia de los cuatro métodos en escala logarítmica" />
      </div>
      {nombrePng && (
        <button
          className="boton boton--secundario grafica__descarga"
          onClick={() => grafica.current && descargarPng(grafica.current, nombrePng, tituloPng)}
        >
          <IconoDescarga /> Descargar PNG
        </button>
      )}
    </>
  )
}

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
import type { ClaveMetodo, ResultadoComparacion } from '../tipos'

Chart.register(LineController, LineElement, PointElement, LinearScale, LogarithmicScale, Legend, Tooltip)

interface Props {
  series: ResultadoComparacion['series']
  seleccionado: ClaveMetodo
  tolerancia: number
}

/** Historial de cada método (máx |V^(k+1) − V^k|) en escala logarítmica; resalta el método elegido. */
export default function GraficaConvergencia({ series, seleccionado, tolerancia }: Props) {
  const lienzo = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    if (!lienzo.current) return
    const metodos = (Object.keys(series) as ClaveMetodo[]).sort((a, b) =>
      a === seleccionado ? 1 : b === seleccionado ? -1 : 0,
    )
    const maxX = Math.max(...metodos.map((m) => series[m].x.at(-1) ?? 1))
    const grafica = new Chart(lienzo.current, {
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
    return () => grafica.destroy()
  }, [series, seleccionado, tolerancia])

  return (
    <div className="grafica">
      <canvas ref={lienzo} aria-label="Curvas de convergencia de los cuatro métodos en escala logarítmica" />
    </div>
  )
}

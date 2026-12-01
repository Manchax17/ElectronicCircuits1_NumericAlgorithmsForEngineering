import { COLORES, estadoSemaforo, porcentajeLimite } from '../semaforo'

interface Props {
  trayectoria: { iteracion: number; potenciales: number[] }[]
  indice: number
  onCambiar: (indice: number) => void
  limite: number
}

/** Control "Paso a paso": recorre los potenciales guardados por iteración y los muestra por nodo (0-based). */
export default function PasoAPaso({ trayectoria, indice, onCambiar, limite }: Props) {
  const paso = trayectoria[indice]
  const ultimo = trayectoria.length - 1

  return (
    <div className="paso">
      <div className="paso__control">
        <h3>Paso a paso: Iteración {paso.iteracion}</h3>
        <input
          type="range"
          min={0}
          max={ultimo}
          value={indice}
          onChange={(e) => onCambiar(Number(e.target.value))}
          aria-label="Iteración mostrada"
        />
        <output className="paso__numero">{paso.iteracion}</output>
      </div>
      <div className="paso__tabla">
        <div className="paso__titulo">Voltajes calculados en la Iteración {paso.iteracion}</div>
        <div className="paso__celdas">
          {paso.potenciales.map((v, i) => (
            <div key={i} className="paso__celda">
              <span>Nodo {i}</span>
              <strong style={{ borderBottomColor: COLORES[estadoSemaforo(porcentajeLimite(v, limite))] }}>
                {v.toFixed(3)}
              </strong>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

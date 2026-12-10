import { useMemo, useState } from 'react'
import {
  aplicacionNodo,
  contarNoNulos,
  derivarEcuacion,
  dispersion,
  formulaMetodo,
  formulaNodal,
  formatearMili,
  formatearMiliamperios,
  formatearNumero,
  formatearOhmios,
  formatearVoltios,
  paginaDeNodos,
  type DerivacionNodal,
  type ElementoNodo,
} from '../ecuacionNodo'
import { NOMBRE_METODO } from '../semaforo'
import type { ClaveMetodo, Estructura } from '../tipos'

const TAMANO_PAGINA = 20

const TIPO_ELEMENTO: Record<ElementoNodo['tipo'], string> = {
  enlace: 'Resistencia entre nodos',
  fuga: 'Fuga a tierra',
  fuente: 'Fuente de tensión',
}

interface Props {
  estructura: Estructura
  metodo: ClaveMetodo
  /** ω efectivo del resultado (sólo SOR y SSOR). */
  omega: number | null
  /** Vector x de la iteración mostrada o la solución final. */
  potenciales: number[] | null
  /** Iteración de la que sale `potenciales`; `null` = solución final. */
  iteracion: number | null
  /** `true` si la simulación trae la traza por iteración (mallas de hasta 100 nodos). */
  hayTrayectoria: boolean
}

/**
 * Explicación desplegable de cómo se arma la ecuación nodal del nodo elegido y
 * cómo la aplica el método iterativo (§S1, S2). Muestra una sola ecuación:
 * el selector de nodos va paginado para que la malla de 50×50 no se renderice
 * entera.
 */
export default function EcuacionNodo({
  estructura,
  metodo,
  omega,
  potenciales,
  iteracion,
  hayTrayectoria,
}: Props) {
  const porDefecto =
    estructura.nodo_falla !== null && estructura.nodo_falla >= 0 && estructura.nodo_falla < estructura.n
      ? estructura.nodo_falla
      : 0
  const [abierto, setAbierto] = useState(false)
  const [elegido, setElegido] = useState<number | null>(null)
  // La página inicial es la del nodo que se muestra, para que el botón activo se vea.
  const [pagina, setPagina] = useState(() => Math.floor(porDefecto / TAMANO_PAGINA))

  const nodo = elegido === null || elegido >= estructura.n ? porDefecto : elegido
  const pag = paginaDeNodos(estructura.n, pagina, TAMANO_PAGINA)
  const derivacion = useMemo(
    () => (abierto ? derivarEcuacion(estructura, nodo) : null),
    [abierto, estructura, nodo],
  )
  const resumenDispersion = useMemo(() => {
    const nnz = contarNoNulos(estructura.ecuaciones)
    return { nnz, porcentaje: dispersion(nnz, estructura.n) }
  }, [estructura])

  /** Cambia de página y selecciona su primer nodo, para que la ecuación mostrada sea la visible. */
  const irAPagina = (nueva: number) => {
    const destino = paginaDeNodos(estructura.n, nueva, TAMANO_PAGINA)
    setPagina(destino.pagina)
    setElegido(destino.desde)
  }

  return (
    <details className="ecuacion" onToggle={(evento) => setAbierto(evento.currentTarget.open)}>
      <summary className="ecuacion__resumen">
        Ecuación nodal de un nodo: de la netlist al sistema G·V = b
      </summary>
      {abierto && derivacion && (
        <div className="ecuacion__cuerpo">
          <div className="ecuacion__selector">
            <div className="ecuacion__paginado">
              <button
                className="boton boton--secundario"
                onClick={() => irAPagina(pag.pagina - 1)}
                disabled={pag.pagina === 0}
              >
                Anterior
              </button>
              <span>
                Nodos {pag.desde}–{pag.hasta - 1} de {pag.total} · página {pag.pagina + 1} de{' '}
                {pag.totalPaginas}
              </span>
              <button
                className="boton boton--secundario"
                onClick={() => irAPagina(pag.pagina + 1)}
                disabled={pag.pagina >= pag.totalPaginas - 1}
              >
                Siguiente
              </button>
            </div>
            <div className="ecuacion__nodos">
              {pag.indices.map((indice) => (
                <button
                  key={indice}
                  className={`ecuacion__nodo${indice === nodo ? ' es-activo' : ''}`}
                  aria-pressed={indice === nodo}
                  onClick={() => setElegido(indice)}
                >
                  Nodo {indice}
                </button>
              ))}
            </div>
          </div>

          <EtapaElementos derivacion={derivacion} />
          <EtapaKirchhoff derivacion={derivacion} />
          <EtapaResistencias derivacion={derivacion} />
          <EtapaAgrupacion derivacion={derivacion} />
          <EtapaFila derivacion={derivacion} />
          <EtapaMetodo
            derivacion={derivacion}
            metodo={metodo}
            omega={omega}
            potenciales={potenciales}
            iteracion={iteracion}
            hayTrayectoria={hayTrayectoria}
          />
          <section className="ecuacion__etapa">
            <h4>7. Dispersión del sistema</h4>
            <p>
              La matriz es {estructura.n}×{estructura.n} = {estructura.n ** 2} casillas y tiene{' '}
              {resumenDispersion.nnz} coeficientes no nulos (la diagonal y los acoplamientos de todas
              las filas).
            </p>
            <p>
              <code>
                100 × (1 − {resumenDispersion.nnz}/{estructura.n}²) ={' '}
                {formatearNumero(resumenDispersion.porcentaje)} % de ceros
              </code>
            </p>
            <p className="ecuacion__nota">
              Esta vista arma sólo la ecuación del nodo elegido y consulta su fila: la matriz densa no
              se construye ni se dibuja.
            </p>
          </section>
        </div>
      )}
    </details>
  )
}

/** 1. Resistencias, fugas y fuentes que tocan el nodo, con su línea de la netlist. */
function EtapaElementos({ derivacion }: { derivacion: DerivacionNodal }) {
  return (
    <section className="ecuacion__etapa">
      <h4>1. Elementos que tocan el nodo {derivacion.nodo}</h4>
      <p className="ecuacion__nota">
        Sólo los elementos de la netlist que inciden en este nodo; el número de línea remite al texto
        de entrada.
      </p>
      <table className="ecuacion__tabla">
        <thead>
          <tr>
            <th>Elemento</th>
            <th>Tipo</th>
            <th>Nodo vecino</th>
            <th>R</th>
            <th>Línea</th>
          </tr>
        </thead>
        <tbody>
          {derivacion.elementos.length === 0 && (
            <tr>
              <td colSpan={5}>Ningún elemento de la netlist toca este nodo.</td>
            </tr>
          )}
          {derivacion.elementos.map((elemento, i) => (
            <tr key={`${elemento.nombre}-${i}`}>
              <td>{elemento.nombre}</td>
              <td>{TIPO_ELEMENTO[elemento.tipo]}</td>
              <td>{elemento.vecino === null ? 'tierra (GND)' : elemento.vecino}</td>
              <td>{formatearOhmios(elemento.ohmios)}</td>
              <td>{elemento.linea}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

/** 2. Ley de corrientes de Kirchhoff con las conductancias del backend. */
function EtapaKirchhoff({ derivacion }: { derivacion: DerivacionNodal }) {
  const nodo = derivacion.nodo
  const fugas = derivacion.elementos.filter((elemento) => elemento.tipo === 'fuga')
  const fuentes = derivacion.elementos.filter((elemento) => elemento.tipo === 'fuente')
  return (
    <section className="ecuacion__etapa">
      <h4>2. Ley de corrientes de Kirchhoff</h4>
      <p>
        La suma de las corrientes que salen del nodo {nodo} es cero. Cada acoplamiento aporta{' '}
        <code>g·(V{nodo} − V_vecino)</code> con la conductancia que entrega el backend:
      </p>
      <ul className="ecuacion__lista">
        {derivacion.conductancias.slice(1).map((conductancia) => (
          <li key={conductancia.nodo}>
            <code>
              {formatearMili(conductancia.g_mS)}·(V{nodo} − V{conductancia.nodo})
            </code>{' '}
            por {conductancia.nombres.length > 0 ? conductancia.nombres.join(' + ') : 'los enlaces al nodo ' + conductancia.nodo}
            {conductancia.agrupado &&
              ` (${conductancia.nombres.length} enlaces en paralelo entre los mismos dos nodos: la suma se informa junta)`}
          </li>
        ))}
        {fugas.map((fuga, i) => (
          <li key={`fuga-${i}`}>
            <code>V{nodo}/R</code> hacia tierra por {fuga.nombre} ({formatearOhmios(fuga.ohmios)})
          </li>
        ))}
        {fuentes.map((fuente, i) => (
          <li key={`fuente-${i}`}>
            <code>(V{nodo} − V_f)/R</code> por {fuente.nombre} ({formatearVoltios(fuente.voltios)} con{' '}
            {formatearOhmios(fuente.ohmiosSerie)} en serie)
          </li>
        ))}
      </ul>
      <p className="ecuacion__nota">
        La fuga y la resistencia en serie de la fuente entran en la diagonal; cuando la fuente está
        en el nodo, el backend lleva su aporte al término independiente <code>b</code>.
      </p>
    </section>
  )
}

/** 3. Tabla R ↔ G con los valores en mS del sistema. */
function EtapaResistencias({ derivacion }: { derivacion: DerivacionNodal }) {
  const nodo = derivacion.nodo
  const enlacesDe = (vecino: number) =>
    derivacion.elementos.filter((elemento) => elemento.tipo === 'enlace' && elemento.vecino === vecino)
  const fuga = derivacion.elementos.find((elemento) => elemento.tipo === 'fuga')
  const fuente = derivacion.elementos.find((elemento) => elemento.tipo === 'fuente')
  const aportesDiagonal = [
    fuga && `${fuga.nombre} (fuga) ${formatearOhmios(fuga.ohmios)}`,
    fuente && `${fuente.nombre} (serie) ${formatearOhmios(fuente.ohmiosSerie)}`,
  ].filter((texto): texto is string => Boolean(texto))

  return (
    <section className="ecuacion__etapa">
      <h4>3. De resistencia a conductancia</h4>
      <table className="ecuacion__tabla">
        <thead>
          <tr>
            <th>Elemento</th>
            <th>R</th>
            <th>G en el sistema</th>
          </tr>
        </thead>
        <tbody>
          {derivacion.conductancias.slice(1).map((conductancia) => {
            const enlaces = conductancia.nodo === null ? [] : enlacesDe(conductancia.nodo)
            return (
              <tr key={conductancia.nodo}>
                <td>
                  {enlaces.length > 0
                    ? enlaces.map((enlace) => enlace.nombre).join(' ∥ ')
                    : `acoplamiento con el nodo ${conductancia.nodo}`}
                  {conductancia.agrupado && ' (en paralelo)'}
                </td>
                <td>{enlaces.map((enlace) => formatearOhmios(enlace.ohmios)).join(' ∥ ') || '—'}</td>
                <td>{formatearMili(conductancia.g_mS)}</td>
              </tr>
            )
          })}
          <tr>
            <td>Diagonal del nodo {nodo}{aportesDiagonal.length > 0 && `: ${aportesDiagonal.join(', ')}`}</td>
            <td>—</td>
            <td>{formatearMili(derivacion.diagonal_mS)}</td>
          </tr>
        </tbody>
      </table>
      <p className="ecuacion__nota">
        El backend entrega la conductancia ya agrupada por término y en la diagonal; por eso cada fila
        muestra las resistencias que la forman y el valor en mS del sistema, sin recalcularlo acá.
      </p>
    </section>
  )
}

/** 4. Agrupación de coeficientes: diagonal positiva y acoplamientos negativos. */
function EtapaAgrupacion({ derivacion }: { derivacion: DerivacionNodal }) {
  return (
    <section className="ecuacion__etapa">
      <h4>4. Agrupación de coeficientes</h4>
      <ul className="ecuacion__lista">
        <li>
          <code>{formatearMili(derivacion.diagonal_mS)}</code> queda en la diagonal: es la suma de
          todo lo que sale del nodo {derivacion.nodo}.
        </li>
        {derivacion.conductancias.slice(1).map((conductancia) => (
          <li key={conductancia.nodo}>
            <code>
              {formatearNumero(conductancia.g_mS)}·V{conductancia.nodo}
            </code>{' '}
            es el acoplamiento con el nodo {conductancia.nodo}
            {conductancia.agrupado &&
              `: agrupa ${conductancia.nombres.length} enlaces en paralelo (${conductancia.nombres.join(', ')})`}
          </li>
        ))}
      </ul>
      <p>
        Con esos coeficientes la ecuación queda: <code>{formulaNodal(derivacion)}</code>
      </p>
    </section>
  )
}

/** 5. La misma ecuación como fila de A y término b. */
function EtapaFila({ derivacion }: { derivacion: DerivacionNodal }) {
  const nodo = derivacion.nodo
  return (
    <section className="ecuacion__etapa">
      <h4>5. La fila de A y el término b</h4>
      <p className="ecuacion__nota">
        Los coeficientes no nulos de la fila {nodo}; el resto de la fila es cero.
      </p>
      <ul className="ecuacion__lista">
        <li>
          <code>
            A[{nodo}][{nodo}] = {formatearNumero(derivacion.diagonal_mS)}
          </code>{' '}
          (diagonal, en mS)
        </li>
        {derivacion.conductancias.slice(1).map((conductancia) => (
          <li key={conductancia.nodo}>
            <code>
              A[{nodo}][{conductancia.nodo}] = {formatearNumero(conductancia.g_mS)}
            </code>{' '}
            (mS)
          </li>
        ))}
      </ul>
      <p>
        <code>
          b[{nodo}] = {formatearMiliamperios(derivacion.b_mA)}
        </code>
      </p>
    </section>
  )
}

/** 6. Fórmula del método y su aplicación sobre este nodo con el vector mostrado. */
function EtapaMetodo({
  derivacion,
  metodo,
  omega,
  potenciales,
  iteracion,
  hayTrayectoria,
}: {
  derivacion: DerivacionNodal
  metodo: ClaveMetodo
  omega: number | null
  potenciales: number[] | null
  iteracion: number | null
  hayTrayectoria: boolean
}) {
  const aplicacion = potenciales ? aplicacionNodo(derivacion, potenciales, metodo, omega) : null
  return (
    <section className="ecuacion__etapa">
      <h4>6. Cómo la resuelve {NOMBRE_METODO[metodo]}</h4>
      <p className="ecuacion__nota">
        El método recorre la fila de cada nodo y actualiza su potencial; no necesita la matriz densa.
      </p>
      <pre className="ecuacion__formula">{formulaMetodo(metodo, omega)}</pre>
      {hayTrayectoria ? (
        <p className="ecuacion__nota">
          El vector x que se usa abajo es el de la iteración {iteracion ?? 0}, el mismo que muestra el
          Paso a paso.
        </p>
      ) : (
        <p className="aviso aviso--info">
          Esta malla no guarda la traza por iteración (el paso a paso se guarda sólo hasta 100 nodos):
          lo que sigue usa la solución final del método, no una iteración intermedia.
        </p>
      )}
      {aplicacion ? (
        <>
          <p>
            Con el vector {hayTrayectoria ? `de la iteración ${iteracion ?? 0}` : 'final'}:{' '}
            <code>
              V{derivacion.nodo} = {formatearVoltios(aplicacion.valorActual)}
            </code>
            , vecinos{' '}
            {aplicacion.acoplamientos
              .map((acoplamiento) => `V${acoplamiento.nodo} = ${formatearVoltios(acoplamiento.potencial)}`)
              .join(', ')}
            .
          </p>
          <ul className="ecuacion__lista">
            {aplicacion.acoplamientos.map((acoplamiento) => (
              <li key={acoplamiento.nodo}>
                <code>
                  {formatearNumero(acoplamiento.g_mS)}·{formatearNumero(acoplamiento.potencial)} ={' '}
                  {formatearNumero(acoplamiento.producto)}
                </code>{' '}
                mA
              </li>
            ))}
          </ul>
          <p>
            <code>{aplicacion.expresion}</code>
          </p>
          <p className="ecuacion__nota">
            Residuo con ese vector: b − Σ g·V = {formatearNumero(aplicacion.residuo)} mA.
            {(metodo === 'gauss_seidel' || metodo === 'ssor') &&
              ' En el barrido real los vecinos ya actualizados en la misma iteración aportan su valor nuevo; acá se usa el vector mostrado tal como está.'}
          </p>
        </>
      ) : (
        <p className="aviso aviso--info">
          No hay un vector x completo para este nodo con el método elegido, así que la fórmula no se
          evalúa con valores concretos.
        </p>
      )}
    </section>
  )
}

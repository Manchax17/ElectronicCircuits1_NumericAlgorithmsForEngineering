import { useMemo, useState } from 'react'
import {
  UMBRAL_MATRIZ_DENSA,
  admiteMatrizDensa,
  contarNoNulos,
  construirSistema,
  dispersion,
  etiquetaSimbolica,
  formulaFila,
  formatearMili,
  formatearNumero,
  formatearVoltios,
  paginaDeNodos,
  type FilaSistema,
} from '../ecuacionNodo'
import type { Estructura } from '../tipos'

const FILAS_POR_PAGINA = 20

interface Props {
  estructura: Estructura
  /** Vector x de la iteración mostrada o la solución final. */
  potenciales: number[] | null
  /** Iteración de la que sale `potenciales`; `null` = solución final. */
  iteracion: number | null
}

/**
 * El sistema Ax = b completo (§S2). Con pocos nodos se muestra la matriz y los
 * vectores enteros; con mallas grandes se consulta la matriz dispersa fila por
 * fila, paginada, sin materializarla (§S4).
 */
export default function SistemaEcuaciones({ estructura, potenciales, iteracion }: Props) {
  const [abierto, setAbierto] = useState(false)
  return (
    <details className="sistema" onToggle={(evento) => setAbierto(evento.currentTarget.open)}>
      <summary className="sistema__resumen">
        Sistema completo A·x = b: ecuaciones, matriz de coeficientes y vectores
      </summary>
      {abierto &&
        (admiteMatrizDensa(estructura.n) ? (
          <SistemaDenso estructura={estructura} potenciales={potenciales} iteracion={iteracion} />
        ) : (
          <SistemaDisperso estructura={estructura} />
        ))}
    </details>
  )
}

/** Coeficiente de A en (fila, columna): diagonal, acoplamiento o `null` si es cero. */
function coeficiente(fila: FilaSistema, columna: number): number | null {
  if (columna === fila.nodo) return fila.diagonal_mS
  const termino = fila.terminos.find((candidato) => candidato.nodo === columna)
  return termino ? termino.g_mS : null
}

/** Modo matriz completa: se usa sólo cuando n ≤ UMBRAL_MATRIZ_DENSA. */
function SistemaDenso({ estructura, potenciales, iteracion }: Props) {
  const sistema = useMemo(() => construirSistema(estructura), [estructura])
  return (
    <div className="sistema__cuerpo">
      <section className="sistema__etapa">
        <h4>1. Conjunto completo de ecuaciones nodales</h4>
        <p className="sistema__nota">
          Una línea por nodo, armada desde los coeficientes del backend: G en mS y b en mA.
        </p>
        <ul className="sistema__lista">
          {sistema.ecuaciones.map((fila) => (
            <li key={fila.nodo}>
              <code>{formulaFila(fila)}</code>
            </li>
          ))}
        </ul>
      </section>

      <section className="sistema__etapa">
        <h4>2. Matriz A: coeficientes en mS</h4>
        <p className="sistema__nota">
          Diagonal y acoplamientos de cada fila. Las casillas fuera de la diagonal sin acoplamiento
          son cero (·). La matriz se dibuja entera porque n = {sistema.n} ≤ {UMBRAL_MATRIZ_DENSA}.
        </p>
        <div className="sistema__desplazable">
          <table className="sistema__matriz">
            <thead>
              <tr>
                <th>fila \ columna</th>
                {sistema.ecuaciones.map((columna) => (
                  <th key={columna.nodo}>{etiquetaSimbolica(columna.nodo)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sistema.ecuaciones.map((fila) => (
                <tr key={fila.nodo}>
                  <th scope="row">{etiquetaSimbolica(fila.nodo)}</th>
                  {sistema.ecuaciones.map((columna) => {
                    const valor = coeficiente(fila, columna.nodo)
                    return (
                      <td key={columna.nodo} className={valor === null ? 'es-cero' : undefined}>
                        {valor === null ? '·' : formatearNumero(valor)}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="sistema__etapa">
        <h4>3. Vector b: términos independientes en mA</h4>
        <table className="sistema__vector">
          <thead>
            <tr>
              <th>fila</th>
              <th>b (mA)</th>
            </tr>
          </thead>
          <tbody>
            {sistema.ecuaciones.map((fila) => (
              <tr key={fila.nodo}>
                <th scope="row">{etiquetaSimbolica(fila.nodo)}</th>
                <td>{formatearNumero(fila.b_mA)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="sistema__etapa">
        <h4>4. Vector x: incógnitas y valores calculados</h4>
        <p className="sistema__nota">
          {potenciales === null
            ? 'Todavía no hay un vector x calculado para mostrar.'
            : iteracion === null
              ? 'Valores de la solución final del método, en V.'
              : `Valores de la iteración ${iteracion}, los mismos que muestra el Paso a paso, en V.`}
        </p>
        <table className="sistema__vector">
          <thead>
            <tr>
              <th>incógnita</th>
              <th>valor calculado</th>
            </tr>
          </thead>
          <tbody>
            {sistema.ecuaciones.map((fila) => (
              <tr key={fila.nodo}>
                <th scope="row">{etiquetaSimbolica(fila.nodo)}</th>
                <td>{formatearVoltios(potenciales ? potenciales[fila.nodo] : null)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="sistema__etapa">
        <h4>5. El sistema en una línea</h4>
        <p>
          <code>A·x = b</code> — A es {sistema.n}×{sistema.n} con {sistema.nnz} coeficientes no nulos
          ({formatearNumero(sistema.dispersion)} % de ceros), x = [V0 … V{sistema.n - 1}]ᵀ en V y b =
          [b0 … b{sistema.n - 1}]ᵀ en mA.
        </p>
      </section>
    </div>
  )
}

/** Modo disperso: la matriz no se materializa, se consultan las filas de la página. */
function SistemaDisperso({ estructura }: { estructura: Estructura }) {
  const [pagina, setPagina] = useState(0)
  const nnz = useMemo(() => contarNoNulos(estructura.ecuaciones), [estructura])
  const porcentaje = dispersion(nnz, estructura.n)
  const pag = paginaDeNodos(estructura.n, pagina, FILAS_POR_PAGINA)
  const filas = pag.indices.map((indice) => estructura.ecuaciones[indice])
  return (
    <div className="sistema__cuerpo">
      <section className="sistema__etapa">
        <h4>1. Resumen del sistema disperso</h4>
        <ul className="sistema__lista">
          <li>
            Nodos: <code>n = {estructura.n}</code>
          </li>
          <li>
            Coeficientes no nulos: <code>nnz = {nnz}</code> (la diagonal y los acoplamientos)
          </li>
          <li>
            Casillas de la matriz densa: <code>n² = {estructura.n ** 2}</code>
          </li>
          <li>
            Dispersión: <code>100 × (1 − {nnz}/{estructura.n}²) = {formatearNumero(porcentaje)} %</code>{' '}
            de ceros
          </li>
        </ul>
      </section>

      <section className="sistema__etapa">
        <h4>2. Filas de A y término b</h4>
        <div className="sistema__paginado">
          <button
            className="boton boton--secundario"
            onClick={() => setPagina(pag.pagina - 1)}
            disabled={pag.pagina === 0}
          >
            Anterior
          </button>
          <span>
            Filas {pag.desde}–{pag.hasta - 1} de {pag.total} · página {pag.pagina + 1} de{' '}
            {pag.totalPaginas}
          </span>
          <button
            className="boton boton--secundario"
            onClick={() => setPagina(pag.pagina + 1)}
            disabled={pag.pagina >= pag.totalPaginas - 1}
          >
            Siguiente
          </button>
        </div>
        <div className="sistema__desplazable">
          <table className="sistema__tabla">
            <thead>
              <tr>
                <th>Fila</th>
                <th>Diagonal (mS)</th>
                <th>Coeficientes no nulos</th>
                <th>b (mA)</th>
              </tr>
            </thead>
            <tbody>
              {filas.map((fila, i) => (
                <tr key={pag.indices[i]}>
                  <th scope="row">{fila.nodo}</th>
                  <td>{formatearMili(fila.diagonal_mS)}</td>
                  <td>{fila.terminos.map((t) => `${t.nodo}: ${formatearNumero(t.g_mS)}`).join(' · ')}</td>
                  <td>{formatearNumero(fila.b_mA)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="sistema__nota">
          Se muestran {filas.length} de {estructura.n} filas. La matriz densa no se materializa: son{' '}
          {estructura.n ** 2} casillas frente a {nnz} coeficientes no nulos, y el método iterativo
          sólo necesita recorrer la fila de cada nodo. Por eso esta vista se consulta página por
          página en lugar de dibujar la matriz completa.
        </p>
      </section>
    </div>
  )
}

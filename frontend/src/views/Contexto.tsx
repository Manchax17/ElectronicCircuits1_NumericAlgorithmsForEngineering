import { IconoCheck } from '../components/Iconos'

interface Props {
  onComenzar: () => void
}

/** Vista de contexto: el fenómeno físico, la norma IEEE Std 80, la industria y el enfoque del proyecto. */
export default function Contexto({ onComenzar }: Props) {
  return (
    <main className="pagina contexto">
      <header className="contexto__titulo">
        <h1>El Fenómeno de la Puesta a Tierra</h1>
        <p>Documentación técnica del problema físico e industrial</p>
      </header>

      <section className="seccion">
        <h2 className="seccion__banda">1. Física y Peligro</h2>
        <div className="seccion__dos">
          <div className="texto">
            <p>
              La puesta a tierra es un sistema fundamental en la ingeniería eléctrica, diseñado para disipar las
              corrientes de falla y limitar las tensiones peligrosas en superficies y equipos. Sin una adecuada puesta a
              tierra, pueden presentarse tensiones de paso y de toque que representan un riesgo grave para la vida
              humana.
            </p>
            <p>
              La <strong>tensión de paso</strong> es la diferencia de potencial entre dos puntos del terreno separados
              por la distancia de un paso humano (≈ 1 m), mientras que la <strong>tensión de toque</strong> aparece al
              entrar en contacto con una estructura metálica energizada mientras se está de pie sobre el terreno.
            </p>
          </div>
          <div className="ilustraciones">
            <figure className="ilustracion">
              <figcaption>Tensión de Paso</figcaption>
              <IlustracionPaso />
            </figure>
            <figure className="ilustracion">
              <figcaption>Tensión de Toque</figcaption>
              <IlustracionToque />
            </figure>
          </div>
        </div>
      </section>

      <section className="seccion">
        <h2 className="seccion__banda">2. IEEE Std 80</h2>
        <div className="seccion__dos">
          <p className="texto">
            La norma IEEE Std 80 proporciona los lineamientos para el diseño y análisis de sistemas de puesta a tierra
            en subestaciones, estableciendo criterios de seguridad basados en la resistividad del terreno, la capa
            superficial y el tiempo de despeje de la falla. Para una persona de 50 kg, las tensiones máximas tolerables
            son:
          </p>
          <div className="formula">
            <div className="formula__ecuacion">
              E<sub>toque</sub> = (1000 + 1.5·C<sub>s</sub>·ρ<sub>s</sub>) ·{' '}
              <span className="fraccion">
                <span>0.116</span>
                <span>√t<sub>s</sub></span>
              </span>
            </div>
            <div className="formula__ecuacion">
              E<sub>paso</sub> = (1000 + 6·C<sub>s</sub>·ρ<sub>s</sub>) ·{' '}
              <span className="fraccion">
                <span>0.116</span>
                <span>√t<sub>s</sub></span>
              </span>
            </div>
            <p>Donde:</p>
            <ul>
              <li>
                <em>E</em>: tensión máxima tolerable (V)
              </li>
              <li>
                <em>C<sub>s</sub></em>: factor de reducción por la capa superficial
              </li>
              <li>
                <em>ρ<sub>s</sub></em>: resistividad de la capa superficial (Ω·m)
              </li>
              <li>
                <em>t<sub>s</sub></em>: tiempo de despeje de la falla (s)
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section className="seccion">
        <h2 className="seccion__banda">3. La Industria</h2>
        <div className="seccion__dos">
          <div className="texto">
            <p>
              En la industria, el análisis de la puesta a tierra se realiza con herramientas especializadas como{' '}
              <strong>CDEGS</strong> y <strong>ETAP</strong>, que permiten modelar sistemas complejos, evaluar riesgos y
              optimizar diseños. Estas plataformas utilizan métodos numéricos avanzados, como el método de elementos de
              frontera y el método de elementos finitos, para simular el comportamiento del sistema en condiciones
              reales de operación.
            </p>
            <p>
              Además, en campo se emplean instrumentos como telurómetros y multímetros para validar el diseño y medir la
              resistencia de puesta a tierra. En este proyecto, la malla 3×3 se arma en Tinkercad, un simulador de
              circuitos, y sus lecturas se contrastan con la simulación de GroundSafe: es una validación cruzada entre
              simuladores, no una medición en campo.
            </p>
          </div>
          <figure className="ilustracion ilustracion--ancha">
            <IlustracionSubestacion />
          </figure>
        </div>
      </section>

      <section className="seccion">
        <h2 className="seccion__banda">4. Nuestro Enfoque</h2>
        <div className="seccion__dos">
          <p className="texto">
            GroundSafe Analytics implementa los métodos iterativos <strong>Jacobi, Gauss-Seidel, SOR y SSOR</strong> para
            resolver el sistema de ecuaciones <strong>G · V = I</strong>, donde <strong>G</strong> es la matriz de
            conductancias, <strong>V</strong> el vector de potenciales e <strong>I</strong> el vector de corrientes
            inyectadas. Con estos métodos se obtiene la distribución de potencial en la malla y se evalúa el riesgo
            mediante un mapa de calor con semáforo de seguridad.
          </p>
          <ul className="lista-check">
            <li>
              <IconoCheck /> Resolución eficiente con métodos iterativos (Jacobi, Gauss-Seidel, SOR y SSOR).
            </li>
            <li>
              <IconoCheck /> Evaluación de riesgo mediante mapas de calor.
            </li>
            <li>
              <IconoCheck /> Criterios de seguridad basados en IEEE Std 80.
            </li>
            <li>
              <IconoCheck /> Mayor seguridad para las personas y los activos.
            </li>
          </ul>
        </div>
        <button className="boton boton--iniciar" onClick={onComenzar}>
          Comenzar una simulación
        </button>
      </section>
    </main>
  )
}

function Persona({ x, y, brazo }: { x: number; y: number; brazo: 'paso' | 'toque' }) {
  return (
    <g transform={`translate(${x} ${y})`} stroke="#4B5563" strokeWidth="5" strokeLinecap="round" fill="none">
      <path d="M-11-75a11 9 0 0 1 22 0z" fill="#fff" strokeWidth="2.5" />
      <circle cx="0" cy="-66" r="9" fill="#E5E7EB" strokeWidth="2.5" />
      <path d="M0-56v34" strokeWidth="9" stroke="#9CA3AF" />
      {brazo === 'paso' ? (
        <>
          <path d="M0-50l-12 18M0-50l12 16" />
          <path d="M0-22l-14 22M0-22l14 22" stroke="#6B7280" strokeWidth="6" />
        </>
      ) : (
        <>
          <path d="M0-50l26-2" />
          <path d="M0-50l-8 20" />
          <path d="M0-22l-6 22M0-22l6 22" stroke="#6B7280" strokeWidth="6" />
        </>
      )}
    </g>
  )
}

function Suelo({ ancho }: { ancho: number }) {
  return (
    <g>
      <line x1="0" y1="150" x2={ancho} y2="150" stroke="#374151" strokeWidth="2" />
      {Array.from({ length: Math.floor(ancho / 12) }, (_, i) => (
        <line key={i} x1={i * 12} y1="160" x2={i * 12 + 10} y2="150" stroke="#9CA3AF" strokeWidth="1.5" />
      ))}
      <g stroke="#374151" strokeWidth="2">
        <line x1="20" y1="150" x2="20" y2="172" />
        <line x1="8" y1="172" x2="32" y2="172" />
        <line x1="12" y1="177" x2="28" y2="177" />
        <line x1="16" y1="182" x2="24" y2="182" />
      </g>
    </g>
  )
}

function IlustracionPaso() {
  return (
    <svg viewBox="0 0 240 200" role="img" aria-label="Persona caminando sobre terreno energizado">
      <Suelo ancho={240} />
      {[24, 38, 52].map((r) => (
        <path key={r} d={`M${120 - r * 1.6} 150 A ${r * 1.6} ${r} 0 0 0 ${120 + r * 1.6} 150`} stroke="#EF4444" strokeDasharray="5 4" fill="none" strokeWidth="1.6" />
      ))}
      <Persona x={120} y={150} brazo="paso" />
      <g stroke="#111827" strokeWidth="1.6">
        <line x1="100" y1="185" x2="140" y2="185" />
        <line x1="100" y1="179" x2="100" y2="191" />
        <line x1="140" y1="179" x2="140" y2="191" />
      </g>
      <text x="120" y="198" textAnchor="middle" fontSize="12">d ≈ 1 m</text>
    </svg>
  )
}

function IlustracionToque() {
  return (
    <svg viewBox="0 0 240 200" role="img" aria-label="Persona tocando una estructura energizada">
      <Suelo ancho={240} />
      <g stroke="#4B5563" strokeWidth="3" fill="none">
        <path d="M170 150V20h34v130M170 20l34 32M204 20l-34 32M170 52l34 32M204 52l-34 32M170 84l34 32M204 84l-34 32M170 116l34 34M204 116l-34 34" />
      </g>
      <Persona x={120} y={150} brazo="toque" />
      <path d="M152 78l-8 12h8l-6 12" stroke="#EF4444" strokeWidth="2.5" fill="none" />
      <path d="M160 92l-6 10h6l-4 10" stroke="#EF4444" strokeWidth="2.5" fill="none" />
    </svg>
  )
}

function IlustracionSubestacion() {
  return (
    <svg viewBox="0 0 420 220" role="img" aria-label="Malla de puesta a tierra bajo una subestación y medición con telurómetro">
      <rect x="0" y="0" width="420" height="220" fill="#F3F4F6" />
      <g stroke="#6B7280" strokeWidth="3" fill="none">
        {[60, 160, 260, 360].map((x) => (
          <g key={x}>
            <path d={`M${x} 120V40M${x - 22} 40h44M${x - 14} 58h28`} />
            <rect x={x - 6} y="62" width="12" height="20" fill="#9CA3AF" stroke="none" />
          </g>
        ))}
        <path d="M38 40C120 30 200 30 382 40" strokeWidth="1.5" />
      </g>
      <rect x="0" y="120" width="420" height="100" fill="#D6D3D1" />
      <g stroke="#78716C" strokeWidth="2">
        {[150, 175, 200].map((y) => (
          <line key={y} x1="30" y1={y} x2="390" y2={y} />
        ))}
        {[30, 120, 210, 300, 390].map((x) => (
          <line key={x} x1={x} y1="150" x2={x} y2="200" />
        ))}
      </g>
      <g transform="translate(250 92)">
        <rect width="86" height="58" rx="6" fill="#FACC15" stroke="#111827" strokeWidth="2" />
        <rect x="10" y="9" width="44" height="26" rx="2" fill="#1F2937" />
        <text x="32" y="27" textAnchor="middle" fontSize="11" fill="#22C55E" fontFamily="monospace">
          2.4 Ω
        </text>
        <circle cx="68" cy="20" r="7" fill="#111827" />
        <circle cx="68" cy="42" r="5" fill="#EF4444" />
      </g>
      <path d="M300 150c0 20 40 30 70 40M280 150c-10 20-40 34-70 40" stroke="#EF4444" strokeWidth="2" fill="none" />
      <text x="210" y="214" textAnchor="middle" fontSize="12" fill="#44403C">
        Malla de puesta a tierra enterrada y telurómetro
      </text>
    </svg>
  )
}

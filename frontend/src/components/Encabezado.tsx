import { IconoLogo } from './Iconos'

export type Vista = 'contexto' | 'inicio' | 'simulacion' | 'casos' | 'validacion'

interface Props {
  vista: Vista
  irA: (vista: Vista) => void
}

/** Barra amarilla superior. En la simulación cambia el título y muestra "Volver al Inicio". */
export default function Encabezado({ vista, irA }: Props) {
  const enSimulacion = vista === 'simulacion'
  return (
    <header className="encabezado">
      <button className="encabezado__marca" onClick={() => irA('inicio')} aria-label="Ir al inicio">
        <IconoLogo />
        <span>GroundSafe Analytics{enSimulacion && ' - Simulación en curso'}</span>
      </button>
      <nav className="encabezado__nav">
        {enSimulacion ? (
          <button className="boton boton--contorno" onClick={() => irA('inicio')}>
            Volver al Inicio
          </button>
        ) : (
          <>
            <button
              className={`encabezado__enlace ${vista === 'contexto' ? 'es-activo' : ''}`}
              onClick={() => irA('contexto')}
            >
              Contexto
            </button>
            <button
              className={`encabezado__enlace ${vista === 'inicio' ? 'es-activo' : ''}`}
              onClick={() => irA('inicio')}
            >
              Inicio
            </button>
            <button
              className={`encabezado__enlace ${vista === 'casos' ? 'es-activo' : ''}`}
              onClick={() => irA('casos')}
            >
              Casos
            </button>
            <button
              className={`encabezado__enlace ${vista === 'validacion' ? 'es-activo' : ''}`}
              onClick={() => irA('validacion')}
            >
              Validación
            </button>
          </>
        )}
      </nav>
    </header>
  )
}

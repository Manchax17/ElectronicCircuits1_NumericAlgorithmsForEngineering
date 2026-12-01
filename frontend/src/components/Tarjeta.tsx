import type { ReactNode } from 'react'

interface Props {
  titulo: ReactNode
  icono?: ReactNode
  acciones?: ReactNode
  className?: string
  children: ReactNode
}

/** Tarjeta blanca con cabecera gris, como en los diseños. */
export default function Tarjeta({ titulo, icono, acciones, className = '', children }: Props) {
  return (
    <section className={`tarjeta ${className}`}>
      <header className="tarjeta__cabecera">
        {icono}
        <h2>{titulo}</h2>
        {acciones && <div className="tarjeta__acciones">{acciones}</div>}
      </header>
      <div className="tarjeta__cuerpo">{children}</div>
    </section>
  )
}

// Iconos SVG de trazo (estilo de los diseños del Sprint 2). Heredan el color del texto.
import type { ReactNode, SVGProps } from 'react'

function Icono({ children, ...props }: SVGProps<SVGSVGElement> & { children: ReactNode }) {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {children}
    </svg>
  )
}

export const IconoLogo = (p: SVGProps<SVGSVGElement>) => (
  <svg width="40" height="40" viewBox="0 0 48 48" aria-hidden="true" {...p}>
    <g fill="#111827">
      {Array.from({ length: 8 }, (_, i) => (
        <rect key={i} x="20" y="1" width="8" height="10" rx="1.5" transform={`rotate(${i * 45} 24 24)`} />
      ))}
      <circle cx="24" cy="24" r="16" />
    </g>
    <circle cx="24" cy="24" r="11" fill="#FACC15" />
    <path d="M26 14l-8 12h6l-2 8 8-12h-6z" fill="#111827" />
  </svg>
)

export const IconoRayo = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M13 2L4 14h7l-1 8 9-12h-7z" fill="currentColor" stroke="none" />
  </Icono>
)

export const IconoDocumento = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <path d="M14 2v6h6M8 13h8M8 17h8M8 9h2" />
  </Icono>
)

export const IconoMalla = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <rect x="3" y="3" width="18" height="18" rx="1" />
    <path d="M3 9h18M3 15h18M9 3v18M15 3v18" />
  </Icono>
)

export const IconoAjustes = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6" />
  </Icono>
)

export const IconoCandado = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <rect x="4" y="11" width="16" height="10" rx="2" fill="currentColor" />
    <path d="M8 11V7a4 4 0 0 1 8 0v4" />
  </Icono>
)

export const IconoBarras = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M3 21h18" />
    <rect x="5" y="12" width="3" height="7" fill="currentColor" />
    <rect x="11" y="8" width="3" height="11" fill="currentColor" />
    <rect x="17" y="4" width="3" height="15" fill="currentColor" />
  </Icono>
)

export const IconoCalculadora = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <rect x="4" y="2" width="16" height="20" rx="2" />
    <path d="M8 6h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 19h.01M12 19h.01M16 19h.01" />
  </Icono>
)

export const IconoDescarga = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M12 3v12M7 10l5 5 5-5M4 21h16" />
  </Icono>
)

export const IconoReiniciar = (p: SVGProps<SVGSVGElement>) => (
  <Icono {...p}>
    <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
    <path d="M3 3v5h5" />
  </Icono>
)

export const IconoCheck = (p: SVGProps<SVGSVGElement>) => (
  <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" {...p}>
    <circle cx="14" cy="14" r="13" fill="#FACC15" />
    <path d="M8 14.5l4 4 8-9" fill="none" stroke="#111827" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
)

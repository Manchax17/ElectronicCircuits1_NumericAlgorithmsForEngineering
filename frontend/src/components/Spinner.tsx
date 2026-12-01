export default function Spinner({ texto }: { texto?: string }) {
  return (
    <span className="spinner" role="status">
      <span className="spinner__circulo" aria-hidden="true" />
      {texto && <span>{texto}</span>}
    </span>
  )
}

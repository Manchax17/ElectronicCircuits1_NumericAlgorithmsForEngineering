import type { PasoSOR } from '../contratoTraza';

// Ranura de integración futura: deliberadamente no montada ni calculadora.
export function EsqueletoTraza({ paso }: { paso: PasoSOR | null }) {
  return (
    <section aria-label="Detalle de actualización SOR">
      <h3>Detalle de actualización SOR</h3>
      <p>{paso === null ? 'Detalle no disponible' : `Iteración ${paso.iteracion}, nodo ${paso.nodo}`}</p>
    </section>
  );
}

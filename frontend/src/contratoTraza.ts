// Propuesta no conectada a la API: un paso es una actualización observada.
export interface VecinoUsado {
  nodo: number; // 0-based
  coeficiente_S: number;
  voltaje_usado_V: number;
  origen: 'actual' | 'anterior';
}

export interface PasoSOR {
  iteracion: number; // 1-based
  nodo: number; // 0-based; referencia a la ecuación
  omega: number; // suministrado/efectivo, no optimizado
  voltaje_antes_V: number;
  voltaje_despues_V: number;
  gauss_seidel_V: number;
  diagonal_S: number;
  b_A: number;
  vecinos: VecinoUsado[] | null; // null: detalle no observado
}

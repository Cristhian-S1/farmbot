import type { Dia, Estructura, Recorrido } from '../api/tipos'

/** Lo que App entrega a cada página: estructura del invernadero y recorrido o día elegido. */
export interface PropsPagina {
  estructura: Estructura | null
  recorridos: Recorrido[]
  dias: Dia[]
  /** null = el último día; "dia:AAAA-MM-DD" = un día completo; otro valor = un recorrido. */
  recorrido: string | null
  elegirRecorrido: (recorrido: string | null) => void
  recargarRecorridos: () => void
}

export function subtitulo(estructura: Estructura | null): string | undefined {
  return estructura ? `${estructura.sector.nombre} · ${estructura.sector.predio}` : undefined
}

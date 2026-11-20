// Lo que se elige en el selector de recorridos: un día completo o un recorrido.
import type { Recorrido } from '../api/tipos'

/** Prefijo de una selección de día: "dia:2026-11-20". */
export const PREFIJO_DIA = 'dia:'

export const seleccionDia = (dia: string) => `${PREFIJO_DIA}${dia}`

export function diaElegido(seleccion: string | null): string | null {
  return seleccion?.startsWith(PREFIJO_DIA) ? seleccion.slice(PREFIJO_DIA.length) : null
}

/** "AAAA-MM-DD" como fecha local (a mediodía, para que la zona horaria no cambie el día). */
export function fechaDia(dia: string): Date {
  return new Date(`${dia}T12:00:00`)
}

const formatoDiaLargo = new Intl.DateTimeFormat('es-CL', { weekday: 'long', day: 'numeric', month: 'long' })

export function nombreDia(dia: string): string {
  const hoy = new Date()
  const clave = (d: Date) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`
  const ayer = new Date(hoy)
  ayer.setDate(hoy.getDate() - 1)
  const fecha = fechaDia(dia)
  if (clave(fecha) === clave(hoy)) return 'Hoy'
  if (clave(fecha) === clave(ayer)) return 'Ayer'
  const texto = formatoDiaLargo.format(fecha)
  return texto.charAt(0).toUpperCase() + texto.slice(1)
}

/** Día (AAAA-MM-DD) en que empezó un recorrido; la API entrega ISO local. */
export const diaDe = (r: Pick<Recorrido, 'inicio'>) => r.inicio.slice(0, 10)

/** Recorridos de un día, del más reciente al más antiguo (la API ya los entrega así). */
export function recorridosDelDia(recorridos: Recorrido[], dia: string | null): Recorrido[] {
  return dia ? recorridos.filter((r) => diaDe(r) === dia) : []
}

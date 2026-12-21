import type {
  Captura,
  Dia,
  EstadoControl,
  Estructura,
  Ficha,
  Mapa,
  Obstaculo,
  Recorrido,
  RenglonHistorial,
} from './tipos'
import { PREFIJO_DIA } from '../utilidades/seleccion'

const TIEMPO_MAXIMO_MS = 15000

async function pedir<T>(url: string, opciones?: RequestInit): Promise<T> {
  const control = new AbortController()
  const temporizador = window.setTimeout(() => control.abort(), TIEMPO_MAXIMO_MS)
  try {
    const respuesta = await fetch(url, { ...opciones, signal: control.signal })
    const datos = await respuesta.json().catch(() => null)
    if (!respuesta.ok) {
      throw new Error(datos?.error ?? `La API respondió ${respuesta.status}`)
    }
    return datos as T
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') {
      throw new Error('La API tardó demasiado en responder')
    }
    throw e
  } finally {
    window.clearTimeout(temporizador)
  }
}

function enviar<T>(url: string, cuerpo: object = {}): Promise<T> {
  return pedir<T>(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cuerpo),
  })
}

/**
 * Agrega a la URL lo que se eligió en el selector: null = el último día con recorridos,
 * "dia:AAAA-MM-DD" = todos los recorridos de ese día, otro valor = un recorrido.
 */
function conRecorrido(url: string, seleccion: string | null): string {
  const sep = url.includes('?') ? '&' : '?'
  if (seleccion == null) return `${url}${sep}dia=ultimo`
  if (seleccion.startsWith(PREFIJO_DIA)) return `${url}${sep}dia=${encodeURIComponent(seleccion.slice(PREFIJO_DIA.length))}`
  return `${url}${sep}recorrido=${encodeURIComponent(seleccion)}`
}

export const api = {
  estructura: () => pedir<Estructura>('/api/estructura'),
  recorridos: () => pedir<Recorrido[]>('/api/recorridos'),
  obstaculo: () => pedir<Obstaculo>('/api/obstaculo'),
  dias: () => pedir<Dia[]>('/api/dias'),
  mapa: (recorrido: string | null) => pedir<Mapa>(conRecorrido('/api/mapa', recorrido)),
  ficha: (zona: number, recorrido: string | null) => pedir<Ficha>(conRecorrido(`/api/zonas/${zona}`, recorrido)),
  historial: (zona: number) => pedir<RenglonHistorial[]>(`/api/zonas/${zona}/historial`),
  capturas: (recorrido: string | null, { hallazgos = false, limite = 50 } = {}) =>
    pedir<Captura[]>(conRecorrido(`/api/capturas?limite=${limite}${hallazgos ? '&hallazgos=1' : ''}`, recorrido)),
  control: () => pedir<EstadoControl>('/api/recorridos/actual'),
  iniciar: (hilera: number | null, zona: number | null) =>
    enviar<{ recorrido: string }>('/api/recorridos', { hilera, zona }),
  detener: () => enviar<{ recorrido: string | null }>('/api/recorridos/actual/detener'),
  cambiarZona: (hilera: number, zona: number) =>
    enviar<{ hilera: number; zona: number }>('/api/recorridos/actual/zona', { hilera, zona }),
}

export function urlFoto(nombre: string): string {
  return `/fotos/${encodeURIComponent(nombre)}`
}

export function urlExportarZona(zona: number, seleccion: string | null): string {
  return conRecorrido(`/api/zonas/${zona}/exportar.csv`, seleccion)
}

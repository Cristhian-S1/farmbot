import type { Estructura, GrupoClase } from '../api/tipos'

/** Clases que el modelo desplegado dice evaluar; si la API es antigua, asume solo frutos. */
export function clasesEvaluadas(estructura: Estructura | null): Set<string> {
  if (!estructura) return new Set()
  if (estructura.clases_evaluadas?.length) return new Set(estructura.clases_evaluadas)
  return new Set(estructura.clases.filter((c) => c.grupo === 'fruto').map((c) => c.codigo))
}

/** ¿El modelo actual evalúa al menos una clase de este grupo? */
export function grupoEvaluado(estructura: Estructura | null, grupo: GrupoClase): boolean {
  if (!estructura) return true
  const delGrupo = estructura.clases.filter((c) => c.grupo === grupo)
  if (!delGrupo.length) return true
  const evaluadas = clasesEvaluadas(estructura)
  return delGrupo.some((c) => evaluadas.has(c.codigo))
}

/** Aviso de alcance del modelo; null si el modelo cubre frutos, maleza y follaje. */
export function resumenAlcanceModelo(estructura: Estructura | null): string | null {
  if (!estructura) return null
  const evaluadas = clasesEvaluadas(estructura)
  const nombres = estructura.clases
    .filter((c) => evaluadas.has(c.codigo))
    .map((c) => c.nombre.toLowerCase())
  const faltan: string[] = []
  if (!grupoEvaluado(estructura, 'maleza')) faltan.push('maleza')
  if (!grupoEvaluado(estructura, 'follaje')) faltan.push('signos del follaje')
  if (!faltan.length) return null
  const textoFaltan = faltan.map((x, i) => (i === 0 ? x.charAt(0).toUpperCase() + x.slice(1) : x)).join(' y ')
  return `El modelo actual solo detecta ${nombres.length ? nombres.join(' y ') : 'frutos'}. ${textoFaltan} no se evalúan todavía y se muestran como «No evaluado».`
}

/** Valor visible de un conteo: si el grupo no se evalúa y no hay datos, no mostrar un falso 0. */
export function valorGrupo(n: number, evaluado: boolean): string {
  if (evaluado) return String(n)
  if (n > 0) return `${n} (fuera del modelo actual)`
  return 'No evaluado'
}

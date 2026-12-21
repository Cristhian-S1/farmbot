import type { Estructura } from '../api/tipos'
import { resumenAlcanceModelo } from '../utilidades/modelo'
import { Aviso } from './Aviso'

/** Aclara qué clases evalúa realmente el modelo para no confundir un 0 con "sin problemas". */
export default function AvisoModelo({ estructura }: { estructura: Estructura | null }) {
  const texto = resumenAlcanceModelo(estructura)
  return texto ? <Aviso tipo="info">{texto}</Aviso> : null
}

import type { Dia, Recorrido } from '../api/tipos'
import { ESTADOS_RECORRIDO } from '../utilidades/estados'
import { formatoHoraCorta, plural } from '../utilidades/formato'
import { diaDe, nombreDia, seleccionDia } from '../utilidades/seleccion'
import Icono from './Icono'

interface Props {
  recorridos: Recorrido[]
  dias: Dia[]
  /** null = el último día; "dia:AAAA-MM-DD" = un día completo; otro valor = un recorrido. */
  valor: string | null
  onCambiar: (seleccion: string | null) => void
}

/** Elige qué mostrar: un día completo (todos sus recorridos juntos) o un recorrido suelto. */
export default function SelectorRecorrido({ recorridos, dias, valor, onCambiar }: Props) {
  return (
    <label className="sb-field">
      <span className="sb-label">Mostrar</span>
      <span className="sb-input">
        <Icono nombre="calendario" />
        <select value={valor ?? ''} onChange={(e) => onCambiar(e.target.value || null)}>
          <option value="">Último día (todos sus recorridos)</option>
          {dias.length > 0 && (
            <optgroup label="Día completo">
              {dias.map((d) => (
                <option key={d.dia} value={seleccionDia(d.dia)}>
                  {nombreDia(d.dia)} · {plural(d.recorridos, 'recorrido')}
                </option>
              ))}
            </optgroup>
          )}
          {dias.map((d) => {
            const delDia = recorridos.filter((r) => diaDe(r) === d.dia)
            return delDia.length > 0 && (
              <optgroup key={d.dia} label={`Recorridos de ${nombreDia(d.dia).toLowerCase()}`}>
                {delDia.map((r) => (
                  <option key={r.id} value={r.id}>
                    {formatoHoraCorta(r.inicio)} · {ESTADOS_RECORRIDO[r.estado].texto}
                  </option>
                ))}
              </optgroup>
            )
          })}
        </select>
      </span>
    </label>
  )
}

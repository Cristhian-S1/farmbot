import type { Captura } from '../api/tipos'
import { formatoHora, nombreZona, plural } from '../utilidades/formato'
import Insignia from './Insignia'

/** Lista breve de capturas: zona, hora y cuántos frutos trae cada una. */
export default function ListaCapturas({ capturas }: { capturas: Captura[] }) {
  return (
    <ul className="sb-list">
      {capturas.map((c) => {
        const frutos = c.detecciones.filter((d) => d.grupo === 'fruto').length
        return (
          <li key={c.id} className="sb-list-item">
            <div>
              <p className="sb-list-title">{nombreZona(c.hilera, c.zona)}</p>
              <p className="sb-list-sub">
                {formatoHora(c.fecha)}
                {frutos > 0 && ` · ${plural(frutos, 'fruto')}`}
              </p>
            </div>
            {c.analisis === 'pendiente' ? (
              <Insignia nivel="neutral" texto="Pendiente" />
            ) : (
              <Insignia nivel="ok" texto="Analizada" />
            )}
          </li>
        )
      })}
    </ul>
  )
}

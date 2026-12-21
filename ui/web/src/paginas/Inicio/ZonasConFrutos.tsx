import type { Captura, ZonaMapa } from '../../api/tipos'
import FotoDetecciones from '../../componentes/FotoDetecciones'
import Icono from '../../componentes/Icono'
import Insignia from '../../componentes/Insignia'
import { enlace } from '../../hooks/useRuta'
import { ESTADOS_ZONA } from '../../utilidades/estados'
import { formatoHora, nombreZona, plural } from '../../utilidades/formato'
import './ZonasConFrutos.css'

function frutos(z: ZonaMapa): string {
  const partes = []
  if (z.verdes) partes.push(plural(z.verdes, 'fruto verde', 'frutos verdes'))
  if (z.maduros) partes.push(plural(z.maduros, 'fruto maduro', 'frutos maduros'))
  return partes.join(' y ')
}

interface Props {
  zonas: ZonaMapa[]
  /** Capturas con detecciones del recorrido, de la más reciente a la más antigua. */
  capturas: Captura[]
}

export const MAX_ZONAS = 8

/** Las MAX_ZONAS zonas con más frutos, de la que más tiene a la que menos. */
export default function ZonasConFrutos({ zonas, capturas }: Props) {
  const ordenadas = [...zonas].sort((a, b) => b.verdes + b.maduros - (a.verdes + a.maduros)).slice(0, MAX_ZONAS)
  return (
    <ul className="sb-list">
      {ordenadas.map((z) => {
        const foto = capturas.find((c) => c.zona_id === z.id && c.detecciones.some((d) => d.grupo === 'fruto'))
        const estado = ESTADOS_ZONA[z.estado]
        return (
          <li key={z.id} className="sb-alert-row">
            {foto ? (
              <FotoDetecciones captura={foto} etiquetas={false} className="sb-alert-thumb" />
            ) : (
              <div className="sb-alert-thumb sb-alert-thumb--vacia">
                <Icono nombre="imagen" />
              </div>
            )}
            <div className="sb-alert-body">
              <div className="sb-alert-head">
                <p className="sb-list-title">{nombreZona(z.hilera, z.numero)}</p>
                <Insignia nivel={estado.nivel} texto={estado.texto} />
              </div>
              <p>{frutos(z)}</p>
              <p className="sb-caption">
                {plural(z.capturas, 'captura')}
                {z.ultima_captura && ` · última a las ${formatoHora(z.ultima_captura)}`}
              </p>
            </div>
            <a className="sb-btn sb-btn--secondary sb-btn--small" href={enlace('zonas', z.id)}>
              Ver detalle
            </a>
          </li>
        )
      })}
    </ul>
  )
}

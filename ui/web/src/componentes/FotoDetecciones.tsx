import { useState } from 'react'
import { urlFoto } from '../api/cliente'
import type { Captura } from '../api/tipos'
import { NIVEL_GRUPO } from '../utilidades/estados'
import { porcentaje } from '../utilidades/formato'
import Icono from './Icono'
import './FotoDetecciones.css'

interface Props {
  captura: Captura
  etiquetas?: boolean
  leyenda?: string
  className?: string
}

function seSolapan(a: number[], b: number[]): boolean {
  return a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1]
}

/** Foto de una captura con las cajas de detección dibujadas encima, en coordenadas de la imagen. */
export default function FotoDetecciones({ captura, etiquetas = true, leyenda, className = '' }: Props) {
  const [tamano, setTamano] = useState<{ ancho: number; alto: number } | null>(null)
  const [falla, setFalla] = useState(false)

  if (!captura.foto || falla) {
    return (
      <div className={`sb-photo sb-photo--ausente ${className}`} role="img" aria-label="Imagen no disponible">
        <Icono nombre="imagen" />
        <span>Imagen no disponible</span>
      </div>
    )
  }

  // Trazo y etiquetas proporcionales a la foto, para que se vean igual en miniatura y en grande.
  const trazo = tamano ? Math.max(2, tamano.ancho / 320) : 2
  const escala = tamano ? Math.max(1, tamano.ancho / 420) : 1
  const descripcion = captura.detecciones.length
    ? `Foto con ${captura.detecciones.map((d) => d.nombre.toLowerCase()).join(', ')}`
    : 'Foto sin hallazgos'
  const textos = captura.detecciones.map(
    (d) => `${d.seguimiento != null ? `#${d.seguimiento} ` : ''}${d.nombre} ${porcentaje(d.confianza)}`,
  )

  // Etiquetas sin solaparse ni salirse de la foto: las de menor confianza solo dejan su caja.
  const posiciones = new Map<number, { x: number; y: number; anchoBase: number }>()
  if (tamano && etiquetas) {
    const colocadas: number[][] = []
    captura.detecciones.forEach((d, i) => {
      const anchoBase = textos[i].length * 7.8 + 18
      const ancho = anchoBase * escala
      const alto = 24 * escala
      if (ancho > tamano.ancho) return
      const x = Math.max(0, Math.min(d.caja[0], tamano.ancho - ancho))
      const y = Math.max(0, Math.min(d.caja[1] - 26 * escala, tamano.alto - alto))
      const rect = [x, y, x + ancho, y + alto]
      if (colocadas.some((otra) => seSolapan(rect, otra))) return
      colocadas.push(rect)
      posiciones.set(i, { x, y, anchoBase })
    })
  }

  return (
    <figure className={`sb-photo ${className}`}>
      <img
        src={urlFoto(captura.foto)}
        alt={descripcion}
        onLoad={(e) => setTamano({ ancho: e.currentTarget.naturalWidth, alto: e.currentTarget.naturalHeight })}
        onError={() => setFalla(true)}
      />
      {tamano && (
        <svg viewBox={`0 0 ${tamano.ancho} ${tamano.alto}`} preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          {captura.detecciones.map((d, i) => {
            const [x1, y1, x2, y2] = d.caja
            const nivel = NIVEL_GRUPO[d.grupo]
            const pos = posiciones.get(i)
            return (
              <g key={i}>
                <title>{textos[i]}</title>
                <rect className="sb-bbox-halo" x={x1} y={y1} width={x2 - x1} height={y2 - y1} strokeWidth={trazo * 2} />
                <rect className={`sb-bbox sb-bbox--${nivel}`} x={x1} y={y1} width={x2 - x1} height={y2 - y1} strokeWidth={trazo} />
                {etiquetas && pos && (
                  <g className={`sb-tag sb-tag--${nivel}`} transform={`translate(${pos.x} ${pos.y}) scale(${escala})`}>
                    <rect width={pos.anchoBase} height="24" rx="3" />
                    <text x="8" y="16.5">{textos[i]}</text>
                  </g>
                )}
              </g>
            )
          })}
        </svg>
      )}
      {leyenda && <figcaption className="sb-photo-cap">{leyenda}</figcaption>}
    </figure>
  )
}

import { useEffect, useRef } from 'react'
import type { Recorrido } from '../../api/tipos'
import { ESTADOS_RECORRIDO } from '../../utilidades/estados'
import { formatoDia, formatoFechaHora, formatoHoraCorta, plural } from '../../utilidades/formato'
import './GraficoRecorridos.css'

const MAX_RECORRIDOS = 12
const TOPE_MINIMO = 4

/** Marcas enteras y redondas del eje, desde 0 hasta un tope que contiene al máximo. */
function marcasEje(maximo: number): number[] {
  // Un paso de 1, 2 o 5 por una potencia de 10, para que el eje tenga unas cinco marcas.
  const bruto = Math.max(1, maximo / 5)
  const potencia = 10 ** Math.floor(Math.log10(bruto))
  const paso = [1, 2, 5, 10].find((m) => m * potencia >= bruto)! * potencia
  const tope = Math.max(TOPE_MINIMO, Math.ceil(maximo / paso) * paso)
  return Array.from({ length: tope / paso + 1 }, (_, i) => i * paso)
}

const altoBarra = (frutos: number, tope: number) => ({ height: `calc(var(--sb-chart-alto) * ${frutos / tope})` })

interface Props {
  /** Del más reciente al más antiguo, como los entrega la API. */
  recorridos: Recorrido[]
  totalZonas: number | null
}

/** Columnas apiladas con los frutos verdes y maduros de cada recorrido, del más antiguo al más reciente. */
export default function GraficoRecorridos({ recorridos, totalZonas }: Props) {
  const ultimos = recorridos.slice(0, MAX_RECORRIDOS).reverse()
  const marcas = marcasEje(Math.max(...ultimos.map((r) => r.verdes + r.maduros)))
  const tope = marcas[marcas.length - 1]
  const posicion = (marca: number) => ({ bottom: `${(marca / tope) * 100}%` })

  // En pantallas angostas el gráfico se desplaza: partir mostrando lo más reciente.
  const desplazable = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = desplazable.current
    if (el) el.scrollLeft = el.scrollWidth
  }, [ultimos.length])

  if (!ultimos.some((r) => r.verdes + r.maduros > 0)) {
    return (
      <div className="sb-vacio">
        <strong>Sin frutos contados en estos recorridos</strong>
        <p>
          Un recorrido que observó pocas zonas cuenta pocos frutos.
        </p>
      </div>
    )
  }

  return (
    <div className="sb-chart">
      <div className="sb-chart-eje" aria-hidden="true">
        {marcas.map((m) => (
          <span key={m} style={posicion(m)}>{m}</span>
        ))}
      </div>
      <div className="sb-chart-desplazable" ref={desplazable}>
        <div className="sb-chart-columnas" role="group" aria-label="Frutos contados en cada recorrido">
          <div className="sb-chart-rejilla" aria-hidden="true">
            {marcas.map((m) => (
              <i key={m} className={m === 0 ? 'base' : undefined} style={posicion(m)} />
            ))}
          </div>
          {ultimos.map((r, i) => {
            const total = r.verdes + r.maduros
            const estado = ESTADOS_RECORRIDO[r.estado]
            const observadas = totalZonas == null ? `${r.zonas}` : `${r.zonas} de ${totalZonas}`
            return (
              <div
                key={r.id}
                className="sb-chart-col"
                role="img"
                tabIndex={0}
                aria-label={`Recorrido del ${formatoFechaHora(r.inicio)}, ${estado.texto.toLowerCase()}: ${plural(total, 'fruto')}, ${r.verdes} verdes y ${r.maduros} maduros. ${observadas} zonas observadas.`}
              >
                <div className="sb-chart-area">
                  <span className="sb-chart-total">{total}</span>
                  {r.maduros > 0 && <span className="sb-chart-seg sb-chart-seg--danger" style={altoBarra(r.maduros, tope)} />}
                  {r.verdes > 0 && <span className="sb-chart-seg sb-chart-seg--ok" style={altoBarra(r.verdes, tope)} />}
                </div>
                <div className="sb-chart-x">
                  <strong>{formatoDia(r.inicio)}</strong>
                  <span>{formatoHoraCorta(r.inicio)}</span>
                  {r.estado !== 'completado' && <span>{estado.texto}</span>}
                </div>
                <div className={`sb-chart-tip ${i < ultimos.length / 2 ? 'sb-chart-tip--izq' : 'sb-chart-tip--der'}`}>
                  <p className="sb-chart-tip-titulo">{formatoFechaHora(r.inicio)}</p>
                  <p className="sb-caption">{estado.texto}</p>
                  <dl>
                    <div><dt><i className="sb-swatch sb-swatch--barra-danger" />Frutos maduros</dt><dd>{r.maduros}</dd></div>
                    <div><dt><i className="sb-swatch sb-swatch--barra-ok" />Frutos verdes</dt><dd>{r.verdes}</dd></div>
                    <div><dt>Zonas observadas</dt><dd>{observadas}</dd></div>
                  </dl>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

/** Leyenda del gráfico, para ponerla en la cabecera de la tarjeta. */
export function LeyendaGrafico() {
  return (
    <div className="sb-legend">
      <span className="sb-legend-item"><i className="sb-swatch sb-swatch--barra-ok" />Frutos verdes</span>
      <span className="sb-legend-item"><i className="sb-swatch sb-swatch--barra-danger" />Frutos maduros</span>
    </div>
  )
}

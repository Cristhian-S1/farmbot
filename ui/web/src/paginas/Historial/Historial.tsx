import { Aviso, Vacio } from '../../componentes/Aviso'
import Encabezado from '../../componentes/Encabezado'
import Insignia from '../../componentes/Insignia'
import Tarjeta from '../../componentes/Tarjeta'
import { enlace } from '../../hooks/useRuta'
import { ESTADOS_RECORRIDO } from '../../utilidades/estados'
import { formatoFechaHora, formatoHora24, plural } from '../../utilidades/formato'
import { diaElegido, nombreDia, seleccionDia } from '../../utilidades/seleccion'
import type { PropsPagina } from '../contexto'
import GraficoRecorridos, { LeyendaGrafico } from './GraficoRecorridos'

export default function Historial({ estructura, recorridos, dias, recorrido, elegirRecorrido }: PropsPagina) {
  const verMapa = (id: string) => {
    elegirRecorrido(id)
    window.location.hash = enlace('zonas')
  }
  const verDia = (dia: string) => {
    elegirRecorrido(seleccionDia(dia))
    window.location.hash = enlace('inicio')
  }
  const diaMostrado = recorrido ? diaElegido(recorrido) : (dias[0]?.dia ?? null)
  const elegido = recorrido && !diaElegido(recorrido) ? recorrido : null
  const totalZonas = estructura ? estructura.sector.hileras.reduce((n, h) => n + h.zonas.length, 0) : null

  return (
    <main className="sb-main">
      <Encabezado titulo="Historial" sub="Recorridos del robot, del más reciente al más antiguo" />
      {recorridos.length > 0 && (
        <Tarjeta
          titulo="Zonas por revisar en cada recorrido"
          extra={<LeyendaGrafico />}
          pie="Cada zona cuenta una vez, con el mismo estado que tiene en el mapa. Pocas zonas por revisar no significa sin problemas si el recorrido no observó todas."
        >
          <GraficoRecorridos recorridos={recorridos} totalZonas={totalZonas} />
        </Tarjeta>
      )}
      {dias.length > 0 && (
        <Tarjeta
          titulo="Por día"
          pie="Cada día junta todos sus recorridos: una zona cuenta una vez y cada fruto seguido también."
        >
          <div className="sb-table-wrap">
            <table className="sb-table sb-table--compacta">
              <thead>
                <tr>
                  <th>Día</th>
                  <th>Horario</th>
                  <th className="num">Recorridos</th>
                  <th className="num">Capturas</th>
                  <th className="num">Zonas</th>
                  <th className="num">Maleza</th>
                  <th className="num">Follaje</th>
                  <th className="num">Frutos</th>
                  <th className="sb-tabla-accion"><span className="sb-sr-only">Acciones</span></th>
                </tr>
              </thead>
              <tbody>
                {dias.map((d) => (
                  <tr key={d.dia} aria-current={d.dia === diaMostrado ? 'true' : undefined}>
                    <td>{nombreDia(d.dia)}</td>
                    <td className="sb-num">
                      {formatoHora24(d.inicio)} – {d.en_curso ? 'en curso' : formatoHora24(d.fin)}
                    </td>
                    <td className="num">{d.recorridos}</td>
                    <td className="num">{d.capturas}</td>
                    <td className="num">{d.zonas}</td>
                    <td className="num">{d.zonas_maleza}</td>
                    <td className="num">{d.zonas_follaje}</td>
                    <td className="num">{d.verdes + d.maduros}</td>
                    <td className="sb-tabla-accion">
                      <button type="button" className="sb-link" onClick={() => verDia(d.dia)}>
                        Ver día
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Tarjeta>
      )}
      <Tarjeta
        titulo="Recorridos"
        extra={<a className="sb-link" href="/api/exportar.csv" download>Exportar todo (CSV)</a>}
        pie={recorridos.length ? `Mostrando ${plural(recorridos.length, 'recorrido')}. "Maleza" y "Follaje" cuentan zonas por revisar; "Hallazgos" cuenta detecciones de ambos grupos; "Frutos", frutos distintos.` : undefined}
      >
        {!recorridos.length ? (
          <Vacio icono="recorrido" titulo="Todavía no hay recorridos" />
        ) : (
          <div className="sb-table-wrap">
            <table className="sb-table sb-table--compacta">
              <thead>
                <tr>
                  <th>Inicio</th>
                  <th>Fin</th>
                  <th>Estado</th>
                  <th className="num">Capturas</th>
                  <th className="num">Zonas</th>
                  <th className="num">Maleza</th>
                  <th className="num">Follaje</th>
                  <th className="num">Hallazgos</th>
                  <th className="num">Frutos</th>
                  <th className="num">Sin zona</th>
                  <th>Modelo</th>
                  <th className="sb-tabla-accion"><span className="sb-sr-only">Acciones</span></th>
                </tr>
              </thead>
              <tbody>
                {recorridos.map((r) => (
                  <tr key={r.id} aria-current={r.id === elegido ? 'true' : undefined}>
                    <td className="sb-num">{formatoFechaHora(r.inicio)}</td>
                    <td className="sb-num">{r.fin ? formatoHora24(r.fin) : '–'}</td>
                    <td><Insignia {...ESTADOS_RECORRIDO[r.estado]} /></td>
                    <td className="num">{r.capturas}</td>
                    <td className="num">{r.zonas}</td>
                    <td className="num">{r.zonas_maleza}</td>
                    <td className="num">{r.zonas_follaje}</td>
                    <td className="num">{r.alertas}</td>
                    <td className="num">{r.verdes + r.maduros}</td>
                    <td className="num">{r.sin_zona}</td>
                    <td>{r.modelo ? `${r.modelo} ${r.modelo_version}` : 'Sin registrar'}</td>
                    <td className="sb-tabla-accion">
                      <button type="button" className="sb-link" onClick={() => verMapa(r.id)}>
                        Ver mapa
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Tarjeta>
      {recorridos.some((r) => r.estado === 'incompleto') && (
        <Aviso tipo="info">Un recorrido incompleto terminó sin que nadie lo detuviera; sus zonas pueden haber quedado sin datos.</Aviso>
      )}
    </main>
  )
}

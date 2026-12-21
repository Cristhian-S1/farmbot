import { api } from '../../api/cliente'
import type { EstadoZona } from '../../api/tipos'
import { Aviso, Vacio } from '../../componentes/Aviso'
import AvisoModelo from '../../componentes/AvisoModelo'
import Encabezado from '../../componentes/Encabezado'
import Insignia from '../../componentes/Insignia'
import Kpi from '../../componentes/Kpi'
import ListaCapturas from '../../componentes/ListaCapturas'
import SelectorRecorrido from '../../componentes/SelectorRecorrido'
import Tarjeta from '../../componentes/Tarjeta'
import { useConsulta } from '../../hooks/useConsulta'
import { enlace } from '../../hooks/useRuta'
import { ESTADOS_RECORRIDO, ORDEN_ESTADOS, esAlerta } from '../../utilidades/estados'
import { formatoFecha, formatoHora24, plural, sinZona } from '../../utilidades/formato'
import { grupoEvaluado } from '../../utilidades/modelo'
import { diaDe, nombreDia, seleccionDia } from '../../utilidades/seleccion'
import { subtitulo, type PropsPagina } from '../contexto'
import BarraEstados from './BarraEstados'
import ZonasPorRevisar from './ZonasPorRevisar'

const INTERVALO_MS = 5000

export default function Inicio({ estructura, recorridos, dias, recorrido, elegirRecorrido }: PropsPagina) {
  const mapa = useConsulta(() => api.mapa(recorrido), [recorrido], INTERVALO_MS)
  // Las capturas usan la misma selección que el mapa: un día completo o un recorrido.
  const conHallazgos = useConsulta(() => api.capturas(recorrido, { hallazgos: true, limite: 200 }), [recorrido], INTERVALO_MS)
  const recientes = useConsulta(() => api.capturas(recorrido, { limite: 6 }), [recorrido], INTERVALO_MS)

  const zonas = mapa.datos?.zonas ?? []
  const dia = mapa.datos?.dia ?? null
  const mostrados = recorridos.filter((r) => mapa.datos?.recorridos.includes(r.id))
  const actual = mostrados[0]
  const conteo = Object.fromEntries(ORDEN_ESTADOS.map((e) => [e, zonas.filter((z) => z.estado === e).length])) as Record<EstadoZona, number>
  const porRevisar = zonas.filter((z) => esAlerta(z.estado))
  const observadas = zonas.length - conteo.sin_datos
  const hileras = new Set(zonas.map((z) => z.hilera)).size
  // Frutos distintos de todo lo mostrado (también los de capturas sin zona): cada fruto seguido cuenta una vez.
  const verdes = mapa.datos?.verdes ?? 0
  const maduros = mapa.datos?.maduros ?? 0
  const sinRecorridos = mapa.datos && !mapa.datos.recorridos.length
  const titulo = dia ? `Resumen del día · ${nombreDia(dia)}` : 'Resumen del recorrido'
  const malezaEvaluada = grupoEvaluado(estructura, 'maleza')
  const follajeEvaluada = grupoEvaluado(estructura, 'follaje')
  const alertasEvaluadas = malezaEvaluada && follajeEvaluada
  const hayAlertas = conteo.revisar_maleza + conteo.revisar_follaje > 0
  const notaRevision = alertasEvaluadas || hayAlertas
    ? `${conteo.revisar_follaje} por follaje · ${conteo.revisar_maleza} por maleza`
    : 'Solo frutos · maleza y follaje no evaluados'
  const textoPlural = !actual
    ? 'Cargando…'
    : dia
      ? `${plural(mostrados.length, 'recorrido')}${mostrados.length > 1 ? ' juntos' : ''}`
      : `Recorrido del ${formatoFecha(actual.inicio)}`

  return (
    <main className="sb-main">
      <Encabezado titulo={titulo} sub={subtitulo(estructura)}>
        <SelectorRecorrido recorridos={recorridos} dias={dias} valor={recorrido} onCambiar={elegirRecorrido} />
      </Encabezado>

      <AvisoModelo estructura={estructura} />
      {mapa.error && <Aviso>No se pudo consultar la API: {mapa.error}</Aviso>}

      {sinRecorridos ? (
        <Tarjeta>
          <Vacio icono="recorrido" titulo="Todavía no hay recorridos">
            Inicia uno desde <a href={enlace('recorrido')}>Recorrido</a>. Los hallazgos aparecerán aquí a medida que
            el robot los registre.
          </Vacio>
        </Tarjeta>
      ) : (
        <>
          <section className="sb-kpis">
            <Kpi
              icono="imagen"
              etiqueta="Capturas"
              valor={mapa.datos?.capturas ?? '–'}
              nota={textoPlural}
            />
            <Kpi
              icono="zonas"
              etiqueta="Zonas observadas"
              valor={observadas}
              nota={`de ${zonas.length} zonas · ${plural(hileras, 'hilera')}`}
            />
            <Kpi
              icono="danger"
              etiqueta="Zonas por revisar"
              valor={porRevisar.length}
              nota={notaRevision}
              alerta={porRevisar.length > 0}
            />
            <Kpi
              icono="fruto"
              etiqueta="Frutos contados"
              valor={verdes + maduros}
              nota={`${verdes} verdes · ${maduros} maduros · cada uno una vez`}
            />
          </section>

          <div className="sb-row">
            <div className="sb-col">
              <Tarjeta
                titulo="Estado del cultivo"
                extra={
                  <p className="sb-muted">
                    {conteo.sin_alertas} de {zonas.length} zonas {alertasEvaluadas ? 'sin alertas registradas' : 'sin alertas de frutos registradas'}
                  </p>
                }
              >
                <BarraEstados conteo={conteo} />
              </Tarjeta>

              <Tarjeta
                titulo="Zonas por revisar"
                extra={<p className="sb-muted">De la más urgente a la menos</p>}
                pie={
                  mapa.datos?.capturas_sin_zona
                    ? `${sinZona(mapa.datos.capturas_sin_zona)} y no se cuentan en el mapa.`
                    : 'Sin datos no significa sin problemas: revisa también las zonas no observadas.'
                }
              >
                {porRevisar.length ? (
                  <ZonasPorRevisar zonas={porRevisar} capturas={conHallazgos.datos ?? []} />
                ) : (
                  <Vacio icono="ok" titulo="No hay zonas con alertas registradas">
                    {observadas < zonas.length && `${zonas.length - observadas} zonas no tienen datos en este recorrido.`}
                  </Vacio>
                )}
              </Tarjeta>
            </div>

            <div className="sb-col sb-aside">
              {dia ? (
                <Tarjeta
                  titulo="Recorridos del día"
                  extra={<p className="sb-muted">{plural(mostrados.length, 'recorrido')}</p>}
                  pie="Elige uno para verlo solo."
                >
                  <ul className="sb-list">
                    {mostrados.map((r) => (
                      <li key={r.id} className="sb-list-item">
                        <div>
                          <p className="sb-list-title sb-num">
                            {formatoHora24(r.inicio)}
                            {r.fin && ` – ${formatoHora24(r.fin)}`}
                          </p>
                          <p className="sb-list-sub">
                            {plural(r.capturas, 'captura')} · {plural(r.verdes + r.maduros, 'fruto')}
                          </p>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
                          <Insignia {...ESTADOS_RECORRIDO[r.estado]} />
                          <button type="button" className="sb-link" onClick={() => elegirRecorrido(r.id)}>
                            Ver
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <a className="sb-btn sb-btn--secondary sb-btn--block" style={{ marginTop: 'var(--space-4)' }} href={enlace('recorrido')}>
                    Ir a recorrido
                  </a>
                </Tarjeta>
              ) : (
                <Tarjeta
                  titulo="Recorrido"
                  extra={actual && <Insignia {...ESTADOS_RECORRIDO[actual.estado]} />}
                >
                  <dl>
                    <div className="sb-dl-row"><dt>Inicio</dt><dd>{actual ? new Date(actual.inicio).toLocaleString('es-CL') : '–'}</dd></div>
                    <div className="sb-dl-row"><dt>Modelo</dt><dd>{actual?.modelo ? `${actual.modelo} ${actual.modelo_version}` : 'Sin registrar'}</dd></div>
                  </dl>
                  {actual && (
                    <button
                      type="button"
                      className="sb-btn sb-btn--secondary sb-btn--block"
                      style={{ marginTop: 'var(--space-4)' }}
                      onClick={() => elegirRecorrido(seleccionDia(diaDe(actual)))}
                    >
                      Ver el día completo
                    </button>
                  )}
                </Tarjeta>
              )}
              <Tarjeta titulo="Últimas capturas" pie="Se actualiza cada 5 segundos.">
                {recientes.datos?.length ? <ListaCapturas capturas={recientes.datos} /> : <Vacio titulo="Sin capturas todavía" />}
              </Tarjeta>
            </div>
          </div>
        </>
      )}
    </main>
  )
}

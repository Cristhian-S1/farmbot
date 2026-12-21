import { useEffect, useState } from 'react'
import { api } from '../../api/cliente'
import { Aviso, Vacio } from '../../componentes/Aviso'
import AvisoModelo from '../../componentes/AvisoModelo'
import Encabezado from '../../componentes/Encabezado'
import LeyendaEstados from '../../componentes/LeyendaEstados'
import SelectorRecorrido from '../../componentes/SelectorRecorrido'
import Tarjeta from '../../componentes/Tarjeta'
import { useConsulta } from '../../hooks/useConsulta'
import { enlace } from '../../hooks/useRuta'
import { plural, sinZona } from '../../utilidades/formato'
import { subtitulo, type PropsPagina } from '../contexto'
import MapaZonas from './MapaZonas'
import PanelZona from './PanelZona'

const INTERVALO_MS = 5000
const HILERAS_POR_PAGINA = 6

export default function Zonas({ estructura, recorridos, dias, recorrido, elegirRecorrido, zona }: PropsPagina & { zona: number | null }) {
  const mapa = useConsulta(() => api.mapa(recorrido), [recorrido], INTERVALO_MS)
  const zonas = mapa.datos?.zonas ?? []
  const hileras = [...new Set(zonas.map((z) => z.hilera))].sort((a, b) => a - b)
  const totalHileras = hileras.length
  const totalPaginas = Math.max(1, Math.ceil(totalHileras / HILERAS_POR_PAGINA))
  const [pagina, setPagina] = useState(1)
  const paginaActual = Math.min(pagina, totalPaginas)
  const primeraHilera = (paginaActual - 1) * HILERAS_POR_PAGINA
  const hilerasPagina = hileras.slice(primeraHilera, primeraHilera + HILERAS_POR_PAGINA)
  const zonasPagina = zonas.filter((z) => hilerasPagina.includes(z.hilera))

  useEffect(() => {
    if (zona == null || !totalHileras) return
    const z = zonas.find((item) => item.id === zona)
    if (z) {
      const indice = hileras.indexOf(z.hilera)
      if (indice >= 0) setPagina(Math.floor(indice / HILERAS_POR_PAGINA) + 1)
    }
    // Solo al cambiar la zona elegida o al cargar el mapa: navegar páginas no debe saltar de vuelta.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [zona, totalHileras])

  const elegir = (id: number) => {
    window.location.hash = enlace('zonas', id)
  }

  return (
    <main className="sb-main">
      <Encabezado titulo="Zonas e hileras" sub={subtitulo(estructura)}>
        <SelectorRecorrido recorridos={recorridos} dias={dias} valor={recorrido} onCambiar={elegirRecorrido} />
      </Encabezado>

      <AvisoModelo estructura={estructura} />
      {mapa.error && <Aviso>No se pudo consultar la API: {mapa.error}</Aviso>}

      <div className="sb-row">
        <Tarjeta
          className="sb-col"
          titulo={`${estructura?.sector.nombre ?? 'Sector'} · ${plural(totalHileras, 'hilera')}, ${plural(zonas.length, 'zona')}`}
          extra={<LeyendaEstados />}
          pie={
            mapa.datos?.capturas_sin_zona
              ? `${sinZona(mapa.datos.capturas_sin_zona)}. Toca una zona para ver su ficha.`
              : 'Toca una zona para ver su ficha. El borde azul marca la zona seleccionada.'
          }
        >
          {zonasPagina.length ? <MapaZonas zonas={zonasPagina} seleccionada={zona} onElegir={elegir} /> : <p className="sb-muted">Cargando…</p>}
          {totalHileras > 0 && (
            <nav className="sb-paginacion" aria-label="Paginación de hileras">
              <p className="sb-paginacion-info">
                Hileras {hilerasPagina[0]}–{hilerasPagina[hilerasPagina.length - 1]} de {totalHileras} · Página {paginaActual} de {totalPaginas}
              </p>
              <button
                type="button"
                className="sb-btn sb-btn--secondary sb-btn--small"
                disabled={paginaActual <= 1}
                onClick={() => setPagina(paginaActual - 1)}
              >
                Anterior
              </button>
              <div className="sb-paginacion-numeros">
                {Array.from({ length: totalPaginas }, (_, i) => i + 1).map((n) => (
                  <button
                    key={n}
                    type="button"
                    className={`sb-paginacion-numero${n === paginaActual ? ' sb-paginacion-numero--activa' : ''}`}
                    aria-current={n === paginaActual ? 'page' : undefined}
                    aria-label={`Página ${n}`}
                    onClick={() => setPagina(n)}
                  >
                    {n}
                  </button>
                ))}
              </div>
              <button
                type="button"
                className="sb-btn sb-btn--secondary sb-btn--small"
                disabled={paginaActual >= totalPaginas}
                onClick={() => setPagina(paginaActual + 1)}
              >
                Siguiente
              </button>
            </nav>
          )}
        </Tarjeta>

        <aside className="sb-card sb-aside" aria-live="polite">
          {zona ? (
            <PanelZona key={zona} zona={zona} recorrido={recorrido} estructura={estructura} onElegirRecorrido={elegirRecorrido} />
          ) : (
            <Vacio icono="zonas" titulo="Elige una zona">
              Su ficha muestra la foto con las detecciones, los conteos y el historial.
            </Vacio>
          )}
        </aside>
      </div>
    </main>
  )
}

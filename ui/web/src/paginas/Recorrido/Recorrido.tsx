import { useState } from 'react'
import { api } from '../../api/cliente'
import type { EstadoCamara } from '../../api/tipos'
import { Vacio } from '../../componentes/Aviso'
import AlertaObstaculo from '../../componentes/AlertaObstaculo'
import Encabezado from '../../componentes/Encabezado'
import ListaCapturas from '../../componentes/ListaCapturas'
import Tarjeta from '../../componentes/Tarjeta'
import { useConsulta } from '../../hooks/useConsulta'
import { formatoHora } from '../../utilidades/formato'
import { subtitulo, type PropsPagina } from '../contexto'
import ControlRecorrido from './ControlRecorrido'
import EnVivo from './EnVivo'

const INTERVALO_CONTROL_MS = 2000
const INTERVALO_CAPTURAS_MS = 3000

export default function Recorrido({ estructura, elegirRecorrido, recargarRecorridos }: PropsPagina) {
  const control = useConsulta(api.control, [], INTERVALO_CONTROL_MS)
  const actual = control.datos?.recorrido ?? null
  const capturas = useConsulta(() => (actual ? api.capturas(actual, { limite: 8 }) : Promise.resolve([])), [actual], INTERVALO_CAPTURAS_MS)
  const [camara, setCamara] = useState<EstadoCamara | null>(null)
  const s = camara?.seguimiento
  const ultima = capturas.datos?.[0]?.fecha ?? null
  const backend = s?.backend
    ? `${s.backend}${s.proveedores?.length ? ` · ${s.proveedores.join(', ')}` : ''}`
    : '–'

  return (
    <main className="sb-main">
      <AlertaObstaculo />
      <Encabezado titulo="Recorrido" sub={subtitulo(estructura)} />
      <div className="sb-row">
        <div className="sb-col">
          <EnVivo onEstado={setCamara} />
        </div>
        <div className="sb-col sb-aside">
          <ControlRecorrido
            estructura={estructura}
            control={control}
            onCambio={() => {
              elegirRecorrido(null)
              recargarRecorridos()
            }}
          />
          <Tarjeta titulo="Salud del sistema" pie="Estado de la cámara, el detector y la última captura recibida.">
            <dl>
              <div className="sb-dl-row"><dt>Cámara</dt><dd>{camara?.video ? `${camara.fps} FPS` : 'Sin señal'}</dd></div>
              <div className="sb-dl-row">
                <dt>Detector</dt>
                <dd>{!camara ? 'Sin datos de transmisión' : s?.error_detector ? 'Error' : s?.cargando ? (s.activo ? 'Cargando…' : 'En espera') : s?.modelo ? 'Modelo cargado' : 'Sin modelo'}</dd>
              </div>
              <div className="sb-dl-row"><dt>Backend</dt><dd>{backend}</dd></div>
              <div className="sb-dl-row">
                <dt>Análisis en vivo</dt>
                <dd>{s?.activo && s.modelo ? `${s.analisis_fps || 0}/s` : 'Inactivo'}</dd>
              </div>
              <div className="sb-dl-row"><dt>Última captura</dt><dd>{ultima ? formatoHora(ultima) : '–'}</dd></div>
            </dl>
          </Tarjeta>
          <Tarjeta titulo="Capturas del recorrido" pie={actual ? `Recorrido ${actual}` : undefined}>
            {capturas.datos?.length ? (
              <ListaCapturas capturas={capturas.datos} />
            ) : (
              <Vacio icono="imagen" titulo="Sin capturas todavía">
                {control.datos?.corriendo && 'Aparecerán aquí a medida que el robot las envíe.'}
              </Vacio>
            )}
          </Tarjeta>
        </div>
      </div>
    </main>
  )
}

import { api } from '../api/cliente'
import { useConsulta } from '../hooks/useConsulta'
import Icono from './Icono'

const INTERVALO_MS = 1000

/** Alerta fija cuando el LiDAR ve un obstáculo al frente del robot (poste, planta, persona). */
export default function AlertaObstaculo() {
  const { datos } = useConsulta(api.obstaculo, [], INTERVALO_MS)
  if (!datos || (datos.nivel !== 'aviso' && datos.nivel !== 'critico')) return null
  const critico = datos.nivel === 'critico'
  const distancia = datos.distancia_m != null ? ` a ${datos.distancia_m.toFixed(1).replace('.', ',')} m` : ''
  return (
    <div className={`sb-alerta-obstaculo${critico ? ' sb-alerta-obstaculo--critica' : ''}`} role="alert">
      <Icono nombre="danger" />
      <strong>{critico ? 'Obstáculo muy cerca' : 'Obstáculo al frente'}{distancia}</strong>
      <span>Detenga el robot o cambie de rumbo.</span>
    </div>
  )
}

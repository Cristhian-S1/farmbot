import { useEffect, useState } from 'react'
import type { EstadoCamara } from '../../api/tipos'
import { Vacio } from '../../componentes/Aviso'
import Insignia from '../../componentes/Insignia'
import Tarjeta from '../../componentes/Tarjeta'
import { CAMARA_URL } from '../../config'
import './EnVivo.css'

const INTERVALO_MS = 1000
const CLAVE_SEGUIMIENTO = 'sabueso.envivo.seguimiento'

function leerPreferencia(): boolean {
  try {
    return localStorage.getItem(CLAVE_SEGUIMIENTO) !== '0'
  } catch {
    return true
  }
}

/**
 * Video MJPEG de `python3 -m transmision` (puerto 8080 del dock). Con el seguimiento activo,
 * el dock dibuja cada fruto con su número (#1, #2…) y lo mantiene mientras sigue a la vista.
 */
export default function EnVivo() {
  const [estado, setEstado] = useState<EstadoCamara | null>(null)
  // Cambia cuando vuelve el video, para que la imagen reabra la transmisión.
  const [conexion, setConexion] = useState(0)
  const [seguimiento, setSeguimiento] = useState(leerPreferencia)

  useEffect(() => {
    let activo = true
    let habiaVideo = false
    const consultar = () =>
      fetch(`${CAMARA_URL}/estado`)
        .then((r) => r.json() as Promise<EstadoCamara>)
        .then((datos) => {
          if (!activo) return
          if (datos.video && !habiaVideo) setConexion((n) => n + 1)
          habiaVideo = datos.video
          setEstado(datos)
        })
        .catch(() => {
          if (!activo) return
          habiaVideo = false
          setEstado(null)
        })

    consultar()
    const id = setInterval(consultar, INTERVALO_MS)
    return () => {
      activo = false
      clearInterval(id)
    }
  }, [])

  const cambiarSeguimiento = () => {
    const nuevo = !seguimiento
    setSeguimiento(nuevo)
    try {
      localStorage.setItem(CLAVE_SEGUIMIENTO, nuevo ? '1' : '0')
    } catch {
      // Sin almacenamiento local la preferencia dura solo esta visita.
    }
  }
  const reiniciar = () => {
    fetch(`${CAMARA_URL}/seguimiento/reiniciar`, { method: 'POST' }).catch(() => undefined)
  }

  const s = estado?.seguimiento
  const disponible = !!s
  const conSeguimiento = seguimiento && disponible
  const src = `${CAMARA_URL}/video?c=${conexion}${conSeguimiento ? '&seguimiento=1' : ''}`

  return (
    <Tarjeta
      titulo="En vivo"
      extra={
        estado?.video ? (
          <Insignia nivel="ok" texto={`${estado.fps} FPS`} />
        ) : (
          <Insignia nivel="vacio" texto="Sin señal" />
        )
      }
      pie={
        conSeguimiento
          ? 'Cámara frontal del Go2. Cada tomate lleva su número mientras se le sigue y se cuenta una sola vez; el conteo se mantiene hasta «Contar desde cero».'
          : 'Cámara frontal del Go2.'
      }
    >
      {estado?.video ? (
        <>
          <img
            className="sb-video"
            src={src}
            alt={conSeguimiento ? 'Video en vivo con los frutos detectados y su número' : 'Video en vivo de la cámara frontal del robot'}
          />
          <div className="sb-envivo-barra">
            {disponible && (
              <button type="button" className="sb-btn sb-btn--secondary sb-btn--small" aria-pressed={seguimiento} onClick={cambiarSeguimiento}>
                {seguimiento ? 'Ocultar seguimiento' : 'Seguir tomates'}
              </button>
            )}
            {conSeguimiento && s && (
              <>
                {!s.modelo && s.activo ? (
                  <span className="sb-muted">El dock no tiene modelo: no se detecta nada.</span>
                ) : (
                  <dl className="sb-envivo-conteo" aria-live="polite">
                    <div><dt>Contados</dt><dd>{s.total}</dd></div>
                    <div><dt>A la vista</dt><dd>{s.a_la_vista}</dd></div>
                    <div><dt>Verdes</dt><dd>{s.conteo.tomate_verde ?? 0}</dd></div>
                    <div><dt>Maduros</dt><dd>{s.conteo.tomate_maduro ?? 0}</dd></div>
                    <div><dt>Análisis</dt><dd>{s.analisis_fps ? `${s.analisis_fps}/s` : '–'}</dd></div>
                  </dl>
                )}
                <button type="button" className="sb-link" onClick={reiniciar}>
                  Contar desde cero
                </button>
              </>
            )}
          </div>
        </>
      ) : (
        <Vacio icono="camara" titulo={estado ? 'La cámara no envía video' : 'Sin transmisión del robot'}>
          En el dock: <code>cd ~/Workspace/farmbot/src && python3 -m transmision</code>
        </Vacio>
      )}
    </Tarjeta>
  )
}

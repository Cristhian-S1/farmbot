// Respuestas de la API Flask (ver ui/api/app.py y ui/api/almacenamiento.py).

export type EstadoZona = 'sin_datos' | 'pendiente' | 'revisar_maleza' | 'revisar_follaje' | 'sin_alertas'
export type EstadoRecorrido = 'en_curso' | 'completado' | 'incompleto' | 'cancelado'
export type GrupoClase = 'fruto' | 'maleza' | 'follaje' | 'otro'

export interface Clase {
  codigo: string
  nombre: string
  grupo: GrupoClase
}

export interface Estructura {
  sector: {
    id: number
    nombre: string
    predio: string
    hileras: { numero: number; zonas: { id: number; numero: number }[] }[]
  }
  clases: Clase[]
  /** Clases que el modelo desplegado realmente evalúa; el resto se muestra como "No evaluado". */
  clases_evaluadas?: string[]
}

export interface Recorrido {
  id: string
  estado: EstadoRecorrido
  inicio: string
  fin: string | null
  iniciado_por: string | null
  modelo: string | null
  modelo_version: string | null
  capturas: number
  zonas: number
  sin_zona: number
  alertas: number
  zonas_maleza: number
  zonas_follaje: number
  /** Frutos distintos: cada número de seguimiento cuenta una vez. */
  verdes: number
  maduros: number
}

/** Un día con recorridos; el mapa de un día junta todos sus recorridos. */
export interface Dia {
  dia: string
  recorridos: number
  inicio: string
  fin: string
  en_curso: number
  capturas: number
  zonas: number
  zonas_maleza: number
  zonas_follaje: number
  verdes: number
  maduros: number
}

export interface ResumenZona {
  capturas: number
  pendientes: number
  sin_foto: number
  verdes: number
  maduros: number
  maleza: number
  follaje: number
  ultima_captura: string | null
}

export interface ZonaMapa extends ResumenZona {
  id: number
  hilera: number
  numero: number
  estado: EstadoZona
}

export interface Mapa {
  /** El recorrido mostrado, o null si se muestra un día completo. */
  recorrido: string | null
  dia: string | null
  recorridos: string[]
  zonas: ZonaMapa[]
  capturas: number
  capturas_sin_zona: number
  verdes: number
  maduros: number
}

export interface Deteccion {
  clase: string
  nombre: string
  grupo: GrupoClase
  confianza: number
  caja: [number, number, number, number]
  /** Número del fruto según el rastreador del robot, dentro de su recorrido. */
  seguimiento: number | null
}

export interface Captura {
  id: string
  recorrido_id: string
  zona_id: number | null
  hilera: number | null
  zona: number | null
  fecha: string
  foto: string | null
  analisis: 'pendiente' | 'listo' | 'error'
  detecciones: Deteccion[]
}

type RecorridoFicha = Omit<Recorrido, 'capturas' | 'zonas' | 'sin_zona' | 'alertas' | 'zonas_maleza' | 'zonas_follaje' | 'verdes' | 'maduros'>

export interface Ficha {
  id: number
  hilera: number
  numero: number
  estado: EstadoZona
  resumen: ResumenZona
  dia: string | null
  /** El más reciente de los recorridos mostrados. */
  recorrido: RecorridoFicha | null
  recorridos: RecorridoFicha[]
  capturas: Captura[]
}

export interface RenglonHistorial extends ResumenZona {
  recorrido: string
  inicio: string
  estado_recorrido: EstadoRecorrido
  estado: EstadoZona
}

export interface EstadoControl {
  corriendo: boolean
  recorrido: string | null
  hilera: number | string | null
  zona: number | string | null
  salida: string[]
}

export interface EstadoSeguimiento {
  activo: boolean
  modelo: boolean
  backend?: string
  proveedores?: string[]
  error_detector?: boolean
  analisis_fps: number
  a_la_vista: number
  total: number
  conteo: Record<string, number>
}

export interface EstadoCamara {
  fps: number
  video: boolean
  /** Ausente si la transmisión del dock es anterior al seguimiento. */
  seguimiento?: EstadoSeguimiento
}

export interface Obstaculo {
  nivel: 'libre' | 'aviso' | 'critico' | 'sin_datos'
  distancia_m: number | null
}

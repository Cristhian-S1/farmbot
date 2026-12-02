"""Rastreador de detecciones por asociación de cajas (estilo SORT, sin dependencias extra).

En el dock el detector analiza unos 2 cuadros por segundo, así que entre un análisis y el
siguiente la caja de un fruto puede moverse bastante. Por eso la asociación usa dos criterios:

1. IoU entre la caja predicha del seguimiento (última caja + velocidad) y la detección.
2. Si no se solapan lo suficiente, la distancia entre centros relativa al tamaño de la caja.

Solo se asocian detecciones del mismo grupo (`tomate_verde` y `tomate_maduro` son el mismo
fruto aunque el modelo dude entre ambas clases; la clase final es la más votada).

Un seguimiento recibe número solo cuando se confirma (`min_golpes` detecciones), así un falso
positivo de un solo cuadro no consume números ni cuenta como fruto.
"""
from collections import Counter, namedtuple
from math import sqrt


# Lo que devuelve `actualizar` por cada fruto confirmado visto en el cuadro.
# `nuevo` es True solo en el cuadro en que el fruto se confirma (para contarlo una vez).
Seguido = namedtuple("Seguido", ["id", "clase", "confianza", "caja", "nuevo"])


def asignar(puntajes, minimo=0.0):
    """Asignación óptima (húngara) que maximiza la suma de puntajes.

    Devuelve [(fila, columna)] para los pares con puntaje > `minimo`. Es O(n²m) y con ≤30
    pistas tarda menos de 1 ms; evita que el mejor par aislado le robe la detección a otra pista.
    """
    if not puntajes or not puntajes[0]:
        return []
    n, m = len(puntajes), len(puntajes[0])
    # La implementación clásica resuelve n filas ≤ m columnas; si hay más pistas, se traspone.
    traspuesta = n > m
    costos = [[1.0 - float(p) for p in fila] for fila in puntajes]
    if traspuesta:
        costos = [list(fila) for fila in zip(*costos)]
        n, m = m, n
    inf = float("inf")
    u, v = [0.0] * (n + 1), [0.0] * (m + 1)
    p, camino = [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minimo_fila, usado = [inf] * (m + 1), [False] * (m + 1)
        while True:
            usado[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, m + 1):
                if not usado[j]:
                    actual = costos[i0 - 1][j - 1] - u[i0] - v[j]
                    if actual < minimo_fila[j]:
                        minimo_fila[j], camino[j] = actual, j0
                    if minimo_fila[j] < delta:
                        delta, j1 = minimo_fila[j], j
            for j in range(m + 1):
                if usado[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minimo_fila[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = camino[j0]
            p[j0] = p[j1]
            j0 = j1
    asignacion = [-1] * n
    for j in range(1, m + 1):
        if p[j]:
            asignacion[p[j] - 1] = j - 1
    pares = [(i, j) for i, j in enumerate(asignacion) if j >= 0]
    if traspuesta:
        pares = [(j, i) for i, j in pares]
    return [(i, j) for i, j in pares if puntajes[i][j] > minimo]


def desplazar(seguidos, dx, dy, ancho, alto):
    """Mueve las cajas de `seguidos` (dx, dy) píxeles, las recorta al cuadro de `ancho` x `alto`
    y descarta las que quedan fuera. Sirve para llevar las cajas de un análisis a un cuadro
    posterior del video cuando la cámara se movió entre ambos."""
    salida = []
    for s in seguidos:
        x1, y1, x2, y2 = s.caja
        x1, x2 = max(int(round(x1 + dx)), 0), min(int(round(x2 + dx)), ancho)
        y1, y2 = max(int(round(y1 + dy)), 0), min(int(round(y2 + dy)), alto)
        if x2 > x1 and y2 > y1:
            salida.append(s._replace(caja=(x1, y1, x2, y2)))
    return salida


def grupo(clase):
    """'tomate_verde' → 'tomate'; 'maleza' → 'maleza'."""
    return clase.split("_", 1)[0]


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def _centro(c):
    return (c[0] + c[2]) / 2.0, (c[1] + c[3]) / 2.0


class _Pista:
    def __init__(self, deteccion):
        self.id = None
        self.caja = tuple(float(v) for v in deteccion.caja)
        self.velocidad = (0.0, 0.0)
        self.votos = Counter({deteccion.clase: deteccion.confianza})
        self.grupo = grupo(deteccion.clase)
        self.confianza = deteccion.confianza
        self.golpes = 1
        self.perdidos = 0

    @property
    def clase(self):
        return self.votos.most_common(1)[0][0]

    def prediccion(self):
        dx, dy = self.velocidad
        x1, y1, x2, y2 = self.caja
        return (x1 + dx, y1 + dy, x2 + dx, y2 + dy)

    def actualizar(self, deteccion):
        (cx0, cy0), (cx1, cy1) = _centro(self.caja), _centro(deteccion.caja)
        # Velocidad suavizada, en píxeles por análisis.
        self.velocidad = (0.5 * self.velocidad[0] + 0.5 * (cx1 - cx0), 0.5 * self.velocidad[1] + 0.5 * (cy1 - cy0))
        self.caja = tuple(float(v) for v in deteccion.caja)
        self.votos[deteccion.clase] += deteccion.confianza
        self.confianza = deteccion.confianza
        self.golpes += 1
        self.perdidos = 0


class Rastreador:
    def __init__(self, min_golpes=2, max_perdidos=5, iou_min=0.2, distancia_max=1.2,
                 umbral_alta=0.5, umbral_baja=0.3, relacion_tamano=(0.5, 2.0)):
        """`max_perdidos`: análisis seguidos sin ver un fruto antes de olvidarlo.
        `distancia_max`: distancia entre centros, en tamaños de caja, para asociar sin solape.
        `umbral_alta`/`umbral_baja`: las detecciones de baja confianza solo actualizan pistas
        existentes, nunca crean una nueva (asociación en dos etapas, como ByteTrack).
        `relacion_tamano`: cociente de lados aceptado entre la caja predicha y la detección."""
        self.min_golpes = max(1, int(min_golpes))
        self.max_perdidos = max_perdidos
        self.iou_min = iou_min
        self.distancia_max = distancia_max
        self.umbral_alta = umbral_alta
        self.umbral_baja = umbral_baja
        self.relacion_min, self.relacion_max = relacion_tamano
        self._pistas = []
        self._siguiente_id = 1
        # Clase final de cada fruto confirmado, incluso de los que ya salieron de cuadro.
        self._clases = {}

    @property
    def total(self):
        """Frutos (u otros hallazgos) distintos confirmados desde que empezó el seguimiento."""
        return len(self._clases)

    def conteo(self):
        """Hallazgos distintos por clase, con la clase más votada de cada uno."""
        return dict(Counter(self._clases.values()))

    def activos(self):
        return sum(1 for p in self._pistas if p.id is not None and p.perdidos == 0)

    def _puntaje(self, pista, deteccion):
        if pista.grupo != grupo(deteccion.clase):
            return 0.0
        prevista = pista.prediccion()
        lado_previsto = sqrt(max((prevista[2] - prevista[0]) * (prevista[3] - prevista[1]), 0.0))
        lado_detectado = sqrt(max((deteccion.caja[2] - deteccion.caja[0]) * (deteccion.caja[3] - deteccion.caja[1]), 0.0))
        if lado_previsto <= 0 or lado_detectado <= 0:
            return 0.0
        relacion = lado_detectado / lado_previsto
        if not (self.relacion_min <= relacion <= self.relacion_max):
            return 0.0
        solape = iou(prevista, deteccion.caja)
        if solape >= self.iou_min:
            return 1.0 + solape
        (px, py), (dx, dy) = _centro(prevista), _centro(deteccion.caja)
        distancia = ((px - dx) ** 2 + (py - dy) ** 2) ** 0.5 / lado_previsto
        return max(0.0, 1.0 - distancia / self.distancia_max)

    def _asociar(self, detecciones, indices_pistas, indices_detecciones):
        """Empareja los índices dados con asignación húngara; devuelve (pista, detección)."""
        if not indices_pistas or not indices_detecciones:
            return []
        puntajes = [[self._puntaje(self._pistas[i], detecciones[j]) for j in indices_detecciones]
                    for i in indices_pistas]
        return [(indices_pistas[i], indices_detecciones[j])
                for i, j in asignar(puntajes) if puntajes[i][j] > 0]

    def actualizar(self, detecciones, desplazamiento=(0.0, 0.0)):
        """Asocia las detecciones de un cuadro y devuelve los `Seguido` confirmados en él.

        `desplazamiento`: movimiento global de la imagen entre análisis (cámara que gira o
        avanza), en píxeles; se aplica a las cajas predichas antes de asociar. Permite mantener
        el número cuando el robot se mueve aunque el IoU entre cuadros sea nulo.
        """
        dx, dy = desplazamiento
        if dx or dy:
            for p in self._pistas:
                p.caja = (p.caja[0] + dx, p.caja[1] + dy, p.caja[2] + dx, p.caja[3] + dy)

        indices = list(range(len(detecciones)))
        altas = [j for j in indices if detecciones[j].confianza >= self.umbral_alta]
        bajas = [j for j in indices if self.umbral_baja <= detecciones[j].confianza < self.umbral_alta]
        asignadas, usadas = {}, set()
        for i, j in self._asociar(detecciones, list(range(len(self._pistas))), altas):
            self._pistas[i].actualizar(detecciones[j])
            asignadas[j] = self._pistas[i]
            usadas.add(i)
        # Segunda etapa: las detecciones dudosas solo rescatan pistas que quedaron sin pareja.
        restantes = [i for i in range(len(self._pistas)) if i not in usadas]
        for i, j in self._asociar(detecciones, restantes, bajas):
            self._pistas[i].actualizar(detecciones[j])
            asignadas[j] = self._pistas[i]
            usadas.add(i)

        for i, p in enumerate(self._pistas):
            if i not in usadas:
                p.perdidos += 1
        self._pistas = [p for p in self._pistas if p.perdidos <= self.max_perdidos]
        for j in altas:
            if j not in asignadas:
                asignadas[j] = _Pista(detecciones[j])
                self._pistas.append(asignadas[j])

        salida = []
        for j in indices:
            p = asignadas.get(j)
            if p is None:
                continue
            nuevo = False
            if p.id is None and p.golpes >= self.min_golpes:
                p.id, nuevo = self._siguiente_id, True
                self._siguiente_id += 1
            if p.id is None:
                continue
            self._clases[p.id] = p.clase
            caja = tuple(int(round(v)) for v in p.caja)
            salida.append(Seguido(p.id, p.clase, p.confianza, caja, nuevo))
        return salida

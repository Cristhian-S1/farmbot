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

# Lo que devuelve `actualizar` por cada fruto confirmado visto en el cuadro.
# `nuevo` es True solo en el cuadro en que el fruto se confirma (para contarlo una vez).
Seguido = namedtuple("Seguido", ["id", "clase", "confianza", "caja", "nuevo"])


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
    def __init__(self, min_golpes=2, max_perdidos=5, iou_min=0.2, distancia_max=1.2):
        """`max_perdidos`: análisis seguidos sin ver un fruto antes de olvidarlo.
        `distancia_max`: distancia entre centros, en tamaños de caja, para asociar sin solape."""
        self.min_golpes = max(1, int(min_golpes))
        self.max_perdidos = max_perdidos
        self.iou_min = iou_min
        self.distancia_max = distancia_max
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
        solape = iou(prevista, deteccion.caja)
        if solape >= self.iou_min:
            return 1.0 + solape
        (px, py), (dx, dy) = _centro(prevista), _centro(deteccion.caja)
        lado = max(((prevista[2] - prevista[0]) * (prevista[3] - prevista[1])) ** 0.5, 1.0)
        distancia = ((px - dx) ** 2 + (py - dy) ** 2) ** 0.5 / lado
        return max(0.0, 1.0 - distancia / self.distancia_max)

    def actualizar(self, detecciones):
        """Asocia las detecciones de un cuadro y devuelve los `Seguido` confirmados en él."""
        pares = []
        for i, p in enumerate(self._pistas):
            for j, d in enumerate(detecciones):
                puntaje = self._puntaje(p, d)
                if puntaje > 0:
                    pares.append((puntaje, i, j))
        pares.sort(reverse=True)
        usadas, asignadas = set(), {}
        for _, i, j in pares:
            if i in usadas or j in asignadas:
                continue
            usadas.add(i)
            asignadas[j] = self._pistas[i]
            self._pistas[i].actualizar(detecciones[j])

        for i, p in enumerate(self._pistas):
            if i not in usadas:
                p.perdidos += 1
        self._pistas = [p for p in self._pistas if p.perdidos <= self.max_perdidos]
        for j, d in enumerate(detecciones):
            if j not in asignadas:
                asignadas[j] = _Pista(d)
                self._pistas.append(asignadas[j])

        salida = []
        for j in range(len(detecciones)):
            p = asignadas[j]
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

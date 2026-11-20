"""Prepara GROUNDBASED_WEED (ODbL 1.0, DIGITAL.CSIC 10261/396144) para entrenar maleza.

Lee las anotaciones Pascal VOC. Las cinco especies de maleza se agrupan en la clase 1
(`maleza`); la planta de tomate (LYPES) no lleva caja porque es fondo, así que una imagen
con solo tomate queda como ejemplo negativo. Las imágenes con la clase NR (no reconocida)
se descartan: no se puede mapear con seguridad. Reescala con lado largo 960 conservando la
proporción y descarta cajas de menos de 4 px, igual que `preparar_datos.py`.

Splits 70/15/15 por bloques contiguos de nombre de archivo, con semilla 42: fotos vecinas
de la misma sesión o lugar no caen unas en train y otras en test.

    SABUESO_CLASES=maleza python ml/preparar_maleza.py --origen datos/groundbased

Cada `<split>.json` tiene, por imagen, `archivo`, `ancho`, `alto`, `fuente`
("groundbased"), `cajas` en [x1, y1, x2, y2] y `etiquetas` (1 = maleza).
"""
import argparse
import collections
import json
import os
import random
import re
import xml.etree.ElementTree as ET

import cv2

LADO_MIN_CAJA = 4  # píxeles tras reescalar; cajas más pequeñas no son aprendibles
MALEZAS = {"SOLNI", "POROL", "SETVE", "ECHCG", "CYPRO"}
TOMATE = "LYPES"
NO_RECONOCIDA = "NR"
SPLITS = ("train", "val", "test")


def clase_sabueso(nombre):
    """Clase de Sabueso para una etiqueta EPPO: 1 maleza, 0 fondo (tomate) o None (descartar)."""
    nombre = nombre.strip().upper()
    if nombre in MALEZAS:
        return 1
    if nombre == TOMATE:
        return 0
    if nombre == NO_RECONOCIDA:
        return None
    raise ValueError("clase EPPO desconocida: %s" % nombre)


def leer_voc(ruta):
    """Devuelve (archivo, ancho, alto, [(nombre, x1, y1, x2, y2)]) de un XML Pascal VOC."""
    raiz = ET.parse(ruta).getroot()
    archivo = raiz.findtext("filename")
    ancho, alto = raiz.findtext("size/width"), raiz.findtext("size/height")
    objetos = []
    for obj in raiz.findall("object"):
        caja = obj.find("bndbox")
        objetos.append((obj.findtext("name"), float(caja.findtext("xmin")), float(caja.findtext("ymin")),
                        float(caja.findtext("xmax")), float(caja.findtext("ymax"))))
    if not archivo or ancho is None or alto is None:
        raise ValueError("XML incompleto: %s" % ruta)
    return archivo, int(ancho), int(alto), objetos


def mapear_objetos(objetos):
    """Devuelve (cajas, etiquetas, especies, descartar). `especies` cuenta antes de agrupar."""
    cajas, etiquetas, especies = [], [], collections.Counter()
    descartar = False
    for nombre, x1, y1, x2, y2 in objetos:
        clase = clase_sabueso(nombre)
        if clase is None:
            descartar = True
            continue
        especies[nombre.strip().upper()] += 1
        if clase == 0:  # tomate: fondo, sin caja
            continue
        cajas.append([x1, y1, x2, y2])
        etiquetas.append(clase)
    return cajas, etiquetas, especies, descartar


def filtrar_cajas(cajas, etiquetas, k):
    """Reescala por k y descarta cajas con algún lado menor que LADO_MIN_CAJA."""
    salida_c, salida_e = [], []
    for (x1, y1, x2, y2), etiqueta in zip(cajas, etiquetas):
        ancho, alto = (x2 - x1) * k, (y2 - y1) * k
        if ancho < LADO_MIN_CAJA or alto < LADO_MIN_CAJA:
            continue
        salida_c.append([round(x1 * k, 1), round(y1 * k, 1), round(x2 * k, 1), round(y2 * k, 1)])
        salida_e.append(etiqueta)
    return salida_c, salida_e


def _numero(nombre):
    """Clave natural: los dígitos del nombre (IMG_4987.JPG -> 4987)."""
    digitos = re.findall(r"\d+", os.path.basename(nombre))
    return (int(digitos[-1]) if digitos else 0, os.path.basename(nombre).lower())


def inventariar(origen):
    """[(grupo, ruta_xml)] ordenado por grupo y número de imagen."""
    encontrados = []
    for raiz, _, archivos in os.walk(origen):
        for nombre in archivos:
            if nombre.lower().endswith(".xml"):
                ruta = os.path.join(raiz, nombre)
                grupo = os.path.relpath(ruta, origen).split(os.sep)[0]
                encontrados.append((grupo, ruta))
    encontrados.sort(key=lambda p: (p[0], _numero(p[1])))
    return encontrados


def repartir(bloques, semilla):
    """Asigna bloques a train/val/test por grupo, ~70/15/15, con semilla fija.

    Se reparte por número de bloques (no por imagen) para que val y test nunca queden
    vacíos cuando un grupo tiene pocos bloques.
    """
    azar = random.Random(semilla)
    asignacion = []
    for grupo in sorted({g for g, _ in bloques}):
        propios = [b for b in bloques if b[0] == grupo]
        azar.shuffle(propios)
        total = len(propios)
        n_val = max(1, int(round(0.15 * total))) if total >= 3 else 0
        n_test = max(1, int(round(0.15 * total))) if total >= 3 else 0
        cortes = {"train": total - n_val - n_test, "val": n_val, "test": n_test}
        inicio = 0
        for split in SPLITS:
            for bloque in propios[inicio:inicio + cortes[split]]:
                asignacion.append((split, bloque))
            inicio += cortes[split]
    return asignacion


def _imagen_de(xml, archivo):
    """Ruta real de la imagen: usa el nombre del XML y tolera mayúsculas o carpeta hermana."""
    carpeta = os.path.dirname(xml)
    candidatos = [os.path.join(carpeta, archivo), os.path.join(os.path.dirname(carpeta), "images", archivo),
                  os.path.join(os.path.dirname(carpeta), os.path.basename(archivo))]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta
    buscado = os.path.basename(archivo).lower()
    for raiz, _, nombres in os.walk(os.path.dirname(carpeta)):
        for nombre in nombres:
            if nombre.lower() == buscado:
                return os.path.join(raiz, nombre)
    return None


def preparar(origen, salida, lado, bloque, semilla, maximo):
    encontrados = inventariar(origen)
    if not encontrados:
        raise SystemExit("no hay XML de anotaciones en %s" % origen)
    bloques = []
    for grupo in sorted({g for g, _ in encontrados}):
        rutas = [r for g, r in encontrados if g == grupo]
        for i in range(0, len(rutas), bloque):
            bloques.append((grupo, rutas[i:i + bloque]))
    if maximo:
        bloques = [(g, b[:maximo]) for g, b in bloques[:1]]

    asignacion = repartir(bloques, semilla)
    por_split = {s: [(g, r) for sp, (g, rutas) in asignacion if sp == s for r in rutas] for s in SPLITS}

    total_imagenes = len(encontrados)
    descartadas_nr = []
    for split in SPLITS:
        os.makedirs(os.path.join(salida, split), exist_ok=True)
        items, cajas_total, especies, usados = [], 0, collections.Counter(), set()
        for _, xml in por_split[split]:
            archivo, _, _, objetos = leer_voc(xml)
            cajas, etiquetas, cuenta, descartar = mapear_objetos(objetos)
            if descartar:
                descartadas_nr.append(xml)
                continue
            ruta_img = _imagen_de(xml, archivo)
            if ruta_img is None:
                raise SystemExit("no encuentro la imagen de %s (dice %s)" % (xml, archivo))
            cuadro = cv2.imread(ruta_img)
            if cuadro is None:
                raise SystemExit("no se puede leer la imagen: %s" % ruta_img)
            alto, ancho = cuadro.shape[:2]
            k = lado / max(ancho, alto)
            if k < 1:
                cuadro = cv2.resize(cuadro, (round(ancho * k), round(alto * k)), interpolation=cv2.INTER_AREA)
            else:
                k = 1.0
            cajas, etiquetas = filtrar_cajas(cajas, etiquetas, k)
            nombre = os.path.basename(ruta_img)  # TOMATO_1 y TOMATO_2 pueden repetir IMG_xxxx
            base, extension = os.path.splitext(nombre)
            while nombre.lower() in usados:
                nombre = "%s_%d%s" % (base, len(usados) + 1, extension)
            usados.add(nombre.lower())
            cv2.imwrite(os.path.join(salida, split, nombre), cuadro, [cv2.IMWRITE_JPEG_QUALITY, 92])
            items.append({"archivo": nombre, "ancho": cuadro.shape[1], "alto": cuadro.shape[0],
                          "fuente": "groundbased", "cajas": cajas, "etiquetas": etiquetas})
            cajas_total += len(cajas)
            especies.update(cuenta)
        with open(os.path.join(salida, split + ".json"), "w") as f:
            json.dump(items, f)
        negativas = sum(1 for i in items if not i["cajas"])
        print("%s: %d imágenes (%d sin cajas), %d cajas; por especie: %s"
              % (split, len(items), negativas, cajas_total, dict(sorted(especies.items()))))

    print("descartadas por NR: %d de %d imágenes (%.1f %%)"
          % (len(descartadas_nr), total_imagenes, 100.0 * len(descartadas_nr) / total_imagenes))
    if len(descartadas_nr) > 0.20 * total_imagenes:
        raise SystemExit("más del 20 %% de las imágenes tienen NR: detente y revísalo antes de seguir")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--origen", default="datos/groundbased")
    p.add_argument("--salida", default=None, help="por defecto <origen>/prep")
    p.add_argument("--lado", type=int, default=960, help="lado largo en píxeles")
    p.add_argument("--bloque", type=int, default=20, help="imágenes por bloque contiguo")
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--maximo", type=int, default=0, help="máximo de imágenes por bloque (humo)")
    a = p.parse_args()
    preparar(a.origen, a.salida or os.path.join(a.origen, "prep"), a.lado, a.bloque, a.semilla, a.maximo)


if __name__ == "__main__":
    main()

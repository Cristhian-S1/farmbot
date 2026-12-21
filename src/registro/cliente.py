"""Envío de capturas del robot a la web del cliente (ui/).

Cada captura es un JSON con la foto en base64 y sus detecciones, enviado por
POST a `<UI_URL>/api/capturas`. Si la web no responde o falla temporalmente, el
registro se guarda en una cola local (escritura atómica) y se reintenta en el
siguiente envío. Una captura rechazada para siempre (HTTP 4xx, salvo timeout o
límite de tasa) o un archivo corrupto se mueve a `cuarentena/` para no bloquear
la cola.
"""
import json
import os
import shutil
import urllib.error
import urllib.request
from datetime import datetime


class ClienteRegistro:
    def __init__(self, url_ui, pendientes_dir, timeout=5):
        self.url_ui = url_ui.rstrip("/")
        self.url = self.url_ui + "/api/capturas"
        self.pendientes_dir = pendientes_dir
        self.cuarentena_dir = os.path.join(os.path.dirname(os.path.abspath(pendientes_dir)), "cuarentena")
        self.timeout = timeout
        os.makedirs(pendientes_dir, exist_ok=True)

    def registrar(self, registro):
        """Envía un registro; si falla temporalmente queda en la cola. Devuelve True si se envió."""
        self.reintentar_pendientes()
        resultado = self._enviar_resultado(registro)
        if resultado == "ok":
            return True
        if resultado == "permanente":
            self._cuarentenar_datos(registro, "rechazado por la API")
            return False
        self._guardar_pendiente(registro)
        return False

    def reintentar_pendientes(self):
        """Reenvía en orden. Los corruptos o rechazados van a cuarentena y no frenan al resto."""
        try:
            nombres = sorted(os.listdir(self.pendientes_dir))
        except OSError:
            return
        for nombre in nombres:
            if not nombre.endswith(".json"):
                continue
            ruta = os.path.join(self.pendientes_dir, nombre)
            try:
                with open(ruta, encoding="utf-8") as f:
                    registro = json.load(f)
            except (OSError, ValueError) as e:
                print("registro: pendiente ilegible %s (%s), a cuarentena" % (nombre, e), flush=True)
                self._mover_a_cuarentena(ruta)
                continue
            resultado = self._enviar_resultado(registro)
            if resultado == "ok":
                try:
                    os.remove(ruta)
                except OSError:
                    pass
            elif resultado == "permanente":
                print("registro: %s rechazado por la API, a cuarentena" % nombre, flush=True)
                self._mover_a_cuarentena(ruta)
            else:
                # Error temporal: se conserva el orden y se reintenta en el próximo envío.
                return

    def finalizar(self, recorrido_id, estado):
        """Avisa a la web que el recorrido terminó. Si no responde, la web lo verá en curso."""
        self.reintentar_pendientes()
        url = "%s/api/recorridos/%s/fin" % (self.url_ui, recorrido_id)
        return self._enviar_resultado({"estado": estado}, url) == "ok"

    def _enviar(self, registro, url=None):
        return self._enviar_resultado(registro, url) == "ok"

    def _enviar_resultado(self, registro, url=None):
        """Devuelve 'ok', 'reintentar' (red/5xx) o 'permanente' (4xx que no se arregla reintentando)."""
        datos = json.dumps(registro).encode()
        req = urllib.request.Request(url or self.url, data=datos, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return "ok" if 200 <= r.status < 300 else "reintentar"
        except urllib.error.HTTPError as e:
            # 408 (timeout) y 429 (rate limit) sí son temporales; el resto de 4xx no.
            permanente = 400 <= e.code < 500 and e.code not in (408, 429)
            print("registro: la API respondió %s%s" % (e.code, "" if permanente else " (se reintentará)"), flush=True)
            return "permanente" if permanente else "reintentar"
        except (urllib.error.URLError, OSError) as e:
            print("registro: no se pudo enviar (%s)" % e, flush=True)
            return "reintentar"

    def _guardar_pendiente(self, registro):
        os.makedirs(self.pendientes_dir, exist_ok=True)
        ruta = os.path.join(self.pendientes_dir, "%s.json" % registro["id"])
        temporal = ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(registro, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporal, ruta)

    def _cuarentenar_datos(self, registro, motivo):
        self._escribir_cuarentena("%s.json" % registro.get("id", "sin_id"), registro, motivo)

    def _mover_a_cuarentena(self, ruta):
        os.makedirs(self.cuarentena_dir, exist_ok=True)
        nombre = os.path.basename(ruta)
        destino = os.path.join(self.cuarentena_dir, nombre)
        if os.path.exists(destino):
            destino = os.path.join(self.cuarentena_dir, "%s-%s" % (datetime.now().strftime("%Y%m%d-%H%M%S"), nombre))
        try:
            os.replace(ruta, destino)
        except OSError:
            shutil.move(ruta, destino)

    def _escribir_cuarentena(self, nombre, registro, motivo):
        os.makedirs(self.cuarentena_dir, exist_ok=True)
        ruta = os.path.join(self.cuarentena_dir, nombre)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"motivo": motivo, "captura": registro}, f)

"""Pruebas de la API. Desde ui/api: python3 -m unittest"""
import base64
import json
import os
import sys
import tempfile
import time
import unittest

from almacenamiento import Almacenamiento
from app import crear_app
from control import ControlRecorrido, python_robot

ESTRUCTURA = {"sector": "Invernadero A", "predio": "Pampa Concordia", "hileras": 2, "zonas_por_hilera": 3}
FOTO = base64.b64encode(b"\xff\xd8\xff\xd9").decode()


def captura(id_, hilera=1, zona=1, detecciones=(), recorrido="R1", fecha="2026-11-04T10:00:00"):
    return {"id": id_, "recorrido": recorrido, "fecha": fecha, "hilera": hilera, "zona": zona,
            "foto_jpeg": FOTO, "detecciones": [
                {"clase": c, "confianza": 0.9, "caja": [1, 2, 3, 4]} for c in detecciones]}


class BaseApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.datos = self.tmp.name
        self.almacenamiento = Almacenamiento(self.datos, ESTRUCTURA)
        self.src = os.path.join(self.datos, "src")
        os.makedirs(os.path.join(self.src, "recorrido"))
        self.control = ControlRecorrido(self.almacenamiento, self.src, sys.executable,
                                        "http://127.0.0.1:1", self.datos)
        self.cliente = crear_app(self.almacenamiento, self.control, web_dir=self.datos, datos_dir=self.datos).test_client()

    def tearDown(self):
        self.control.detener()
        self.tmp.cleanup()

    def zona(self, mapa, hilera, numero):
        return next(z for z in mapa["zonas"] if z["hilera"] == hilera and z["numero"] == numero)


class PruebasCapturas(BaseApi):
    def test_estructura_crea_hileras_y_zonas(self):
        datos = self.cliente.get("/api/estructura").get_json()
        self.assertEqual(datos["sector"]["nombre"], "Invernadero A")
        self.assertEqual([len(h["zonas"]) for h in datos["sector"]["hileras"]], [3, 3])

    def test_captura_repetida_no_se_duplica(self):
        r = self.cliente.post("/api/capturas", json=captura("a", detecciones=["maleza"]))
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.get_json()["nueva"])
        r = self.cliente.post("/api/capturas", json=captura("a", detecciones=["maleza"]))
        self.assertFalse(r.get_json()["nueva"])
        self.assertEqual(len(self.cliente.get("/api/capturas").get_json()), 1)

    def test_formato_antiguo_de_registros(self):
        registro = {"id": "b", "recorrido": "R1", "fecha": "2026-11-04T10:00:00", "clase": "maleza",
                    "confianza": 0.8, "caja": [1, 2, 3, 4], "hilera": "1", "zona": None}
        self.assertEqual(self.cliente.post("/api/registros", json=registro).status_code, 201)
        capturas = self.cliente.get("/api/capturas").get_json()
        self.assertEqual(capturas[0]["detecciones"][0]["clase"], "maleza")
        self.assertIsNone(capturas[0]["zona_id"])

    def test_captura_incompleta_responde_400(self):
        r = self.cliente.post("/api/capturas", json={"id": "x"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("faltan campos", r.get_json()["error"])


class PruebasMapa(BaseApi):
    def test_estados_de_las_zonas(self):
        self.cliente.post("/api/capturas", json=captura("1", 1, 1))
        self.cliente.post("/api/capturas", json=captura("2", 1, 2, ["maleza", "tomate_verde"]))
        self.cliente.post("/api/capturas", json=captura("3", 1, 3, ["follaje_mancha"]))
        self.cliente.post("/api/capturas", json=captura("4", 2, 1, ["maleza", "follaje_marchitez"]))
        self.cliente.post("/api/capturas", json=captura("5", None, None, ["maleza"]))
        mapa = self.cliente.get("/api/mapa").get_json()
        self.assertEqual(mapa["recorrido"], "R1")
        self.assertEqual(self.zona(mapa, 1, 1)["estado"], "sin_alertas")
        self.assertEqual(self.zona(mapa, 1, 2)["estado"], "revisar_maleza")
        self.assertEqual(self.zona(mapa, 1, 2)["verdes"], 1)
        self.assertEqual(self.zona(mapa, 1, 3)["estado"], "revisar_follaje")
        self.assertEqual(self.zona(mapa, 2, 1)["estado"], "revisar_maleza")
        self.assertEqual(self.zona(mapa, 2, 1)["follaje"], 1)
        self.assertEqual(self.zona(mapa, 2, 2)["estado"], "sin_datos")
        self.assertEqual(mapa["capturas_sin_zona"], 1)

    def test_recorridos_cuentan_zonas_como_el_mapa(self):
        self.cliente.post("/api/capturas", json=captura("1", 1, 1, ["maleza", "follaje_mancha"]))
        self.cliente.post("/api/capturas", json=captura("2", 1, 1, ["maleza"]))
        self.cliente.post("/api/capturas", json=captura("3", 1, 2, ["follaje_mancha"]))
        self.cliente.post("/api/capturas", json=dict(captura("4", 1, 3, ["maleza"]), analisis="pendiente"))
        self.cliente.post("/api/capturas", json=captura("5", None, None, ["maleza"]))
        self.cliente.post("/api/capturas", json=captura("6", 2, 1, ["follaje_mancha"], recorrido="R2"))
        recorridos = {r["id"]: r for r in self.cliente.get("/api/recorridos").get_json()}
        self.assertEqual(recorridos["R1"]["zonas_maleza"], 1)
        self.assertEqual(recorridos["R1"]["zonas_follaje"], 1)
        self.assertEqual(recorridos["R2"]["zonas_maleza"], 0)
        self.assertEqual(recorridos["R2"]["zonas_follaje"], 1)

    def test_ficha_e_historial(self):
        self.cliente.post("/api/capturas", json=captura("1", 1, 1, ["maleza"], recorrido="R1"))
        self.cliente.post("/api/capturas", json=captura("2", 1, 2, [], recorrido="R2", fecha="2026-11-05T10:00:00"))
        zona_id = self.zona(self.cliente.get("/api/mapa?recorrido=R1").get_json(), 1, 1)["id"]

        ficha = self.cliente.get("/api/zonas/%d?recorrido=R1" % zona_id).get_json()
        self.assertEqual(ficha["estado"], "revisar_maleza")
        self.assertEqual(ficha["capturas"][0]["detecciones"][0]["caja"], [1, 2, 3, 4])

        historial = self.cliente.get("/api/zonas/%d/historial" % zona_id).get_json()
        self.assertEqual([(h["recorrido"], h["estado"]) for h in historial],
                         [("R2", "sin_datos"), ("R1", "revisar_maleza")])
        self.assertEqual(self.cliente.get("/api/zonas/999").status_code, 404)

    def test_un_fruto_seguido_cuenta_una_vez(self):
        # El mismo tomate (#7) en tres capturas del recorrido y otro sin seguimiento.
        for i in range(3):
            c = captura(str(i), 1, 1, ["tomate_maduro"])
            c["detecciones"][0]["seguimiento"] = 7
            self.cliente.post("/api/capturas", json=c)
        self.cliente.post("/api/capturas", json=captura("x", 1, 1, ["tomate_verde"]))
        mapa = self.cliente.get("/api/mapa").get_json()
        self.assertEqual((self.zona(mapa, 1, 1)["maduros"], self.zona(mapa, 1, 1)["verdes"]), (1, 1))
        self.assertEqual((mapa["maduros"], mapa["verdes"], mapa["capturas"]), (1, 1, 4))
        r1 = self.cliente.get("/api/recorridos").get_json()[0]
        self.assertEqual((r1["maduros"], r1["verdes"]), (1, 1))
        capturas = self.cliente.get("/api/capturas").get_json()
        self.assertIn(7, [d["seguimiento"] for c in capturas for d in c["detecciones"]])

    def test_el_dia_junta_sus_recorridos(self):
        def fruto(id_, recorrido, hilera, zona, numero, fecha, clases=("tomate_verde",)):
            c = captura(id_, hilera, zona, clases, recorrido=recorrido, fecha=fecha)
            for d in c["detecciones"]:
                d["seguimiento"] = numero
            self.cliente.post("/api/capturas", json=c)

        # Dos recorridos el 4 con el mismo número de seguimiento (cada uno cuenta su fruto) y uno el 5.
        fruto("a", "R1", 1, 1, 1, "2026-11-04T09:00:00")
        fruto("b", "R2", 1, 2, 1, "2026-11-04T15:00:00", ("tomate_verde", "maleza"))
        fruto("c", "R3", 2, 1, 1, "2026-11-05T09:00:00")
        mapa = self.cliente.get("/api/mapa?dia=2026-11-04").get_json()
        self.assertEqual(sorted(mapa["recorridos"]), ["R1", "R2"])
        self.assertIsNone(mapa["recorrido"])
        self.assertEqual(mapa["verdes"], 2)
        self.assertEqual(self.zona(mapa, 1, 1)["estado"], "sin_alertas")
        self.assertEqual(self.zona(mapa, 1, 2)["estado"], "revisar_maleza")
        self.assertEqual(self.zona(mapa, 2, 1)["estado"], "sin_datos")

        ultimo = self.cliente.get("/api/mapa?dia=ultimo").get_json()
        self.assertEqual((ultimo["dia"], ultimo["recorridos"]), ("2026-11-05", ["R3"]))
        capturas = self.cliente.get("/api/capturas?dia=2026-11-04").get_json()
        self.assertEqual(sorted(c["id"] for c in capturas), ["a", "b"])

        zona_id = self.zona(mapa, 1, 2)["id"]
        ficha = self.cliente.get("/api/zonas/%d?dia=2026-11-04" % zona_id).get_json()
        self.assertEqual((ficha["estado"], ficha["dia"], len(ficha["recorridos"])), ("revisar_maleza", "2026-11-04", 2))
        self.assertEqual(ficha["recorrido"]["id"], "R2")

        dias = self.cliente.get("/api/dias").get_json()
        self.assertEqual([(d["dia"], d["recorridos"], d["verdes"], d["zonas_maleza"]) for d in dias],
                         [("2026-11-05", 1, 1, 0), ("2026-11-04", 2, 2, 1)])
        self.assertEqual(self.cliente.get("/api/mapa?dia=ayer").status_code, 400)

    def test_base_anterior_recibe_la_columna_de_seguimiento(self):
        import sqlite3
        db = sqlite3.connect(self.almacenamiento.ruta_db)
        db.execute("ALTER TABLE detecciones DROP COLUMN seguimiento") if sqlite3.sqlite_version_info >= (3, 35) else None
        db.commit()
        db.close()
        Almacenamiento(self.datos, ESTRUCTURA)
        db = sqlite3.connect(self.almacenamiento.ruta_db)
        self.assertIn("seguimiento", [f[1] for f in db.execute("PRAGMA table_info(detecciones)")])
        db.close()

    def test_mapa_sin_recorridos(self):
        mapa = self.cliente.get("/api/mapa").get_json()
        self.assertIsNone(mapa["recorrido"])
        self.assertTrue(all(z["estado"] == "sin_datos" for z in mapa["zonas"]))


class PruebasControl(BaseApi):
    def escribir_recorrido(self, codigo):
        with open(os.path.join(self.src, "recorrido", "__main__.py"), "w") as f:
            f.write(codigo)

    def test_iniciar_y_detener(self):
        self.escribir_recorrido("import time\nprint('listo', flush=True)\ntime.sleep(60)\n")
        r = self.cliente.post("/api/recorridos", json={"hilera": 1, "zona": 2})
        self.assertEqual(r.status_code, 201)
        recorrido_id = r.get_json()["recorrido"]
        self.assertTrue(self.cliente.get("/api/recorridos/actual").get_json()["corriendo"])
        self.assertEqual(self.cliente.post("/api/recorridos", json={}).status_code, 409)

        self.cliente.post("/api/recorridos/actual/detener")
        self.assertFalse(self.cliente.get("/api/recorridos/actual").get_json()["corriendo"])
        self.assertEqual(self.almacenamiento.recorrido(recorrido_id)["estado"], "completado")

    def test_recorrido_que_se_cae_queda_incompleto(self):
        self.escribir_recorrido("raise SystemExit(3)\n")
        recorrido_id = self.cliente.post("/api/recorridos", json={}).get_json()["recorrido"]
        for _ in range(50):
            if not self.cliente.get("/api/recorridos/actual").get_json()["corriendo"]:
                break
            time.sleep(0.1)
        self.assertEqual(self.almacenamiento.recorrido(recorrido_id)["estado"], "incompleto")
        incidencias = self.cliente.get("/api/recorridos/%s/incidencias" % recorrido_id).get_json()
        self.assertEqual(incidencias[0]["tipo"], "proceso")

    def test_robot_avisa_el_fin(self):
        self.cliente.post("/api/capturas", json=captura("1"))
        self.cliente.post("/api/recorridos/R1/fin", json={"estado": "completado"})
        recorridos = self.cliente.get("/api/recorridos").get_json()
        self.assertEqual(recorridos[0]["estado"], "completado")
        self.assertEqual(recorridos[0]["capturas"], 1)

    def test_estado_incluye_la_zona_activa_y_se_puede_cambiar_en_caliente(self):
        self.escribir_recorrido("import time\nprint('listo', flush=True)\ntime.sleep(60)\n")
        self.assertEqual(self.cliente.post("/api/recorridos/actual/zona", json={"hilera": 1, "zona": 1}).status_code, 409)
        r = self.cliente.post("/api/recorridos", json={"hilera": 1, "zona": 2})
        self.assertEqual(r.status_code, 201)
        estado = self.cliente.get("/api/recorridos/actual").get_json()
        self.assertEqual((str(estado["hilera"]), str(estado["zona"])), ("1", "2"))
        r = self.cliente.post("/api/recorridos/actual/zona", json={"hilera": 2, "zona": 3})
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.get_json()["hilera"], r.get_json()["zona"]), (2, 3))
        estado = self.cliente.get("/api/recorridos/actual").get_json()
        self.assertEqual((str(estado["hilera"]), str(estado["zona"])), ("2", "3"))
        with open(os.path.join(self.datos, "recorrido_zona.json")) as f:
            self.assertEqual(json.load(f), {"hilera": 2, "zona": 3})

        self.assertEqual(self.cliente.post("/api/recorridos/actual/zona", json={"hilera": 1}).status_code, 400)
        self.assertEqual(self.cliente.post("/api/recorridos/actual/zona", json={"hilera": 1, "zona": 99}).status_code, 400)
        self.cliente.post("/api/recorridos/actual/detener")

    def test_modo_demo_agrega_imagen_y_duracion_al_proceso(self):
        self.escribir_recorrido("import sys, time\nprint('ARGS:' + ' '.join(sys.argv[1:]), flush=True)\ntime.sleep(60)\n")
        antes = {k: os.environ.get(k) for k in ("SABUESO_DEMO_IMAGEN", "SABUESO_DEMO_DURACION")}
        ruta_demo = os.path.join(self.datos, "demo.jpg")
        with open(ruta_demo, "wb") as f:
            f.write(b"jpg")
        os.environ["SABUESO_DEMO_IMAGEN"] = ruta_demo
        os.environ["SABUESO_DEMO_DURACION"] = "25"
        try:
            self.assertEqual(self.cliente.post("/api/recorridos", json={"hilera": 1, "zona": 1}).status_code, 201)
            log = ""
            for _ in range(50):
                try:
                    with open(os.path.join(self.datos, "recorrido.log"), encoding="utf-8", errors="replace") as f:
                        log = f.read()
                except OSError:
                    log = ""
                if "ARGS:" in log:
                    break
                time.sleep(0.05)
            self.assertIn("--imagen " + ruta_demo, log)
            self.assertIn("--duracion 25", log)
            self.cliente.post("/api/recorridos/actual/detener")
        finally:
            for k, v in antes.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class PruebasRobustez(BaseApi):
    def test_estructura_declara_las_clases_que_evalua_el_modelo(self):
        datos = self.cliente.get("/api/estructura").get_json()
        self.assertEqual(datos["clases_evaluadas"], ["tomate_verde", "tomate_maduro"])

    def test_limite_negativo_o_cero_no_saltea_el_tope(self):
        for i in range(3):
            self.cliente.post("/api/capturas", json=captura("c%d" % i))
        self.assertEqual(len(self.cliente.get("/api/capturas?limite=-1").get_json()), 1)
        self.assertEqual(len(self.cliente.get("/api/capturas?limite=0").get_json()), 1)
        self.assertEqual(len(self.cliente.get("/api/capturas?limite=999").get_json()), 3)
        self.assertEqual(self.cliente.get("/api/capturas?limite=abc").status_code, 400)

    def test_iniciar_recorrido_con_cuerpo_que_no_es_objeto_responde_400(self):
        r = self.cliente.post("/api/recorridos", data="[1, 2]", content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("error", r.get_json())

    def test_iniciar_recorrido_valida_hilera_y_zona(self):
        self.assertEqual(self.cliente.post("/api/recorridos", json={"zona": 1}).status_code, 400)
        self.assertEqual(self.cliente.post("/api/recorridos", json={"hilera": 1, "zona": 99}).status_code, 400)
        self.assertEqual(self.cliente.post("/api/recorridos", json={"hilera": 9}).status_code, 400)

    def test_captura_rechaza_campos_invalidos_sin_guardar_nada(self):
        base = captura("valida", 1, 1, ["tomate_verde"])
        casos = [
            dict(base, id="fecha", fecha="no-es-fecha"),
            dict(base, id="confianza", detecciones=[{"clase": "tomate_verde", "confianza": 99, "caja": [1, 2, 3, 4]}]),
            dict(base, id="caja", detecciones=[{"clase": "tomate_verde", "confianza": 0.5, "caja": [10, 10, 1, 1]}]),
            dict(base, id="analisis", analisis="cualquiera"),
            dict(base, id="base64", foto_jpeg="!!!no-base64!!!"),
            dict(base, id="clase", detecciones=[{"clase": "", "confianza": 0.5, "caja": [1, 2, 3, 4]}]),
        ]
        for caso in casos:
            with self.subTest(caso=caso["id"]):
                r = self.cliente.post("/api/capturas", json=caso)
                self.assertEqual(r.status_code, 400)
                self.assertIn("error", r.get_json())
        self.assertEqual(self.cliente.get("/api/capturas").get_json(), [])
        self.assertEqual(os.listdir(self.almacenamiento.fotos_dir), [])

    def test_fotos_con_ids_que_colisionarian_no_se_sobrescriben(self):
        for i in ("c!", "c?"):
            self.assertEqual(self.cliente.post("/api/capturas", json=captura(i)).status_code, 201)
        self.assertEqual(len(os.listdir(self.almacenamiento.fotos_dir)), 2)
        self.assertEqual(len(self.cliente.get("/api/capturas").get_json()), 2)

    def test_cuerpo_demasiado_grande_responde_413_json(self):
        r = self.cliente.post("/api/capturas", data="x" * (9 * 1024 * 1024), content_type="application/json")
        self.assertEqual(r.status_code, 413)
        self.assertIn("error", r.get_json())

    def test_cerrar_recorrido_acepta_fin_explicito(self):
        self.almacenamiento.iniciar_recorrido("R-demo", "test", "2026-11-27T10:00:00")
        self.assertTrue(self.almacenamiento.cerrar_recorrido("R-demo", "completado", fin="2026-11-27T10:30:00"))
        self.assertEqual(self.almacenamiento.recorrido("R-demo")["fin"], "2026-11-27T10:30:00")

    def test_recorrido_en_curso_huerfano_se_marca_incompleto_al_recuperar(self):
        self.almacenamiento.iniciar_recorrido("R-huerfano", "test", "2026-01-01T10:00:00")
        self.almacenamiento.recuperar_en_curso("API reiniciada")
        fila = self.almacenamiento.recorrido("R-huerfano")
        self.assertEqual(fila["estado"], "incompleto")
        self.assertIsNotNone(fila["fin"])
        incidencias = self.almacenamiento.listar_incidencias("R-huerfano")
        self.assertEqual((incidencias[0]["tipo"], incidencias[0]["detalle"]), ("proceso", "API reiniciada"))

    def test_guardar_captura_abre_y_cierra_sus_conexiones(self):
        self.cliente.post("/api/capturas", json=captura("x"))
        # En Windows un archivo abierto impide borrar el directorio; en Linux no se nota.
        self.cliente.post("/api/recorridos/R1/fin", json={"estado": "completado"})
        import gc
        gc.collect()
        self.tmp.cleanup()
        self.assertFalse(os.path.exists(self.datos))


class PruebasExportacion(BaseApi):
    def test_exportar_csv_incluye_detecciones_y_coordenadas(self):
        self.cliente.post("/api/capturas", json=captura("a", 1, 1, ["tomate_verde", "maleza"], recorrido="R1"))
        r = self.cliente.get("/api/exportar.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r.headers["Content-Type"])
        texto = r.get_data(as_text=True).lstrip("\ufeff")
        lineas = [l for l in texto.splitlines() if l.strip()]
        self.assertTrue(lineas[0].startswith("recorrido,captura_id,fecha"))
        self.assertEqual(len(lineas), 3)
        self.assertIn("tomate_verde", texto)
        self.assertIn("maleza", texto)
        self.assertIn(",1,2,3,4,", texto)

    def test_exportar_csv_de_zona_filtra_por_zona_y_recorrido(self):
        self.cliente.post("/api/capturas", json=captura("a", 1, 1, ["tomate_verde"], recorrido="R1"))
        self.cliente.post("/api/capturas", json=captura("b", 1, 2, ["tomate_maduro"], recorrido="R1"))
        self.cliente.post("/api/capturas", json=captura("c", 1, 1, ["maleza"], recorrido="R2"))
        zona = self.cliente.get("/api/mapa?recorrido=R1").get_json()["zonas"][0]
        r = self.cliente.get("/api/zonas/%d/exportar.csv?recorrido=R1" % zona["id"])
        self.assertEqual(r.status_code, 200)
        texto = r.get_data(as_text=True)
        self.assertIn("tomate_verde", texto)
        self.assertNotIn("tomate_maduro", texto)
        self.assertNotIn("maleza", texto)
        self.assertEqual(self.cliente.get("/api/zonas/999/exportar.csv").status_code, 404)

    def test_exportar_csv_valida_dia(self):
        self.assertEqual(self.cliente.get("/api/exportar.csv?dia=ayer").status_code, 400)

    def test_respaldo_es_una_base_sqlite_completa(self):
        self.cliente.post("/api/capturas", json=captura("a", 1, 1, ["tomate_verde"]))
        r = self.cliente.get("/api/respaldo")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data.startswith(b"SQLite format 3\x00"))
        import sqlite3
        ruta = os.path.join(self.datos, "copia.db")
        with open(ruta, "wb") as f:
            f.write(r.data)
        db = sqlite3.connect(ruta)
        try:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM capturas").fetchone()[0], 1)
        finally:
            db.close()


class PruebasPythonRobot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src")
        os.makedirs(self.src)
        self.antes = os.environ.pop("SABUESO_PYTHON_ROBOT", None)

    def tearDown(self):
        os.environ.pop("SABUESO_PYTHON_ROBOT", None)
        if self.antes is not None:
            os.environ["SABUESO_PYTHON_ROBOT"] = self.antes
        self.tmp.cleanup()

    def crear_venv(self):
        bin_dir = os.path.join(self.tmp.name, ".venv", "Scripts" if sys.platform == "win32" else "bin")
        os.makedirs(bin_dir)
        ruta = os.path.join(bin_dir, "python.exe" if sys.platform == "win32" else "python")
        open(ruta, "w").close()
        return os.path.normpath(ruta)

    def test_usa_el_venv_del_repositorio(self):
        venv = self.crear_venv()
        self.assertEqual(python_robot(self.src), venv)

    def test_sin_venv_usa_el_del_sistema(self):
        esperado = "python3" if sys.platform != "win32" else sys.executable
        self.assertEqual(python_robot(self.src), esperado)

    def test_la_variable_tiene_prioridad(self):
        self.crear_venv()
        os.environ["SABUESO_PYTHON_ROBOT"] = "/opt/otro/python"
        self.assertEqual(python_robot(self.src), "/opt/otro/python")


class PruebasObstaculo(BaseApi):
    def escribir(self, **estado):
        with open(os.path.join(self.datos, "obstaculo.json"), "w") as f:
            json.dump(estado, f)

    def test_sin_archivo_responde_sin_datos(self):
        self.assertEqual(self.cliente.get("/api/obstaculo").get_json()["nivel"], "sin_datos")

    def test_lectura_reciente_se_entrega(self):
        self.escribir(nivel="critico", distancia_m=0.4, t=time.time())
        r = self.cliente.get("/api/obstaculo").get_json()
        self.assertEqual((r["nivel"], r["distancia_m"]), ("critico", 0.4))

    def test_lectura_vieja_no_se_cree(self):
        self.escribir(nivel="libre", distancia_m=None, t=time.time() - 10)
        self.assertEqual(self.cliente.get("/api/obstaculo").get_json()["nivel"], "sin_datos")

if __name__ == "__main__":
    unittest.main()

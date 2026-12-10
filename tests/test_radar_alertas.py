"""Tests de las alertas de TradingView del radar (src/radar_alertas.py): sin internet y sin tocar los datos de Joan."""
import datetime as dt
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import radar_alertas as ra  # noqa: E402

HOY = dt.date(2026, 12, 10)


def alerta(ticker="CELH", precio=33.62, tv="NASDAQ:CELH", nombre="Celsius", divisa="USD"):
    return {"ticker": ticker, "nombre": nombre, "tv": tv, "precio": precio, "media200": round(precio / 1.05, 2),
            "divisa": divisa, "condicion": "cruza hacia abajo"}


def estado(**alertas):
    return {"alertas": {t: dict({"tv": "NASDAQ:" + t, "nombre": t, "caduca": "2027-01-08"}, **e)
                        for t, e in alertas.items()}}


class Plan(unittest.TestCase):
    def test_nueva_se_crea_con_lo_que_pide_tradingview(self):
        p = ra.plan([alerta()], {"alertas": {}}, HOY)
        self.assertEqual([x["ticker"] for x in p["crear"]], ["CELH"])
        c = p["crear"][0]
        self.assertEqual((c["symbol"], c["price"], c["condition"], c["auto_deactivate"]),
                         ("NASDAQ:CELH", 33.62, "cross_down", True))
        self.assertEqual((p["mover"], p["renovar"], p["quitar"]), ([], [], []))

    def test_a_tradingview_no_va_nada_de_su_dinero_ni_el_enlace_al_dashboard(self):
        c = ra.plan([alerta(precio=1234.5)], {"alertas": {}}, HOY)["crear"][0]
        texto = c["name"] + " " + c["message"]
        self.assertIn("1.234,50 $", c["message"])
        self.assertNotIn("http", texto)
        self.assertNotIn("vercel", texto)
        self.assertNotIn("€", texto)          # ni importes ni posiciones: solo el precio de mercado, en su divisa
        self.assertEqual(set(c), {"ticker", "symbol", "price", "condition", "auto_deactivate", "name", "message"})

    def test_no_se_mueve_si_el_nivel_cambia_poco_ni_en_el_borde(self):
        # 1,5 % exacto no mueve: solo «más de un 1,5 %»
        for nuevo in (100.0, 101.0, 98.6, 101.5, 98.5):
            p = ra.plan([alerta("AAPL", nuevo, "NASDAQ:AAPL")], estado(AAPL={"id": 7, "precio": 100.0}), HOY)
            self.assertEqual(p, {"crear": [], "mover": [], "renovar": [], "quitar": []}, nuevo)

    def test_se_mueve_si_el_nivel_cambia_mas_de_un_1_5(self):
        for nuevo in (101.52, 98.48, 120.0):
            p = ra.plan([alerta("AAPL", nuevo, "NASDAQ:AAPL")], estado(AAPL={"id": 7, "precio": 100.0}), HOY)
            self.assertEqual(len(p["mover"]), 1, nuevo)
            m = p["mover"][0]
            self.assertEqual((m["id_viejo"], m["precio_viejo"], m["price"]), (7, 100.0, round(nuevo, 2)))
            self.assertEqual(p["crear"], [])

    def test_el_umbral_sale_de_la_config(self):
        p = ra.plan([alerta("AAPL", 101.0, "NASDAQ:AAPL")], estado(AAPL={"id": 7, "precio": 100.0}), HOY, mover_si=0.5)
        self.assertEqual(len(p["mover"]), 1)

    def test_si_ya_no_esta_activa_se_vuelve_a_poner(self):
        e = estado(AAPL={"id": 7, "precio": 100.0})
        p = ra.plan([alerta("AAPL", 100.0, "NASDAQ:AAPL")], e, HOY, activas={8, 9})
        self.assertEqual([(m["ticker"], m["id_viejo"]) for m in p["mover"]], [("AAPL", 7)])
        self.assertIn("activa", p["mover"][0]["motivo"])
        # si sigue activa, no se toca
        p = ra.plan([alerta("AAPL", 100.0, "NASDAQ:AAPL")], e, HOY, activas={7})
        self.assertEqual(p["mover"], [])
        # sin saber cuáles están activas (None), tampoco
        self.assertEqual(ra.plan([alerta("AAPL", 100.0, "NASDAQ:AAPL")], e, HOY)["mover"], [])

    def test_si_cambia_el_simbolo_se_mueve(self):
        p = ra.plan([alerta("AAPL", 100.0, "NYSE:AAPL")], estado(AAPL={"id": 7, "precio": 100.0}), HOY)
        self.assertEqual(p["mover"][0]["symbol"], "NYSE:AAPL")

    def test_se_renueva_si_le_quedan_menos_de_7_dias(self):
        for caduca, renueva in (("2026-12-16", True), ("2026-12-17", False), ("2026-12-01", True)):
            p = ra.plan([alerta("AAPL", 100.0, "NASDAQ:AAPL")],
                        estado(AAPL={"id": 7, "precio": 100.0, "caduca": caduca}), HOY)
            self.assertEqual(bool(p["renovar"]), renueva, caduca)
        r = ra.plan([alerta("AAPL", 100.0, "NASDAQ:AAPL")],
                    estado(AAPL={"id": 7, "precio": 100.0, "caduca": "2026-12-12"}), HOY)["renovar"][0]
        self.assertEqual((r["id"], r["expiration"]), (7, "2027-01-09T17:00:00Z"))

    def test_se_quita_la_que_ya_no_toca(self):
        # el valor ha entrado en su rango, ha perdido los fundamentales o es de la lista sin convicción
        p = ra.plan([alerta()], estado(CELH={"id": 1, "precio": 33.62, "tv": "NASDAQ:CELH"},
                                       NET={"id": 2, "precio": 278.64}), HOY)
        self.assertEqual([(q["ticker"], q["id"]) for q in p["quitar"]], [("NET", 2)])
        self.assertEqual((p["crear"], p["mover"]), ([], []))

    def test_sin_alertas_del_radar_quita_todas_las_suyas(self):
        p = ra.plan([], estado(A={"id": 1, "precio": 1}, B={"id": 2, "precio": 2}), HOY)
        self.assertEqual([q["id"] for q in p["quitar"]], [1, 2])


class Linea(unittest.TestCase):
    """La tarea programada usa la línea de comandos: plan, creada, quitada y renovada sobre ficheros de prueba."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "radar.json").write_text(json.dumps({"alertas": [alerta(), alerta("NET", 278.64, "NYSE:NET",
                                                                                         "Cloudflare")]}))
        self.p = [mock.patch.object(ra, "ESTADO", self.dir / "estado.json"),
                  mock.patch.object(ra, "RADAR", self.dir / "radar.json")]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def run_main(self, *args, hoy=HOY):
        with redirect_stdout(io.StringIO()) as out:
            r = ra.main(list(args), hoy=hoy)
        return r, out.getvalue()

    def test_ciclo_completo(self):
        r, out = self.run_main("plan")
        self.assertEqual([x["ticker"] for x in r["crear"]], ["CELH", "NET"])
        self.assertEqual(json.loads(out), r)
        self.run_main("creada", "CELH", "111", "33.62")
        self.run_main("creada", "NET", "222", "278.64")
        e = json.loads((self.dir / "estado.json").read_text())
        self.assertEqual(e["alertas"]["CELH"], {"id": 111, "tv": "NASDAQ:CELH", "nombre": "Celsius", "precio": 33.62,
                                                "creada": "2026-12-10", "caduca": "2027-01-08"})
        self.assertIn("a mano", e["_nota"])
        r, _ = self.run_main("plan", "--activas", "111,222")
        self.assertEqual(r, {"crear": [], "mover": [], "renovar": [], "quitar": []})
        # NET saltó (ya no está activa): se vuelve a poner
        r, _ = self.run_main("plan", "--activas", "111")
        self.assertEqual([(m["ticker"], m["id_viejo"]) for m in r["mover"]], [("NET", 222)])
        # ninguna activa: «--activas» vacío
        r, _ = self.run_main("plan", "--activas", "")
        self.assertEqual(len(r["mover"]), 2)
        # a los 25 días toca renovarlas
        r, _ = self.run_main("plan", "--activas", "111, 222", hoy=HOY + dt.timedelta(days=25))
        self.assertEqual([x["ticker"] for x in r["renovar"]], ["CELH", "NET"])
        self.run_main("renovada", "CELH", hoy=HOY + dt.timedelta(days=25))
        e = json.loads((self.dir / "estado.json").read_text())
        self.assertEqual(e["alertas"]["CELH"]["caduca"], "2027-02-02")
        self.run_main("quitada", "NET")
        e = json.loads((self.dir / "estado.json").read_text())
        self.assertEqual(list(e["alertas"]), ["CELH"])

    def test_no_apunta_una_alerta_que_el_radar_no_pide(self):
        with self.assertRaises(SystemExit):
            self.run_main("creada", "AAPL", "5", "300")
        self.assertFalse((self.dir / "estado.json").exists())

    def test_orden_desconocida_explica_el_uso(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_main("borrar", "CELH")
        self.assertIn("plan", str(cm.exception.code))

    def test_activas_de(self):
        self.assertEqual(ra.activas_de("1, 2,3"), {1, 2, 3})
        self.assertEqual(ra.activas_de(""), set())


if __name__ == "__main__":
    unittest.main()

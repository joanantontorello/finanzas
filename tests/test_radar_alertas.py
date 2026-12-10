"""Tests de las alertas de TradingView del radar (src/radar_alertas.py): sin internet y sin tocar los datos de Joan."""
import datetime as dt
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import radar_alertas as ra  # noqa: E402

HOY = dt.date(2026, 12, 10)


def quiero(ticker="CELH", precio=33.62, tv="NASDAQ:CELH", nombre="Celsius", divisa="USD"):
    """Una alerta de data/radar.json."""
    return {"ticker": ticker, "nombre": nombre, "tv": tv, "precio": precio, "media200": round(precio / 1.05, 2) if precio else None,
            "divisa": divisa, "condicion": "cruza hacia abajo"}


def hay(i, simbolo="NASDAQ:CELH", precio=33.62, activa=True, nombre=None, caduca="2027-01-08"):
    """Una alerta ya puesta en TradingView, normalizada."""
    return {"id": i, "nombre": nombre if nombre is not None else ra.PREFIJO + "Celsius entra en tu rango",
            "simbolo": simbolo, "activa": activa, "precio": precio,
            "caduca": dt.date.fromisoformat(caduca) if caduca else None}


def radar(*alertas, sin_datos=()):
    return {"alertas": list(alertas), "sin_datos": [{"ticker": t, "nombre": t, "motivo": "Yahoo no da datos"}
                                                     for t in sin_datos]}


def ids(lista):
    return [x["id"] for x in lista]


class Plan(unittest.TestCase):
    def test_sin_nada_en_tradingview_se_crean(self):
        p = ra.plan(radar(quiero(), quiero("NET", 278.64, "NYSE:NET", "Cloudflare")), [], HOY)
        self.assertEqual([c["ticker"] for c in p["crear"]], ["CELH", "NET"])
        c = p["crear"][0]
        self.assertEqual((c["symbol"], c["price"], c["condition"], c["auto_deactivate"]),
                         ("NASDAQ:CELH", 33.62, "cross_down", True))
        self.assertTrue(c["name"].startswith(ra.PREFIJO))
        self.assertEqual((p["quitar"], p["quedan"]), ([], []))

    def test_a_tradingview_no_va_nada_de_su_dinero_ni_el_enlace_al_dashboard(self):
        c = ra.plan(radar(quiero(precio=1234.5)), [], HOY)["crear"][0]
        texto = c["name"] + " " + c["message"]
        self.assertIn("1.234,50 $", c["message"])
        for prohibido in ("http", "vercel", "€", "cartera"):
            self.assertNotIn(prohibido, texto)
        self.assertEqual(set(c), {"ticker", "symbol", "price", "condition", "auto_deactivate", "name", "message"})

    def test_la_que_esta_bien_se_queda_y_el_borde_del_1_5_no_la_cambia(self):
        for puesta in (33.62, 33.13, 34.11):          # 33,62 frente a 33,13 y 34,11: menos de un 1,5 %
            p = ra.plan(radar(quiero()), [hay(5, precio=puesta)], HOY)
            self.assertEqual((ids(p["quitar"]), p["crear"], ids(p["quedan"])), ([], [], [5]), puesta)
        p = ra.plan(radar(quiero(precio=101.5)), [hay(5, precio=100.0)], HOY)   # 1,5 % justo
        self.assertEqual((p["quitar"], p["crear"]), ([], []))

    def test_si_el_nivel_cambia_mas_de_un_1_5_se_quita_y_se_crea(self):
        for nuevo in (101.52, 98.48, 130.0):
            p = ra.plan(radar(quiero(precio=nuevo)), [hay(5, precio=100.0)], HOY)
            self.assertEqual(ids(p["quitar"]), [5], nuevo)
            self.assertIn("nivel", p["quitar"][0]["motivo"])
            self.assertEqual([c["price"] for c in p["crear"]], [round(nuevo, 2)])

    def test_el_umbral_sale_de_la_config(self):
        p = ra.plan(radar(quiero(precio=101.0)), [hay(5, precio=100.0)], HOY, mover_si=0.5)
        self.assertEqual((ids(p["quitar"]), len(p["crear"])), ([5], 1))

    def test_si_ya_salto_o_caduco_se_pone_otra(self):
        p = ra.plan(radar(quiero()), [hay(5, activa=False)], HOY)
        self.assertEqual((ids(p["quitar"]), len(p["crear"])), ([5], 1))
        self.assertIn("saltó", p["quitar"][0]["motivo"])

    def test_se_pone_de_nuevo_si_le_quedan_menos_de_7_dias(self):
        for caduca, cambia in (("2026-12-16", True), ("2026-12-17", False), ("2026-12-01", True)):
            p = ra.plan(radar(quiero()), [hay(5, caduca=caduca)], HOY)
            self.assertEqual((ids(p["quitar"]), len(p["crear"])), ([5], 1) if cambia else ([], 0), caduca)
        # sin fecha de caducidad no se toca: si caduca, la siguiente pasada la ve inactiva y pone otra
        p = ra.plan(radar(quiero()), [hay(5, caduca=None)], HOY)
        self.assertEqual((p["quitar"], p["crear"]), ([], []))

    def test_las_repetidas_se_quitan_y_queda_una(self):
        # una pasada que se cortó después de crear y antes de acabar deja dos: se queda una
        p = ra.plan(radar(quiero()), [hay(5), hay(6), hay(7, activa=False)], HOY)
        self.assertEqual(ids(p["quedan"]), [5])
        self.assertEqual(sorted(ids(p["quitar"])), [6, 7])
        self.assertEqual(p["crear"], [])

    def test_la_que_ya_no_toca_se_quita(self):
        # el valor ha entrado en su rango, ha perdido los fundamentales o es de la lista sin convicción
        p = ra.plan(radar(quiero()), [hay(5), hay(9, "NYSE:NET", 278.64, nombre=ra.PREFIJO + "Cloudflare")], HOY)
        self.assertEqual(ids(p["quitar"]), [9])
        self.assertEqual(ids(p["quedan"]), [5])
        p = ra.plan(radar(), [hay(5), hay(9, "NYSE:NET")], HOY)
        self.assertEqual(sorted(ids(p["quitar"])), [5, 9])

    def test_las_de_joan_no_se_tocan_nunca(self):
        suyas = [hay(1, nombre="CELH soporte"), hay(2, "NYSE:NET", nombre=""), hay(3, nombre="radar celsius"),
                 hay(4, "NASDAQ:AAPL", 1.0, activa=False, nombre="Apple")]
        for r in (radar(), radar(quiero()), radar(quiero(precio=10.0))):
            p = ra.plan(r, suyas, HOY)
            self.assertEqual(p["quitar"], [])
            self.assertNotIn(1, ids(p["quedan"]))
        # aunque tenga una suya del mismo valor, la del radar se crea
        self.assertEqual(len(ra.plan(radar(quiero()), suyas, HOY)["crear"]), 1)

    def test_sin_datos_hoy_su_alerta_se_queda(self):
        p = ra.plan(radar(sin_datos=["CELH"]), [hay(5)], HOY, simbolos={"CELH": "NASDAQ:CELH"})
        self.assertEqual((p["quitar"], ids(p["quedan"])), ([], [5]))
        # un dato raro en el informe (sin precio) tampoco quita ni crea nada
        p = ra.plan(radar(quiero(precio=None)), [hay(5)], HOY)
        self.assertEqual((p["quitar"], p["crear"], ids(p["quedan"])), ([], [], [5]))
        p = ra.plan(radar(quiero(precio=0)), [], HOY)
        self.assertEqual(p["crear"], [])

    def test_una_puesta_sin_precio_o_a_cero_se_cambia_sin_romper(self):
        for raro in (0, None):
            p = ra.plan(radar(quiero()), [hay(5, precio=raro)], HOY)
            self.assertEqual((ids(p["quitar"]), len(p["crear"])), ([5], 1), raro)

    def test_el_prefijo_tiene_que_ir_al_principio(self):
        suyas = [hay(1, nombre="Mi " + ra.PREFIJO + "Celsius"), hay(2, nombre=" " + ra.PREFIJO + "Celsius")]
        for r in (radar(), radar(quiero(precio=10.0))):
            self.assertEqual(ra.plan(r, suyas, HOY)["quitar"], [])

    def test_sin_datos_de_un_valor_que_solo_esta_en_tu_lista(self):
        zs = hay(6, simbolo="NASDAQ:ZS", nombre=ra.PREFIJO + "Zscaler entra en tu rango")
        for falta in ({"ticker": "ZS", "nombre": "Zscaler", "tv": "NASDAQ:ZS", "motivo": "sin datos"},
                      {"ticker": "ZS", "nombre": "Zscaler", "motivo": "sin datos"}, "ZS"):
            p = ra.plan({"alertas": [], "sin_datos": [falta]}, [zs], HOY, simbolos={})
            self.assertEqual((p["quitar"], ids(p["quedan"])), ([], [6]), falta)

    def test_la_misma_accion_dos_veces_en_el_informe_crea_una(self):
        p = ra.plan(radar(quiero(), quiero(precio=40.0)), [], HOY)
        self.assertEqual([c["price"] for c in p["crear"]], [33.62])

    def test_un_informe_raro_no_quita_nada(self):
        with self.assertRaises(ra.Fallo):
            ra.plan({"alertas": ["CELH"]}, [hay(5)], HOY)
        with self.assertRaises(ra.Fallo):
            ra.plan({"alertas": [{"nombre": "Sin símbolo", "precio": None}]}, [hay(5)], HOY)
        # con el ticker solo basta: la suya se queda y la que ya no toca se quita
        p = ra.plan({"alertas": [{"ticker": "ZS", "precio": None}]},
                    [hay(5), hay(6, simbolo="NASDAQ:ZS", nombre=ra.PREFIJO + "Zscaler entra en tu rango")], HOY)
        self.assertEqual((ids(p["quitar"]), ids(p["quedan"])), ([5], [6]))
        # sin símbolo pero con un ticker conocido: su alerta se queda
        p = ra.plan({"alertas": [{"ticker": "CELH", "nombre": "Celsius", "precio": None}]}, [hay(5)], HOY,
                    simbolos={"CELH": "NASDAQ:CELH"})
        self.assertEqual((p["quitar"], p["crear"], ids(p["quedan"])), ([], [], [5]))
        p = ra.plan(radar(quiero(precio=float("inf"))), [hay(5)], HOY)
        self.assertEqual((p["quitar"], p["crear"]), ([], []))
        # sin_datos con tickers sueltos
        p = ra.plan({"alertas": [], "sin_datos": ["CELH"]}, [hay(5)], HOY, simbolos={"CELH": "NASDAQ:CELH"})
        self.assertEqual(ids(p["quedan"]), [5])

    def test_la_misma_accion_aunque_tradingview_cambie_la_bolsa(self):
        p = ra.plan(radar(quiero()), [hay(5, "BATS:CELH")], HOY)
        self.assertEqual((p["quitar"], p["crear"], ids(p["quedan"])), ([], [], [5]))

    def test_sin_lista_de_alertas_en_el_informe_no_hace_nada(self):
        for malo in ({}, {"alertas": None}, [], {"sin_datos": []}):
            with self.assertRaises(ra.Fallo):
                ra.plan(malo, [hay(5)], HOY)


class TradingView(unittest.TestCase):
    def test_normaliza_la_respuesta(self):
        d = {"alerts": [
            {"alert_id": 11, "name": "Radar · Apple entra en tu rango", "symbol": "NASDAQ:AAPL", "active": True,
             "threshold": 323.71, "timestamps": {"created": "2026-12-10T16:30:00Z"}},
            {"alert_id": "12", "name": None, "symbol": "NYSE:NET", "active": "yes", "threshold": "x",
             "expiration": 1797000000000},
            {"alert_id": None, "name": "sin id"}, "basura", {"id": "abc"}],
            "connected": True, "success": True}
        a = ra.de_tradingview(d)
        self.assertEqual([x["id"] for x in a], [11, 12])
        self.assertEqual(a[0]["caduca"], dt.date(2027, 1, 9))               # creada + 30 días
        self.assertEqual((a[1]["nombre"], a[1]["activa"], a[1]["precio"]), ("", True, None))
        self.assertEqual(a[1]["caduca"], dt.date(2026, 12, 11))             # epoch en milisegundos
        self.assertEqual(ra.de_tradingview([]), [])
        self.assertEqual(ra.de_tradingview({"alerts": []}), [])
        for malo in ({"success": False}, "nada", None):
            with self.assertRaises(ra.Fallo):
                ra.de_tradingview(malo)

    def test_formas_distintas_no_cambian_la_alerta_en_cada_pasada(self):
        base = {"alert_id": 5, "name": ra.PREFIJO + "Celsius entra en tu rango", "symbol": "NASDAQ:CELH",
                "threshold": 33.62, "active": True}
        for cambio in ({"threshold": "33.62"}, {"threshold": {"value": 33.62}}, {"active": "true"}, {"active": 1},
                       {"alert_id": "5"}, {"alert_id": 5.0}, {"name": None, "alert_name": base["name"]}):
            a = dict(base, **cambio)
            if "active" not in cambio:
                a.pop("active")                      # sin «active»: se da por activa
            p = ra.plan(radar(quiero()), ra.de_tradingview({"alerts": [a]}), HOY)
            self.assertEqual((p["quitar"], p["crear"], ids(p["quedan"])), ([], [], [5]), cambio)
        for apagada in (False, "false", 0, "inactive"):
            self.assertFalse(ra.de_tradingview([dict(base, active=apagada)])[0]["activa"], apagada)

    def test_cada_alerta_una_vez(self):
        a = {"alert_id": 5, "name": ra.PREFIJO + "Celsius entra en tu rango", "symbol": "NASDAQ:CELH",
             "threshold": 33.62, "active": True}
        tv = ra.de_tradingview({"alerts": [a, dict(a), dict(a, alert_id=True), dict(a, alert_id=5.7)]})
        self.assertEqual(ids(tv), [5])
        p = ra.plan(radar(quiero()), tv, HOY)
        self.assertEqual((p["quitar"], ids(p["quedan"])), ([], [5]))

    def test_sin_nombres_no_se_sabe_cuales_son_del_radar(self):
        with self.assertRaises(ra.Fallo):
            ra.de_tradingview({"alerts": [{"alert_id": 5, "symbol": "NASDAQ:CELH", "threshold": 1}]})

    def test_fechas_en_segundos_y_numeros_raros(self):
        self.assertEqual(ra.caduca_de({"expiration": 1797000000}), dt.date(2026, 12, 11))
        for raro in (1797000000000000, float("nan"), float("inf"), "2026-13-45", True):
            self.assertIsNone(ra.caduca_de({"expiration": raro, "created": raro}), raro)

    def test_la_lista_real_de_tradingview_no_cambia_nada(self):
        # Respuesta real de mcp-tv-list-alerts del 10/12/2026, justo después de crear las cuatro alertas.
        real = {"alerts": [
            {"active": True, "alert_id": 6259828027, "condition_type": "cross_down", "create_time": "2026-12-10T10:29:08Z",
             "expiration": "2027-01-09T10:29:08Z", "last_fire_time": None, "name": "Radar · e.l.f. Beauty entra en tu rango",
             "resolution": "1", "symbol": "NYSE:ELF", "threshold": 89.53, "type": "price"},
            {"active": True, "alert_id": 6259827970, "condition_type": "cross_down", "create_time": "2026-12-10T10:29:06Z",
             "expiration": "2027-01-09T10:29:06Z", "last_fire_time": None, "name": "Radar · Celsius entra en tu rango",
             "resolution": "1", "symbol": "NASDAQ:CELH", "threshold": 33.62, "type": "price"}],
            "connected": True, "success": True}
        quiere = {"alertas": [{"ticker": "ELF", "nombre": "e.l.f. Beauty", "tv": "NYSE:ELF", "precio": 89.53},
                              {"ticker": "CELH", "nombre": "Celsius", "tv": "NASDAQ:CELH", "precio": 33.62}]}
        tv = ra.de_tradingview(real)
        self.assertEqual({x["caduca"] for x in tv}, {dt.date(2027, 1, 9)})
        p = ra.plan(quiere, tv, dt.date(2026, 12, 10))
        self.assertEqual((p["quitar"], p["crear"], sorted(ids(p["quedan"]))), ([], [], [6259827970, 6259828027]))
        # a los 24 días toca renovarlas; antes no
        self.assertEqual(len(ra.plan(quiere, tv, dt.date(2027, 1, 2))["crear"]), 0)
        self.assertEqual(len(ra.plan(quiere, tv, dt.date(2027, 1, 3))["crear"]), 2)

    def test_caducidad_antes_que_creacion(self):
        a = {"expiration": "2027-01-02T00:00:00Z", "created": "2026-12-10"}
        self.assertEqual(ra.caduca_de(a), dt.date(2027, 1, 2))
        self.assertIsNone(ra.caduca_de({"created": "ayer"}))
        self.assertIsNone(ra.caduca_de({"created": 12}))


class Linea(unittest.TestCase):
    """La tarea programada usa la línea de comandos sobre ficheros: aquí, de prueba."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.radar = self.dir / "radar.json"
        self.tv = self.dir / "tv.json"
        self.radar.write_text(json.dumps(radar(quiero(), quiero("NET", 278.64, "NYSE:NET", "Cloudflare"))))
        self.tv.write_text(json.dumps({"alerts": [
            {"alert_id": 5, "name": ra.PREFIJO + "Celsius entra en tu rango", "symbol": "NASDAQ:CELH",
             "active": True, "threshold": 33.62, "timestamps": {"created": "2026-12-10"}},
            {"alert_id": 8, "name": "La mía", "symbol": "NASDAQ:AAPL", "active": True, "threshold": 1}]}))
        self.p = mock.patch.object(ra, "RADAR", self.radar)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def run_main(self, *args, hoy=HOY):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                r, code = ra.main(list(args), hoy=hoy), 0
            except SystemExit as x:
                r, code = None, x.code
        return r, code, out.getvalue(), err.getvalue()

    def test_plan(self):
        r, code, out, _ = self.run_main("plan", str(self.tv))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), r)
        self.assertEqual(([c["ticker"] for c in r["crear"]], ids(r["quitar"]), ids(r["quedan"])), (["NET"], [], [5]))
        # 25 días después, la de Celsius caduca pronto
        r, *_ = self.run_main("plan", str(self.tv), hoy=HOY + dt.timedelta(days=25))
        self.assertEqual(ids(r["quitar"]), [5])

    def test_sin_informe_del_radar_no_toca_nada(self):
        self.radar.unlink()
        r, code, out, err = self.run_main("plan", str(self.tv))
        self.assertEqual((r, code, out), (None, 2, ""))
        self.assertIn("No toco las alertas", err)
        self.radar.write_text("{roto")
        self.assertEqual(self.run_main("plan", str(self.tv))[1], 2)

    def test_lista_de_tradingview_ilegible_no_toca_nada(self):
        for contenido in ("{roto", '{"success": false}'):
            self.tv.write_text(contenido)
            r, code, out, err = self.run_main("plan", str(self.tv))
            self.assertEqual((code, out), (2, ""), contenido)
        self.assertEqual(self.run_main("plan", str(self.dir / "no_existe.json"))[1], 2)

    def test_sin_datos_con_la_config_de_verdad(self):
        self.radar.write_text(json.dumps({"alertas": [], "sin_datos": [{"ticker": "CELH", "nombre": "Celsius",
                                                                         "motivo": "Yahoo no da datos"}]}))
        r, code, *_ = self.run_main("plan", str(self.tv))
        self.assertEqual((code, r["quitar"], ids(r["quedan"])), (0, [], [5]))

    def test_cualquier_error_sale_sin_plan(self):
        with mock.patch.object(ra, "plan", side_effect=RuntimeError("roto")):
            r, code, out, err = self.run_main("plan", str(self.tv))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("inesperado", err)
        with mock.patch.object(ra, "CONFIG", self.dir / "no_existe.yaml"):
            self.assertEqual(self.run_main("plan", str(self.tv))[1], 2)
        cfg = self.dir / "radar.yaml"
        cfg.write_text("reglas: {alertas: {mover_si_cambia: null}}\n")
        with mock.patch.object(ra, "CONFIG", cfg):
            r, code, *_ = self.run_main("plan", str(self.tv))
        self.assertEqual((code, ids(r["quedan"])), (0, [5]))

    def test_uso(self):
        for args in ((), ("plan",), ("crear", "x"), ("plan", "a", "b")):
            r, code, *_ = self.run_main(*args)
            self.assertIn("plan FICHERO", str(code))


if __name__ == "__main__":
    unittest.main()

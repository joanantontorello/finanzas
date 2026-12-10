"""Tests del informe del radar (src/radar.py) con datos inventados: sin internet y sin tocar los datos de Joan."""
import datetime as dt
import json
import pathlib
import re
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import radar  # noqa: E402
import radar_datos as rd  # noqa: E402

HOY = dt.date(2026, 12, 10)
CONSEJO = re.compile(r"\b(compra|compres|comprar|vende|vendas|vender|mantén|mantener)\b", re.I)


def historia(final, dias=1500, base=100.0, tipo="accion"):
    """Precio plano a `base` durante `dias` y el último día `final`: la distancia a la media de 200 es conocida."""
    fechas = [(HOY - dt.timedelta(days=dias - 1 - i)).isoformat() for i in range(dias)]
    return {"fechas": fechas, "cierres": [base] * (dias - 1) + [final], "divisa": "USD", "tipo": tipo,
            "nombre": None, "bolsa": "NMS"}


def balance(deuda=10.0, caja=50.0, caja_libre=15.0):
    anual = [{"fecha": f"{2022 + i}-12-31", "ingresos": 100.0 * 1.1 ** i, "bruto": 60.0 * 1.1 ** i,
              "operativo": 30.0 * 1.1 ** i, "neto": 20.0 * 1.1 ** i, "caja_libre": caja_libre, "deuda": deuda,
              "caja": caja, "acciones": 10.0} for i in range(4)]
    trim = [{"fecha": f, "ingresos": 30.0 + i, "neto": 8.0, "caja_libre": caja_libre / 4, "deuda": deuda,
             "caja": caja, "acciones": 10.0} for i, f in enumerate(("2025-09-30", "2025-12-31", "2026-03-31",
                                                                   "2026-06-30", "2026-09-30"))]
    trim[-1]["per"] = 12.5
    return {"anual": anual, "trimestral": trim, "divisa": "USD"}


def config():
    ck = yaml.safe_load((ROOT / "config" / "radar.yaml").read_text(encoding="utf-8"))["checklist"]
    emp = {t: {"nombre": n, "tv": f"NASDAQ:{t}", "competidores": []} for t, n in
           (("AAA", "Alfa"), ("BBB", "Beta"), ("CCC", "Gamma"), ("DDD", "Delta"), ("EEE", "Épsilon"),
            ("FFF", "Fi"), ("CDE", "Coeur"))}
    return {"siempre": [{"ticker": t, "nombre": emp[t]["nombre"]} for t in ("AAA", "BBB", "CCC", "DDD", "EEE")],
            "radar": [{"ticker": "FFF", "nombre": "Fi"}], "empresas": emp, "reglas": {}, "notas": [], "checklist": ck,
            "sin_conviccion": ["BTC-USD", "CDE", "FFF"], "referencia": "^GSPC",
            "otros": {"VWCE.DE": {"nombre": "FTSE All-World", "tipo": "fondo", "tv": "XETR:VWCE"},
                      "BTC-USD": {"nombre": "Bitcoin", "tipo": "cripto", "tv": "BITSTAMP:BTCUSD", "cartera": "BTC-EUR"},
                      "^GSPC": {"nombre": "S&P 500", "tipo": "indice", "tv": "SP:SPX"}}}


POS = [{"ticker": "CDE", "isin": "US1921085049", "valor": 300.0},
       {"ticker": "VWCE.DE", "isin": "IE00BK5BQT80", "valor": 600.0},
       {"ticker": "BTC-EUR", "isin": "XF000BTC0017", "valor": 100.0}]
VERSIONES = [{"desde": "2026-01", "inversion_mensual": 1000, "ingreso_mensual": 3639.73, "nombre": "General"}]
MOVS = [-56.96, 313.45, 81.52]  # diciembre: compras 56,96 y ventas 394,97


def datos_base():
    return {
        "AAA": {"h": historia(103.0), "f": balance()},                        # +3 %: en su rango
        "BBB": {"h": historia(90.0), "f": balance()},                         # −10 %: tramos pequeños
        "CCC": {"h": historia(120.0), "f": balance()},                        # +20 %: por encima
        "DDD": {"h": historia(102.0), "f": balance(deuda=500.0, caja=10.0)},  # en rango, deuda de 30 años
        "EEE": {"h": historia(120.0), "f": balance(deuda=500.0, caja=10.0)},  # por encima y sin fundamentales
        "FFF": {"h": historia(120.0), "f": balance()},                        # por encima, pero sin convicción
        "CDE": {"h": historia(103.0), "f": balance()},                        # cumpliría, pero sin convicción
        "VWCE.DE": {"h": historia(102.0, tipo="fondo"), "f": None},
        "BTC-USD": {"h": historia(70.0, tipo="cripto"), "f": None},
        "^GSPC": {"h": historia(99.0, tipo="indice"), "f": None},
    }


def informe(datos=None, errores=None, versiones=VERSIONES):
    cfg = config()
    universo, de_cartera = radar.armar_universo(cfg, POS, [])
    datos = datos_base() if datos is None else datos
    return radar.construir(cfg, datos, errores or {}, universo, de_cartera, POS, {}, HOY, MOVS, "2026-12-06", versiones)


class Informe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = informe()
        cls.por = {v["ticker"]: v for v in cls.r["acciones"] + cls.r["fondos"] + cls.r["sin_conviccion"]}

    def test_cumplen_y_el_orden(self):
        c = [x["ticker"] for x in self.r["resumen"]["cumplen"]]
        self.assertEqual(set(c), {"AAA", "BBB", "VWCE.DE"})
        self.assertEqual(c[-1], "VWCE.DE")  # los fondos no tienen nota: van detrás
        self.assertEqual(self.por["BBB"]["estado"], "tramos")
        self.assertEqual(self.por["DDD"]["estado"], "en_rango_no")
        self.assertEqual([v["ticker"] for v in self.r["acciones"]][:2], c[:2])

    def test_sin_conviccion_fuera_de_cumplen_y_del_reparto(self):
        self.assertTrue(self.por["CDE"]["cumple"])  # su veredicto se ve…
        self.assertNotIn("CDE", [x["ticker"] for x in self.r["resumen"]["cumplen"]])  # …pero no entra
        for rep in self.r["resumen"]["repartos"].values():
            self.assertNotIn("CDE", [t for t, _ in rep["i"]])
            self.assertNotIn("BTC-USD", [t for t, _ in rep["i"]])
        self.assertEqual([v["ticker"] for v in self.r["sin_conviccion"]], ["CDE", "BTC-USD", "FFF"])
        self.assertEqual(len(self.por["CDE"]["p23"]["negocio"]), 5)
        self.assertNotIn("BTC-USD", [v["ticker"] for v in self.r["fondos"]])

    def test_alerta_solo_si_cumple_y_esta_por_encima(self):
        al = {a["ticker"]: a for a in self.r["alertas"]}
        self.assertEqual(set(al), {"CCC"})  # ni EEE (fundamentales que no cumplen) ni FFF (sin convicción)
        self.assertEqual((self.por["EEE"]["estado"], self.por["EEE"]["alerta"]), ("encima", None))
        self.assertIsNotNone(self.por["FFF"]["alerta"])  # su tarjeta la calcula, pero no se crea
        self.assertAlmostEqual(al["CCC"]["precio"], (199 * 100 + 120) / 200 * 1.05, places=2)
        self.assertIn("alerta de TradingView", self.por["CCC"]["frase"])

    def test_lo_que_queda_y_repartos(self):
        res = self.r["resumen"]
        self.assertEqual((res["queda"], res["cuenta"]["queda"]), (1350, 1338.01))
        self.assertEqual(list(res["cuenta"]["banda"]), [750, 1100])
        # en tu rango, una parte entera; en tramos pequeños, media
        self.assertEqual(dict(res["repartos"]["250"]["i"]), {"AAA": 100, "BBB": 50, "VWCE.DE": 100})
        for cifra, rep in res["repartos"].items():
            imp = [x for _, x in rep["i"]]
            self.assertEqual(sum(imp), int(cifra))
            self.assertTrue(all(x % 50 == 0 and x >= 50 for x in imp))

    def test_pesos(self):
        self.assertEqual(self.por["CDE"]["peso_acciones"], 100.0)
        self.assertEqual(self.por["CDE"]["peso_cartera"], 30.0)
        self.assertEqual(self.por["BTC-USD"]["peso_cartera"], 10.0)
        self.assertEqual(self.por["BTC-USD"]["peso_acciones"], 0.0)

    def test_referencia_aparte(self):
        self.assertEqual(self.r["resumen"]["referencia"]["ticker"], "^GSPC")
        self.assertNotIn("^GSPC", self.por)

    def test_telegram(self):
        tg = self.r["telegram"]
        self.assertTrue(tg.startswith("📡 Radar del jueves 10/12"))
        self.assertIn("En tu rango y cumplen tus reglas: Alfa y FTSE All-World.", tg)
        self.assertIn("en tramos pequeños: Beta.", tg)
        self.assertIn("Te quedan 1.350 € por invertir en diciembre.", tg)
        self.assertTrue(tg.endswith("#radar"))

    def test_nunca_dice_que_comprar_ni_vender(self):
        textos = [self.r["telegram"]] + [v["frase"] for v in self.por.values()]
        textos += [v.get("tendencia") or "" for v in self.por.values()]
        for v in self.por.values():
            for b in v.get("bloques") or []:
                textos += [it["texto"] for it in b["items"]]
        for t in textos:
            self.assertIsNone(CONSEJO.search(t), t)

    def test_cada_accion_responde_las_25_preguntas(self):
        for t in ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "CDE"):
            ns = sorted(n for b in self.por[t]["bloques"] for it in b["items"] for n in it["ns"])
            self.assertEqual(ns, list(range(1, 26)), t)

    def test_se_puede_guardar(self):
        json.dumps(self.r, ensure_ascii=False, allow_nan=False)


class Casos(unittest.TestCase):
    def test_sin_presupuesto_no_se_inventa_lo_que_queda(self):
        r = informe(versiones=[])
        self.assertIsNone(r["resumen"]["queda"])
        self.assertEqual(r["resumen"]["repartos"], {})
        self.assertIn("No hay presupuesto de inversión para diciembre", r["telegram"])
        self.assertNotIn("Te quedan", r["telegram"])

    def test_yahoo_caido_lo_dice(self):
        datos = {t: dict(d, aviso="Yahoo no respondió: datos guardados del 08/12/2026", guardado="2026-12-08")
                 for t, d in datos_base().items()}
        self.assertIn("⚠️ Yahoo no respondió: todo va con los datos guardados del 08/12/2026.", informe(datos)["telegram"])
        datos = datos_base()
        datos["AAA"] = dict(datos["AAA"], aviso="Yahoo no respondió: datos guardados del 08/12/2026", guardado="2026-12-08")
        self.assertIn("⚠️ Yahoo no respondió para Alfa: van con los datos guardados.", informe(datos)["telegram"])

    def test_sin_ningun_dato(self):
        errores = {t: "Yahoo no da datos" for t in datos_base()}
        tg = informe({}, errores)["telegram"]
        self.assertIn("no se ha podido revisar ningún valor", tg)
        self.assertNotIn("ningún valor cumple", tg)
        self.assertRegex(tg, r"Sin datos hoy: .+ y \d+ más\.")

    def test_sin_datos_lleva_su_simbolo_para_no_tocar_su_alerta(self):
        falta = {x["ticker"]: x for x in informe({}, {t: "Yahoo no da datos" for t in datos_base()})["sin_datos"]}
        self.assertEqual(falta["AAA"]["tv"], "NASDAQ:AAA")
        self.assertEqual(falta["VWCE.DE"]["tv"], "XETR:VWCE")


class Repartir(unittest.TestCase):
    def test_el_reparto_de_siempre(self):
        self.assertEqual(radar.repartir(1345, 4, 2), [300, 250, 250, 250, 150, 150])
        self.assertEqual(radar.repartir(1000, 5), [200] * 5)
        self.assertEqual(radar.repartir(100, 0), [])


class SoloTickers(unittest.TestCase):
    """A Yahoo solo se le manda el ticker: ni importes, ni posiciones, ni nada de Joan."""

    def comprobar(self, url, ticker):
        u = urllib.parse.urlsplit(url)
        self.assertEqual((u.scheme, u.netloc), ("https", "query1.finance.yahoo.com"))
        self.assertEqual(urllib.parse.unquote(u.path.rsplit("/", 1)[1]), ticker)
        q = urllib.parse.parse_qs(u.query)
        self.assertLessEqual(set(q), {"period1", "period2", "interval", "symbol", "type"})
        for k in ("period1", "period2"):
            if k in q:
                self.assertTrue(q[k][0].isdigit())
        if "symbol" in q:
            self.assertEqual(q["symbol"], [ticker])
        if "type" in q:
            permitidos = {p + c for p in ("annual", "quarterly") for c in rd.CAMPOS} | {"quarterlyPeRatio"}
            self.assertLessEqual(set(q["type"][0].split(",")), permitidos)

    def bajar_sin_red(self, pedidos, cache=None, **kw):
        llamadas = []

        def falso(req, timeout=None):  # todo lo que saldría por urllib: dirección y cabeceras
            llamadas.append((req.full_url, dict(req.header_items())))
            raise OSError("sin red en los tests")

        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "c.json"
            if cache is not None:
                p.write_text(json.dumps(cache), encoding="utf-8")
            with mock.patch.object(rd, "CACHE", p), mock.patch("urllib.request.urlopen", falso), \
                    mock.patch.object(rd.time, "sleep", lambda s: None):
                datos, errores = rd.bajar(pedidos, **kw)
        return datos, errores, llamadas

    def test_las_urls_y_cabeceras_llevan_solo_el_ticker(self):
        datos, errores, llamadas = self.bajar_sin_red({"MSFT": (True, 5), "^GSPC": (False, 2), "BTC-USD": (False, 2)})
        self.assertEqual(datos, {})
        self.assertEqual(set(errores), {"MSFT", "^GSPC", "BTC-USD"})
        self.assertEqual(len(llamadas), 6)  # un reintento por valor
        for url, cab in llamadas:
            self.comprobar(url, next(t for t in ("MSFT", "^GSPC", "BTC-USD") if urllib.parse.quote(t) in url))
            self.assertEqual(cab, {"User-agent": "Mozilla/5.0 (finanzas personales)"})
        self.comprobar(rd.url_fundamentales("MSFT"), "MSFT")

    def test_copia_guardada_solo_si_es_reciente(self):
        hoy = dt.date.today()
        h = historia(100.0)
        cache = {"AAA": {"h": h, "f": None, "t": (hoy - dt.timedelta(days=3)).isoformat()},
                 "BBB": {"h": h, "f": None, "t": (hoy - dt.timedelta(days=30)).isoformat()}}
        datos, errores, _ = self.bajar_sin_red({"AAA": (False, 2), "BBB": (False, 2)}, cache)
        self.assertEqual(set(datos), {"AAA"})
        self.assertIn("Yahoo no respondió: datos guardados del", datos["AAA"]["aviso"])
        self.assertIn("demasiado vieja", errores["BBB"])
        datos, _, llamadas = self.bajar_sin_red({"BBB": (False, 2)}, cache, solo_cache=True)  # con --cache, la que haya
        self.assertEqual((set(datos), llamadas), ({"BBB"}, []))


if __name__ == "__main__":
    unittest.main()

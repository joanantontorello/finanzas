"""Datos del radar: cierres diarios y fundamentales de Yahoo Finance. A Yahoo solo se envía el ticker.

Guarda una copia en data/radar_cache.json (fuera de git): si Yahoo no responde para un valor, se usa la última copia y
se dice de qué día es; si no hay copia, el valor sale «sin datos» y el resto sigue.
También traduce los símbolos de TradingView (BOLSA:X) a tickers de Yahoo y al revés.
"""
import concurrent.futures
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import cartera  # noqa: E402  (_get: la misma descarga que valora la cartera)

CACHE = ROOT / "data" / "radar_cache.json"
CAMPOS = {"OperatingRevenue": "ingresos", "GrossProfit": "bruto", "OperatingIncome": "operativo",
          "NetIncomeCommonStockholders": "neto", "FreeCashFlow": "caja_libre", "TotalDebt": "deuda",
          "CashCashEquivalentsAndShortTermInvestments": "caja", "OrdinarySharesNumber": "acciones"}
TIPO_YAHOO = {"EQUITY": "accion", "ETF": "fondo", "MUTUALFUND": "fondo", "CRYPTOCURRENCY": "cripto", "INDEX": "indice"}
BOLSA_TV = {"NMS": "NASDAQ", "NGM": "NASDAQ", "NCM": "NASDAQ", "NAS": "NASDAQ", "NYQ": "NYSE", "ASE": "AMEX",
            "PCX": "AMEX", "BTS": "AMEX", "GER": "XETR", "PAR": "EURONEXT", "AMS": "EURONEXT", "LSE": "LSE", "MCE": "BME"}
SUFIJO_TV = {"XETR": ".DE", "EURONEXT": ".PA", "LSE": ".L", "BME": ".MC", "MIL": ".MI", "SIX": ".SW"}
CRIPTO_TV = ("BITSTAMP", "BINANCE", "COINBASE", "KRAKEN", "BITFINEX", "CRYPTO")


def url_historico(ticker, desde):
    p1 = int(dt.datetime.combine(desde, dt.time()).timestamp())
    p2 = int(time.time()) + 86400
    return (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}"
            f"?period1={p1}&period2={p2}&interval=1d")


def url_fundamentales(ticker, anios=6):
    tipos = ",".join([f"annual{t}" for t in CAMPOS] + [f"quarterly{t}" for t in CAMPOS] + ["quarterlyPeRatio"])
    p2 = int(time.time())
    p1 = p2 - anios * 366 * 86400
    t = urllib.parse.quote(ticker)
    return (f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{t}"
            f"?symbol={t}&type={tipos}&period1={p1}&period2={p2}")


def historico(ticker, anios=5):
    """Cierres diarios (con el precio de ahora si la bolsa está abierta) y datos del valor."""
    j = cartera._get(url_historico(ticker, dt.date.today() - dt.timedelta(days=int(anios * 365.25) + 7)))
    r = j["chart"]["result"][0]
    meta = r.get("meta") or {}
    cierres = (r.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    serie = [(dt.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d"), c)
             for t, c in zip(r.get("timestamp") or [], cierres) if c]
    precio, hora = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
    if precio and hora:  # el último precio de verdad (la vela de hoy a veces llega vacía)
        off = ((meta.get("currentTradingPeriod") or {}).get("regular") or {}).get("gmtoffset") or 0
        hoy = dt.datetime.utcfromtimestamp(hora + off).strftime("%Y-%m-%d")
        if serie and serie[-1][0] == hoy:
            serie[-1] = (hoy, precio)
        elif not serie or serie[-1][0] < hoy:
            serie.append((hoy, precio))
    if not serie:
        raise ValueError("Yahoo no da precios para este ticker")
    return {"fechas": [f for f, _ in serie], "cierres": [round(c, 4) for _, c in serie],
            "divisa": meta.get("currency"), "tipo": TIPO_YAHOO.get(meta.get("instrumentType")),
            "nombre": meta.get("longName") or meta.get("shortName"), "bolsa": meta.get("exchangeName"),
            "hora": dt.datetime.utcfromtimestamp(hora).isoformat(timespec="minutes") + "Z" if hora else None}


def fundamentales(ticker):
    """Ejercicios (hasta 4) y trimestres (hasta 5) con ingresos, beneficio, caja, deuda… y el PER trimestral de Yahoo."""
    j = cartera._get(url_fundamentales(ticker))
    por = {"annual": {}, "quarterly": {}}
    divisa = None
    for x in (j.get("timeseries") or {}).get("result") or []:
        tipo = (x.get("meta") or {}).get("type", [None])[0]
        if not tipo:
            continue
        periodo = "annual" if tipo.startswith("annual") else "quarterly"
        nombre = tipo[len(periodo):]
        campo = "per" if nombre == "PeRatio" else CAMPOS.get(nombre)
        for v in x.get(tipo) or []:
            if not v or not v.get("reportedValue"):
                continue
            fila = por[periodo].setdefault(v["asOfDate"], {"fecha": v["asOfDate"]})
            fila[campo] = v["reportedValue"].get("raw")
            divisa = divisa or v.get("currencyCode")
    anual = [por["annual"][k] for k in sorted(por["annual"])][-4:]
    trim = [por["quarterly"][k] for k in sorted(por["quarterly"])][-5:]
    return {"anual": anual, "trimestral": trim, "divisa": divisa}


def _uno(ticker, con_fund, anios):
    err = None
    for intento in range(2):
        try:
            h = historico(ticker, anios)
            f = fundamentales(ticker) if con_fund else None
            return {"h": h, "f": f}
        except Exception as e:  # sin conexión, ticker roto o Yahoo saturado: un reintento y luego la copia
            err = e
            time.sleep(1.5 * (intento + 1))
    raise err


def _dia(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def bajar(pedidos, hilos=4, solo_cache=False, max_dias=10):
    """pedidos: {ticker: (con_fundamentales, años)}. Devuelve ({ticker: {"h", "f", "aviso", "guardado"}}, {ticker: motivo}).
    Si Yahoo falla para un valor, usa su copia guardada si tiene como mucho `max_dias` días (con --cache, la que haya)."""
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    datos, errores = {}, {}
    if solo_cache:
        for t in pedidos:
            if t in cache:
                datos[t] = dict(cache[t], aviso=f"datos guardados del {_dia(cache[t]['t'])}", guardado=cache[t]["t"])
            else:
                errores[t] = "sin copia guardada"
        return datos, errores
    with concurrent.futures.ThreadPoolExecutor(hilos) as ex:
        fut = {ex.submit(_uno, t, cf, a): t for t, (cf, a) in pedidos.items()}
        for f in concurrent.futures.as_completed(fut):
            t = fut[f]
            try:
                d = f.result()
                datos[t] = dict(d, aviso=None, guardado=None)
                cache[t] = dict(d, t=dt.date.today().isoformat())
            except Exception as e:
                c = cache.get(t)
                if c and (c.get("f") is not None or not pedidos[t][0]):
                    if (dt.date.today() - dt.date.fromisoformat(c["t"])).days <= max_dias:
                        datos[t] = dict(c, aviso=f"Yahoo no respondió: datos guardados del {_dia(c['t'])}", guardado=c["t"])
                    else:
                        errores[t] = f"Yahoo no da datos y la copia guardada es del {_dia(c['t'])}, demasiado vieja"
                else:
                    errores[t] = f"Yahoo no da datos ({str(e)[:80]})"
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return datos, errores


def yahoo_de_tv(simbolo, equivalencias):
    """Símbolo de TradingView → ticker de Yahoo (None para los títulos de sección «###…»)."""
    s = (simbolo or "").strip()
    if not s or s.startswith("###"):
        return None
    if s in equivalencias:
        return equivalencias[s]
    bolsa, _, t = s.partition(":")
    if not t:
        return s
    if bolsa in CRIPTO_TV:
        for base in ("USDT", "USD", "EUR"):
            if t.endswith(base) and len(t) > len(base):
                return f"{t[:-len(base)]}-{'USD' if base == 'USDT' else base}"
    return t.replace(".", "-") + SUFIJO_TV.get(bolsa, "")


def tv_de_yahoo(ticker, bolsa=None):
    """Ticker de Yahoo → símbolo de TradingView (para el enlace y las alertas) cuando no está en la configuración."""
    for suf, b in ((".DE", "XETR"), (".PA", "EURONEXT"), (".AS", "EURONEXT"), (".L", "LSE"), (".MC", "BME")):
        if ticker.endswith(suf):
            return f"{b}:{ticker[:-len(suf)]}"
    if ticker.endswith("-USD") or ticker.endswith("-EUR"):
        return f"BITSTAMP:{ticker.replace('-', '')}"
    return f"{BOLSA_TV.get(bolsa, 'NASDAQ')}:{ticker.replace('-', '.')}"


def enlace_tv(simbolo):
    return "https://es.tradingview.com/chart/?symbol=" + urllib.parse.quote(simbolo, safe="")

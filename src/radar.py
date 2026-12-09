"""Radar de inversiones: los números que Joan mira antes de su compra semanal (DCA).

Para cada acción del radar (config/radar.yaml: los 7 magníficos siempre, lo que Joan añade y lo que ya tiene en
cartera) calcula, con los cierres diarios de Yahoo (solo se envía el ticker):
  - distancia a la media de 200 y de 50 sesiones,
  - caída desde el máximo del último año,
  - variación de las últimas 5 sesiones,
  - y, si la tiene en cartera, cuánto pesa en sus acciones y en toda la cartera.
No recomienda nada: da los datos para que Joan aplique su checklist (02-DOCS/wiki/inversiones/checklist.md).

Reparto del presupuesto en importes redondos (múltiplos de 50), sin elegir valores:
  python3 src/radar.py --repartir 1345 --partes 4 --medias 2   → 4 partes enteras y 2 a medio peso
Guarda el resultado en data/radar.json.
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import cartera  # noqa: E402  (reutiliza la descarga de Yahoo)

PASO = 50  # Joan invierte en números redondos: 50, 100, 150, 250, 300…


def cargar_radar():
    cfg = yaml.safe_load((ROOT / "config" / "radar.yaml").read_text(encoding="utf-8")) or {}
    lista, vistos = [], set()
    for grupo in ("siempre", "radar"):
        for x in cfg.get(grupo) or []:
            if x["ticker"] not in vistos:
                vistos.add(x["ticker"])
                lista.append({"ticker": x["ticker"], "nombre": x.get("nombre") or x["ticker"], "grupo": grupo})
    notas = {}
    for n in cfg.get("notas") or []:
        notas.setdefault(n["ticker"], []).append(f"{n['fecha']}: {n['texto']}")
    return lista, vistos, notas


def cartera_actual():
    """Acciones en cartera (no fondos ni cripto) con su valor, según el último dashboard/data.json."""
    p = ROOT / "dashboard" / "data.json"
    if not p.exists():
        return [], 0.0
    pos = json.loads(p.read_text(encoding="utf-8"))["estados"]["patrimonio"]["posiciones"]
    total = sum(x["valor"] for x in pos)
    acciones = [x for x in pos if x.get("ticker") and not x["isin"].startswith(("IE", "LU", "XF")) and x["valor"] > 0]
    return acciones, total


def metricas(ticker):
    serie, divisa = cartera._historico(ticker, dt.date.today() - dt.timedelta(days=420))
    c = [p for _, p in serie]
    if len(c) < 200:
        return None
    sma50, sma200, alto = sum(c[-50:]) / 50, sum(c[-200:]) / 200, max(c[-252:])
    pct = lambda a, b: round((a / b - 1) * 100, 1)
    return {"fecha": serie[-1][0], "cierre": round(c[-1], 2), "divisa": divisa, "vs_media_200": pct(c[-1], sma200),
            "vs_media_50": pct(c[-1], sma50), "vs_maximo_1a": pct(c[-1], alto), "ultimas_5": pct(c[-1], c[-6])}


def repartir(presupuesto, partes, medias=0, paso=PASO):
    """Reparte en múltiplos de `paso`: `partes` a peso entero y `medias` a medio peso. Empieza por lo redondo de
    abajo y va sumando `paso` a la parte que va más corta respecto a su peso, hasta quedarse a menos de medio paso."""
    pesos = [1.0] * partes + [0.5] * medias
    if not pesos:
        return []
    unidad = presupuesto / sum(pesos)
    imp = [max(paso, math.floor(unidad * w / paso) * paso) for w in pesos]
    resto = presupuesto - sum(imp)
    while resto >= paso / 2:
        i = min(range(len(imp)), key=lambda k: imp[k] / pesos[k])
        imp[i] += paso
        resto -= paso
    return imp


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repartir", type=float, help="presupuesto a repartir en €")
    ap.add_argument("--partes", type=int, default=5, help="partes a peso entero")
    ap.add_argument("--medias", type=int, default=0, help="partes a medio peso")
    a = ap.parse_args(argv)

    lista, vistos, notas = cargar_radar()
    acciones, total = cartera_actual()
    total_acc = sum(x["valor"] for x in acciones)
    peso = {x["ticker"]: x["valor"] for x in acciones}
    for x in acciones:  # lo que ya tiene en cartera entra solo
        if x["ticker"] not in vistos:
            vistos.add(x["ticker"])
            lista.append({"ticker": x["ticker"], "nombre": x["ticker"], "grupo": "cartera"})

    filas = []
    for x in lista:
        try:
            m = metricas(x["ticker"])
        except Exception as e:  # sin conexión o ticker roto: se dice y se sigue
            print(f"  {x['ticker']}: sin datos ({e})")
            continue
        if not m:
            continue
        v = peso.get(x["ticker"], 0.0)
        filas.append({**x, **m, "en_cartera": round(v, 2),
                      "peso_acciones": round(v / total_acc * 100, 1) if total_acc and v else 0.0,
                      "peso_cartera": round(v / total * 100, 1) if total and v else 0.0,
                      "notas": notas.get(x["ticker"], [])})
    filas.sort(key=lambda r: r["vs_media_200"])

    print(f"{'':6} {'vs 200':>7} {'vs 50':>7} {'vs máx 1a':>9} {'5 ses.':>7} {'en cartera':>11}")
    for r in filas:
        cart = f"{r['peso_acciones']:.0f} % acc." if r["en_cartera"] else ""
        print(f"{r['ticker']:6} {r['vs_media_200']:+6.1f}% {r['vs_media_50']:+6.1f}% {r['vs_maximo_1a']:+8.1f}% {r['ultimas_5']:+6.1f}% {cart:>11}")

    out = {"generado": dt.datetime.now().isoformat(timespec="minutes"), "acciones": filas}
    if a.repartir:
        imp = repartir(a.repartir, a.partes, a.medias)
        out["reparto"] = {"presupuesto": a.repartir, "partes": a.partes, "medias": a.medias, "importes": imp, "total": sum(imp)}
        eur = lambda v: f"{v:,.0f}".replace(",", ".")
        print(f"\nReparto de {eur(a.repartir)} € ({a.partes} enteras + {a.medias} medias, múltiplos de {PASO}): "
              f"{' + '.join(str(i) for i in imp)} = {eur(sum(imp))} €")
    (ROOT / "data" / "radar.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

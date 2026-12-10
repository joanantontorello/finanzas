"""Radar de inversiones de Joan: el informe de los lunes y jueves (pestaña «Radar» del dashboard).

Junta los 7 magníficos, lo que Joan añade (config/radar.yaml), todo lo que tiene en cartera (dashboard/data.json), su
lista de TradingView (data/watchlist_tv.json) y el S&P 500. Para cada valor, con datos de Yahoo (solo se envía el ticker):
  - acciones: la checklist de WIT (25 preguntas: las medibles con su dato y las cualitativas con la opinión del agente,
    data/radar_opiniones.json), la nota de 5 apartados (/25), si cumple las reglas de Joan y por qué, su peso, una
    gráfica de un año con la media de 200 y el enlace a TradingView;
  - fondos, cripto e índices: precio frente a la media de 200 y peso;
  - Bitcoin, Ethereum y Coeur (sin convicción, pregunta 23): tendencia, negocio de Coeur y peso.
Arriba: lo que queda por invertir este mes (múltiplos de 50) y el reparto para cada cifra entre los que cumplen.
No recomienda nada: ordena la información y aplica sus reglas; Joan decide.

  python3 src/radar.py                                  → data/radar.json y dashboard/radar.json
  python3 src/radar.py --cache                          → sin internet: con la última copia de Yahoo
  python3 src/radar.py --repartir 1345 --partes 4 --medias 2   → además, el reparto de siempre (4 enteras y 2 medias)
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import sqlite3
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import radar_datos as rd  # noqa: E402
import radar_reglas as rr  # noqa: E402

PASO = 50  # Joan invierte en números redondos: 50, 100, 150, 250, 300…
URL = "https://finanzas-kappa-gold.vercel.app/#radar"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def lista_y(nombres):
    """«A», «A y B», «A, B y C»."""
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def resumir(nombres, n=6):
    """Hasta `n` nombres y, si hay más, «y 3 más»."""
    return lista_y(nombres if len(nombres) <= n else nombres[:n] + [f"{len(nombres) - n} más"])


# ───────────────────────────────────────────── el reparto de siempre (CLI) ─────────────────────────────────────────────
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


# ───────────────────────────────────────────── lo que hay en casa ─────────────────────────────────────────────
def leer_json(p, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def posiciones():
    d = leer_json(ROOT / "dashboard" / "data.json", {})
    return ((d.get("estados") or {}).get("patrimonio") or {}).get("posiciones") or []


def inversion_del_mes(mes):
    """Importes de inversión del mes (compras en negativo, ventas en positivo) y hasta qué día hay extractos."""
    p = ROOT / "data" / "finanzas.db"
    if not p.exists():
        return [], None
    con = sqlite3.connect(p)
    try:
        movs = [r[0] for r in con.execute(
            "SELECT importe * COALESCE(participacion, 1) FROM movimientos WHERE tipo = 'Inversion' AND mes = ?", (mes,))]
        hasta = con.execute("SELECT max(fecha) FROM movimientos WHERE cuenta = 'Trade Republic'").fetchone()[0]
    finally:
        con.close()
    return movs, hasta


def armar_universo(cfg, pos, watch):
    """Cada valor una vez: ticker de Yahoo → nombre, tipo, de dónde viene (grupos), símbolo de TradingView y web."""
    empresas, otros = cfg.get("empresas") or {}, cfg.get("otros") or {}
    eq = (cfg.get("tradingview") or {}).get("equivalencias") or {}
    de_cartera = {v["cartera"]: k for k, v in otros.items() if v.get("cartera")}
    u = {}

    def add(t, grupo, nombre=None, tv=None):
        conf = empresas.get(t) or otros.get(t) or {}
        x = u.setdefault(t, {"ticker": t, "grupos": [], "nombre": conf.get("nombre"), "tv": conf.get("tv"),
                             "web": conf.get("web"), "tipo": "accion" if t in empresas else conf.get("tipo")})
        if grupo not in x["grupos"]:
            x["grupos"].append(grupo)
        x["nombre"] = x["nombre"] or nombre
        x["tv"] = x["tv"] or tv

    for g in ("siempre", "radar"):
        for x in cfg.get(g) or []:
            add(x["ticker"], g, x.get("nombre"))
    for p in pos:
        if p.get("ticker") and (p.get("valor") or 0) > 0:
            add(de_cartera.get(p["ticker"], p["ticker"]), "cartera")
    for s in watch:
        t = rd.yahoo_de_tv(s, eq)
        if t:
            add(t, "tradingview", tv=s)
    if cfg.get("referencia"):
        add(cfg["referencia"], "referencia")
    return u, de_cartera


# ───────────────────────────────────────────── análisis de cada valor ─────────────────────────────────────────────
def tecnica(h, reglas):
    f, c = h["fechas"], h["cierres"]
    m200, m50 = rr.media(c, 200), rr.media(c, 50)
    return {"fecha": f[-1], "precio": round(c[-1], 4), "divisa": h.get("divisa"), "sesiones": len(c),
            "media200": round(m200, 4) if m200 else None, "media50": round(m50, 4) if m50 else None,
            "dist200": rr.distancia(c[-1], m200), "dist50": rr.distancia(c[-1], m50),
            "max1a": rr.distancia(c[-1], max(c[-252:])), "ult5": rr.distancia(c[-1], c[-6]) if len(c) > 5 else None,
            "tendencia": rr.tendencia(c), "soporte": rr.soporte(f, c), "grafica": rr.grafica(f, c)}


def misma_divisa(h, f):
    """¿El precio y los resultados van en la misma moneda? (TSMC: precio en dólares, resultados en TWD)."""
    return not f or not f.get("divisa") or not h.get("divisa") or f["divisa"] == h["divisa"]


def per_de(dat):
    """PER actual de un valor con datos (para comparar con sus competidores)."""
    if not dat or not dat.get("f"):
        return None
    h = dat["h"]
    return rr.per_actual(h["cierres"][-1], dat["f"]["trimestral"], h["fechas"], h["cierres"],
                         misma_divisa(h, dat["f"]))["per"]


def analizar_accion(x, dat, t, comp, cfg, reglas, opiniones):
    """Nota de WIT, fundamentales, veredicto y detalle de las 25 preguntas de una acción."""
    h, f = dat["h"], dat.get("f") or {"anual": [], "trimestral": [], "divisa": None}
    anual, trim = f["anual"], f["trimestral"]
    crec = rr.crecimiento_ingresos(anual)
    marg = rr.margenes(anual)
    sol = rr.solidez(anual, trim)
    per = rr.per_actual(h["cierres"][-1], trim, h["fechas"], h["cierres"], misma_divisa(h, f))
    hist = rr.per_historico(anual, h["fechas"], h["cierres"], per["k"])
    vals = [[c, round(p, 1)] for c, p in comp if p]
    med = rr.mediana([p for _, p in vals])
    ref, ref_tipo = (hist["per"], "historico") if hist else (med, "competidores") if med else (None, None)
    perdidas = per["perdidas"] or bool(marg and marg["neto_fin_val"] is not None and marg["neto_fin_val"] <= 0)
    ok, motivos = rr.fundamentales_cumplen(crec["anual"] if crec else None, sol["caja_libre_12m"], sol["deuda_neta"], reglas)
    estrellas = {
        "calidad": rr.estrella_calidad(crec["anual"] if crec else None, (marg or {}).get("op_ini"),
                                       (marg or {}).get("op_fin"), perdidas, reglas),
        "ventaja": rr.estrella_ventaja((marg or {}).get("bruto_fin"), reglas),
        "solidez": rr.estrella_solidez(sol["caja"], sol["deuda"], sol["caja_libre_12m"], reglas),
        "valoracion": rr.estrella_valoracion(per["per"], ref, per["perdidas"], reglas),
        "entrada": rr.estrella_entrada(t["dist200"], reglas)}
    alerta = None
    if ok and t["dist200"] is not None and t["dist200"] > reglas["rango"]["hasta"]:
        alerta = round(t["media200"] * (1 + reglas["alertas"]["sobre_media"] / 100), 2)
    ver = rr.veredicto("accion", t["dist200"], ok, t["sesiones"], reglas, motivos,
                       alerta=rr.fmt_dinero(alerta, t["divisa"]) if alerta else None)
    op = opiniones.get(x["ticker"])
    d = dict(t, divisa_fin=f.get("divisa") or t["divisa"], crec=crec, crec_trim=rr.crecimiento_trimestre(trim),
             fecha_trim=trim[-1]["fecha"] if trim else None, margenes=marg, solidez=sol, per=per, per_hist=hist,
             per_comp={"valores": vals, "mediana": med}, per_ref=ref, per_ref_tipo=ref_tipo,
             crec_necesario=rr.crecimiento_necesario(per["per"], ref),
             regla_venta=(cfg.get("reglas_venta") or {}).get(x["ticker"]),
             peso_acciones=x.get("peso_acciones", 0.0), peso_cartera=x.get("peso_cartera", 0.0))
    return {"nota": rr.nota(estrellas) if t["dist200"] is not None or any(estrellas.values()) else None,
            "fund_ok": ok, "motivos": motivos, "alerta": alerta, **ver,
            "bloques": rr.respuestas_empresa(cfg["checklist"], d, op, reglas),
            "opinion": {"fecha": op.get("fecha"), "verificada": bool(op.get("verificada")),
                        "fuentes": op.get("fuentes") or []} if op else None,
            "per": round(per["per"], 1) if per["per"] else None, "perdidas": per["perdidas"]}


def negocio_trimestral(f):
    """Pregunta 23 de Coeur: ingresos, beneficio, caja y deuda de cada trimestre."""
    if not f:
        return []
    return [{"fecha": q["fecha"], "ingresos": q.get("ingresos"), "neto": q.get("neto"), "caja": q.get("caja"),
             "deuda": q.get("deuda")} for q in f["trimestral"]]


def orden_resto(v, reglas):
    """El resto, de más cerca a más lejos de su rango (los que no tienen media de 200, al final)."""
    d = v.get("dist200")
    if d is None:
        return (1, 0)
    a, b = reglas["rango"]["desde"], reglas["rango"]["hasta"]
    return (0, 0 if a <= d <= b else (a - d if d < a else d - b))


# ───────────────────────────────────────────── el informe ─────────────────────────────────────────────
def construir(cfg, datos, errores, universo, de_cartera, pos, opiniones, hoy, mes_movs, extractos_hasta, versiones):
    reglas = rr.mezclar_reglas(cfg.get("reglas"))
    sin_conv = set(cfg.get("sin_conviccion") or [])
    empresas = cfg.get("empresas") or {}

    # pesos (en euros, de la cartera)
    total = sum(p.get("valor") or 0 for p in pos)
    total_acc = sum(p.get("valor") or 0 for p in pos if p.get("ticker") and not p["isin"].startswith(("IE", "LU", "XF")))
    valor = {}
    for p in pos:
        if p.get("ticker"):
            k = de_cartera.get(p["ticker"], p["ticker"])
            valor[k] = valor.get(k, 0) + (p.get("valor") or 0)

    valores, sin_datos = [], []
    for t, x in universo.items():
        dat = datos.get(t)
        if not dat:
            sin_datos.append({"ticker": t, "nombre": x["nombre"] or t, "tv": x["tv"], "motivo": errores.get(t, "sin datos")})
            continue
        h = dat["h"]
        tipo = x["tipo"] or h.get("tipo") or "accion"
        v = valor.get(t, 0.0)
        es_acc_cartera = tipo == "accion"
        card = {"ticker": t, "nombre": x["nombre"] or h.get("nombre") or t, "tipo": tipo, "grupos": x["grupos"],
                "tv": x["tv"] or rd.tv_de_yahoo(t, h.get("bolsa")), "web": x.get("web"), "aviso": dat.get("aviso"),
                "guardado": dat.get("guardado"),
                "en_cartera": round(v, 2),
                "peso_acciones": round(v / total_acc * 100, 1) if total_acc and v and es_acc_cartera else 0.0,
                "peso_cartera": round(v / total * 100, 1) if total and v else 0.0}
        card["tv_url"] = rd.enlace_tv(card["tv"])
        if len(h["cierres"]) < 6:
            sin_datos.append({"ticker": t, "nombre": card["nombre"], "tv": card["tv"], "motivo": "muy poca historia en bolsa"})
            continue
        tec = tecnica(h, reglas)
        card.update({k: tec[k] for k in ("fecha", "precio", "divisa", "sesiones", "media200", "media50", "dist200",
                                          "dist50", "max1a", "ult5", "grafica")})
        card["tendencia"] = rr.frase_tendencia(tec["tendencia"], tec["dist200"])
        if tipo == "accion":
            comp = [(c, per_de(datos.get(c))) for c in (empresas.get(t) or {}).get("competidores") or []]
            card.update(analizar_accion(card, dat, tec, comp, cfg, reglas, opiniones))
            card["notas"] = [f"{rr.fmt_fecha(str(n['fecha']))}: {n['texto']}" for n in cfg.get("notas") or []
                             if n["ticker"] == t]
        else:
            card.update(rr.veredicto(tipo, tec["dist200"], None, tec["sesiones"], reglas))
            card["nota"] = None
        if t in sin_conv:
            tt = tec["tendencia"]
            card["p23"] = {"tendencia": card["tendencia"], "media": tt.get("media"),
                           "sesiones_debajo": tt.get("sesiones_debajo"), "sesiones_encima": tt.get("sesiones_encima"),
                           "negocio": negocio_trimestral(dat.get("f")) if tipo == "accion" else [],
                           "divisa_fin": (dat.get("f") or {}).get("divisa")}
        valores.append(card)

    # resumen: lo que queda del mes, los que cumplen y el reparto
    mes = hoy.strftime("%Y-%m")
    ver = rr.version_presupuesto(versiones, mes) or {}
    objetivo = ver.get("inversion_mensual")
    q = rr.queda_mes(objetivo or 0, mes_movs, reglas["paso"])
    if objetivo is None:  # sin presupuesto no hay «lo que queda»: no se inventa
        q.update(objetivo=None, queda=None, redondo=None, ya_esta=False)
    banda = rr.banda_ingresos(ver["ingreso_mensual"], reglas["paso"]) if ver.get("ingreso_mensual") else None
    elegibles = [v for v in valores if v.get("cumple") and v["ticker"] not in sin_conv and v["tipo"] in ("accion", "fondo")]
    cumplen = rr.ordenar_candidatos(elegibles)
    cands = [(v["ticker"], 1.0 if v["estado"] == "en_rango" else 0.5) for v in cumplen]
    maximo = max(q["redondo"], rr.a_paso(objetivo, reglas["paso"])) if objetivo is not None else 0
    ref = next((v for v in valores if v["ticker"] == cfg.get("referencia")), None)
    nombre_mes = MESES[hoy.month - 1]
    resumen = {
        "mes": nombre_mes, "queda": q["redondo"], "ya_esta": q["ya_esta"],
        "cuenta": dict(q, version=ver.get("nombre"), ingreso=ver.get("ingreso_mensual"), banda=banda,
                       extractos_hasta=extractos_hasta),
        "cumplen": [{"ticker": v["ticker"], "nombre": v["nombre"], "estado": v["estado"], "dist200": v["dist200"],
                     "nota": (v.get("nota") or {}).get("texto")} for v in cumplen],
        "repartos": {str(k): r for k, r in rr.repartos(maximo, cands, reglas["paso"]).items()} if maximo else {},
        "referencia": {"ticker": ref["ticker"], "nombre": ref["nombre"], "dist200": ref["dist200"],
                       "frase": f"{ref['nombre']}: {ref['frase'][0].lower()}{ref['frase'][1:]}"} if ref else None,
    }

    # orden: los que cumplen (por nota), el resto de acciones (de más cerca a más lejos de su rango), fondos e índices
    orden_c = {v["ticker"]: i for i, v in enumerate(cumplen)}
    acciones = [v for v in valores if v["tipo"] == "accion" and v["ticker"] not in sin_conv]
    acciones.sort(key=lambda v: (0, orden_c[v["ticker"]]) if v["ticker"] in orden_c else (1,) + orden_resto(v, reglas))
    fondos = [v for v in valores if v["tipo"] in ("fondo", "indice") and v["ticker"] != cfg.get("referencia")]
    fondos.sort(key=lambda v: (v["tipo"] != "fondo", -(v["peso_cartera"] or 0), v["nombre"]))
    sinconv = sorted((v for v in valores if v["ticker"] in sin_conv), key=lambda v: -(v["peso_cartera"] or 0))
    otros_cripto = [v for v in valores if v["tipo"] == "cripto" and v["ticker"] not in sin_conv]

    alertas = [{"ticker": v["ticker"], "nombre": v["nombre"], "tv": v["tv"], "precio": v["alerta"],
                "media200": round(v["media200"], 2), "divisa": v["divisa"], "condicion": "cruza hacia abajo"}
               for v in acciones if v.get("alerta")]
    fecha_txt = f"{DIAS[hoy.weekday()]} {hoy.strftime('%d/%m')}"
    en_rango = [c["nombre"] for c in resumen["cumplen"] if c["estado"] == "en_rango"]
    tramos = [c["nombre"] for c in resumen["cumplen"] if c["estado"] == "tramos"]
    lineas = [f"📡 Radar del {fecha_txt}"]
    if en_rango:
        lineas.append(f"En tu rango y cumplen tus reglas: {lista_y(en_rango)}.")
    if tramos:
        lineas.append(f"Por debajo de la media de 200, en tramos pequeños: {lista_y(tramos)}.")
    if not valores:
        lineas.append("⚠️ Hoy Yahoo no ha dado datos: no se ha podido revisar ningún valor.")
    elif not en_rango and not tramos:
        lineas.append("Hoy ningún valor cumple tus reglas.")
    if objetivo is None:
        lineas.append(f"No hay presupuesto de inversión para {nombre_mes}: no puedo calcular lo que te queda.")
    elif q["ya_esta"]:
        lineas.append(f"La inversión de {nombre_mes} ya está hecha.")
    else:
        lineas.append(f"Te quedan {rr.fmt_num(q['redondo'], 0)} € por invertir en {nombre_mes}.")
    viejos = [v for v in valores if v.get("aviso")]
    if viejos and len(viejos) == len(valores):
        dia = min(v.get("guardado") or "" for v in viejos)
        lineas.append(f"⚠️ Yahoo no respondió: todo va con los datos guardados{' del ' + rr.fmt_fecha(dia) if dia else ''}.")
    elif viejos:
        lineas.append(f"⚠️ Yahoo no respondió para {resumir([v['nombre'] for v in viejos])}: van con los datos guardados.")
    if sin_datos:
        lineas.append(f"⚠️ Sin datos hoy: {resumir([x['nombre'] for x in sin_datos])}.")
    lineas.append(f"→ {URL}")
    tg = "\n".join(lineas)
    ck = cfg["checklist"]
    return {
        "generado": dt.datetime.now().isoformat(timespec="minutes"), "hoy": hoy.isoformat(), "dia": fecha_txt,
        "datos_hasta": ref["fecha"] if ref else None, "reglas": {"rango": reglas["rango"], "paso": reglas["paso"]},
        "resumen": resumen, "acciones": acciones, "fondos": fondos + otros_cripto, "sin_conviccion": sinconv,
        "sin_datos": sin_datos, "alertas": alertas, "telegram": tg,
        "checklist": {"apartados": ck.get("apartados"), "decision": ck.get("decision"), "recuerda": ck.get("recuerda"),
                      "aviso": ck.get("aviso"), "fuente": ck.get("fuente"),
                      "p23": ((ck.get("preguntas") or {}).get(23) or {}).get("texto")},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repartir", type=float, help="presupuesto a repartir en € (el reparto de siempre)")
    ap.add_argument("--partes", type=int, default=5, help="partes a peso entero")
    ap.add_argument("--medias", type=int, default=0, help="partes a medio peso")
    ap.add_argument("--cache", action="store_true", help="sin internet: usa la última copia de Yahoo")
    a = ap.parse_args(argv)

    cfg = yaml.safe_load((ROOT / "config" / "radar.yaml").read_text(encoding="utf-8")) or {}
    pos = posiciones()
    watch = leer_json(ROOT / "data" / "watchlist_tv.json", {}).get("simbolos") or []
    opiniones = {k: v for k, v in leer_json(ROOT / "data" / "radar_opiniones.json", {}).items() if not k.startswith("_")}
    universo, de_cartera = armar_universo(cfg, pos, watch)
    empresas = cfg.get("empresas") or {}
    pedidos = {t: (x["tipo"] in (None, "accion"), 5 if x["tipo"] in (None, "accion") else 2) for t, x in universo.items()}
    for t in universo:  # competidores: solo para comparar el PER
        for c in (empresas.get(t) or {}).get("competidores") or []:
            pedidos.setdefault(c, (True, 2))
    print(f"Radar: {len(universo)} valores y {len(pedidos) - len(universo)} competidores. Bajando datos de Yahoo…")
    datos, errores = rd.bajar(pedidos, solo_cache=a.cache)

    hoy = dt.date.today()
    movs, hasta = inversion_del_mes(hoy.strftime("%Y-%m"))
    versiones = leer_json(ROOT / "data" / "presupuesto.json", {}).get("versiones") or []
    out = construir(cfg, datos, errores, universo, de_cartera, pos, opiniones, hoy, movs, hasta, versiones)

    if a.repartir:
        imp = repartir(a.repartir, a.partes, a.medias)
        out["reparto"] = {"presupuesto": a.repartir, "partes": a.partes, "medias": a.medias, "importes": imp, "total": sum(imp)}

    texto = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "data" / "radar.json").write_text(texto + "\n", encoding="utf-8")
    (ROOT / "dashboard" / "radar.json").write_text(texto + "\n", encoding="utf-8")

    # lo que se ve en la terminal
    r = out["resumen"]
    con_nota = [v for v in out["acciones"] + out["sin_conviccion"] if v.get("nota")]
    completas = [v for v in con_nota if v["nota"]["completa"]]
    print(f"Con precio: {len(out['acciones']) + len(out['fondos']) + len(out['sin_conviccion'])} · con nota: "
          f"{len(con_nota)} ({len(completas)} completas) · sin datos: {len(out['sin_datos'])}")
    for s in out["sin_datos"]:
        print(f"  sin datos: {s['ticker']} ({s['motivo']})")
    print(f"\n{'':7}{'vs 200':>8}  {'nota':<22} veredicto")
    for v in out["acciones"]:
        n = (v.get("nota") or {}).get("texto", "")
        print(f"{v['ticker']:7}{rr.fmt_pct(v['dist200']):>8}  {n:<22} {v['frase'][:90]}")
    if r["queda"] is None:
        print(f"\nNo hay presupuesto de inversión para {r['mes']}: no se calcula lo que queda.")
    else:
        print(f"\nQueda por invertir en {r['mes']}: {rr.fmt_num(r['queda'], 0)} € (exacto: {rr.fmt_num(r['cuenta']['queda'], 2)} €;"
              f" extractos hasta el {rr.fmt_fecha(r['cuenta']['extractos_hasta'])})")
    print("Cumplen tus reglas: " + (", ".join(c["nombre"] + (f" ({c['nota']})" if c["nota"] else "") for c in r["cumplen"])
                                    or "ninguno"))
    if r["referencia"]:
        print(r["referencia"]["frase"])
    if out["alertas"]:
        print("Alertas de TradingView: " + ", ".join(f"{x['tv']} a {rr.fmt_dinero(x['precio'], x['divisa'])}" for x in out["alertas"]))
    print("\nTelegram:\n" + out["telegram"])
    if a.repartir:
        rep = out["reparto"]
        print(f"\nReparto de {rr.fmt_num(a.repartir, 0)} € ({a.partes} enteras + {a.medias} medias, múltiplos de {PASO}): "
              f"{' + '.join(str(i) for i in rep['importes'])} = {rr.fmt_num(rep['total'], 0)} €")


if __name__ == "__main__":
    main()

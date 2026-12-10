"""Motor de reglas del radar de inversiones: funciones puras, sin red ni ficheros (tests en tests/test_radar_reglas.py).

Aplica la checklist de WIT y las reglas de Joan (config/radar.yaml → reglas; explicadas en
02-DOCS/wiki/inversiones/checklist.md). No recomienda nada: ordena los datos, aplica sus reglas y hace las cuentas.
Los redondeos son «al medio hacia arriba» y las reglas se comparan con el número que Joan ve (un decimal).
"""
import math
from decimal import ROUND_HALF_UP, Decimal

REGLAS = {
    "rango": {"desde": 0.0, "hasta": 5.0},
    "fundamentales": {"crecimiento_min": 0.0, "anios_deuda_max": 3},
    "alertas": {"sobre_media": 5.0, "mover_si_cambia": 1.5},
    "paso": 50,
    "estrellas": {"calidad": [20, 10, 5, 0], "calidad_margen_cae": 3, "ventaja": [60, 45, 30, 15],
                  "solidez": [1, 3], "valoracion": [0.8, 0.95, 1.1, 1.3]},
}
APARTADOS = ["calidad", "ventaja", "solidez", "valoracion", "entrada"]
NOMBRE_APARTADO = {"calidad": "calidad", "ventaja": "ventaja", "solidez": "solidez", "valoracion": "valoración",
                   "entrada": "entrada"}
SIMBOLO = {"USD": "$", "EUR": "€", "GBP": "£", "GBp": "p", "CHF": "CHF", "TWD": "TWD", "CAD": "CAD", "JPY": "¥"}
MENOS = "−"  # el signo menos de verdad, para leerlo bien


def mezclar_reglas(cfg):
    """Las reglas de config/radar.yaml encima de las de por defecto (lo que falte, por defecto)."""
    def mezcla(a, b):
        out = dict(a)
        for k, v in (b or {}).items():
            out[k] = mezcla(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
        return out
    return mezcla(REGLAS, cfg or {})


# ───────────────────────────────────────────── formato (español) ─────────────────────────────────────────────
def redondea(x, nd=1):
    if x is None or not math.isfinite(x):
        return None
    q = Decimal(1).scaleb(-nd)
    v = float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))
    return 0.0 if v == 0 else v  # sin «−0,0»


def fmt_num(x, dec=1):
    v = redondea(x, dec)
    if v is None:
        return "—"
    s = f"{abs(v):,.{dec}f}".replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
    return (MENOS if v < 0 else "") + s


def fmt_pct(x, signo=True):
    v = redondea(x, 1)
    if v is None:
        return "—"
    return ("+" if signo and v > 0 else "") + fmt_num(v, 1) + " %"


def fmt_dinero(x, divisa="EUR"):
    if x is None:
        return "—"
    return fmt_num(x, 0 if abs(redondea(x, 2) or 0) >= 1000 else 2) + " " + SIMBOLO.get(divisa, divisa or "")


def fmt_grande(x, divisa="USD"):
    if x is None:
        return "—"
    s = SIMBOLO.get(divisa, divisa or "")
    m = "M" if len(s) == 1 else "M "  # «M$», pero «M TWD»
    if abs(x) >= 1e9:
        return f"{fmt_num(x / 1e9, 1)} mil {m}{s}"
    if abs(x) >= 1e6:
        return f"{fmt_num(x / 1e6, 0)} {m}{s}"
    return f"{fmt_num(x, 0)} {s}"


def mayus(s):
    """Primera letra en mayúscula sin tocar el resto (que «PER» y «MSFT» sigan igual)."""
    return s[:1].upper() + s[1:] if s else s


def fmt_fecha(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[0:4]}" if iso else "—"


# ───────────────────────────────────────────── técnica ─────────────────────────────────────────────
def distancia(precio, ref):
    """% de `precio` sobre `ref`, a un decimal (lo que se ve es lo que cuenta para las reglas)."""
    if precio is None or not ref:
        return None
    return redondea((precio / ref - 1) * 100, 1)


def media(c, n):
    return sum(c[-n:]) / n if len(c) >= n else None


def medias_moviles(c, n):
    out, s = [], 0.0
    for i, x in enumerate(c):
        s += x
        if i >= n:
            s -= c[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def tendencia(c, sesiones=20, plana=0.5):
    """Pregunta 17: alcista si el precio está sobre la media de 200 y la media sube; bajista si está debajo y la media
    baja; lateral en el resto. También cuántas sesiones seguidas lleva por encima o por debajo de la media."""
    m = medias_moviles(c, 200)
    out = {"tipo": None, "media": None, "pendiente": None, "sesiones_debajo": 0, "sesiones_encima": 0}
    if len(c) < 200:
        return out
    i = len(c) - 1
    lado = c[i] < m[i]
    while i >= 199 and (c[i] < m[i]) == lado:
        i -= 1
    out["sesiones_debajo" if lado else "sesiones_encima"] = len(c) - 1 - i
    if len(c) < 200 + sesiones:
        return out
    pend = (m[-1] / m[-1 - sesiones] - 1) * 100
    out["pendiente"] = redondea(pend, 2)
    out["media"] = "sube" if pend > plana else "baja" if pend < -plana else "plana"
    if c[-1] > m[-1] and out["media"] == "sube":
        out["tipo"] = "alcista"
    elif c[-1] < m[-1] and out["media"] == "baja":
        out["tipo"] = "bajista"
    else:
        out["tipo"] = "lateral"
    return out


def frase_tendencia(t, dist):
    if dist is None:
        return "Sin media de 200 todavía: no hay tendencia de largo plazo que medir."
    lado = "por encima" if dist >= 0 else "por debajo"
    racha = t["sesiones_encima"] if dist >= 0 else t["sesiones_debajo"]
    partes = [f"un {fmt_num(abs(dist), 1)} % {lado} de la media de 200", f"{racha} sesiones seguidas {lado}"]
    if t.get("media"):
        partes.append({"sube": "la media sube", "baja": "la media baja", "plana": "la media está plana"}[t["media"]])
    tipo = f"Tendencia {t['tipo']}: " if t.get("tipo") else "Tendencia: "
    return tipo + ", ".join(partes[:-1]) + " y " + partes[-1] + "."


def soporte(fechas, c, ventana=10, sesiones=252):
    """Pregunta 19: el mínimo del último año más cercano por debajo del precio (un cierre que es el más bajo de las
    `ventana` sesiones de antes y de después: ahí aparecieron compradores)."""
    n = len(c)
    if n == 0:
        return None
    precio, mejor = c[-1], None
    for i in range(max(n - sesiones, ventana), n - ventana):
        if c[i] < precio and c[i] == min(c[i - ventana:i + ventana + 1]) and (mejor is None or c[i] > c[mejor]):
            mejor = i
    if mejor is None:
        return None
    return {"precio": round(c[mejor], 2), "fecha": fechas[mejor], "distancia": distancia(c[mejor], precio)}


def rango_precio(media200, reglas=REGLAS):
    """Pregunta 20: el rango de Joan en precio (de la media de 200 a +5 %)."""
    r = reglas["rango"]
    return round(media200 * (1 + r["desde"] / 100), 2), round(media200 * (1 + r["hasta"] / 100), 2)


def grafica(fechas, c, cada=5, sesiones=252):
    """Un año: un punto cada `cada` sesiones contando hacia atrás desde hoy (el último es hoy) y la media de 200."""
    n = len(c)
    m = medias_moviles(c, 200)
    idx = list(range(n - 1, max(n - sesiones, 0) - 1, -cada))[::-1]
    nd = 3 if c and c[-1] < 10 else 2
    return {"f": [fechas[i] for i in idx], "p": [round(c[i], nd) for i in idx],
            "m": [round(m[i], nd) if m[i] is not None else None for i in idx]}


# ───────────────────────────────────────────── fundamentales ─────────────────────────────────────────────
def cagr(ini, fin, anios):
    if ini is None or fin is None or anios <= 0 or ini <= 0 or fin <= 0:
        return None
    return ((fin / ini) ** (1 / anios) - 1) * 100


def crecimiento_ingresos(anual):
    """Pregunta 7: crecimiento anual de los ingresos entre el primer y el último ejercicio (3 años con 4 ejercicios)."""
    a = [x for x in anual if x.get("ingresos")]
    if len(a) < 2:
        return None
    anios = len(a) - 1
    g = cagr(a[0]["ingresos"], a[-1]["ingresos"], anios)
    if g is None:
        return None
    return {"anual": g, "anios": anios, "desde": a[0]["fecha"], "hasta": a[-1]["fecha"],
            "ini": a[0]["ingresos"], "fin": a[-1]["ingresos"]}


def crecimiento_trimestre(trim):
    """Pregunta 7: el último trimestre frente al mismo del año anterior."""
    if len(trim) < 5:
        return None
    a, b = trim[-5], trim[-1]
    if not a.get("ingresos") or not b.get("ingresos") or a["ingresos"] <= 0:
        return None
    import datetime as dt
    dias = (dt.date.fromisoformat(b["fecha"]) - dt.date.fromisoformat(a["fecha"])).days
    if not 330 <= dias <= 400:
        return None
    return (b["ingresos"] / a["ingresos"] - 1) * 100


def margen(num, den):
    return num / den * 100 if num is not None and den else None


def suma_12m(trim, campo):
    """Suma de los 4 últimos trimestres (None si falta alguno)."""
    u = [t.get(campo) for t in trim[-4:]]
    return sum(u) if len(u) == 4 and all(v is not None for v in u) else None


def ultimo(filas, campo):
    for f in reversed(filas):
        if f.get(campo) is not None:
            return f[campo], f["fecha"]
    return None, None


def margenes(anual):
    """Pregunta 8: márgenes bruto, operativo y neto del primer y del último ejercicio, y cómo creció el beneficio."""
    a = [x for x in anual if x.get("ingresos")]
    if not a:
        return None
    ini, fin = a[0], a[-1]
    anios = len(a) - 1
    return {"fecha": fin["fecha"], "anios": anios,
            "bruto_fin": margen(fin.get("bruto"), fin["ingresos"]),
            "op_ini": margen(ini.get("operativo"), ini["ingresos"]) if anios else None,
            "op_fin": margen(fin.get("operativo"), fin["ingresos"]),
            "neto_ini": margen(ini.get("neto"), ini["ingresos"]) if anios else None,
            "neto_fin": margen(fin.get("neto"), fin["ingresos"]),
            "neto_ini_val": ini.get("neto") if anios else None, "neto_fin_val": fin.get("neto"),
            "crec_neto": cagr(ini.get("neto"), fin.get("neto"), anios) if anios else None}


def solidez(anual, trim):
    """Pregunta 10: caja y deuda del último trimestre (o ejercicio) y caja libre de los 12 últimos meses."""
    caja, f1 = ultimo(trim, "caja")
    deuda, f2 = ultimo(trim, "deuda")
    if caja is None:
        caja, f1 = ultimo(anual, "caja")
    if deuda is None:
        deuda, f2 = ultimo(anual, "deuda")
    cl = suma_12m(trim, "caja_libre")
    if cl is None:
        cl, _ = ultimo(anual, "caja_libre")
    neta = deuda - caja if caja is not None and deuda is not None else None
    return {"caja": caja, "deuda": deuda, "deuda_neta": neta, "caja_libre_12m": cl, "fecha": max(filter(None, (f1, f2)), default=None)}


def fundamentales_cumplen(crec, caja_libre_12m, deuda_neta, reglas=REGLAS):
    """«Fundamentales que cumplen» (preguntas 7 y 10): los ingresos crecen, genera caja libre y paga su deuda neta con
    menos de `anios_deuda_max` años de esa caja. Devuelve (True/False/None, motivos)."""
    f = reglas["fundamentales"]
    faltan = [n for n, v in (("ingresos", crec), ("caja libre", caja_libre_12m), ("deuda", deuda_neta)) if v is None]
    if faltan:
        return None, ["faltan datos de " + " y ".join(faltan)]
    motivos = []
    if not redondea(crec, 1) > f["crecimiento_min"]:
        motivos.append(f"los ingresos no crecen ({fmt_pct(crec)} al año)")
    if not caja_libre_12m > 0:
        motivos.append("no genera caja libre")
    elif deuda_neta > 0:
        anios = redondea(deuda_neta / caja_libre_12m, 1)
        if not anios < f["anios_deuda_max"]:
            motivos.append(f"pagar su deuda neta le llevaría {fmt_num(anios, 1)} años de caja libre")
    return not motivos, motivos


# ───────────────────────────────────────────── PER (preguntas 14-16) ─────────────────────────────────────────────
def precio_en(fechas, c, fecha):
    """Cierre de esa fecha o del último día con sesión antes (None si es anterior a la serie)."""
    from bisect import bisect_right
    i = bisect_right(fechas, fecha)
    return c[i - 1] if i else None


def per_actual(precio, trim, fechas, c, misma_divisa=True):
    """PER = k × precio × acciones / beneficio de los 4 últimos trimestres. k sale del PER que publica Yahoo al cierre
    del último trimestre (con el beneficio de los 4 trimestres anteriores): absorbe ADR y otras monedas. Sin él, k = 1
    solo si el precio y los resultados van en la misma moneda; si no (TSMC en dólares con resultados en TWD), k = None:
    se usa el PER de Yahoo del último trimestre o no hay PER, nunca una mezcla de monedas."""
    neto = suma_12m(trim, "neto")
    acciones, _ = ultimo(trim, "acciones")
    out = {"per": None, "k": 1.0 if misma_divisa else None, "perdidas": False, "beneficio_12m": neto, "de_yahoo": False}
    if len(trim) >= 5 and trim[-1].get("per"):
        previo = [t.get("neto") for t in trim[-5:-1]]
        p_d, acc_d = precio_en(fechas, c, trim[-1]["fecha"]), trim[-1].get("acciones") or acciones
        if all(v is not None for v in previo) and sum(previo) > 0 and p_d and acc_d:
            k = trim[-1]["per"] / (p_d * acc_d / sum(previo))
            if k > 0 and math.isfinite(k):
                out["k"] = k
    if neto is not None and neto <= 0:
        out["perdidas"] = True
        return out
    if out["k"] is None or neto is None or not acciones or precio is None:
        # a Yahoo le falta algún trimestre (o no hay forma de pasar de una moneda a otra): su PER del último
        # trimestre, llevado al precio de hoy
        p_d = precio_en(fechas, c, trim[-1]["fecha"]) if trim and trim[-1].get("per") else None
        if p_d and precio is not None and trim[-1]["per"] > 0:
            out.update(per=trim[-1]["per"] * precio / p_d, de_yahoo=True)
        return out
    out["per"] = out["k"] * precio * acciones / neto
    return out


def per_historico(anual, fechas, c, k=1.0):
    """Media del PER al cierre de cada ejercicio con beneficio (hasta 4). Sin k (monedas distintas), no hay."""
    if k is None:
        return None
    vals = []
    for a in anual[-4:]:
        p = precio_en(fechas, c, a["fecha"])
        if a.get("neto") and a["neto"] > 0 and a.get("acciones") and p:
            vals.append(k * p * a["acciones"] / a["neto"])
    return {"per": sum(vals) / len(vals), "anios": len(vals)} if vals else None


def mediana(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def crecimiento_necesario(per, ref, anios=5):
    """Pregunta 16: cuánto tendría que crecer el beneficio cada año para que, con el precio de hoy, su PER volviera a
    su referencia en `anios` años."""
    if not per or not ref or per <= 0 or ref <= 0:
        return None
    return 0.0 if per <= ref else ((per / ref) ** (1 / anios) - 1) * 100


# ───────────────────────────────────────────── estrellas (nota de WIT, /25) ─────────────────────────────────────────────
def _por_cortes(x, cortes):
    for estrellas, corte in zip((5, 4, 3, 2), cortes):
        if x >= corte:
            return estrellas
    return 1


def estrella_calidad(crec, margen_op_ini, margen_op_fin, perdidas, reglas=REGLAS):
    e = reglas["estrellas"]
    if crec is None:
        return None
    n = _por_cortes(redondea(crec, 1), e["calidad"])
    cae = (margen_op_ini is not None and margen_op_fin is not None
           and redondea(margen_op_fin - margen_op_ini, 1) < -e["calidad_margen_cae"])
    return max(1, n - 1) if (cae or perdidas) else n


def estrella_ventaja(margen_bruto, reglas=REGLAS):
    return None if margen_bruto is None else _por_cortes(redondea(margen_bruto, 1), reglas["estrellas"]["ventaja"])


def estrella_solidez(caja, deuda, caja_libre_12m, reglas=REGLAS):
    if caja is None or deuda is None or caja_libre_12m is None:
        return None
    if caja_libre_12m <= 0:
        return 2 if caja >= deuda else 1
    if caja >= deuda:
        return 5
    anios = redondea((deuda - caja) / caja_libre_12m, 1)
    uno, tres = reglas["estrellas"]["solidez"]
    return 4 if anios <= uno else 3 if anios <= tres else 2


def estrella_valoracion(per, ref, perdidas, reglas=REGLAS):
    if perdidas:
        return 1
    if not per or not ref or ref <= 0:
        return None
    x = redondea(per / ref, 2)
    for estrellas, corte in zip((5, 4, 3, 2), reglas["estrellas"]["valoracion"]):
        if x <= corte:
            return estrellas
    return 1


def estrella_entrada(dist, reglas=REGLAS):
    dist = redondea(dist, 1)
    if dist is None:
        return None
    a, b = reglas["rango"]["desde"], reglas["rango"]["hasta"]
    if a <= dist <= b:
        return 5
    if a - 5 <= dist < a:
        return 4
    if a - 15 <= dist < a - 5 or b < dist <= b + 5:
        return 3
    if dist < a - 15 or b + 5 < dist <= b + 15:
        return 2
    return 1


def nota(estrellas):
    hay = {k: v for k, v in estrellas.items() if v is not None}
    falta = [NOMBRE_APARTADO[k] for k in APARTADOS if estrellas.get(k) is None]
    total, maximo = sum(hay.values()), 5 * len(hay)
    texto = f"{total}/{maximo}" + (", falta " + " y ".join(falta) if falta else "")
    return {"total": total, "max": maximo, "falta": falta, "completa": not falta, "texto": texto,
            "estrellas": {k: estrellas.get(k) for k in APARTADOS}}


# ───────────────────────────────────────────── veredicto (frase de una línea) ─────────────────────────────────────────────
def veredicto(tipo, dist, fund_ok, sesiones, reglas=REGLAS, motivos=(), alerta=None):
    """Si cumple las reglas de Joan y por qué, en una frase. Nunca dice «compra» ni «vende»: él decide.
    tipo: accion | fondo | cripto | indice. fund_ok: True/False/None (sin datos)."""
    a, b = reglas["rango"]["desde"], reglas["rango"]["hasta"]
    rango = f"de {fmt_num(a, 0)} a +{fmt_num(b, 0)} %"
    dist = redondea(dist, 1)
    if dist is None:
        return {"estado": "sin_media", "cumple": False,
                "frase": f"Sin media de 200 todavía: lleva {sesiones} sesiones en bolsa. Sin veredicto."}
    arriba, abajo = f"un {fmt_num(abs(dist), 1)} % por encima", f"un {fmt_num(abs(dist), 1)} % por debajo"
    if tipo in ("cripto", "indice"):
        return {"estado": "info", "cumple": False,
                "frase": f"{mayus(arriba if dist >= 0 else abajo)} de su media de 200."}
    por_que = " y ".join(motivos) if motivos else "faltan datos"
    if a <= dist <= b:
        if tipo == "fondo":
            return {"estado": "en_rango", "cumple": True,
                    "frase": f"Cumple tus reglas: {arriba} de la media de 200 (tu rango, {rango}). En fondos solo se mira el rango."}
        if fund_ok:
            return {"estado": "en_rango", "cumple": True,
                    "frase": f"Cumple tus reglas: {arriba} de la media de 200 (tu rango, {rango}) y fundamentales que cumplen."}
        if fund_ok is None:
            return {"estado": "en_rango_sin_datos", "cumple": False,
                    "frase": f"En tu rango ({arriba} de la media de 200), pero faltan datos para comprobar los fundamentales."}
        return {"estado": "en_rango_no", "cumple": False,
                "frase": f"En tu rango ({arriba} de la media de 200), pero los fundamentales no cumplen: {por_que}."}
    if dist < a:
        if tipo == "fondo":
            return {"estado": "debajo_no", "cumple": False,
                    "frase": f"{mayus(abajo)} de la media de 200: en fondos solo se mira el rango ({rango})."}
        if fund_ok:
            return {"estado": "tramos", "cumple": True,
                    "frase": f"Cumple tus reglas en tramos pequeños: {abajo} de la media de 200 y fundamentales que cumplen."}
        if fund_ok is None:
            return {"estado": "debajo_sin_datos", "cumple": False,
                    "frase": f"{mayus(abajo)} de la media de 200; faltan datos de fundamentales, y por debajo solo cuenta si cumplen."}
        return {"estado": "debajo_no", "cumple": False,
                "frase": f"{mayus(abajo)} de la media de 200, pero los fundamentales no cumplen ({por_que}): por debajo solo cuenta si cumplen."}
    frase = f"Fuera de tu rango: {arriba} de la media de 200 (tu rango llega a +{fmt_num(b, 0)} %)."
    if tipo == "accion" and fund_ok and alerta:
        frase += f" Fundamentales que cumplen: te avisa una alerta de TradingView si baja a {alerta}."
    return {"estado": "encima", "cumple": False, "frase": frase}


# ───────────────────────────────────────────── dinero del mes y reparto ─────────────────────────────────────────────
def a_paso(x, paso=50):
    """Al múltiplo de `paso` más cercano (los medios, hacia arriba)."""
    return int(math.floor(x / paso + 0.5)) * paso


def version_presupuesto(versiones, mes):
    """La versión «solo» de ese mes o, si no hay, la última general que empezó antes o ese mes."""
    solo = [v for v in versiones if v.get("solo") and v.get("desde") == mes]
    if solo:
        return solo[-1]
    gen = [v for v in versiones if not v.get("solo") and v.get("desde") and v["desde"] <= mes]
    return max(gen, key=lambda v: v["desde"]) if gen else None


def queda_mes(objetivo, movimientos, paso=50):
    """Lo que queda por invertir: inversión del presupuesto − (compras − ventas) del mes. movimientos = importes de
    inversión del mes (compras en negativo, ventas en positivo). Lo vendido se suma a lo que queda porque se recompra el
    mismo mes (rotación); el objetivo del presupuesto no cambia."""
    comprado = -sum(x for x in movimientos if x < 0)
    vendido = sum(x for x in movimientos if x > 0)
    neto = comprado - vendido
    queda = objetivo - neto
    redondo = max(0, a_paso(queda, paso))
    return {"objetivo": objetivo, "comprado": round(comprado, 2), "vendido": round(vendido, 2), "neto": round(neto, 2),
            "queda": round(queda, 2), "redondo": redondo, "ya_esta": redondo == 0}


def banda_ingresos(ingreso, paso=50):
    """Su regla del 20-30 % de los ingresos, en múltiplos de 50."""
    return a_paso(ingreso * 0.2, paso), a_paso(ingreso * 0.3, paso)


def ordenar_candidatos(valores):
    """Primero la mejor nota (en %, para que una nota incompleta compita igual) y, si empatan, la más cerca de la media."""
    def clave(v):
        n = v.get("nota") or {}
        pct = n["total"] / n["max"] if n.get("max") else 0
        return (-round(pct, 4), abs(v.get("dist200") or 0))
    return sorted(valores, key=clave)


def reparto(cifra, candidatos, paso=50):
    """Reparte `cifra` (múltiplo de `paso`) entre candidatos [(id, peso)] ordenados del mejor al peor: peso 1 = parte
    entera (en su rango), 0,5 = media parte (tramos pequeños). Cada uno recibe al menos `paso`; si no llega, salen los
    últimos. Los importes son múltiplos de `paso` y suman `cifra`."""
    cifra = int(cifra // paso) * paso
    if cifra < paso or not candidatos:
        return {"importes": [], "fuera": [i for i, _ in candidatos]}
    elegidos = list(candidatos)
    while len(elegidos) > 1 and cifra * min(w for _, w in elegidos) / sum(w for _, w in elegidos) < paso:
        elegidos.pop()
    total_w = sum(w for _, w in elegidos)
    objetivo = [cifra * w / total_w for _, w in elegidos]
    imp = [max(paso, int(o // paso) * paso) for o in objetivo]
    resto = cifra - sum(imp)
    while resto >= paso:
        i = max(range(len(imp)), key=lambda k: (objetivo[k] - imp[k], -k))
        imp[i] += paso
        resto -= paso
    return {"importes": [(e[0], x) for e, x in zip(elegidos, imp)], "fuera": [i for i, _ in candidatos[len(elegidos):]]}


def repartos(maximo, candidatos, paso=50):
    """El reparto para cada cifra de `paso` en `paso` hasta `maximo` (el dashboard solo lo enseña)."""
    out = {}
    for cifra in range(paso, int(maximo) + 1, paso):
        r = reparto(cifra, candidatos, paso)
        out[cifra] = {"i": [[t, x] for t, x in r["importes"]], "f": r["fuera"]}
    return out


# ───────────────────────────────────────────── respuestas a las 25 preguntas ─────────────────────────────────────────────
def respuestas_empresa(ck, d, op, reglas=REGLAS):
    """Detalle de una empresa: los 6 bloques de WIT con la respuesta de cada pregunta. Las preguntas de opinión que
    comparten respuesta van juntas (1 y 3; 4, 5 y 6; 9 y 13). d = datos calculados por radar.py; op = opinión del
    agente (data/radar_opiniones.json) o None."""
    pre = {int(k): v for k, v in ck["preguntas"].items()}
    dv, df = d.get("divisa"), d.get("divisa_fin") or d.get("divisa")
    sin_op = "Sin opinión todavía: la escribe el agente en una próxima ejecución."

    def dato(n):
        f = d.get("fecha")
        if n == 7:
            c = d.get("crec")
            if not c:
                return "Sin datos de ingresos en Yahoo.", None
            txt = (f"Ingresos: {fmt_pct(c['anual'])} al año en {c['anios']} años "
                   f"({fmt_grande(c['ini'], df)} → {fmt_grande(c['fin'], df)}).")
            if d.get("crec_trim") is not None:
                txt += f" Último trimestre: {fmt_pct(d['crec_trim'])} frente al mismo del año anterior."
            return txt, d.get("fecha_trim") or c["hasta"]
        if n == 8:
            m = d.get("margenes")
            if not m:
                return "Sin datos de beneficios en Yahoo.", None
            partes = [f"Beneficio del último ejercicio: {fmt_grande(m['neto_fin_val'], df)}"]
            if m.get("crec_neto") is not None:
                partes[0] += f" ({fmt_pct(m['crec_neto'])} al año en {m['anios']} años)"
            elif m.get("neto_ini_val") is not None and m["neto_ini_val"] <= 0:
                partes[0] += " (antes tenía pérdidas)"
            for nombre, a, b in (("operativo", "op_ini", "op_fin"), ("neto", "neto_ini", "neto_fin")):
                if m.get(a) is not None and m.get(b) is not None:
                    partes.append(f"margen {nombre}: {fmt_num(m[a], 1)} % → {fmt_num(m[b], 1)} %")
            return "; ".join(partes) + ".", m.get("fecha")
        if n == 10:
            s = d.get("solidez")
            if not s or s.get("caja") is None or s.get("deuda") is None:
                return "Sin datos de caja y deuda en Yahoo.", None
            txt = f"Caja: {fmt_grande(s['caja'], df)} · deuda: {fmt_grande(s['deuda'], df)}"
            cl = s.get("caja_libre_12m")
            if cl is not None:
                txt += f" · caja libre de 12 meses: {fmt_grande(cl, df)}"
            if s["caja"] >= s["deuda"]:
                txt += ". Tiene más caja que deuda."
            elif cl and cl > 0:
                txt += f". Pagaría su deuda neta con {fmt_num((s['deuda'] - s['caja']) / cl, 1)} años de caja libre."
            else:
                txt += ". No genera caja libre para pagarla."
            return txt, s.get("fecha")
        if n == 14:
            p = d.get("per") or {}
            if p.get("perdidas"):
                return "No aplica: tiene pérdidas en los 4 últimos trimestres.", f
            if not p.get("per"):
                return "Sin datos para calcularlo.", None
            if p.get("de_yahoo"):
                return f"PER actual: {fmt_num(p['per'], 1)} (el de Yahoo del último trimestre, al precio de hoy).", f
            return f"PER actual: {fmt_num(p['per'], 1)} (pagas {fmt_num(p['per'], 0)} veces su beneficio de los 4 últimos trimestres).", f
        if n == 15:
            h, comp = d.get("per_hist"), d.get("per_comp") or {}
            partes = []
            if h:
                partes.append(f"PER histórico: {fmt_num(h['per'], 1)} (media de {h['anios']} ejercicios)")
            vals = [f"{t} {fmt_num(v, 1)}" for t, v in comp.get("valores", []) if v]
            if vals:
                partes.append("competidores: " + " · ".join(vals) + (f" (mediana {fmt_num(comp['mediana'], 1)})" if len(vals) > 1 else ""))
            if not partes:
                return "Sin PER histórico ni de competidores.", None
            p, ref = (d.get("per") or {}).get("per"), d.get("per_ref")
            txt = mayus("; ".join(partes)) + "."
            if p and ref:
                x = redondea(p / ref, 2)
                donde = "en línea con" if 0.95 <= x <= 1.05 else "por encima de" if x > 1 else "por debajo de"
                txt += (f" Cotiza {donde} su valoración habitual ({fmt_num(x, 2)} veces la "
                        f"{'suya' if d.get('per_ref_tipo') == 'historico' else 'de sus competidores'}).")
            return txt, f
        if n == 16:
            g = d.get("crec_necesario")
            if g is None:
                return "Sin datos para calcularlo.", None
            if g == 0:
                txt = "Su PER está en su media o por debajo: con el precio de hoy no necesita crecer para justificarlo."
            else:
                txt = (f"El beneficio tendría que crecer un {fmt_num(g, 1)} % al año durante 5 años para que, con el precio "
                       f"de hoy, su PER volviera a su media.")
            m = d.get("margenes") or {}
            if m.get("crec_neto") is not None:
                txt += f" En los últimos {m['anios']} años creció un {fmt_num(m['crec_neto'], 1)} % al año."
            return txt, f
        if n == 17:
            return frase_tendencia(d.get("tendencia") or {}, d.get("dist200")), f
        if n == 18:
            if d.get("media200") is None:
                return f"Precio: {fmt_dinero(d.get('precio'), dv)}. Sin media de 200 todavía.", f
            txt = (f"Precio: {fmt_dinero(d['precio'], dv)} · media de 200: {fmt_dinero(d['media200'], dv)} · "
                   f"distancia: {fmt_pct(d['dist200'])} ({'por encima' if d['dist200'] >= 0 else 'por debajo'}).")
            if d.get("dist50") is not None:
                txt += f" Frente a la media de 50: {fmt_pct(d['dist50'])}."
            if d.get("max1a") is not None:
                txt += f" Desde el máximo del último año: {fmt_pct(d['max1a'])}."
            return txt, f
        if n == 19:
            s = d.get("soporte")
            txt = (f"Soporte más cercano: {fmt_dinero(s['precio'], dv)} ({fmt_pct(s['distancia'])}), donde rebotó el "
                   f"{fmt_fecha(s['fecha'])}." if s else "No hay un mínimo del último año por debajo del precio de hoy.")
            if d.get("media200") is not None:
                dm = distancia(d["media200"], d["precio"])
                txt += f" La media de 200 está en {fmt_dinero(d['media200'], dv)} ({fmt_pct(dm)} desde el precio)."
            return txt, f
        if n == 20:
            if d.get("media200") is None:
                return "Sin media de 200 todavía: no hay rango que calcular.", f
            a, b = rango_precio(d["media200"], reglas)
            return (f"Tu rango hoy: de {fmt_dinero(a, dv)} a {fmt_dinero(b, dv)} (de la media de 200 a "
                    f"+{fmt_num(reglas['rango']['hasta'], 0)} %). Por debajo de la media, solo en tramos pequeños y si "
                    f"los fundamentales cumplen. El precio lo eliges tú."), f
        if n == 23:
            return d.get("regla_venta") or "Sin escribir todavía: dile a Claude tu regla de venta para este valor.", None
        if n == 24:
            if d.get("peso_cartera"):
                return (f"Hoy pesa un {fmt_num(d['peso_acciones'], 1)} % de tus acciones y un "
                        f"{fmt_num(d['peso_cartera'], 1)} % de toda tu cartera."), None
            return "No la tienes en cartera.", None
        if n == 25:
            return "Lo decides tú: " + " / ".join(o.lower() for o in pre[25].get("opciones", [])) + ".", None
        return "", None

    bloques = []
    for b in ck["bloques"]:
        items, hechos = [], set()
        for n in b["preguntas"]:
            if n in hechos:
                continue
            q = pre[n]
            if q["tipo"] == "opinion":
                ns = [m for m in b["preguntas"] if pre[m]["tipo"] == "opinion" and pre[m].get("campo") == q.get("campo")]
                hechos.update(ns)
                val = (op or {}).get(q.get("campo"))
                if isinstance(val, list):
                    val = " · ".join(val)
                items.append({"ns": ns, "pregunta": " ".join(pre[m]["texto"] for m in ns), "tipo": "opinion",
                              "texto": val or sin_op, "fecha": fmt_fecha((op or {}).get("fecha")) if val else None,
                              "verificada": bool((op or {}).get("verificada")) if val else False})
            else:
                hechos.add(n)
                txt, fecha = dato(n)
                items.append({"ns": [n], "pregunta": q["texto"], "tipo": q["tipo"], "texto": txt,
                              "fecha": fmt_fecha(fecha) if fecha else None})
        bloques.append({"n": b["n"], "nombre": b["nombre"], "items": items})
    return bloques

#!/usr/bin/env python3
"""Genera dashboard/data.json (agregados + movimientos) y un resumen en texto del último mes cerrado.

Definiciones:
  ingresos     = sueldo, paga, intereses, extras (parte mía)
  gasto neto   = gastos − reembolsos recibidos (parte mía; la conjunta cuenta al 50 %)
  inversión    = aportaciones netas (compras − ventas)
  ahorro       = ingresos − gasto neto        (lo que no te has gastado)
  liquidez     = ahorro − inversión           (lo que queda en cuenta corriente)
  trabajo      = etiqueta Trabajo: ingresos de trabajo − gastos con etiqueta Trabajo (cuota, IRPF, gestoría, herramientas, deuda Hacienda)
  no esencial  = parte del gasto en grupos marcados como no esenciales (hábitos, ocio, viajes, suscripciones, formación). "Otros" queda fuera
  ½ pareja     = compra pagada por ti a medias y liquidada aparte (Tricount): tu mitad va a su categoría y la otra a Ajustes con la pareja
"""
import json
import pathlib
import sys
from collections import defaultdict
from datetime import datetime

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from db import connect, ROOT  # noqa: E402
import cats as catsmod  # noqa: E402
import estados  # noqa: E402

FLAT, GRUPOS, ROLES = catsmod.cargar(ROOT)

OUT = ROOT / "dashboard" / "data.json"


def r2(x):
    return round(x or 0, 2)


def agregar(rows):
    """rows: lista de dicts con tipo, categoria, ambito, mio. Devuelve dict de métricas."""
    m = defaultdict(float)
    cats = defaultdict(float)
    grupos = defaultdict(float)
    cats_inv = defaultdict(float)
    ajustes = ROLES.get("ajustes_pareja", "Ajustes con la pareja")

    def sumar(cat, v):
        cats[cat] -= v
        info = FLAT.get(cat) or {}
        grupos[info.get("grupo") or "Sin categoría"] -= v
        if info.get("esencial") is True:
            m["esencial"] -= v
        elif info.get("esencial") is False:
            m["no_esencial"] -= v
    for x in rows:
        t, mio = x["tipo"], x["mio"]
        if t == "Ingreso":
            m["ingresos"] += mio
            if x["ambito"] == "Trabajo":
                m["ingresos_trabajo"] += mio
        elif t in ("Gasto", "Reembolso"):
            m["gasto_neto"] -= mio
            if t == "Gasto" and mio < 0:
                m["gasto_bruto"] -= mio
            else:
                m["reembolsos"] += mio
            if x["ambito"] == "Trabajo":
                m["gastos_trabajo"] -= mio
            sumar(x["categoria"] or "Sin categoría", mio)
            if x.get("compensar") and t == "Gasto":
                resto = x["importe"] - mio  # la mitad de la pareja, ya incluida en la liquidación de Tricount
                m["gasto_neto"] -= resto
                sumar(ajustes, resto)
        elif t == "Inversion":
            m["inversion"] -= mio
            cats_inv[x["categoria"] or "Sin categoría"] -= mio
    m["ahorro"] = m["ingresos"] - m["gasto_neto"]
    m["liquidez"] = m["ahorro"] - m["inversion"]
    m["tasa_ahorro"] = (m["ahorro"] / m["ingresos"]) if m["ingresos"] else None
    m["beneficio_trabajo"] = m["ingresos_trabajo"] - m["gastos_trabajo"]
    m["gasto_personal"] = m["gasto_neto"] - m["gastos_trabajo"]
    base_fugas = m["esencial"] + m["no_esencial"]
    m["pct_no_esencial"] = (m["no_esencial"] / base_fugas) if base_fugas > 0 else None
    out = {k: (r2(v) if k not in ("tasa_ahorro", "pct_no_esencial") else (round(v, 4) if v is not None else None)) for k, v in m.items()}
    out["categorias"] = {k: r2(v) for k, v in sorted(cats.items(), key=lambda kv: -kv[1])}
    out["grupos"] = {k: r2(v) for k, v in sorted(grupos.items(), key=lambda kv: -kv[1])}
    out["inversiones"] = {k: r2(v) for k, v in sorted(cats_inv.items(), key=lambda kv: -kv[1])}
    return out


def main():
    con = connect()
    pp = ROOT / "config" / "perfil.yaml"
    perfil = (yaml.safe_load(pp.read_text(encoding="utf-8")) or {}) if pp.exists() else {}
    cat_list = [{"nombre": s, "grupo": g["nombre"], "tipo": g["tipo"], "esencial": g["esencial"],
                 "ambito": FLAT[s]["ambito"], "rol": FLAT[s]["rol"]} for g in GRUPOS for s in g["sub"]]

    rows = [dict(r) for r in con.execute("SELECT * FROM movimientos ORDER BY fecha, id").fetchall()]
    mover = catsmod.mover(ROOT)
    for x in rows:
        x["categoria"] = mover.get(x["categoria"], x["categoria"])
        x["mio"] = r2(x["importe"] * (x["participacion"] or 1.0))

    por_mes = defaultdict(list)
    por_anio = defaultdict(list)
    for x in rows:
        if x["tipo"] == "Traspaso":
            continue
        por_mes[x["mes"]].append(x)
        por_anio[x["mes"][:4]].append(x)

    meses = []
    for mes in sorted(por_mes):
        a = agregar(por_mes[mes])
        a["mes"] = mes
        a["pendientes"] = sum(1 for x in por_mes[mes] if x["estado"] == "pendiente")
        a["historico"] = all(x["cuenta"] == "Histórico" for x in por_mes[mes])
        meses.append(a)
    anios = {}
    for anio in sorted(por_anio):
        a = agregar(por_anio[anio])
        n_meses = len({x["mes"] for x in por_anio[anio]})
        a["meses"] = n_meses
        a["media_ingresos"] = r2(a["ingresos"] / n_meses)
        a["media_gasto"] = r2(a["gasto_neto"] / n_meses)
        a["media_ahorro"] = r2(a["ahorro"] / n_meses)
        anios[anio] = a

    # cuentas conjuntas (Revolut hasta diciembre de 2026 y Trade Republic desde entonces): todas las que empiezan por «Conjunta»
    conj = [x for x in rows if x["cuenta"].startswith("Conjunta")]
    conjunta = {
        "aportado_yo": r2(sum(x["importe"] for x in conj if x["tipo"] == "Traspaso" and x["categoria"] == ROLES.get("traspaso"))),
        "aportado_pareja": r2(sum(x["importe"] for x in conj if x["categoria"] == ROLES.get("aportacion_pareja"))),
        "gasto_total": r2(-sum(x["importe"] for x in conj if x["tipo"] in ("Gasto", "Reembolso"))),
        "mi_parte": r2(-sum(x["mio"] for x in conj if x["tipo"] in ("Gasto", "Reembolso"))),
        "saldo": None,  # se calcula abajo con el saldo de cada cuenta (apertura + movimientos), el mismo del saldo total
        "por_mes": {},
    }
    for mes in sorted({x["mes"] for x in conj}):
        ms = [x for x in conj if x["mes"] == mes]
        conjunta["por_mes"][mes] = {
            "yo": r2(sum(x["importe"] for x in ms if x["tipo"] == "Traspaso" and x["categoria"] == ROLES.get("traspaso"))),
            "pareja": r2(sum(x["importe"] for x in ms if x["categoria"] == ROLES.get("aportacion_pareja"))),
            "gasto": r2(-sum(x["importe"] for x in ms if x["tipo"] in ("Gasto", "Reembolso"))),
        }

    # cuentas: último saldo conocido e importación
    cuentas = []
    for c in con.execute("SELECT DISTINCT cuenta FROM movimientos WHERE cuenta NOT IN ('Histórico', 'Ajustes')").fetchall():
        c = c[0]
        # saldo = apertura + suma de movimientos (la apertura que cuadra con la mayoría de saldos del banco): con varios
        # movimientos el mismo día, «el último saldo» del extracto puede no ser el real
        ms = con.execute("SELECT fecha, importe, saldo FROM movimientos WHERE cuenta=? ORDER BY fecha, id", (c,)).fetchall()
        cum, votos = 0.0, {}
        for r in ms:
            cum += r["importe"]
            if r["saldo"] is not None:
                k = round(r["saldo"] - cum, 2); votos[k] = votos.get(k, 0) + 1
        saldo = round(max(votos, key=votos.get) + cum, 2) if votos else None
        last = {"fecha": ms[-1]["fecha"]} if ms else None
        imp = con.execute("SELECT fecha_max, created_at FROM importaciones WHERE cuenta=? ORDER BY id DESC LIMIT 1", (c,)).fetchone()
        cuentas.append({"cuenta": c, "saldo": saldo, "fecha_saldo": last["fecha"] if last else None,
                        "hasta": imp["fecha_max"] if imp else None, "importado": imp["created_at"] if imp else None})
    saldos_conj = [c["saldo"] for c in cuentas if c["cuenta"].startswith("Conjunta") and c["saldo"] is not None]
    conjunta["saldo"] = r2(sum(saldos_conj)) if saldos_conj else None

    # deudas con calendario (config/deudas.yaml): lo vencido antes de hoy se da por pagado
    deudas = []
    dp = ROOT / "config" / "deudas.yaml"
    hoy_s = datetime.now().strftime("%Y-%m-%d")
    calendario = defaultdict(float)
    if dp.exists():
        for d in yaml.safe_load(dp.read_text(encoding="utf-8")) or []:
            plazos = [{"fecha": str(f), "importe": float(i)} for f, i in d["plazos"]]
            # cada plazo se busca en el extracto (mismo importe exacto, ±7 días): así se sabe de qué liquidación es cada cargo
            cta = d.get("cuenta", "BBVA")
            hasta = next((c["hasta"] for c in cuentas if c["cuenta"] == cta), None)
            for x in plazos:
                cargo = con.execute("SELECT fecha FROM movimientos WHERE cuenta=? AND ABS(importe + ?) < 0.006 AND fecha BETWEEN date(?, '-7 day') AND date(?, '+7 day') LIMIT 1",
                                    (cta, x["importe"], x["fecha"], x["fecha"])).fetchone()
                x["cargo"] = cargo["fecha"] if cargo else None
            sin_cargo = [x for x in plazos if not x["cargo"] and x["fecha"] < hoy_s and hasta and x["fecha"] <= hasta]
            pagado = sum(x["importe"] for x in plazos if x["fecha"] < hoy_s)
            restantes = [x for x in plazos if x["fecha"] >= hoy_s]
            for x in restantes:
                calendario[x["fecha"][:7]] += x["importe"]
            deudas.append({"nombre": d["nombre"], "total": r2(sum(x["importe"] for x in plazos)), "pagado": r2(pagado),
                           "pendiente": r2(sum(x["importe"] for x in restantes)), "plazos": len(plazos),
                           "plazos_pendientes": len(restantes), "proximo": restantes[0] if restantes else None,
                           "fin": plazos[-1]["fecha"], "intereses": d.get("intereses"), "cuenta": cta,
                           "confirmados": [{"fecha": x["fecha"], "importe": x["importe"], "cargo": x["cargo"]} for x in plazos if x["cargo"]],
                           "sin_cargo": [{"fecha": x["fecha"], "importe": x["importe"]} for x in sin_cargo], "_plazos": plazos})
    deudas_calendario = {k: r2(v) for k, v in sorted(calendario.items())}

    # aviso de saldo: cuentas con saldo_minimo en config/cuentas.yaml (en BBVA se pagan autónomos, impuestos y gestoría)
    from datetime import date, timedelta
    def mes_mas(f, n=1):
        y, m = f.year + (f.month - 1 + n) // 12, (f.month - 1 + n) % 12 + 1
        dias = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
        return date(y, m, min(f.day, dias))
    cfg_c = yaml.safe_load((ROOT / "config" / "cuentas.yaml").read_text(encoding="utf-8")) or {}
    hoy_d, avisos = date.today(), []
    tope = hoy_d + timedelta(days=31)
    for cta, cfg in cfg_c.items():
        if not isinstance(cfg, dict) or cfg.get("saldo_minimo") is None:
            continue
        info = next((c for c in cuentas if c["cuenta"] == cta), None)
        if not info or info["saldo"] is None:
            continue
        hasta = date.fromisoformat(info["hasta"]) if info.get("hasta") else hoy_d
        previstos = []
        for d in deudas:
            if d["cuenta"] == cta:
                for x in d.get("_plazos", []):
                    f = date.fromisoformat(x["fecha"])
                    if hasta < f <= tope:
                        previstos.append({"concepto": "Plazo " + d["nombre"].split("(")[0].strip(), "fecha": x["fecha"], "importe": r2(x["importe"]),
                                          "categoria": d.get("categoria") or "Deuda Hacienda"})
        for sub in cfg.get("recurrentes") or []:
            ult = con.execute("SELECT fecha, importe FROM movimientos WHERE cuenta=? AND categoria=? AND importe<0 ORDER BY fecha DESC LIMIT 1", (cta, sub)).fetchone()
            if not ult or (hoy_d - date.fromisoformat(ult["fecha"])).days > 62:  # ya no se cobra
                continue
            f = mes_mas(date.fromisoformat(ult["fecha"]))
            while f <= tope:
                if f > hasta:
                    previstos.append({"concepto": sub, "fecha": f.isoformat(), "importe": r2(-ult["importe"]), "categoria": sub})
                f = mes_mas(f)
        previstos.sort(key=lambda x: x["fecha"])
        necesario = r2(sum(x["importe"] for x in previstos))
        umbral = max(float(cfg["saldo_minimo"]), necesario)
        av = {"cuenta": cta, "saldo": info["saldo"], "minimo": float(cfg["saldo_minimo"]), "necesario": necesario, "umbral": r2(umbral),
              "falta": r2(max(0.0, umbral - info["saldo"])), "ok": info["saldo"] >= umbral, "previstos": previstos, "hasta": info.get("hasta")}
        avisos.append(av)
        print(("⚠ " if not av["ok"] else "") + f"Saldo {cta}: {info['saldo']:.2f} € · próximos 31 días {necesario:.2f} € · mínimo {cfg['saldo_minimo']} €"
              + (f" → AÑADE AL MENOS {av['falta']:.2f} €" if not av["ok"] else " → ok"))
    for d in deudas:
        d.pop("_plazos", None)

    pend = [{"id": x["id"], "fecha": x["fecha"], "cuenta": x["cuenta"], "concepto": x["concepto"], "importe": x["importe"],
             "tipo": x["tipo"], "categoria": x["categoria"], "nota": x["nota"]} for x in rows if x["estado"] == "pendiente"]

    movs = [{"id": x["id"], "fecha": x["fecha"], "mes": x["mes"], "cuenta": x["cuenta"], "concepto": x["concepto"], "importe": x["importe"],
             "mio": x["mio"], "part": x["participacion"], "compensar": x.get("compensar") or 0, "tipo": x["tipo"], "categoria": x["categoria"], "ambito": x["ambito"], "estado": x["estado"],
             "nota": x["nota"]} for x in rows]
    saldo_total = sum((c["saldo"] or 0) * (0.5 if c["cuenta"].startswith("Conjunta") else 1.0) for c in cuentas)

    data = {
        "generado": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "perfil": {k: perfil.get(k) for k in ("nombre", "pareja_nombre", "github_repo", "dashboard_url")},
        "definiciones": __doc__.strip().split("Definiciones:")[1].strip(),
        "meses": meses,
        "anios": anios,
        "categorias": cat_list,
        "grupos": [{"nombre": g["nombre"], "tipo": g["tipo"], "esencial": g["esencial"], "color": g["color"], "sub": g["sub"]} for g in GRUPOS],
        "roles": ROLES,
        "cuentas": cuentas,
        "deudas": deudas,
        "deudas_calendario": deudas_calendario,
        "avisos_saldo": avisos,
        "saldo_total": r2(saldo_total),
        "conjunta": conjunta,
        "estados": estados.calcular(rows, FLAT, ROLES, ROOT),
        "pendientes": pend,
        "movimientos": movs,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # presupuesto (editable desde el dashboard, vive en data/presupuesto.json en GitHub): copia para el despliegue
    pres = ROOT / "data" / "presupuesto.json"
    if pres.exists():
        (OUT.parent / "presupuesto.json").write_text(pres.read_text(encoding="utf-8"), encoding="utf-8")
    cj = ROOT / "data" / "categorias.json"
    if cj.exists():
        (OUT.parent / "categorias.json").write_text(cj.read_text(encoding="utf-8"), encoding="utf-8")

    # CSV espejo completo + resumen compacto mes x categoría (el resumen es el que se sube a Drive)
    import csv
    anio_actual = datetime.now().strftime("%Y")
    meses_a = [m for m in meses if m["mes"].startswith(anio_actual)]
    cats_a = [s for g in GRUPOS if g["tipo"] in ("Gasto", "Reembolso", "Inversion") for s in g["sub"]
              if any(s in m["categorias"] or s in m["inversiones"] for m in meses_a)]
    with open(ROOT / "data" / "resumen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["concepto"] + [m["mes"] for m in meses_a] + ["total " + anio_actual, "media mensual"])
        def fila(nombre, vals):
            w.writerow([nombre] + [round(v, 2) for v in vals] + [round(sum(vals), 2), round(sum(vals) / max(len(vals), 1), 2)])
        for k, label in [("ingresos", "INGRESOS"), ("gasto_neto", "GASTO NETO"), ("ahorro", "AHORRO"), ("inversion", "INVERTIDO"), ("liquidez", "LIQUIDEZ"), ("beneficio_trabajo", "BENEFICIO TRABAJO")]:
            fila(label, [m.get(k, 0) or 0 for m in meses_a])
        w.writerow(["TASA AHORRO"] + [f"{(m['tasa_ahorro'] or 0)*100:.0f}%" for m in meses_a] + ["", ""])
        w.writerow(["% NO ESENCIAL"] + [f"{(m.get('pct_no_esencial') or 0)*100:.0f}%" for m in meses_a] + ["", ""])
        w.writerow([])
        w.writerow(["POR GRUPO (gasto neto, tu parte)"])
        for g in [g["nombre"] for g in GRUPOS if g["tipo"] in ("Gasto", "Reembolso")]:
            if any(g in m["grupos"] for m in meses_a):
                fila(g, [m["grupos"].get(g, 0) for m in meses_a])
        w.writerow([])
        w.writerow(["POR SUBCATEGORÍA (gastos netos e inversiones, tu parte)"])
        for c in cats_a:
            fila(f"{FLAT[c]['grupo']} · {c}", [m["categorias"].get(c, m["inversiones"].get(c, 0)) for m in meses_a])
        w.writerow([])
        w.writerow(["PENDIENTES DE REVISAR", "fecha", "cuenta", "importe", "concepto"])
        for x in pend:
            w.writerow(["", x["fecha"], x["cuenta"], x["importe"], x["concepto"]])
        w.writerow([])
        w.writerow(["Generado", data["generado"], "Dashboard", perfil.get("dashboard_url") or ""])
    with open(ROOT / "data" / "movimientos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha", "cuenta", "concepto", "importe", "tu_parte", "tipo", "grupo", "subcategoria", "ambito", "estado"])
        for x in movs:
            w.writerow([x["fecha"], x["cuenta"], x["concepto"], x["importe"], x["mio"], x["tipo"],
                        (FLAT.get(x["categoria"]) or {}).get("grupo", ""), x["categoria"], x["ambito"], x["estado"]])

    # resumen en texto del último mes completo (el anterior al actual)
    hoy = datetime.now().strftime("%Y-%m")
    cerrados = [m for m in meses if m["mes"] < hoy and not m["historico"]]
    if cerrados:
        m = cerrados[-1]
        print(f"Cierre {m['mes']}: ingresos {m['ingresos']:.2f} | gasto neto {m['gasto_neto']:.2f} | inversión {m['inversion']:.2f} | "
              f"ahorro {m['ahorro']:.2f} ({(m['tasa_ahorro'] or 0)*100:.0f} %) | pendientes {m['pendientes']}")
        top = list(m["grupos"].items())[:5]
        print("Top grupos: " + ", ".join(f"{k} {v:.0f}" for k, v in top) + f" | no esencial {(m.get('pct_no_esencial') or 0)*100:.0f} %")
    print(f"data.json: {len(meses)} meses, {len(movs)} movimientos, {len(pend)} pendientes -> {OUT}")


if __name__ == "__main__":
    main()

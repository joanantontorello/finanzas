#!/usr/bin/env python3
"""Importa extractos de inbox/ a la base de datos y los clasifica con config/reglas.yaml.

Uso:
  python3 src/ingest.py                    # importa todo lo que haya en inbox/ y reclasifica
  python3 src/ingest.py inbox/fichero.csv  # importa un fichero concreto
  python3 src/ingest.py --reclasificar     # vuelve a aplicar las reglas a lo no revisado a mano
  python3 src/ingest.py --pendientes       # lista lo que queda por revisar
  python3 src/ingest.py set ID TIPO CATEGORIA [AMBITO] [NOTA]   # corrige un movimiento a mano (estado=revisado)
  python3 src/ingest.py --overrides        # aplica data/overrides.json (correcciones hechas desde el dashboard)
"""
import hashlib
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from db import connect, ROOT  # noqa: E402
from parsers import detect, es_patrimonio_tr, numero_tr, parse_tr_patrimonio  # noqa: E402

CONFIG = ROOT / "config"
INBOX = ROOT / "inbox"


def cargar_perfil():
    path = CONFIG / "perfil.yaml"
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def cargar_reglas():
    reglas = yaml.safe_load((CONFIG / "reglas.yaml").read_text(encoding="utf-8"))
    perfil = cargar_perfil()
    subs = {"{TITULAR}": f"(?:{perfil.get('titular') or 'TITULAR_SIN_CONFIGURAR'})",
            "{PAREJA}": f"(?:{perfil.get('pareja') or 'PAREJA_SIN_CONFIGURAR'})",
            "{TARJETAS_PAREJA}": f"(?:{perfil.get('tarjetas_pareja') or 'TARJETA_SIN_CONFIGURAR'})"}
    for r in reglas:
        for k, v in subs.items():
            r["match"] = r["match"].replace(k, v)
        r["_re"] = re.compile(r["match"], re.I)
        if "cuenta" in r and isinstance(r["cuenta"], str):
            r["cuenta"] = [r["cuenta"]]
    return reglas


def cargar_cuentas():
    return yaml.safe_load((CONFIG / "cuentas.yaml").read_text(encoding="utf-8"))


def cargar_categorias():
    """{subcategoría: {tipo, grupo, esencial, ambito, rol}} desde data/categorias.json (dos niveles)."""
    import cats
    return cats.cargar(ROOT)[0]


_MOVER = None


def cargar_mover():
    """Subcategorías quitadas o renombradas desde el dashboard → la que las sustituye (se lee una vez por ejecución)."""
    global _MOVER
    if _MOVER is None:
        import cats
        _MOVER = cats.mover(ROOT)
    return _MOVER


def rol(categorias, nombre):
    return next((k for k, v in categorias.items() if v.get("rol") == nombre), None)


def clasificar(mov, reglas, categorias):
    """Devuelve dict con tipo, categoria, ambito, estado, regla para un movimiento."""
    for r in reglas:
        if "cuenta" in r and mov["cuenta"] not in r["cuenta"]:
            continue
        if "desde" in r and mov["fecha"] < str(r["desde"]):
            continue
        if "hasta" in r and mov["fecha"] > str(r["hasta"]):
            continue
        if "min" in r and abs(mov["importe"]) < r["min"]:
            continue
        if "max" in r and abs(mov["importe"]) > r["max"]:
            continue
        if "signo" in r and ((r["signo"] == "+") != (mov["importe"] > 0)):
            continue
        if not r["_re"].search(mov["concepto"]):
            continue
        cat = r.get("categoria")
        cat = cargar_mover().get(cat, cat)  # la regla puede apuntar a una subcategoría ya renombrada o quitada
        ambito = r.get("ambito") or categorias.get(cat, {}).get("ambito") or "Personal"
        # compensar: pagado a medias con la pareja y liquidado aparte (como el botón «½» del dashboard)
        return {"tipo": r["tipo"], "categoria": cat, "ambito": ambito, "participacion": 0.5 if r.get("compensar") else r.get("participacion"),
                "compensar": 1 if r.get("compensar") else 0,
                "estado": r.get("estado", "auto"), "regla": r["id"], "nota": r.get("nota")}
    # sin regla: gasto si sale dinero. Lo pequeño (<30 €) va a Imprevistos sin molestar; lo grande queda pendiente.
    if mov["importe"] < 0 and abs(mov["importe"]) < 30:
        return {"tipo": "Gasto", "categoria": rol(categorias, "imprevistos") or "Imprevistos", "ambito": "Personal", "estado": "auto",
                "regla": "fallback_pequeno", "nota": "sin regla, importe pequeño"}
    return {"tipo": "Gasto" if mov["importe"] < 0 else None, "categoria": None,
            "ambito": "Personal", "estado": "pendiente", "regla": None, "nota": None}


PATRIMONIO_TR = ROOT / "data" / "cartera_tr.json"


def guardar_patrimonio_tr(path):
    """Guarda el «Extracto del patrimonio neto» de Trade Republic en data/cartera_tr.json (una foto por fecha).
    Es la referencia del valor de la cartera: los precios diarios de Yahoo se ajustan para cuadrar con estas fotos."""
    import json
    snap = parse_tr_patrimonio(path)
    data = json.loads(PATRIMONIO_TR.read_text(encoding="utf-8")) if PATRIMONIO_TR.exists() else {}
    data[snap["fecha"]] = snap
    PATRIMONIO_TR.write_text(json.dumps(dict(sorted(data.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return snap


def hash_mov(cuenta, clave):
    return hashlib.sha1(f"{cuenta}|{clave}".encode("utf-8")).hexdigest()[:20]


def cuenta_de_numero(numero, cuentas):
    """La cuenta de config/cuentas.yaml cuyo IBAN o cuenta de valores acaba en uno de sus `numeros`, o None."""
    if not numero:
        return None
    return next((c for c, d in cuentas.items()
                 if any(str(numero).endswith(str(n)) for n in ((d or {}).get("numeros") or []))), None)


def comprobar_numero(nombre, cuenta, numero, cuentas):
    """Para si un extracto es de otra cuenta. Los PDF de la cuenta personal y de la conjunta de Trade Republic son iguales
    salvo el IBAN y los titulares, y «conjunta_» y «conjuntatr_» solo se distinguen por dos letras: un fichero en la cuenta
    equivocada da 0 movimientos o descuadra las dos cuentas sin ningún error."""
    otra = cuenta_de_numero(numero, cuentas)
    if otra and otra != cuenta:
        raise ValueError(f"{nombre}: el extracto es de «{otra}» (cuenta acabada en {str(numero)[-4:]}), no de «{cuenta}». "
                         "Cambia el prefijo del fichero.")
    esperados = [str(n) for n in ((cuentas.get(cuenta) or {}).get("numeros") or [])]
    if not esperados:
        return
    if not numero:
        raise ValueError(f"{nombre}: no encuentro el IBAN en el PDF y no puedo comprobar que sea de «{cuenta}». "
                         "Mira la cabecera del PDF y el prefijo del fichero.")
    if not any(str(numero).endswith(n) for n in esperados):
        raise ValueError(f"{nombre}: el extracto es de la cuenta acabada en {str(numero)[-4:]}, no de «{cuenta}». "
                         "Cambia el prefijo del fichero.")


def es_mi_cartera(numero, cuentas):
    """Solo el «Extracto del patrimonio neto» de la cuenta personal de Trade Republic es la foto de la cartera.
    El de cualquier otra cuenta, o uno cuyo número no se reconoce, no se guarda (pisaría la foto buena)."""
    return cuenta_de_numero(numero, cuentas) == "Trade Republic"


def importar(path, con, reglas, cuentas, categorias):
    parser, cuenta = detect(path)
    if str(path).lower().endswith(".pdf"):
        comprobar_numero(pathlib.Path(path).name, cuenta, numero_tr(path), cuentas)
    filas = parser(path)
    part = cuentas.get(cuenta, {}).get("participacion", 1.0)
    nuevas = 0
    for f in filas:
        h = hash_mov(f["cuenta"], f["clave"])
        if con.execute("SELECT 1 FROM movimientos WHERE hash=?", (h,)).fetchone():
            continue
        # el mismo movimiento exportado en otro formato (CSV, Excel, PDF) trae otro texto: se reconoce por fecha, importe y saldo
        if f.get("saldo") is not None and con.execute(
                "SELECT 1 FROM movimientos WHERE cuenta=? AND fecha=? AND ABS(importe-?)<0.005 AND ABS(saldo-?)<0.005",
                (f["cuenta"], f["fecha"], f["importe"], f["saldo"])).fetchone():
            continue
        if f.get("tipo"):  # ya viene clasificado (histórico)
            c = {k: f.get(k) for k in ("tipo", "categoria", "ambito", "estado", "regla")}
            c["nota"] = None
        else:
            c = clasificar(f, reglas, categorias)
        p = 1.0 if c["tipo"] in ("Traspaso",) else (c.get("participacion") or part)
        con.execute(
            """INSERT INTO movimientos (hash,cuenta,fecha,mes,concepto,importe,saldo,tipo,categoria,ambito,participacion,estado,regla,nota,fuente,compensar)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (h, f["cuenta"], f["fecha"], f["fecha"][:7], f["concepto"], f["importe"], f.get("saldo"),
             c["tipo"], c["categoria"], c["ambito"], p, c["estado"], c["regla"], c["nota"], pathlib.Path(path).name, c.get("compensar") or 0),
        )
        nuevas += 1
    fechas = sorted(f["fecha"] for f in filas)
    ultimo = max(filas, key=lambda f: f["fecha"]) if filas else None
    con.execute(
        "INSERT INTO importaciones (fichero,cuenta,filas,nuevas,fecha_min,fecha_max,saldo_final) VALUES (?,?,?,?,?,?,?)",
        (pathlib.Path(path).name, cuenta, len(filas), nuevas, fechas[0] if fechas else None,
         fechas[-1] if fechas else None, ultimo["saldo"] if ultimo else None),
    )
    con.commit()
    return cuenta, len(filas), nuevas, fechas[0] if fechas else None, fechas[-1] if fechas else None


def reclasificar(con, reglas, cuentas, categorias):
    """Vuelve a aplicar las reglas a todo lo que no se haya revisado a mano."""
    cambios = 0
    # los plazos de deuda (marcar_plazos) no se tocan: si no, cada reclasificación los devolvía a «IRPF e IVA trimestral»
    for row in con.execute("SELECT * FROM movimientos WHERE estado != 'revisado' AND cuenta != 'Histórico' AND COALESCE(regla, '') != 'deuda_plazo'").fetchall():
        c = clasificar(dict(row), reglas, categorias)
        part = 1.0 if c["tipo"] == "Traspaso" else (c.get("participacion") or cuentas.get(row["cuenta"], {}).get("participacion", 1.0))
        comp = c.get("compensar") or 0
        if (c["tipo"], c["categoria"], c["ambito"], c["estado"], c["regla"], part, comp) != (row["tipo"], row["categoria"], row["ambito"], row["estado"], row["regla"], row["participacion"], row["compensar"] or 0):
            con.execute("UPDATE movimientos SET tipo=?,categoria=?,ambito=?,estado=?,regla=?,nota=?,participacion=?,compensar=? WHERE id=?",
                        (c["tipo"], c["categoria"], c["ambito"], c["estado"], c["regla"], c["nota"], part, comp, row["id"]))
            cambios += 1
    con.commit()
    return cambios


def importar_ajustes(con):
    """Movimientos manuales de config/ajustes.yaml (cuenta 'Ajustes'). Idempotente por contenido."""
    path = CONFIG / "ajustes.yaml"
    if not path.exists():
        return 0
    nuevas = 0
    for a in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
        fecha = str(a["fecha"])
        h = hash_mov("Ajustes", f"{fecha}|{a['concepto']}|{a['importe']}")
        if con.execute("SELECT 1 FROM movimientos WHERE hash=?", (h,)).fetchone():
            continue
        con.execute(
            """INSERT INTO movimientos (hash,cuenta,fecha,mes,concepto,importe,saldo,tipo,categoria,ambito,participacion,estado,regla,nota,fuente)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (h, "Ajustes", fecha, fecha[:7], a["concepto"], float(a["importe"]), None, a["tipo"], a["categoria"],
             a.get("ambito", "Personal"), 1.0, "revisado", "ajuste_manual", a.get("nota"), "ajustes.yaml"))
        nuevas += 1
    con.commit()
    return nuevas


OVERRIDES = ROOT / "data" / "overrides.json"


def aplicar_overrides(con, categorias=None):
    """Correcciones hechas desde el dashboard (data/overrides.json: {id: {categoria, tipo, ambito, nota, participacion, mes}})."""
    import json
    if not OVERRIDES.exists():
        return aplicar_mover(con)
    data = json.loads(OVERRIDES.read_text(encoding="utf-8") or "{}")
    categorias = categorias or cargar_categorias()
    n = 0
    for id_, o in data.items():
        row = con.execute("SELECT * FROM movimientos WHERE id=?", (int(id_),)).fetchone()
        if not row:
            continue
        campos = {k: o[k] for k in ("categoria", "tipo", "ambito", "nota", "participacion", "mes") if k in o and o[k] not in (None, "")}
        if "compensar" in o:
            campos["compensar"] = 1 if o["compensar"] else 0
        if not campos:
            continue
        # el tipo sigue a la categoría elegida (antes solo se guardaba la categoría y el tipo quedaba viejo)
        cat = campos.get("categoria")
        if cat and "tipo" not in campos and cat in categorias:
            t = categorias[cat]["tipo"]
            if t in ("Gasto", "Reembolso"):
                t = "Gasto" if row["importe"] < 0 else "Reembolso"
            campos["tipo"] = t
        if cat and "ambito" not in campos and (categorias.get(cat) or {}).get("ambito"):
            campos["ambito"] = categorias[cat]["ambito"]
        sets = ", ".join(f"{k}=?" for k in campos) + ", estado='revisado', regla='dashboard'"
        con.execute(f"UPDATE movimientos SET {sets} WHERE id=?", (*campos.values(), int(id_)))
        n += 1
    con.commit()
    return n + aplicar_mover(con)


def aplicar_mover(con):
    """Los movimientos de subcategorías quitadas o renombradas desde el dashboard pasan a la que las sustituye."""
    n = 0
    for viejo, nuevo in cargar_mover().items():
        n += con.execute("UPDATE movimientos SET categoria=? WHERE categoria=?", (nuevo, viejo)).rowcount
    con.commit()
    return n


def _clave_aprendizaje(concepto):
    """Extrae del concepto la parte estable que identifica al comercio o persona (sin códigos ni fechas)."""
    c = re.sub(r"^\[[^\]]+\]\s*", "", concepto).strip()
    m = re.match(r"(Bizum payment to: .+|Outgoing transfer for [^(]+|Incoming transfer from [^(]+|Transfer to .+|Transfer from .+|Payment from .+|Sepa Direct Debit transfer to [^(]+)", c)
    if m:
        return m.group(1).strip()
    c = c.split("|")[0]  # BBVA: quedarse con el concepto principal
    palabras = [w for w in re.split(r"[\s,*]+", c) if w and not re.search(r"\d", w) and len(w) > 1]
    return " ".join(palabras[:3]) if palabras else None


# comercios donde se compra de todo: una corrección no dice nada sobre la siguiente compra
NO_APRENDER = ("MONEY ADDED", "CARD REFUND", "TRANSFERENCIA RECIBIDA", "PAGO DE IMPUESTOS", "TOP-UP", "TRANSFER FROM", "PAYMENT FROM", "AMAZON", "EL CORTE INGL", "MEDIA MARKT", "CORTE INGLES", "FNAC", "IKEA", "DECATHLON", "CARREFOUR", "ALCAMPO", "SUMUP", "PAYPAL", "GLOVO", "UBER")  # Uber: casi siempre taxi; una corrección suelta no se generaliza


def aprender(con, categorias):
    """Convierte las correcciones del dashboard en reglas nuevas (config/reglas.yaml, sección 'aprendidas').
    Solo si el patrón no lo cubre ya una regla y ningún movimiento revisado a mano lo contradice."""
    import json
    if not OVERRIDES.exists():
        return 0
    data = json.loads(OVERRIDES.read_text(encoding="utf-8") or "{}")
    reglas_txt = (CONFIG / "reglas.yaml").read_text(encoding="utf-8")
    reglas = cargar_reglas()
    pareja = cargar_perfil().get("pareja")
    pareja_re = re.compile(pareja, re.I) if pareja else None
    nuevas = []
    for id_, o in data.items():
        cat = o.get("categoria")
        row = con.execute("SELECT * FROM movimientos WHERE id=?", (int(id_),)).fetchone()
        if not cat or not row or row["cuenta"] in ("Histórico", "Ajustes"):
            continue
        clave = _clave_aprendizaje(row["concepto"])
        if not clave or len(clave) < 5 or any(g in clave.upper() for g in NO_APRENDER):
            continue
        if pareja_re and pareja_re.search(clave):
            continue  # con la pareja cada movimiento es distinto (piso, viaje, ajuste): no se generaliza
        # ¿ya hay una regla que da esa categoría a este concepto?
        c = clasificar(dict(row), reglas, categorias)
        if c["categoria"] == cat and c["estado"] == "auto":
            continue
        # ¿contradice a algo revisado a mano con otra categoría?
        like = "%" + clave.lower() + "%"
        conflicto = con.execute("SELECT COUNT(*) FROM movimientos WHERE estado='revisado' AND lower(concepto) LIKE ? AND categoria != ?", (like, cat)).fetchone()[0]
        if conflicto:
            continue
        slug = re.sub(r"[^a-z0-9]+", "_", clave.lower()).strip("_")[:40]
        if f"auto_{slug}" in {r["id"] for r in reglas} or any(r["id"] == f"auto_{slug}" for r in nuevas):  # ya aprendida (aunque otra regla anterior le gane)
            continue
        tipo = categorias.get(cat, {}).get("tipo", row["tipo"] or "Gasto")
        ambito = o.get("ambito") or categorias.get(cat, {}).get("ambito", "Personal")
        nuevas.append({"id": f"auto_{slug}", "match": re.escape(clave), "tipo": tipo, "categoria": cat, "ambito": ambito,
                       "nota": f"aprendida de la corrección #{id_}"})
    if nuevas:
        marca = "# --- aprendidas de las correcciones del dashboard (van antes que las genéricas para ganarles)\n"
        if marca not in reglas_txt:
            ancla = "# ---------------------------------------------------------------- 6. Viajes"
            reglas_txt = reglas_txt.replace(ancla, marca + "\n" + ancla) if ancla in reglas_txt else reglas_txt.rstrip("\n") + "\n\n" + marca
        bloque = "".join("- " + json.dumps(r, ensure_ascii=False) + "\n" for r in nuevas)
        reglas_txt = reglas_txt.replace(marca, marca + bloque)
        (CONFIG / "reglas.yaml").write_text(reglas_txt, encoding="utf-8")
    return len(nuevas)


def marcar_plazos(con):
    """Los cargos de Hacienda que coinciden con un plazo de config/deudas.yaml (importe exacto, ±7 días) pasan a Deuda Hacienda."""
    import datetime as dt
    path = CONFIG / "deudas.yaml"
    if not path.exists():
        return 0
    plazos = []
    for d in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
        for f, imp in d["plazos"]:
            plazos.append((dt.date.fromisoformat(str(f)), round(float(imp), 2), d.get("subcategoria", "Deuda Hacienda")))
    n = 0
    rows = con.execute("SELECT id, fecha, importe FROM movimientos WHERE tipo='Gasto' AND estado!='revisado' "
                       "AND categoria='IRPF e IVA trimestral'").fetchall()
    for r in rows:
        f = dt.date.fromisoformat(r["fecha"])
        for pf, imp, sub in plazos:
            if abs(round(-r["importe"], 2) - imp) < 0.005 and abs((f - pf).days) <= 7:
                con.execute("UPDATE movimientos SET categoria=?, ambito='Trabajo', regla='deuda_plazo', nota=? WHERE id=?",
                            (sub, f"plazo del {pf.isoformat()} de un fraccionamiento", r["id"]))
                n += 1
                break
    con.commit()
    return n


def pendientes(con):
    rows = con.execute("SELECT id,cuenta,fecha,importe,concepto,tipo,categoria,nota FROM movimientos WHERE estado='pendiente' ORDER BY fecha").fetchall()
    for r in rows:
        print(f"#{r['id']:<5} {r['fecha']} {r['cuenta']:<14} {r['importe']:>9.2f}  {r['concepto'][:70]:<70} -> {r['tipo'] or '?'}/{r['categoria'] or '?'}  {r['nota'] or ''}")
    print(f"\n{len(rows)} pendientes")
    return rows


def set_manual(con, id_, tipo, categoria, ambito=None, nota=None, cuentas=None, reglas=None, categorias=None):
    """Corrección a mano: queda «revisado» y las reclasificaciones no la tocan. La parte de Joan sigue al tipo, como al
    importar: un traspaso cuenta entero y no se compensa con Kate; uno que deja de ser traspaso recupera la parte y la
    compensación que le dan las reglas (o la parte de su cuenta: la mitad en las conjuntas). Entre dos tipos que no son
    traspaso, la parte no cambia (una regla puede haberla fijado a propósito)."""
    row = con.execute("SELECT * FROM movimientos WHERE id=?", (id_,)).fetchone()
    if row is None:
        raise ValueError(f"no hay ningún movimiento con id {id_}")
    part, comp = row["participacion"], row["compensar"] or 0
    if tipo == "Traspaso":
        part, comp = 1.0, 0
    elif row["tipo"] == "Traspaso":
        c = clasificar(dict(row), reglas, categorias or {}) if reglas else {}
        part = c.get("participacion") or ((cuentas or {}).get(row["cuenta"]) or {}).get("participacion", 1.0)
        comp = c.get("compensar") or 0
    con.execute("UPDATE movimientos SET tipo=?,categoria=?,ambito=COALESCE(?,ambito),nota=COALESCE(?,nota),participacion=?,"
                "compensar=?,estado='revisado' WHERE id=?", (tipo, categoria, ambito, nota, part, comp, id_))
    con.commit()


def main(argv):
    con = connect()
    reglas, cuentas, categorias = cargar_reglas(), cargar_cuentas(), cargar_categorias()
    if argv and argv[0] == "set":
        set_manual(con, int(argv[1]), argv[2], argv[3], argv[4] if len(argv) > 4 else None, argv[5] if len(argv) > 5 else None,
                   cuentas, reglas, categorias)
        print("ok")
        return
    if argv and argv[0] == "--pendientes":
        pendientes(con)
        return
    if argv and argv[0] == "--reclasificar":
        print("reclasificados:", reclasificar(con, reglas, cuentas, categorias))
        print("ajustes nuevos:", importar_ajustes(con), "| overrides aplicados:", aplicar_overrides(con, categorias),
              "| plazos de deuda:", marcar_plazos(con))
        n = aprender(con, categorias)
        if n:
            print("reglas aprendidas:", n, "| reclasificados:", reclasificar(con, cargar_reglas(), cuentas, categorias))
        pendientes(con)
        return
    if argv and argv[0] == "--overrides":
        print("overrides aplicados:", aplicar_overrides(con, categorias), "| plazos de deuda:", marcar_plazos(con))
        n = aprender(con, categorias)
        print("reglas aprendidas:", n)
        if n:
            print("reclasificados:", reclasificar(con, cargar_reglas(), cuentas, categorias))
        return
    files = [pathlib.Path(a) for a in argv] or sorted(p for p in INBOX.iterdir() if p.suffix.lower() in (".csv", ".pdf", ".xlsx", ".xls"))
    for f in files:
        if es_patrimonio_tr(f):  # foto de la cartera (valor de mercado), no movimientos
            numero = numero_tr(f)
            if not es_mi_cartera(numero, cuentas):  # el de la conjunta solo trae su efectivo: no es la cartera de Joan
                de = cuenta_de_numero(numero, cuentas) or "una cuenta que no reconozco"
                print(f"⚠ {f.name}: patrimonio neto de «{de}», no es tu cartera: no lo guardo")
                continue
            snap = guardar_patrimonio_tr(f)
            print(f"{f.name}: patrimonio de Trade Republic a {snap['fecha']}: {snap['total']:.2f} € ({len(snap['posiciones'])} posiciones)")
            continue
        cuenta, n, nuevas, fmin, fmax = importar(str(f), con, reglas, cuentas, categorias)
        print(f"{f.name}: {cuenta} {n} filas, {nuevas} nuevas ({fmin} .. {fmax})"
              + ("  ⚠ 0 movimientos: ¿es de esta cuenta y de estas fechas?" if n == 0 else ""))
    print("reclasificados:", reclasificar(con, reglas, cuentas, categorias))
    print("ajustes nuevos:", importar_ajustes(con), "| overrides aplicados:", aplicar_overrides(con, categorias),
          "| plazos de deuda:", marcar_plazos(con))
    n = aprender(con, categorias)
    if n:
        print("reglas aprendidas:", n, "| reclasificados:", reclasificar(con, cargar_reglas(), cuentas, categorias))
    tot = con.execute("SELECT COUNT(*) c, SUM(estado='pendiente') p FROM movimientos").fetchone()
    print(f"total en base: {tot['c']} movimientos, {tot['p']} pendientes")


if __name__ == "__main__":
    main(sys.argv[1:])

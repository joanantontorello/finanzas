"""Alertas de TradingView del radar: qué crear y qué quitar en cada pasada.

Regla de Joan: solo para acciones con fundamentales que cumplen y que están por encima de su rango, al precio de la
media de 200 + 5 %: si bajan hasta ahí, entran en su rango y TradingView le avisa (una vez). Se cambia una alerta solo
si ese nivel se mueve más de un 1,5 % (config/radar.yaml → reglas.alertas). TradingView no deja cambiar el precio de
una alerta: cambiarla es quitar la vieja y crear otra. Caducan a los 30 días: se ponen de nuevo cuando les quedan menos
de 7. Si ya saltó o caducó y el valor sigue por encima de su rango, se pone otra.

Manda la lista de alertas de TradingView: las del radar se llaman «Radar · …» y las que Joan crea a mano (con otro
nombre) no se tocan nunca. No se apunta nada aparte: si una pasada se corta a medias, la siguiente ve lo que hay en
TradingView y lo deja bien (quita las repetidas y pone las que falten). Si a un valor le faltan datos hoy, su alerta se
queda como está. A TradingView solo van el símbolo, el precio y un texto sin importes, sin posiciones y sin el enlace
al dashboard.

  python3 src/radar_alertas.py plan FICHERO   → qué quitar y qué crear, en JSON. FICHERO: la lista de alertas de
                                                 TradingView (la respuesta de mcp-tv-list-alerts) guardada en JSON.
"""
import datetime as dt
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
RADAR = ROOT / "data" / "radar.json"
CONFIG = ROOT / "config" / "radar.yaml"
PREFIJO = "Radar · "   # así se reconocen las alertas del radar: no pongas este nombre a las tuyas
DIAS = 30              # lo que dura una alerta en TradingView si no se dice otra cosa
RENOVAR = 7            # se pone de nuevo si le quedan menos días que estos


class Fallo(Exception):
    """Algo impide hacer un plan seguro: mejor no tocar las alertas en esta pasada."""


def leer_json(ruta, que):
    try:
        return json.loads(pathlib.Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as x:
        raise Fallo(f"No puedo leer {que} ({ruta}): {x}")


def precio_txt(x, divisa):
    s = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} {'$' if divisa == 'USD' else '€' if divisa == 'EUR' else divisa or ''}".strip()


def deseada(a):
    """Lo que se le pide a TradingView para una alerta del radar."""
    p = round(a["precio"], 2)
    return {"ticker": a.get("ticker"), "symbol": a["tv"], "price": p, "condition": "cross_down",
            "auto_deactivate": True, "name": f"{PREFIJO}{a['nombre']} entra en tu rango",
            "message": (f"{a['nombre']} ha bajado a {precio_txt(p, a.get('divisa'))}: entra en tu rango "
                        "(media de 200 + 5 %). Míralo en el radar de tu dashboard.")}


def _fecha(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        if v < 1e9:
            return None
        return dt.datetime.fromtimestamp(v / 1000 if v > 1e12 else v, dt.timezone.utc).date()
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def caduca_de(a):
    """Cuándo caduca: el campo de caducidad si TradingView lo da; si no, 30 días desde que se creó; si no, None."""
    sitios = [a] + ([a["timestamps"]] if isinstance(a.get("timestamps"), dict) else [])
    for claves, mas in ((("expiration", "expires_at", "expiration_time", "expire_time", "expires"), 0),
                        (("created", "created_at", "create_time", "creation_time"), DIAS)):
        for s in sitios:
            for k in claves:
                f = _fecha(s.get(k))
                if f:
                    return f + dt.timedelta(days=mas)
    return None


def de_tradingview(d):
    """Normaliza la respuesta de mcp-tv-list-alerts: [{id, nombre, simbolo, activa, precio, caduca}]."""
    if isinstance(d, dict):
        d = d.get("alerts", d.get("alertas"))
    if not isinstance(d, list):
        raise Fallo("La lista de TradingView no trae las alertas («alerts»)")
    out = []
    for a in d:
        if not isinstance(a, dict):
            continue
        try:
            i = int(a.get("alert_id", a.get("id")))
        except (TypeError, ValueError):
            continue
        p = a.get("threshold")
        out.append({"id": i, "nombre": str(a.get("name") or ""), "simbolo": str(a.get("symbol") or ""),
                    "activa": a.get("active") is True, "caduca": caduca_de(a),
                    "precio": float(p) if isinstance(p, (int, float)) and not isinstance(p, bool) else None})
    return out


def _sim(s):
    return str(s or "").strip().upper()


def mismo(a, b):
    """El mismo valor aunque TradingView cambie la bolsa delante (NASDAQ:CELH = BATS:CELH)."""
    a, b = _sim(a), _sim(b)
    return bool(a) and (a == b or a.split(":")[-1] == b.split(":")[-1])


def plan(radar, tv, hoy, mover_si=1.5, simbolos=None):
    """{quitar, crear, quedan}. radar: data/radar.json; tv: de_tradingview(...); simbolos: ticker → símbolo de
    TradingView (config), para dejar como están las alertas de los valores que hoy se han quedado sin datos."""
    if not isinstance(radar, dict) or not isinstance(radar.get("alertas"), list):
        raise Fallo("data/radar.json no trae la lista de alertas: ejecuta antes python3 src/radar.py")
    quiero, dejar = [], []
    for a in radar["alertas"]:
        ok = isinstance(a, dict) and a.get("tv") and a.get("nombre") and isinstance(a.get("precio"), (int, float)) \
            and not isinstance(a.get("precio"), bool) and a["precio"] > 0
        if ok:
            quiero.append(a)
        elif isinstance(a, dict) and a.get("tv"):
            dejar.append(a["tv"])                     # un dato raro: no se toca lo que haya
    for x in radar.get("sin_datos") or []:
        s = (simbolos or {}).get((x or {}).get("ticker"))
        if s:
            dejar.append(s)
    mias = [m for m in tv if m["nombre"].startswith(PREFIJO)]
    out = {"quitar": [], "crear": [], "quedan": []}
    vistas = set()
    for a in quiero:
        nuevo, buena = round(a["precio"], 2), None
        for m in (m for m in mias if mismo(m["simbolo"], a["tv"])):
            vistas.add(m["id"])
            if buena is not None:
                motivo = "repetida"
            elif not m["activa"]:
                motivo = "ya saltó o caducó"
            elif not m["precio"] or round(abs(nuevo / m["precio"] - 1) * 100, 2) > mover_si:  # 1,5 justo no cambia
                motivo = f"el nivel pasa de {m['precio']} a {nuevo}"
            elif m["caduca"] and (m["caduca"] - hoy).days < RENOVAR:
                motivo = "caduca pronto"
            else:
                buena = m
                out["quedan"].append({"id": m["id"], "symbol": m["simbolo"], "price": m["precio"],
                                      "caduca": m["caduca"].isoformat() if m["caduca"] else None})
                continue
            out["quitar"].append({"id": m["id"], "symbol": m["simbolo"], "name": m["nombre"], "motivo": motivo})
        if buena is None:
            out["crear"].append(deseada(a))
    for m in mias:
        if m["id"] in vistas:
            continue
        if any(mismo(m["simbolo"], s) for s in dejar):
            out["quedan"].append({"id": m["id"], "symbol": m["simbolo"], "price": m["precio"],
                                  "caduca": m["caduca"].isoformat() if m["caduca"] else None,
                                  "motivo": "hoy no hay datos de este valor"})
        else:
            out["quitar"].append({"id": m["id"], "symbol": m["simbolo"], "name": m["nombre"],
                                  "motivo": "ya no toca: está en su rango, no cumple o ya no está en el radar"})
    return out


def main(argv=None, hoy=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) != 2 or a[0] != "plan":
        sys.exit(__doc__)
    try:
        cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
        mover_si = ((cfg.get("reglas") or {}).get("alertas") or {}).get("mover_si_cambia", 1.5)
        simbolos = {t: v.get("tv") for g in ("empresas", "otros") for t, v in (cfg.get(g) or {}).items()
                    if isinstance(v, dict) and v.get("tv")}
        res = plan(leer_json(RADAR, "el informe del radar"), de_tradingview(leer_json(a[1], "la lista de TradingView")),
                   hoy or dt.date.today(), mover_si, simbolos)
    except Fallo as x:
        print(f"No toco las alertas en esta pasada: {x}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


if __name__ == "__main__":
    main()

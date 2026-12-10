"""Alertas de TradingView del radar: qué crear, mover, renovar o quitar en cada pasada.

Regla de Joan: solo para acciones con fundamentales que cumplen y que están por encima de su rango, al precio de la
media de 200 + 5 %: si bajan hasta ahí, entran en su rango y TradingView le avisa (una vez). La alerta se mueve solo si
ese nivel cambia más de un 1,5 % (config/radar.yaml → reglas.alertas). TradingView no deja cambiar el precio de una
alerta: mover es quitar la vieja y crear otra. Caducan a los 30 días: se renuevan cuando les quedan menos de 7. Si ya
saltó o caducó (no está activa) y el valor sigue por encima de su rango, se pone otra.
Solo toca las alertas que creó el radar (las de data/radar_alertas.json): las que Joan crea a mano no se tocan nunca.
A TradingView solo van el símbolo, el precio y un texto sin importes, sin posiciones y sin el enlace al dashboard.

  python3 src/radar_alertas.py plan [--activas ID,ID,...]   → qué hacer, en JSON (lee data/radar.json); --activas son
                                                               las alertas activas que lista TradingView
  python3 src/radar_alertas.py creada TICKER ID PRECIO      → apunta una alerta creada (o movida)
  python3 src/radar_alertas.py quitada TICKER               → la olvida (quitada en TradingView o ya no existe)
  python3 src/radar_alertas.py renovada TICKER              → apunta que se renovó 30 días más
"""
import datetime as dt
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
ESTADO = ROOT / "data" / "radar_alertas.json"
RADAR = ROOT / "data" / "radar.json"
CONFIG = ROOT / "config" / "radar.yaml"
DIAS = 30            # lo que dura una alerta en TradingView si no se dice otra cosa
RENOVAR = 7          # se renueva si le quedan menos días que estos
NOTA = ("Alertas de TradingView que creó el radar (src/radar_alertas.py). Las que Joan crea a mano no están aquí "
        "y no se tocan.")


def leer(p, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def guardar(estado, ruta=None):
    estado["_nota"] = NOTA
    (ruta or ESTADO).write_text(json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                encoding="utf-8")


def precio_txt(x, divisa):
    s = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} {'$' if divisa == 'USD' else '€' if divisa == 'EUR' else divisa or ''}".strip()


def deseada(a):
    """Lo que se le pide a TradingView para una alerta del radar."""
    p = round(a["precio"], 2)
    return {"ticker": a["ticker"], "symbol": a["tv"], "price": p, "condition": "cross_down", "auto_deactivate": True,
            "name": f"Radar · {a['nombre']} entra en tu rango",
            "message": (f"{a['nombre']} ha bajado a {precio_txt(p, a.get('divisa'))}: entra en tu rango "
                        "(media de 200 + 5 %). Míralo en el radar de tu dashboard.")}


def plan(alertas_radar, estado, hoy, mover_si=1.5, activas=None):
    """{crear, mover, renovar, quitar}: crear y mover llevan lo que se pide a TradingView; mover y quitar, el id viejo.

    activas: ids de las alertas activas en TradingView (None si no se sabe). Una alerta del radar que ya no está activa
    (saltó, caducó o Joan la quitó) se vuelve a poner si el valor sigue por encima de su rango."""
    quiero = {a["ticker"]: a for a in alertas_radar}
    tengo = estado.get("alertas") or {}
    out = {"crear": [], "mover": [], "renovar": [], "quitar": []}
    for t, a in quiero.items():
        e = tengo.get(t)
        if not e:
            out["crear"].append(deseada(a))
            continue
        nuevo, viejo = round(a["precio"], 2), e.get("precio")
        if activas is not None and e.get("id") not in activas:
            motivo = "ya no está activa en TradingView"
        elif e.get("tv") != a["tv"]:
            motivo = "cambia el símbolo de TradingView"
        elif not viejo or round(abs(nuevo / viejo - 1) * 100, 2) > mover_si:   # el % que se ve: 1,5 justo no mueve
            motivo = f"la media de 200 + 5 % pasa de {viejo} a {nuevo}"
        else:
            motivo = None
        if motivo:
            out["mover"].append(dict(deseada(a), id_viejo=e.get("id"), precio_viejo=viejo, motivo=motivo))
        elif e.get("caduca") and (dt.date.fromisoformat(e["caduca"]) - hoy).days < RENOVAR:
            caduca = dt.datetime.combine(hoy + dt.timedelta(days=DIAS), dt.time(17, 0))
            out["renovar"].append({"ticker": t, "id": e.get("id"), "expiration": caduca.isoformat() + "Z"})
    for t, e in sorted(tengo.items()):
        if t not in quiero:
            out["quitar"].append({"ticker": t, "id": e.get("id"), "symbol": e.get("tv"), "nombre": e.get("nombre")})
    return out


def creada(estado, ticker, alerta_id, precio, tv, nombre, hoy):
    estado.setdefault("alertas", {})[ticker] = {
        "id": int(alerta_id), "tv": tv, "nombre": nombre, "precio": round(float(precio), 2),
        "creada": hoy.isoformat(), "caduca": (hoy + dt.timedelta(days=DIAS - 1)).isoformat()}
    return estado


def renovada(estado, ticker, hoy):
    estado["alertas"][ticker]["caduca"] = (hoy + dt.timedelta(days=DIAS - 1)).isoformat()
    return estado


def activas_de(texto):
    """'12, 34' → {12, 34}; '' → set() (ninguna activa)."""
    return {int(x) for x in texto.replace(" ", "").split(",") if x}


def main(argv=None, hoy=None):
    a = list(sys.argv[1:] if argv is None else argv)
    hoy = hoy or dt.date.today()
    estado = leer(ESTADO, {"alertas": {}})
    orden = a[0] if a else "plan"
    if orden == "plan":
        activas = None
        if "--activas" in a:
            i = a.index("--activas")
            activas = activas_de(a[i + 1] if i + 1 < len(a) else "")
        cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
        mover_si = ((cfg.get("reglas") or {}).get("alertas") or {}).get("mover_si_cambia", 1.5)
        res = plan(leer(RADAR, {}).get("alertas") or [], estado, hoy, mover_si, activas)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return res
    ticker = a[1] if len(a) > 1 else None
    if orden == "creada" and len(a) == 4:
        r = {x["ticker"]: x for x in leer(RADAR, {}).get("alertas") or []}.get(ticker)
        if not r:
            sys.exit(f"{ticker} no está en las alertas de data/radar.json")
        guardar(creada(estado, ticker, a[2], a[3], r["tv"], r["nombre"], hoy))
    elif orden == "quitada" and ticker:
        (estado.get("alertas") or {}).pop(ticker, None)
        guardar(estado)
    elif orden == "renovada" and ticker and ticker in (estado.get("alertas") or {}):
        guardar(renovada(estado, ticker, hoy))
    else:
        sys.exit(__doc__)
    print(f"{orden}: {ticker}")


if __name__ == "__main__":
    main()

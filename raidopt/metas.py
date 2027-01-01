"""Metas: «consigue X en este modo» y seguimiento intento a intento hasta lograrlo.

La app no lanza batallas. Tú juegas (a mano o con la Multi-Battle del propio juego) y RSL Helper las graba;
después de cada intento la app compara con la meta, dice si está conseguida y, si no, por qué y qué cambiar.

Tipos de meta:
  - danio    : daño total ≥ valor (Hydra, Clan Boss, Quimera…).
  - victoria : ganar la fase (dungeons 25, Doom Tower, Sand Devil, Shogun…).
  - turnos   : ganar en ≤ valor turnos del equipo (velocidad de granja).
  - maximo   : máximo daño. No termina nunca: cada vez que superas tu récord, el récord nuevo pasa a ser la meta.
Guardadas en cuentas/<cuenta>/metas.json.
"""
import json
import os
import time
from datetime import datetime

TIPOS = {"maximo": "Máximo daño (superar tu récord una y otra vez)", "danio": "Daño ≥", "victoria": "Ganar",
         "turnos": "Ganar en ≤ turnos"}


def _ruta(carpeta_cuenta):
    return os.path.join(carpeta_cuenta, "metas.json")


def cargar(carpeta_cuenta):
    try:
        with open(_ruta(carpeta_cuenta), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def guardar(carpeta_cuenta, metas):
    os.makedirs(carpeta_cuenta, exist_ok=True)
    tmp = _ruta(carpeta_cuenta) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(metas, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _ruta(carpeta_cuenta))


def nueva(carpeta_cuenta, modo, tipo, valor=None, nombre_modo=None):
    if tipo not in TIPOS:
        raise ValueError("Tipo de meta desconocido: %s" % tipo)
    if tipo == "maximo":
        valor = float(valor) if valor not in (None, "") else 0.0  # 0: el récord sale de tus batallas anteriores
    elif tipo in ("danio", "turnos"):
        valor = float(str(valor).replace(".", "").replace(",", ".")) if isinstance(valor, str) else float(valor)
        if valor <= 0:
            raise ValueError("El valor de la meta tiene que ser mayor que 0")
    metas = cargar(carpeta_cuenta)
    m = {"id": int(time.time() * 1000), "modo": modo.upper(), "nombre_modo": nombre_modo or modo, "tipo": tipo,
         "valor": valor, "creada": datetime.utcnow().isoformat(timespec="seconds") + "Z", "conseguida": None}
    metas.append(m)
    guardar(carpeta_cuenta, metas)
    return m


def borrar(carpeta_cuenta, meta_id):
    metas = [m for m in cargar(carpeta_cuenta) if m["id"] != int(meta_id)]
    guardar(carpeta_cuenta, metas)


def _cumple(m, b):
    gana = str(b.get("Result") or "").lower() in ("win", "victory", "victoria")
    if m["tipo"] == "danio":
        return (b.get("TotalDamage") or 0) >= m["valor"]
    if m["tipo"] == "victoria":
        return gana
    if m["tipo"] == "turnos":
        return gana and (b.get("TeamTurns") or 10 ** 9) <= m["valor"]
    return False


def evaluar(metas, batallas, codigo_de_fase, nombre_de, consejos=None):
    """Para cada meta: intentos (batallas de ese modo desde que se creó), mejor intento, si está conseguida y,
    si no, qué ha fallado en el último intento y qué cambiar.
    codigo_de_fase(stage_id) -> código de modo; nombre_de: {id_campeon: nombre};
    consejos(modo, ids_equipo) -> lista de textos (stats que faltan, logros sin cubrir…)."""
    out = []
    for m in metas:
        ints, previas = [], []
        for b in batallas:
            cod = b.get("codigo") or codigo_de_fase(b.get("StageId"))
            if not cod or not (cod == m["modo"] or m["modo"].startswith(cod + "_") or cod.startswith(m["modo"])):
                continue
            (previas if str(b.get("StartedAt") or "") < m["creada"][:19] else ints).append(b)
        ints.sort(key=lambda b: str(b.get("StartedAt") or ""))
        filas = []
        for b in ints:
            eq = b.get("equipo") or []
            total = sum(e.get("danio") or 0 for e in eq) or 1
            filas.append({
                "fecha": str(b.get("StartedAt") or "")[:16].replace("T", " "),
                "resultado": "victoria" if str(b.get("Result") or "").lower() == "win" else str(b.get("Result") or "?"),
                "danio": b.get("TotalDamage") or 0, "turnos": b.get("TeamTurns"),
                "cumple": _cumple(m, b),
                "equipo": [{"nombre": nombre_de.get(e.get("id"), "#%s" % e.get("id")), "muerto": bool(e.get("muerto")),
                            "danio": e.get("danio") or 0, "parte": round(100.0 * (e.get("danio") or 0) / total)}
                           for e in eq],
                "ids": [e.get("id") for e in eq], "curva": b.get("curva") or [], "total_real": b.get("TotalDamage") or 0})
        if m["tipo"] == "maximo":
            res = _maximo(m, previas, filas, consejos)
            out.append(res)
            continue
        conseguida = next((f for f in filas if f["cumple"]), None)
        res = dict(m, intentos=len(filas), ultimos=filas[-10:][::-1])
        if filas:
            if m["tipo"] == "danio":
                mejor = max(filas, key=lambda f: f["danio"])
            elif m["tipo"] == "turnos":
                mejor = min(filas, key=lambda f: (not f["resultado"] == "victoria", f["turnos"] or 10 ** 9))
            else:
                mejor = next((f for f in filas if f["resultado"] == "victoria"), filas[-1])
            res["mejor"] = mejor
        if conseguida:
            res["conseguida"] = m.get("conseguida") or conseguida["fecha"]
            res["estado"] = "CONSEGUIDA el %s" % res["conseguida"]
        elif not filas:
            res["estado"] = "Pendiente: juega un intento (RSL Helper debe grabar las batallas)"
        else:
            ult = filas[-1]
            motivos = []
            if m["tipo"] == "danio":
                falta = m["valor"] - res["mejor"]["danio"]
                motivos.append("Mejor intento: %s de %s (faltan %s, %.0f %%)"
                               % (_m(res["mejor"]["danio"]), _m(m["valor"]), _m(falta), 100.0 * falta / m["valor"]))
            if ult["resultado"] != "victoria":
                motivos.append("Último intento: %s" % ult["resultado"])
            muertos = [e["nombre"] for e in ult["equipo"] if e["muerto"]]
            if muertos:
                motivos.append("Murieron: %s" % ", ".join(muertos))
            nulos = [e["nombre"] for e in ult["equipo"] if not e["danio"]]
            if m["tipo"] == "danio" and nulos and len(nulos) < len(ult["equipo"]):
                motivos.append("Sin daño: %s (apoyo o muertos pronto)" % ", ".join(nulos))
            if m["tipo"] == "turnos" and ult["turnos"]:
                motivos.append("Turnos: %s (meta ≤ %d)" % (ult["turnos"], m["valor"]))
            if consejos:
                try:
                    motivos += consejos(m["modo"], ult["ids"])
                except Exception as ex:  # un consejo que falla no tapa el resto
                    motivos.append("(no se pudieron calcular los cambios: %s)" % ex)
            res["estado"] = "Sin conseguir tras %d intento%s" % (len(filas), "" if len(filas) == 1 else "s")
            res["motivos"] = motivos
        out.append(res)
    return out


def _maximo(m, previas, filas, consejos):
    """Máximo daño: el listón es tu récord (el que tenías al crear la meta o el que guardó la meta); cada intento que
    lo supera es un récord nuevo y el listón sube. La meta sigue abierta para siempre."""
    inicial = max([m.get("valor") or 0] + [b.get("TotalDamage") or 0 for b in previas])
    liston, records = inicial, []
    for f in filas:
        f["cumple"] = f["danio"] > liston
        if f["cumple"]:
            records.append({"fecha": f["fecha"], "antes": liston, "nuevo": f["danio"]})
            liston = f["danio"]
    res = dict(m, intentos=len(filas), ultimos=filas[-10:][::-1], valor=liston, record_inicial=inicial,
               records=records[::-1], conseguida=None)
    res["ritmo"] = ritmo(previas, filas, liston)
    if not filas:
        res["estado"] = "Récord a batir: %s. Juega un intento (RSL Helper debe grabar la batalla)" % _m(liston)
        return res
    ult = filas[-1]
    if ult["cumple"]:
        res["estado"] = "¡Récord nuevo! %s (antes %s). Siguiente meta: superarlo" % (_m(ult["danio"]), _m(records[0]["antes"]))
    else:
        res["estado"] = "Récord a batir: %s · último intento %s (%.0f %%)" % (
            _m(liston), _m(ult["danio"]), 100.0 * ult["danio"] / liston if liston else 0)
    motivos = []
    if records:
        motivos.append("Has mejorado %d vez/veces desde que creaste la meta (%s → %s)"
                       % (len(records), _m(inicial), _m(liston)))
    muertos = [e["nombre"] for e in ult["equipo"] if e["muerto"]]
    if muertos:
        motivos.append("Murieron en el último intento: %s (cada turno vivo es daño)" % ", ".join(muertos))
    if ult["equipo"]:
        top = max(ult["equipo"], key=lambda e: e["danio"])
        motivos.append("Hace el daño: %s (%d %%)" % (top["nombre"], top["parte"]))
    if consejos:
        try:
            motivos += consejos(m["modo"], ult["ids"])
        except Exception as ex:
            motivos.append("(no se pudieron calcular los cambios: %s)" % ex)
    res["motivos"] = motivos
    return res


PUNTOS = (50, 100, 150, 200, 300, 400, 500, 600, 800, 1000)


def _en_turno(curva, turno):
    """Daño acumulado en ese turno (interpolado); None si la batalla no llegó a ese turno."""
    if not curva or curva[-1][0] < turno:
        return None
    ant = (0, 0, 0)
    for p in curva:
        if p[0] >= turno:
            if p[0] == ant[0]:
                return p[2]
            return ant[2] + (p[2] - ant[2]) * (turno - ant[0]) / float(p[0] - ant[0])
        ant = p
    return None


def ritmo(previas, filas, record):
    """Ritmo de referencia por turno (el contador de turnos del juego) y el del último intento, para decidir en la
    batalla si sigues o abandonas. La referencia es tu mejor batalla GRABADA con curva (RSL Helper): un récord
    anotado a mano no tiene curva y no se inventa (escalarlo daría cifras falsas). Cuando grabes una batalla mejor,
    pasa a ser la referencia."""
    cands = [(b.get("TotalDamage") or 0, b.get("curva"), str(b.get("StartedAt") or "")[:10]) for b in previas
             if b.get("curva")]
    cands += [(f.get("total_real") or f["danio"], f.get("curva"), f["fecha"][:10]) for f in filas if f.get("curva")]
    cands = [c for c in cands if c[1] and c[1][-1][2] > 0]
    if not cands:
        return None
    tot, curva, fecha = max(cands, key=lambda c: c[0])
    fin = curva[-1][2]
    esc = tot / float(fin) if fin else 1.0  # RSL Helper deja de seguir cabezas nuevas: se lleva al total real
    ult = filas[-1]["curva"] if filas and filas[-1].get("curva") else None
    ult_tot = filas[-1].get("total_real") if filas else None
    esc_ult = (ult_tot / float(ult[-1][2])) if ult and ult[-1][2] and ult_tot else 1.0
    puntos = []
    for t in PUNTOS:
        r = _en_turno(curva, t)
        if r is None:
            continue
        u = _en_turno(ult, t) if ult else None
        puntos.append({"turno": t, "record": r * esc, "ultimo": u * esc_ult if u is not None else None})
    return {"puntos": puntos, "referencia": "tu mejor batalla grabada (%s, %s)" % (fecha, _m(tot)),
            "record_sin_curva": bool(record and record > tot)}


def _m(x):
    x = float(x or 0)
    if x >= 1e9:
        return "%.2f B" % (x / 1e9)
    if x >= 1e6:
        return "%.1f M" % (x / 1e6)
    return "{:,.0f}".format(x).replace(",", ".")

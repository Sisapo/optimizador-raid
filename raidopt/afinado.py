"""Afinado de velocidad y protección frente al jefe, a partir de las batallas que graba RSL Helper.

Lo que se mide es lo que pasó de verdad en tu batalla (registro battleLiveState de RSL Helper), no una simulación:
  - cuántos turnos tiene cada campeón por cada turno del jefe (el «ritmo» del afinado: 1:1, 2:1…);
  - en cada ataque del jefe, quién tenía Inmortal, Bloquear daño o escudo, y quién recibió daño sin protección;
  - a quién aturdió el jefe y cuándo murió cada uno.
Así se ve si un equipo «inmortal» (unkillable) está bien afinado y en qué turno del jefe se rompe.
Sirve para Clan Boss (sobre todo), Hydra y Quimera. Las Batallas rápidas (Quick Battle) no se graban: juega con
«Start» para que RSL Helper registre el combate.
"""
import json
import os
import zlib

INMORTAL, BLOQ_DANIO = 320, 60
ESCUDOS = {280, 370}          # Shield, ArtifactSet_Shield
CONTROL = {10, 20, 30, 40, 50, 80} | {11, 12}  # se completa con los nombres de enums abajo


def _tipos_estado():
    from .enums import STATUSEFFECTTYPEID as S
    control = {k for k, v in S.items() if v in ("Stun", "Freeze", "Sleep", "Fear1", "Fear2", "Petrification")}
    return S, control


def _leer(ruta):
    datos = open(ruta, "rb").read()
    for _ in range(12):
        try:
            datos = zlib.decompress(datos)
        except zlib.error:
            break
    out = []
    for ln in datos.decode("utf-8", "replace").splitlines():
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("type") == "battleLiveState":
            out.append(d)
    return out


def analizar(ruta, nombre_de=None, nombre_hab=None):
    """Resumen de afinado de una batalla. nombre_de: {id de campeón: nombre}; nombre_hab: {id de habilidad: nombre}."""
    S, control = _tipos_estado()
    estados = _leer(ruta)
    if not estados:
        return {"error": "registro vacío o ilegible"}
    nombre_de, nombre_hab = nombre_de or {}, nombre_hab or {}
    propios, enemigos, info = set(), set(), {}
    for d in estados:
        for t in d.get("teams") or []:
            for h in t.get("heroes") or []:
                (propios if t.get("isPlayer") else enemigos).add(h["id"])
                if t.get("isPlayer") and h["id"] not in info:
                    info[h["id"]] = {"inv": h.get("inv"), "tipo": h.get("typeId")}
    nom = {i: nombre_de.get(v["inv"], "#%s" % v["inv"]) for i, v in info.items()}
    turnos_desde_jefe = {i: 0 for i in propios}
    ritmo = {i: [] for i in propios}
    ataques, muertes, aturdidos = [], [], []
    vivos_antes = {}
    previo = None
    for d in estados:
        cast = d.get("cast") or {}
        prod = cast.get("producer")
        if prod is None:
            prod = next((e.get("producer") for e in d.get("events") or [] if e.get("k") == "skill"), None)
        jefe_turno = d.get("bossTurns") or 0
        heroes = {h["id"]: h for t in d.get("teams") or [] if t.get("isPlayer") for h in t.get("heroes") or []}
        if prod in propios:
            turnos_desde_jefe[prod] = turnos_desde_jefe.get(prod, 0) + 1
        elif prod in enemigos:
            for i in propios:
                ritmo[i].append(turnos_desde_jefe.get(i, 0))
                turnos_desde_jefe[i] = 0
            antes = {h["id"]: h for t in (previo or {}).get("teams") or [] if t.get("isPlayer")
                     for h in t.get("heroes") or []}
            golpes = {}
            for e in d.get("events") or []:
                if e.get("k") == "dmg" and e.get("t") in propios:
                    golpes[e["t"]] = golpes.get(e["t"], 0) + (e.get("v") or 0)
            fila = {"turno_jefe": jefe_turno, "habilidad": nombre_hab.get(cast.get("skillId"), cast.get("skillId")),
                    "sin_proteccion": [], "protegidos": []}
            for i in propios:
                a = antes.get(i) or heroes.get(i)
                if not a or a.get("dead"):
                    continue
                bufos = {b.get("t") for b in a.get("buffs") or []}
                prot = ("Inmortal" if INMORTAL in bufos else "Bloquear daño" if BLOQ_DANIO in bufos
                        else "Escudo" if bufos & ESCUDOS else None)
                if prot:
                    fila["protegidos"].append((nom[i], prot))
                elif golpes.get(i):
                    fila["sin_proteccion"].append((nom[i], golpes[i]))
            for i, h in heroes.items():
                if any(x.get("t") in control for x in h.get("debuffs") or []) and not any(
                        x.get("t") in control for x in (antes.get(i) or {}).get("debuffs") or []):
                    aturdidos.append({"turno_jefe": jefe_turno, "campeon": nom.get(i)})
            ataques.append(fila)
        for i, h in heroes.items():
            if h.get("dead") and vivos_antes.get(i, True):
                muertes.append({"turno_jefe": jefe_turno, "campeon": nom.get(i)})
            vivos_antes[i] = not h.get("dead")
        previo = d
    ultimo = estados[-1]
    res = {"turnos_jefe": ultimo.get("bossTurns"), "turnos_equipo": ultimo.get("turn"), "terminada": bool(ultimo.get("finished")),
           "fase": ultimo.get("stageId"), "ataques_jefe": len(ataques), "muertes": muertes, "aturdidos": aturdidos[:20],
           "campeones": []}
    for i in sorted(propios):
        r = [x for x in ritmo[i][1:]] or ritmo[i]   # el primer tramo depende de la barra de turno inicial
        prot = sum(1 for a in ataques if any(n == nom[i] for n, _ in a["protegidos"]))
        golpeado = sum(1 for a in ataques if any(n == nom[i] for n, _ in a["sin_proteccion"]))
        res["campeones"].append({
            "campeon": nom[i], "turnos_por_turno_jefe": round(sum(r) / len(r), 2) if r else None,
            "min": min(r) if r else None, "max": max(r) if r else None,
            "ataques_protegido": prot, "ataques_sin_proteccion": golpeado})
    rotura = next((a for a in ataques if a["sin_proteccion"]), None)
    res["primera_rotura"] = rotura
    res["ataques"] = ataques[:60]
    return res


def texto(res):
    """Resumen legible para el informe y la ventana."""
    if res.get("error"):
        return [res["error"]]
    out = ["%d turnos del jefe, %d del equipo%s" % (res["turnos_jefe"] or 0, res["turnos_equipo"] or 0,
                                                     "" if res["terminada"] else " (sin terminar)")]
    for c in res["campeones"]:
        out.append("%s: %s turnos por turno del jefe (entre %s y %s) · protegido en %d ataques, golpeado sin "
                   "protección en %d" % (c["campeon"], c["turnos_por_turno_jefe"], c["min"], c["max"],
                                         c["ataques_protegido"], c["ataques_sin_proteccion"]))
    r = res.get("primera_rotura")
    if r:
        out.append("Primer ataque del jefe con daño sin protección: turno %s del jefe (%s) → %s" % (
            r["turno_jefe"], r["habilidad"], ", ".join("%s %s" % (n, "{:,}".format(int(v)).replace(",", "."))
                                                       for n, v in r["sin_proteccion"])))
    else:
        out.append("Ningún campeón recibió daño del jefe sin Inmortal, Bloquear daño o escudo")
    for m in res["muertes"]:
        out.append("Murió %s en el turno %s del jefe" % (m["campeon"], m["turno_jefe"]))
    return out

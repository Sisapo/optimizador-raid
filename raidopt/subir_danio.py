"""Subir el daño de tus equipos: piezas para los que hacen el daño en cada modo.

Para cada modo (tu equipo fijo o, si no hay, el que propone la app) toma a los que hacen el daño (por el reparto
real de tus partidas si lo hay; si no, por la app) y busca con construir.py las piezas que más suben su daño:
maximiza su daño esperado por golpe: stat con la que escalan (ATQ, DEF o VIDA) × (1 + crítico (hasta 100 %) ×
daño crítico) si sus golpes críticos cuentan. Nunca le baja la VEL que tiene en ese modo (el equipo puede estar afinado), respeta la
PREC mínima del modo (o la que tenga, si ahora no llega) y no toca las piezas de sus compañeros. Las de tus equipos
de otros modos sí (se comparten con los sets predefinidos del juego); con Ajustes → compartir_piezas_presets = NO
tampoco las toca. En Hydra no deja el DAÑO CRIT del que pega
por encima del señuelo (las cabezas se tragan al de más DAÑO CRIT de los del equipo).
Si ya lleva 4 o más piezas de un set (p. ej. 6 de Merciless), el plan lo conserva: en esas ranuras solo entran
piezas del mismo set, porque los efectos de los sets (ignorar DEF, turno extra…) no entran en la estimación.
La ganancia es una estimación por stats (stat de escala x multiplicador de crítico); no incluye sets de efecto,
mejoras ni perjuicios. La app no equipa nada: el plan es pieza a pieza y lo cambias tú.
"""
import re

from . import objetivos as O

VARS_FORMULA = {"ATK", "DEF", "HP", "SPD", "ACC", "RES", "SHIELDS_SUM_VALUE"}


def escudos_equipo(conf, eq, c, codigo):
    """Suma de escudos que sus compañeros ponen a todo el equipo (de cada tipo vale el mayor; tipos distintos se
    suman), como en equipos.py."""
    from .modelo import evaluar_multiplicador
    por_tipo = {}
    for x in eq:
        if x.id == c.id:
            continue
        st = None
        for tipo, mult, _cd in getattr(x, "escudos_aliados", []):
            st = st or conf.stats_en_zona(x, codigo)
            v = evaluar_multiplicador(mult, {"ATK": st["ATQ"], "DEF": st["DEF"], "HP": st["HP"], "SPD": st["VEL"]})
            por_tipo[tipo] = max(por_tipo.get(tipo, 0.0), v)
    return sum(por_tipo.values())


def formula(c, hay_escudo):
    """Fórmulas de daño de sus habilidades: [(usos por turno, expresión, golpes × bono de libros, siempre crítico)].
    Las que tienen enfriamiento se usan 1 de cada «enfriamiento» turnos (con los libros); la A1 el resto. Devuelve
    None si alguna fórmula usa algo que no son sus stats o los escudos (vida del enemigo, perjuicios…)."""
    from .modelo import nombre_enum, pct
    from .enums import EFFECTKINDID
    habs = []
    for idx, st, nivel in c._habilidades():
        if int(st.get("group") or 0) == 1:   # pasivas
            continue
        cd = int(st.get("cooldown") or 0)
        bono = 0.0
        for i, up in enumerate(st.get("upgrades") or []):
            if i < nivel - 1 and str(up.get("type")) in ("Attack", "0"):
                bono += pct(up.get("value", 0)) / 100.0
            elif i < nivel - 1 and str(up.get("type")) in ("CooldownReduction", "3"):
                cd = max(0, cd - int(round(up.get("value", 1) or 1)))
        golpes = []
        for ef in st.get("effects") or []:
            if nombre_enum(ef.get("kindId"), EFFECTKINDID) != "Damage" or not ef.get("multiplier"):
                continue
            cond = str(ef.get("condition") or "")
            if "!OwnerHasEffectOfKind(Shield_KindId)" in cond:
                if hay_escudo:
                    continue
            elif "OwnerHasEffectOfKind(Shield_KindId)" in cond and not hay_escudo:
                continue
            expr = ef["multiplier"]
            if set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", expr)) - VARS_FORMULA:
                return None
            siempre = str((ef.get("damageParams") or {}).get("hitType")) == "2"
            golpes.append((expr, max(1, int(ef.get("count") or 1)) * (1 + bono), siempre))
        if golpes:
            habs.append((cd, golpes))
    if not habs:
        return None
    usos_cd = sum(1.0 / cd for cd, _g in habs if cd > 0)
    out = []
    for cd, golpes in habs:
        peso = (1.0 / cd) if cd > 0 else max(0.0, 1.0 - usos_cd)
        out += [(peso, e, n, sv) for e, n, sv in golpes]
    return out

MARGEN_RES = 50   # RES por encima de la PREC del jefe para empezar a resistir sus perjuicios
SIN_DANIO = ("GRANJA_", "GRIM_FOREST", "FW_NORMAL")   # granjas, mazo de cartas y FW normal: no es daño que subir


def multiplicador(st, escala, crit):
    """Daño esperado por golpe en unidades de la stat de escala."""
    m = float(st.get(escala) or 0)
    if crit:
        p = min(100.0, float(st.get("PCRIT") or 0)) / 100.0
        m *= 1 + p * (float(st.get("DCRIT") or 0) / 100.0)
    return m


def filas(cuenta, conf, grupos, fijos, compartir=False):
    """grupos: [(formación, jefe, reparto_real)] en orden de prioridad. Una fila por campeón (el primer modo en el
    que hace el daño); devuelve (filas, info por campeón).
    compartir=True (Ajustes → compartir_piezas_presets): las piezas de los equipos de OTROS modos se pueden usar,
    porque con los sets predefinidos del juego una pieza va con uno en CB y con otro en Hydra. Nunca se toman las de
    sus compañeros en los modos en que juega (eso sí lo rompería)."""
    vistos, out, info, primera = set(), [], {}, {}
    modos_de = {}   # campeón -> modos (de estos equipos) en los que juega
    for f, _j, _r in grupos:
        for x in f.get("equipo") or []:
            modos_de.setdefault(x.id, [])
            if f["modo"]["codigo"] not in modos_de[x.id]:
                modos_de[x.id].append(f["modo"]["codigo"])
    for f, jefe, real in grupos:
        modo = f["modo"]
        cod = modo["codigo"].upper()
        if cod.startswith(SIN_DANIO) or not f.get("equipo"):
            continue
        eq = f["equipo"]
        for c in O._atacantes(eq, conf, modo["codigo"], real):
            # con sets predefinidos, cada equipo fijo tiene su propio plan (Titus en CB y Titus en Hydra); si no,
            # un plan por campeón (el del primer modo) que vale para los demás
            por_modo = compartir and f.get("fijo")
            clave = (c.id, cod) if por_modo else c.id
            if clave in vistos or (not por_modo and c.id in primera):
                info[clave if clave in info else primera[c.id]]["otros_modos"].append(modo["codigo"])
                continue
            obj = O.objetivos(c, eq, modo, conf, jefe, real)
            escala = next((o["stat"] for o in obj if o["stat"] in ("ATQ", "DEF", "HP") and o["objetivo"] == "máx."), None)
            if not escala:
                continue
            crit = any(o["stat"] == "PCRIT" for o in obj)
            senuelo = any(o["stat"] == "DCRIT" and "señuelo" in str(o["objetivo"]) for o in obj)
            st = conf.stats_en_zona(c, modo["codigo"])
            minimos = {"VEL": int(st["VEL"])}
            # el crítico no es un mínimo: el objetivo ya es el daño esperado (crítico hasta 100 % × daño crítico)
            # PREC del modo; si ahora no llega, no puede bajar de la que tiene (el plan es para el daño: lo que le
            # falte de PREC o VEL lo dice la hoja Objetivos_Equipo). La VEL nunca baja de la que tiene.
            for o in obj:
                if o["stat"] == "PREC" and isinstance(o.get("valor"), (int, float)):
                    minimos["PREC"] = max(minimos.get("PREC", 0), int(min(o["valor"], st["PREC"])))
                # RES: la PREC del jefe (Hydra: la cabeza de más PREC) + 50 para resistir sus perjuicios; si ahora no
                # llega, no puede bajar de la que tiene
                if o["stat"] == "RES" and isinstance(o.get("valor"), (int, float)):
                    minimos["RES"] = max(minimos.get("RES", 0), int(min(o["valor"] + MARGEN_RES, st["RES"])))
            tope = ""
            if senuelo:   # Hydra: su DAÑO CRIT, por debajo del de más DAÑO CRIT de sus compañeros (el señuelo)
                otros = [conf.stats_en_zona(x, modo["codigo"])["DCRIT"] for x in eq if x.id != c.id]
                if otros:
                    tope = ";DCRIT<%d" % int(max(otros))
            objetivo = [escala] + (["PCRIT", "DCRIT"] if crit else [])
            # si se puede, el daño sale de las fórmulas de sus habilidades (Titus: 3,5×DEF en la A1 y
            # 5,5×DEF×(1 + escudos/VIDA) en la A2, siempre crítica con escudo: menos VIDA y más DEF pegan más)
            escudos = escudos_equipo(conf, eq, c, modo["codigo"])
            form = formula(c, escudos > 0)
            danio = {"escala": escala, "crit": crit}
            pesos = None
            if form:
                danio.update(formula=form, escudos=escudos)
                if any("SHIELDS_SUM_VALUE" in e for _p, e, _n, _s in form):
                    pesos = {escala: 1.0, "PCRIT": 0.5, "DCRIT": 0.5, "HP": -0.4}
            vistos.add(clave)
            primera.setdefault(c.id, clave)
            parte = (real or {}).get("reparto", {}).get(c.id)
            info[clave] = {"formula": form, "escudos": escudos, "modo": modo["codigo"], "nombre_modo": modo["nombre"], "formacion": f.get("nombre", ""),
                          "escala": escala, "crit": crit, "senuelo": senuelo, "parte_real": parte,
                          "otros_modos": [], "antes_zona": dict(st)}
            out.append({"campeon": c.nombre, "objetivo": objetivo,
                        "minimos": ";".join("%s>=%d" % kv for kv in minimos.items()) + tope,
                        "no_tocar": [modo["codigo"]] if por_modo else
                        ([modo["codigo"]] + [m for m in modos_de.get(c.id, []) if m != modo["codigo"]])
                        if compartir else [modo["codigo"]] + [x for x in fijos if x.upper() != cod],
                        "_clave": clave,
                        "nota": "Subir daño (%s)" % modo["nombre"], "set": "",
                        "grupo": ("SUBIR_DANIO_" + cod) if compartir else "SUBIR_DANIO",
                        "danio": danio, "pesos": pesos, "conservar_set": True})
    # no se quitan piezas entre los que pegan (cada uno conserva lo suyo y solo puede mejorar)
    if not compartir:
        atacantes = [f["campeon"] for f in out]
        for f in out:
            f["no_tocar"] = f["no_tocar"] + [n for n in atacantes if n != f["campeon"]]
    return out, info


def planificar(cuenta, conf, forms, grupos, rapido=True):
    """Planes de piezas para subir el daño; cada uno con la ganancia estimada. Las piezas no se repiten entre
    campeones (el de más prioridad, el primero)."""
    from . import construir as K
    # equipos fijos: los de la hoja Equipos_Fijos y los que la app toma de tus batallas grabadas (p. ej. tu equipo de CB)
    fijos = sorted({f["modo"]["codigo"] for f in forms if f.get("fijo")} | set(conf.fijos))
    compartir = str(conf.ajustes.get("compartir_piezas_presets", "SI")).upper() == "SI"
    filas_, info = filas(cuenta, conf, grupos, fijos, compartir)
    en_equipo = {}   # portador -> modos de tus equipos fijos donde juega (pieza compartida por preset)
    for f in forms:
        if f.get("fijo"):
            for x in f["equipo"]:
                en_equipo.setdefault(x.id, [])
                if f["modo"]["codigo"] not in en_equipo[x.id]:
                    en_equipo[x.id].append(f["modo"]["codigo"])
    if not filas_:
        return []
    guardadas, conf.construir = conf.construir, filas_
    try:
        kw = dict(ancho=240, por_ranura=14, precios=(0, 2, 6, 15)) if rapido else {}
        planes = K.construir(cuenta, conf, forms, **kw)
    finally:
        conf.construir = guardadas
    out = []
    for p in planes:
        if p.get("error"):
            continue
        c = p["campeon"]
        i = info[p["fila"]["_clave"]]
        zona = p.get("zona") or {}
        antes = {k: v + zona.get(k, 0) for k, v in p["antes"].items()}
        despues = {k: v + zona.get(k, 0) for k, v in p["stats"].items()}
        if i.get("formula"):
            from .construir import danio_formula
            dd = {"formula": i["formula"], "escudos": i["escudos"]}
            m0, m1 = danio_formula(dd, antes), danio_formula(dd, despues)
        else:
            m0, m1 = multiplicador(antes, i["escala"], i["crit"]), multiplicador(despues, i["escala"], i["crit"])
        ganancia = (m1 / m0 - 1) if m0 else 0.0
        cambia = any(p["actuales"].get(a["kind"], {}).get("id") != a.get("id") for a in p["piezas"])
        # si con tus piezas no llega a algún mínimo, al menos no puede quedar más lejos de lo que está ahora
        peor = [s for s, m in p["minimos"].items() if despues.get(s, 0) < min(m, antes.get(s, 0)) - 0.5]
        peor += [s for s, m in (p.get("maximos") or {}).items() if despues.get(s, 0) > max(m, antes.get(s, 0)) + 0.5]
        if compartir:   # de quién sale: si juega en otro de tus equipos, se comparte con un set predefinido
            for a in p["piezas"]:
                modos = en_equipo.get(a.get("_portador")) or []
                if modos and p["actuales"].get(a["kind"], {}).get("id") != a.get("id"):
                    a["_compartir"] = modos
        out.append(dict(i, campeon=c, plan=p, ganancia=ganancia, cumple=bool(p["cumple"]), peor=peor,
                        util=not peor and cambia and ganancia >= 0.03))
    return out


def _orden(plan):
    from .modelo import RANURAS
    por = {a["kind"]: a for a in plan.get("piezas") or []}
    return [por[r] for r in RANURAS if r in por]


def a_json(res, cuenta):
    from .movil import _plan_json
    out = []
    for r in res:
        j = _plan_json(r["plan"], cuenta)
        nombre_de = {x.id: x.nombre for x in cuenta.campeones}
        for pz, a in zip(j.get("piezas") or [], _orden(r["plan"])):
            if a.get("_compartir"):
                pz["origen"] = "compartir con %s (%s): set predefinido" % (
                    nombre_de.get(a.get("_portador"), "otro"), ", ".join(a["_compartir"]))
        sc = r["plan"].get("set_conservado")
        if sc:
            from .modelo import texto
            j["set_conservado"] = "%s (%d piezas)" % (texto((cuenta.info_set(sc[0]) or {}).get("name")) or sc[0], sc[1])
        j.update({k: r[k] for k in ("modo", "nombre_modo", "escala", "crit", "senuelo", "parte_real", "otros_modos",
                                     "ganancia", "cumple", "util", "peor")} | {"por_habilidades": bool(r.get("formula")), "escudos": round(r.get("escudos") or 0)})
        out.append(j)
    return out

"""Qué estadísticas necesita cada campeón de un equipo para cumplir su papel en ese modo.

Para cada miembro de cada formación (tu equipo fijo o el que propone la app) da, en orden de prioridad:
  · PREC: si pone perjuicios que se pueden resistir → la RES del jefe (datos del juego) o la PREC mínima del modo.
    En la Quimera, por forma (Carnero, León y Víbora tienen RES distinta).
  · VEL: la mínima del modo si la hay. Quien da mejoras al equipo o pone los perjuicios clave (Bajar DEF, Debilitar…)
    debe moverse antes que los que hacen el daño: VEL > la del atacante más rápido del equipo.
  · PCRIT 100 % (el tope del juego) y DCRIT lo más alto posible para quien hace el daño con golpes que pueden ser
    críticos. No para el daño según la VIDA del jefe (en jefes tiene tope por golpe) ni para quien no ataca.
  · Su estadística de daño (ATQ, DEF o VIDA, la que usan sus habilidades) al máximo si hace daño; si no, VIDA y DEF.
  · RES: la PREC del jefe, para resistir sus perjuicios (y en Quimera, el logro de resistir perjuicios en Víbora).
Las cifras se miden como en el juego en esa zona (bonos del Gran Salón, reliquia del modo…): conf.stats_en_zona.
"""

FIJO_PCRIT = 100


def reparto_real(cuenta, eq, codigo):
    """Mejor partida grabada de ese modo con exactamente estos campeones: daño total y reparto por campeón."""
    ids = {c.id for c in eq}
    mejor = None
    for b in cuenta.raw.get("_batallas_rsl") or []:
        if str(b.get("codigo") or "").upper() != codigo.upper() or not b.get("equipo"):
            continue
        if {h.get("id") for h in b["equipo"]} != ids or not any(h.get("danio") for h in b["equipo"]):
            continue
        if mejor is None or (b.get("TotalDamage") or 0) > (mejor.get("TotalDamage") or 0):
            mejor = b
    if not mejor:
        return None
    total = max(1, sum(h.get("danio") or 0 for h in mejor["equipo"]) + (mejor.get("danio_otros") or 0))
    return {"fecha": str(mejor.get("StartedAt") or "")[:10], "total": mejor.get("TotalDamage") or 0,
            "turnos_jefe": mejor.get("BossTurns"), "otros": (mejor.get("danio_otros") or 0) / total,
            "reparto": {h["id"]: (h.get("danio") or 0) / total for h in mejor["equipo"]}}


def _atacantes(equipo, conf, codigo, real=None):
    """Los que hacen el daño del equipo: por el reparto real de tus partidas si lo hay; si no, por la app."""
    if real and real.get("reparto"):
        orden = sorted(equipo, key=lambda c: -real["reparto"].get(c.id, 0))
        return [c for c in orden if real["reparto"].get(c.id, 0) >= 0.15][:3] or orden[:1]
    # sin partidas: los de más daño según la app, dejando fuera a quien protege o resucita al equipo
    cand = [c for c in equipo if not ({"PROTEGER_ALIADO", "REVIVIR"} & set(c.etiquetas))] or list(equipo)
    orden = sorted(cand, key=lambda c: -getattr(c, "indice_danio", 0))
    tope = getattr(orden[0], "indice_danio", 0) if orden else 0
    return [c for c in orden[:2] if getattr(c, "indice_danio", 0) >= 0.5 * tope]   # el 2.º solo si pega de verdad


def _apoyo(c, atacantes):
    """Mejoras/perjuicios de c que suben el daño de cada atacante: {atacante: [efectos]}. Subir ATQ solo cuenta para
    quien escala con ATQ y Subir DEF para quien escala con DEF; crítico, VEL, Bajar DEF y Debilitar, para todos."""
    e = c.etiquetas
    nombres = {"SUBE_ATQ": "Subir ATQ", "SUBE_CRIT": "Subir crítico", "SUBE_VEL": "Subir VEL", "BAJA_DEF": "Bajar DEF",
               "DEBILITAR": "Debilitar", "SUBE_DEF": "Subir DEF"}
    out = {}
    for a in atacantes:
        if a is c:
            continue
        esc = getattr(a, "escala_principal", "ATK")
        claves = ["SUBE_CRIT", "SUBE_VEL", "BAJA_DEF", "DEBILITAR"] + (["SUBE_ATQ"] if esc == "ATK" else []) + \
            (["SUBE_DEF"] if esc == "DEF" else [])
        ef = [nombres[k] for k in claves if k in e]
        if ef:
            out[a] = ef
    return out


def _danio_critico(c):
    """¿Hace daño con golpes que pueden ser críticos? (no si su daño es fijo)."""
    return bool(getattr(c, "danio_habs", [])) and "DANIO_FIJO" not in c.etiquetas


def objetivos(c, equipo, modo, conf, jefe=None, real=None):
    """Lista de dicts: stat, objetivo (texto), valor (número o None), actual, cumple (True/False/None), motivo."""
    codigo = modo["codigo"]
    st = conf.stats_en_zona(c, codigo)
    out = []
    atac = _atacantes(equipo, conf, codigo, real)
    es_atac = c in atac
    apoyos = _apoyo(c, atac)

    def fila(stat, valor, motivo, texto=None, minimo=True):
        act = st.get(stat)
        cumple = None if valor is None or act is None else (act >= valor if minimo else act <= valor)
        out.append({"stat": stat, "objetivo": texto or (">= %d" % valor if valor is not None else "máx."),
                    "valor": valor, "actual": act, "cumple": cumple, "motivo": motivo})

    # PREC
    if c.necesita_prec and not getattr(c, "prec_solo_sin_escudo", False):
        if jefe and jefe.get("RES_formas"):
            rf = jefe["RES_formas"]
            fila("PREC", jefe["PREC_pedida"], "Pone perjuicios que se resisten. RES de la Quimera: %s (+%d de margen). "
                 "El Carnero devuelve los perjuicios que se le pueden quitar" % (
                     ", ".join("%s %d" % kv for kv in rf.items()), jefe["margen"]))
        elif jefe and jefe.get("RES_jefes"):
            fila("PREC", max(jefe["PREC_pedida"], int(modo.get("prec") or 0)),
                 "Pone perjuicios que se resisten. RES real de los jefes en tu batalla del %s: %s (+%d de margen)%s" % (
                     jefe.get("fecha"), ", ".join("%s %d" % kv for kv in jefe["RES_jefes"].items()), jefe["margen"],
                     " · mínimo del modo %s" % modo["prec"] if modo.get("prec") else ""))
        elif modo.get("prec"):
            fila("PREC", int(modo["prec"]), "Pone perjuicios que se resisten (PREC mínima del modo, hoja Modos)")
    elif getattr(c, "prec_solo_sin_escudo", False):
        out.append({"stat": "PREC", "objetivo": "solo si va sin escudo", "valor": None, "actual": st.get("PREC"),
                    "cumple": None, "motivo": "Con Escudo sus perjuicios no se resisten (necesita un compañero que "
                                              "le dé escudo)"})
    # VEL
    if modo.get("vel"):
        fila("VEL", int(modo["vel"]), "VEL mínima del modo (hoja Modos)")
    if apoyos and not es_atac:
        ref = max(apoyos, key=lambda x: conf.stats_en_zona(x, codigo)["VEL"])
        v = int(conf.stats_en_zona(ref, codigo)["VEL"]) + 1
        act = st.get("VEL")
        out.append({"stat": "VEL", "objetivo": "> %d (VEL de %s), orientativo" % (v - 1, ref.nombre), "valor": v,
                    "actual": act, "cumple": None,
                    "motivo": "Orientativo: da %s a %s, que hace el daño; si actúa antes, ya los tiene puestos. "
                              "%s. Si tu equipo está afinado por velocidad, manda tu afinado" % (
                                  ", ".join(apoyos[ref]), ref.nombre,
                                  "Ya es más rápido" if act is not None and act >= v else "Ahora es más lento")})
    # Crítico y estadística de daño
    hydra = codigo.upper().startswith("HYDRA")
    principal = atac[0] if atac else None
    if es_atac and _danio_critico(c):
        fila("PCRIT", FIJO_PCRIT, "Hace el daño del equipo: el crítico pasa de 100 % no sirve", "100 %")
        if hydra and c is principal:
            out.append({"stat": "DCRIT", "objetivo": "alto, pero por debajo del señuelo", "valor": None,
                        "actual": st.get("DCRIT"), "cumple": None,
                        "motivo": "En Hydra las cabezas se tragan al de más DAÑO CRIT (regla comprobada en tu cuenta y "
                                  "comentario en HellHades): otro del equipo debe tener más que él"})
        else:
            out.append({"stat": "DCRIT", "objetivo": "máx. (tras PCRIT 100 %)", "valor": None, "actual": st.get("DCRIT"),
                        "cumple": None, "motivo": "Multiplica el daño de los críticos"})
    if hydra and principal is not None and c is not principal:
        dc = {x.id: conf.stats_en_zona(x, codigo)["DCRIT"] for x in equipo}
        senuelo = max((x for x in equipo if x is not principal), key=lambda x: dc[x.id])
        if c is senuelo:
            v = int(dc[principal.id]) + 1
            fila("DCRIT", v, "Señuelo: es el de más DAÑO CRIT tras %s; debe superarle para que las cabezas se lo traguen "
                 "a él y no a %s" % (principal.nombre, principal.nombre), "> %d (DCRIT de %s)" % (v - 1, principal.nombre))
    if es_atac:
        esc = {"ATK": "ATQ", "DEF": "DEF", "HP": "HP"}.get(getattr(c, "escala_principal", "ATK"), "ATQ")
        out.append({"stat": esc, "objetivo": "máx.", "valor": None, "actual": st.get(esc), "cumple": None,
                    "motivo": "Sus habilidades de daño escalan con %s" % ("VIDA" if esc == "HP" else esc)})
    else:
        out.append({"stat": "HP", "objetivo": "alta (y DEF)", "valor": None, "actual": st.get("HP"), "cumple": None,
                    "motivo": "No hace el daño: su trabajo es aguantar para poner sus mejoras/perjuicios"})
    # RES
    if jefe and jefe.get("PREC"):
        v = int(jefe.get("PREC_res") or jefe["PREC"])
        fila("RES", v, "Orientativo. PREC del jefe (%s): con la RES por debajo, sus perjuicios entran siempre que "
             "salgan; por encima empiezas a resistirlos. No se busca a costa de VEL o PREC" % (jefe.get("PREC_txt") or "?"),
             ">= %d (orientativo)" % v)
    elif modo.get("res"):
        fila("RES", int(modo["res"]), "RES mínima del modo (hoja Modos)")
    return out


def jefe_real(cuenta, codigo):
    """RES y PREC REALES de los jefes en tu última batalla grabada de ese modo (RSL Helper guarda sus stats con los
    modificadores de la semana; los datos del juego de rslSim.dat pueden ir retrasados). None si no hay batalla."""
    from .datosjuego import MARGEN_PREC
    bats = [b for b in cuenta.raw.get("_batallas_rsl") or []
            if str(b.get("codigo") or "").upper() == codigo.upper() and b.get("enemigos_stats")]
    if not bats:
        return None
    b = max(bats, key=lambda x: str(x.get("StartedAt") or ""))
    jefes = [e for e in b["enemigos_stats"] if e.get("jefe")] or b["enemigos_stats"]
    res = {(e.get("nombre") or "#%s" % e.get("tipo")): e["RES"] for e in jefes if e.get("RES")}
    prec = {(e.get("nombre") or "#%s" % e.get("tipo")): e["PREC"] for e in jefes if e.get("PREC")}
    if not res:
        return None
    return {"RES_jefes": res, "margen": MARGEN_PREC, "PREC_pedida": max(res.values()) + MARGEN_PREC,
            "PREC": max(prec.values()) if prec else None, "PREC_res": max(prec.values()) if prec else None,
            "PREC_txt": ", ".join("%s %d" % kv for kv in prec.items()),
            "fecha": str(b.get("StartedAt") or "")[:10]}


def jefe_quimera(ctx):
    """RES y PREC de las formas de la Quimera para objetivos(). La PREC que se pide es la RES de León y Víbora + el
    margen de la app (25); el Carnero devuelve los perjuicios que se le ponen, así que su RES se informa aparte."""
    from .datosjuego import MARGEN_PREC
    f = ctx.get("formas") or {}
    rf = {k: v["RES"] for k, v in f.items() if v.get("RES")}
    pf = {k: v["PREC"] for k, v in f.items() if v.get("PREC")}
    if not rf:
        return None
    return {"RES_formas": rf, "margen": MARGEN_PREC,
            "PREC_pedida": max(rf.get("León", 0), rf.get("Víbora", 0)) + MARGEN_PREC,
            "PREC": max(pf.values()) if pf else None,
            # RES de referencia: la PREC de la Víbora (logro «resistir perjuicios» y sus Miedos/Congelar…)
            "PREC_res": pf.get("Víbora") or (max(pf.values()) if pf else None),
            "PREC_txt": ", ".join("%s %d" % kv for kv in pf.items())}


def filas_construir(eq, modo, conf, cuenta, jefe=None, real=None, fijos=(), de_todos=False):
    """Filas para la búsqueda de piezas (construir.py) de los miembros que no llegan a sus mínimos o van sin equipar."""
    principales = ("Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots")
    filas = []
    for c in eq:
        obj = objetivos(c, eq, modo, conf, jefe, real)
        minimos = {}
        for o in obj:   # la RES del jefe es orientativa: no se persigue a costa de VEL o PREC
            if o["valor"] is not None and o["cumple"] is False and o["stat"] in ("PREC", "VEL", "PCRIT"):
                minimos[o["stat"]] = max(minimos.get(o["stat"], 0), int(o["valor"]))
        piezas = sum(1 for i in c.ids_artefactos if cuenta.artefactos.get(i, {}).get("kind") in principales)
        if not minimos and piezas >= 6:
            continue
        if piezas >= 6:   # ya equipado: el plan nunca le baja la VEL que tiene (el equipo está afinado con ella)
            v_act = int(conf.stats_en_zona(c, modo["codigo"])["VEL"])
            minimos["VEL"] = max(minimos.get("VEL", 0), v_act)
        atac = any(o["stat"] == "PCRIT" for o in obj)
        esc = next((o["stat"] for o in obj if o["stat"] in ("ATQ", "DEF") and o["objetivo"] == "máx."), None)
        objetivo = ([esc or "HP", "DCRIT"] if atac else ["HP", "DEF"])
        filas.append({"campeon": c.nombre, "objetivo": objetivo,
                      "minimos": ";".join("%s>=%d" % kv for kv in minimos.items()),
                      # de_todos: puede quitar piezas a cualquiera menos a sus compañeros (tú guardas el equipo
                      # de los demás en el juego y lo cambias antes de jugar)
                      "no_tocar": [modo["codigo"]] + ([] if de_todos else [x for x in fijos if x != modo["codigo"]]),
                      "nota": "Automático (%s): %s" % (modo["nombre"], "sin equipar" if piezas < 6
                                                       else "no llega a sus mínimos"),
                      "set": "", "grupo": modo["codigo"]})
    return filas

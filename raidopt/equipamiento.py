"""Optimizador de artefactos (búsqueda por haz / beam search).

Para cada campeón de las formaciones, en orden de prioridad, busca la
combinación de artefactos que cumple las stats mínimas del modo y maximiza su
objetivo (daño si es atacante, velocidad y aguante si es soporte). Los
artefactos asignados a un campeón dejan de estar disponibles para los demás.
"""
from .modelo import RANURAS, ACCESORIOS, STAT_RAID, RANURA_ES, pct, stats_con_artefactos, STATS


def vector_artefacto(a, base):
    v = dict.fromkeys(STATS, 0.0)
    for b in [a.get("primaryBonus"), a.get("ascendBonus")] + list(a.get("secondaryBonuses") or []):
        if not b:
            continue
        s = STAT_RAID.get(b.get("kind"))
        if not s:
            continue
        val = float(b.get("value") or 0) + float(b.get("enhancement") or 0)
        absoluto = b.get("isAbsolute", True)
        if s in ("HP", "ATQ", "DEF", "VEL"):
            v[s] += val if absoluto else base[s] * pct(val) / 100.0
        elif s in ("PCRIT", "DCRIT"):
            v[s] += pct(val)
        else:
            v[s] += val
    return v


class Objetivo:
    def __init__(self, campeon, modo, atacante, especial=None):
        self.c = campeon
        self.especial = especial or {}
        papel = self.especial.get("papel", "AUTO")
        if papel in ("ATACANTE", "SOPORTE"):
            atacante = papel == "ATACANTE"
        self.atacante = atacante
        self.min = {}
        if modo["prec"] and campeon.necesita_prec:
            self.min["PREC"] = modo["prec"]
        if modo["vel"]:
            self.min["VEL"] = modo["vel"]
        if modo["res"]:
            self.min["RES"] = modo["res"]
        b = campeon.base
        esc = {"ATK": "ATQ", "DEF": "DEF", "HP": "HP"}[campeon.escala_principal]
        self.esc = esc
        # pesos lineales para preseleccionar artefactos
        if atacante:
            self.w = {esc: 1.0 / max(1.0, b[esc]) * 100, "PCRIT": 1.0, "DCRIT": 0.8, "VEL": 1.2,
                      "HP": 0.15 / max(1.0, b["HP"]) * 100, "DEF": 0.15 / max(1.0, b["DEF"]) * 100}
        else:
            self.w = {"VEL": 2.0, "HP": 0.6 / max(1.0, b["HP"]) * 100, "DEF": 0.6 / max(1.0, b["DEF"]) * 100,
                      "RES": 0.3, esc: 0.3 / max(1.0, b[esc]) * 100}
        for s in self.min:
            self.w[s] = self.w.get(s, 0) + 1.0
        self.no_subir = [s for s in self.especial.get("no_subir", []) if s in b]
        # «RES>=505» en Priorizar: mínimo propio de ese campeón (p. ej. RES de Titus contra el robo de buffs)
        import re as _re
        for x in self.especial.get("priorizar", []):
            m = _re.match(r"^\s*([A-Z]+)\s*>=\s*(\d+)\s*$", str(x).upper())
            if m and m.group(1) in b:
                self.min[m.group(1)] = max(self.min.get(m.group(1), 0), int(m.group(2)))
                self.w[m.group(1)] = self.w.get(m.group(1), 0) + 1.0
        if "SIN_PREC" in self.especial.get("priorizar", []):   # su papel no depende de acertar debuffs
            self.min.pop("PREC", None)
        self.priorizar = [s for s in self.especial.get("priorizar", []) if s in b]
        for s in self.no_subir:
            self.w[s] = -abs(self.w.get(s, 0.5)) - 0.5 / max(1.0, b[s]) * 100
        for s in self.priorizar:
            self.w[s] = self.w.get(s, 0) + (1.0 / max(1.0, b[s]) * 100 if s in ("HP", "ATQ", "DEF") else 1.0)

    def puntuar_vector(self, v):
        return sum(self.w.get(s, 0) * v[s] for s in v)

    def valor(self, stats):
        pen = 0.0
        for s, m in self.min.items():
            if stats[s] < m:
                pen += (m - stats[s]) * 3.0
        extra = 0.0
        for s in self.no_subir:   # cuanto menos suba sobre la base, mejor
            extra -= (stats[s] / max(1.0, self.c.base[s]) - 1.0) * 40
        for s in self.priorizar:
            extra += (stats[s] / max(1.0, self.c.base[s]) - 1.0) * 40 if s in ("HP", "ATQ", "DEF") else stats[s] * 0.5
        if self.atacante:
            crit_exceso = max(0.0, stats["PCRIT"] - 100)
            st = dict(stats)
            for s in self.no_subir:
                st[s] = self.c.stats[s]
            exceso = sum(max(0.0, stats[s] - m - 40) * 0.05 for s, m in self.min.items())  # no pasarse sin motivo
            v = self.c.indice_danio_con(st) / max(1.0, self.c.indice_danio or 1.0) * 100 - crit_exceso * 0.5 - exceso
        else:
            v = stats["VEL"] * 1.0 + stats["HP"] / max(1.0, self.c.base["HP"]) * 30 + \
                stats["DEF"] / max(1.0, self.c.base["DEF"]) * 30
        return v - pen + extra


def _reparar(c, obj, por_ranura, cuenta, pasos=9):
    """Cambios mínimos sobre el equipo actual para cumplir los mínimos de obj que hoy no se cumplen.
    En cada paso elige el cambio de una pieza que más reduce lo que falta por cada punto de daño perdido."""
    falta = {s_: m for s_, m in obj.min.items() if c.stats[s_] < m}
    if not falta:
        return None
    actual = {}
    for i in c.ids_artefactos:
        a = cuenta.artefactos.get(i)
        if a and a.get("kind") in RANURAS:
            actual[a["kind"]] = a
    elegidos = dict(actual)
    st = dict(c.stats)
    cache = {}

    def vec(a):
        return cache.get(a["id"]) or cache.setdefault(a["id"], vector_artefacto(a, c.base))

    def valor_danio(x):
        return c.indice_danio_con(x) if obj.atacante and c.indice_danio else obj.valor(x)

    cero = dict.fromkeys(STATS, 0.0)

    def rompe_set(viejo, a):
        """Quitar «viejo» rompería un set completo (p. ej. bajar de 4 a 3 piezas de Merciless)."""
        k = str((viejo or {}).get("setKind") or "")
        if not k or str(a.get("setKind") or "") == k:
            return False
        n = sum(1 for x in elegidos.values() if x and str(x.get("setKind") or "") == k)
        tam = int((cuenta.info_set(k) or {}).get("artifactCount") or 2)
        return n % tam == 0 and tam > 1

    for _ in range(pasos):
        if all(st[s_] >= m for s_, m in falta.items()):
            break
        mejor = None
        d_act = valor_danio(st)
        falta_l = list(falta.items())
        for r in RANURAS:
            viejo = elegidos.get(r)
            vo = vec(viejo) if viejo else cero
            # rompe_set solo depende del set de la pieza que sale: se calcula una vez por ranura y paso
            k_set, rompe = "", False
            if r not in ACCESORIOS and viejo is not None:
                k_set = str(viejo.get("setKind") or "")
                if k_set:
                    rompe = rompe_set(viejo, {"setKind": None})
            id_viejo = viejo["id"] if viejo is not None else None
            for a in por_ranura.get(r, []):
                if a["id"] == id_viejo:
                    continue
                if rompe and str(a.get("setKind") or "") != k_set:
                    continue
                v = vec(a)
                # primero solo lo que falta (barato); el resto de stats si de verdad arregla algo
                gana = sum(min(m, st[s_] + v[s_] - vo[s_]) - min(m, st[s_]) for s_, m in falta_l)
                if gana <= 0:
                    continue
                s2 = {k: st[k] + v[k] - vo[k] for k in st}
                if any(s2[s_] < m <= st[s_] for s_, m in obj.min.items()):
                    continue   # no arregla nada o rompe un mínimo que ya cumple
                pierde = max(0.0, d_act - valor_danio(s2)) / max(1e-9, abs(d_act))
                clave = (pierde / gana, -gana)
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, r, a, s2)
        if mejor is None:
            return None
        _, r, a, s2 = mejor
        elegidos[r], st = a, s2
    lista = list(elegidos.values())
    exacto, _ = stats_con_artefactos(c.base, lista, cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
    exacto = c.con_ajuste(exacto)
    if any(exacto[s_] < m for s_, m in falta.items()):
        return None
    return lista, exacto


def optimizar_equipamiento(cuenta, conf, formaciones, log=print):
    if conf.ajustes.get("optimizar_equipamiento", "SI").upper() != "SI":
        return []
    from .config import nombre_en
    protegidos = [x.strip() for x in conf.ajustes.get("proteger_equipo_de", "").split(";") if x.strip()]
    usar_otros = conf.ajustes.get("usar_artefactos_de_otros", "SI").upper() == "SI"
    presets = conf.ajustes.get("equipos_guardados_juego", "SI").upper() == "SI"
    k = conf.ajuste_int("candidatos_por_ranura", 10)
    ancho = conf.ajuste_int("ancho_busqueda", 250)
    mejora_min = conf.ajuste_int("mejora_minima_pct", 5)
    nombre_de = cuenta.nombre_de

    # Orden de prioridad: según orden de modos, atacantes primero dentro de cada equipo
    orden, vistos = [], set()
    companeros = {}   # id -> ids de su mismo equipo (no se les quita equipo: lo necesitan en ese combate)
    de_tu_equipo = set()
    fw = conf.ajustes.get("optimizar_equipo_fw", "NO").upper() == "SI"
    forms = [f for f in formaciones if f.get("fijo")] + [
        f for f in formaciones if not f.get("fijo") and not f.get("alternativa")
        and f["modo"]["tipo"] != "MAZO" and (fw or f["modo"]["tipo"] != "FACCION")]
    for f in forms:
        eq = sorted(f["equipo"], key=lambda c: -c.indice_danio)
        for c in eq:
            companeros.setdefault((f["modo"]["codigo"], c.id), set()).update(x.id for x in eq if x.id != c.id)
            if f.get("fijo"):
                de_tu_equipo.add(c.id)
        for i, c in enumerate(eq):
            if (f["modo"]["codigo"], c.id) not in vistos:   # cada modo tiene su propio reparto de equipo
                vistos.add((f["modo"]["codigo"], c.id))
                atac = c.indice_danio > 0 and i < max(1, len(eq) // 2)
                orden.append((c, f["modo"], atac))

    fijos = set()  # equipo de campeones protegidos (Ajustes > proteger_equipo_de)
    bloq = set(cuenta.raw.get("_bloqueados_rsl") or [])   # campeones bloqueados en RSL Helper (Champion Index)
    for c in cuenta.campeones:
        if nombre_en(c.nombre, protegidos) or c.id in bloq:
            fijos.update(c.ids_artefactos)
    por_modo = {}  # artefactos ya asignados en cada modo (entre modos se puede reutilizar: se cambia al cambiar de modo)
    prioritarios = {c.id for c, _, _ in orden}

    resultados = []
    vectores = {}   # campeón -> {artefacto: vector}: el vector solo depende de la pieza y de las stats base
    for c, modo, atac in orden:
        if nombre_en(c.nombre, protegidos) or getattr(c, "ficha_otro_equipo", False) or c.id in bloq:
            continue   # ficha de un equipo guardado distinto del que lleva puesto ahora: no se le propone equipo
        vec_c = vectores.setdefault(c.id, {})

        def vec(a, vec_c=vec_c, base=c.base):
            v = vec_c.get(a["id"])
            if v is None:
                v = vec_c[a["id"]] = vector_artefacto(a, base)
            return v
        bloqueados = por_modo.setdefault(modo["codigo"], set(fijos))
        obj = Objetivo(c, modo, atac, conf.especial(c.nombre, modo["codigo"]))
        zona = conf.bono_zona(modo["codigo"])
        if c.id in de_tu_equipo and not obj.atacante:
            # soporte de un equipo tuyo: no bajar su velocidad (el equipo suele ir sincronizado por velocidad)
            obj.min["VEL"] = max(obj.min.get("VEL", 0), c.stats["VEL"] + zona.get("VEL", 0) - 3)
        for s_ in list(obj.min):
            if s_ in zona:
                obj.min[s_] = obj.min[s_] - zona[s_]   # lo que falta lo pone el Gran Salón de esa zona
        por_ranura = {r: [] for r in RANURAS}
        for a in cuenta.artefactos.values():
            if a["id"] in bloqueados:
                continue
            portador = a.get("_portador")
            if portador and portador != c.id:
                if not usar_otros or portador in companeros.get((modo["codigo"], c.id), ()):
                    continue
            r = a.get("kind")
            if r not in por_ranura:
                continue
            if r in ACCESORIOS and a.get("requiredFraction") not in (None, "", "Unknown", c.faccion):
                continue
            por_ranura[r].append(a)
        # Set obligatorio (hoja Ajustes_Campeon): solo piezas de ese set en todas las ranuras que lo permitan
        set_oblig, aviso_set = None, ""
        nombre_set = (obj.especial or {}).get("set") or ""
        if nombre_set:
            from .modelo import texto
            from .config import normalizar
            set_oblig = next((k for k, v in cuenta.sets.items()
                              if normalizar(texto(v.get("name"))) == normalizar(nombre_set)), None)
            if set_oblig is None:
                aviso_set = "Set «%s» no reconocido" % nombre_set
            else:
                variable = bool(cuenta.info_set(set_oblig).get("variable"))
                for r in por_ranura:
                    if r in ACCESORIOS and not variable:
                        continue
                    del_set = [a for a in por_ranura[r] if str(a.get("setKind")) == str(set_oblig)]
                    if del_set:
                        por_ranura[r] = del_set
                    else:
                        aviso_set = (aviso_set + "; " if aviso_set else "") + "sin pieza de %s para %s" % (
                            nombre_set, RANURA_ES.get(r, r))
        candidatos = {}
        for r, lista in por_ranura.items():
            punt = sorted(((obj.puntuar_vector(vec(a)), a) for a in lista),
                          key=lambda x: -x[0])
            sel = [a for _, a in punt[:k]]
            # incluir los mejores de sets de velocidad/precisión y el que ya lleva
            for sk in ("AttackSpeed", "Accuracy", "AccuracyAndSpeed", "LifeDrain", "CriticalDamage"):
                sel += [a for _, a in punt if a.get("setKind") == sk][:2]
            sel += [a for a in lista if a["id"] in c.ids_artefactos]
            uniq = {a["id"]: a for a in sel}
            candidatos[r] = [None] + list(uniq.values())
        # beam search (cada artefacto que hay que mover "cuesta" un poco, para no proponer cambios inútiles)
        propios = set(c.ids_artefactos)
        coste = abs(obj.valor(c.stats)) * mejora_min / 100.0 / 3.0 + 0.5
        # (elegidos, suma de stats, piezas que hay que mover); la puntuación de cada rama se calcula una sola vez
        haz = [([], dict.fromkeys(STATS, 0.0), 0)]
        base = c.base
        for r in RANURAS:
            nuevo = []
            for elegidos, suma, mov in haz:
                for a in candidatos[r]:
                    if a is None:
                        nuevo.append((elegidos, suma, mov))
                        continue
                    v = vec(a)
                    s2 = {s: suma[s] + v[s] for s in suma}
                    nuevo.append((elegidos + [a], s2, mov + (a["id"] not in propios)))
            claves = [-(obj.valor({s: base[s] + x[1][s] for s in STATS}) - coste * x[2]) for x in nuevo]
            orden_n = sorted(range(len(nuevo)), key=claves.__getitem__)
            haz = [nuevo[i] for i in orden_n[:ancho]]
        # evaluación final exacta con sets y Gran Salón
        mejor, mejor_v, mejor_stats = None, -1e18, None
        for elegidos, _, _ in haz[:max(30, ancho // 4)]:
            st, _ = stats_con_artefactos(c.base, elegidos, cuenta, c.afinidad, faccion=c.faccion,
                                         rareza=c.rareza)
            st = c.con_ajuste(st)
            v = obj.valor(st) - coste * sum(1 for a in elegidos if a["id"] not in propios)
            if v > mejor_v:
                mejor, mejor_v, mejor_stats = elegidos, v, st
        actual_v = obj.valor(c.stats)
        rechazar = mejor is None or mejor_v <= actual_v * (1 + mejora_min / 100.0) + 0.5
        if set_oblig is not None and mejor is not None:
            ya = sum(1 for i in c.ids_artefactos if str((cuenta.artefactos.get(i) or {}).get("setKind")) == str(set_oblig))
            rechazar = ya >= sum(1 for a in mejor if str(a.get("setKind")) == str(set_oblig))  # ya lo lleva
        if not rechazar and obj.atacante and set_oblig is None:
            # Un atacante no pierde más de un 10 % de daño, y solo si así cumple un mínimo que hoy no cumple
            d0, d1 = c.indice_danio or 0, c.indice_danio_con(mejor_stats)
            arregla = any(c.stats[s_] < m <= mejor_stats[s_] for s_, m in obj.min.items())
            if d0 and d1 < d0 and (not arregla or d1 < d0 * 0.9):
                rechazar = True
        aviso_rep = ""
        if any(c.stats[s_] < m for s_, m in obj.min.items()):
            # Hoy no cumple algún mínimo: cambios mínimos sobre su equipo actual, perdiendo el menor daño posible
            # (p. ej. RES de Titus en Quimera). Mejor que rehacer todo el equipo.
            rep = _reparar(c, obj, por_ranura, cuenta)
            beam_ok = mejor_stats is not None and all(mejor_stats[s_] >= m for s_, m in obj.min.items())
            if rep and not (beam_ok and obj.valor(mejor_stats) > obj.valor(rep[1])):
                mejor, mejor_stats = rep   # la reparación mínima rinde igual o más que rehacer el equipo
                rechazar = False
            elif beam_ok:
                rechazar = False           # rehacer el equipo cumple los mínimos y rinde más
                if obj.atacante and c.indice_danio:
                    perd = 1 - c.indice_danio_con(mejor_stats) / c.indice_danio
                    if perd > 0.005:
                        aviso_rep = "cumple los mínimos perdiendo un %d %% de daño" % round(perd * 100)
        elif mejor_stats is not None and any(mejor_stats[s_] < m for s_, m in obj.min.items()):
            rechazar = True   # la propuesta rompería un mínimo que hoy cumple
        if rechazar:
            mejor = [cuenta.artefactos[i] for i in c.ids_artefactos if i in cuenta.artefactos]
            mejor_stats = c.stats
            cambia = False
        else:
            cambia = True
        bloqueados.update(a["id"] for a in mejor)
        movimientos = []
        for a in mejor:
            p = a.get("_portador")
            if p == c.id:
                origen = "ya lo lleva"
            elif p is None:
                origen = "libre (inventario)"
            else:
                origen = ("compartida con " if presets else "quitar a ") + nombre_de.get(p, "otro campeón") + (
                    " (equipo guardado del juego: la pieza vuelve a su dueño al cargar su equipo)" if presets else
                    " (se le reequipa después)" if p in prioritarios else "")
            movimientos.append({"ranura": a.get("kind"), "artefacto": a, "origen": origen})
        resultados.append({"campeon": c, "modo": modo, "atacante": obj.atacante, "cambia": cambia,
                           "antes": dict(c.stats), "despues": mejor_stats, "minimos": obj.min,
                           "movimientos": movimientos, "set_obligatorio": nombre_set if set_oblig else "",
                           "aviso_set": "; ".join(x for x in (aviso_set, aviso_rep) if x),
                           "danio_antes": c.indice_danio, "danio_despues": c.indice_danio_con(mejor_stats)})
    log("  · %d campeones revisados, %d con mejoras de equipo" % (len(resultados), sum(r["cambia"] for r in resultados)))
    return resultados

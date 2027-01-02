"""Construir un campeón concreto con las piezas de la cuenta (hoja «Construir» de la configuración).

Para cada fila (campeón, stats a maximizar, mínimos y equipo que no se toca) busca la mejor combinación de piezas
de toda la cuenta con una búsqueda por haz y da el plan pieza a pieza: qué pieza, de quién sale y cómo quedan
las stats (con la calibración del juego aplicada, para que coincidan con la ficha).
Ejemplo: Pelops the Victor · HP · VEL>=250 · HYDRA_PESADILLA (su Escudo de magma es el 30 % de su VIDA).
"""
import re

from .equipamiento import vector_artefacto
from .modelo import RANURAS, ACCESORIOS, STATS, stats_con_artefactos


def _minimos(txt):
    out = {}
    for x in str(txt or "").replace(",", ";").split(";"):
        m = re.match(r"^\s*([A-Z]+)\s*>=\s*(\d+)\s*$", x.strip().upper())
        if m and m.group(1) in STATS:
            out[m.group(1)] = int(m.group(2))
    return out


def danio_formula(danio, st):
    """Daño esperado por turno con las fórmulas de sus habilidades (danio["formula"]: [(peso, expresión, golpes,
    siempre_crítico)]) y la suma de escudos que le pone su equipo (danio["escudos"])."""
    from .modelo import evaluar_multiplicador
    var = {"ATK": st["ATQ"], "DEF": st["DEF"], "HP": max(1.0, st["HP"]), "SPD": st["VEL"], "ACC": st["PREC"],
           "RES": st["RES"], "SHIELDS_SUM_VALUE": danio.get("escudos", 0.0)}
    p = min(100.0, st["PCRIT"]) / 100.0
    d = st["DCRIT"] / 100.0
    total = 0.0
    for peso, expr, golpes, siempre in danio["formula"]:
        total += peso * golpes * evaluar_multiplicador(expr, var) * ((1 + d) if siempre else (1 + p * d))
    return total


def _maximos(txt):
    """Topes («DCRIT<380», «DCRIT<=379»): el plan no los pasa (p. ej. el que pega en Hydra, por debajo del señuelo)."""
    out = {}
    for x in str(txt or "").replace(",", ";").split(";"):
        m = re.match(r"^\s*([A-Z]+)\s*<(=?)\s*(\d+)\s*$", x.strip().upper())
        if m and m.group(1) in STATS:
            out[m.group(1)] = int(m.group(3)) - (0 if m.group(2) else 1)
    return out


def construir(cuenta, conf, formaciones, ancho=500, por_ranura=25, precios=(0, 1, 2, 4, 7, 12, 20)):
    """Lista de planes, uno por fila de la hoja Construir."""
    from .config import nombre_en
    planes = []
    # Piezas ya asignadas a otro campeón del mismo grupo (p. ej. los cinco de un equipo de Quimera): no se repiten
    reservadas = {}
    for fila in getattr(conf, "construir", []):
        nombre, objetivo, minimos, no_tocar = fila["campeon"], fila["objetivo"], _minimos(fila["minimos"]), fila["no_tocar"]
        maximos = _maximos(fila["minimos"])
        c = next((x for x in cuenta.campeones if nombre_en(x.nombre, [nombre])), None)
        if not c:
            planes.append({"fila": fila, "error": "No está en la cuenta (o está en el almacén / por debajo del nivel mínimo)"})
            continue
        # piezas que no se tocan: las de los campeones de esos modos (equipo propuesto o fijado) o con esos nombres
        intocables, referencias = set(), []
        for cod in no_tocar:
            for f in formaciones:
                if f["modo"]["codigo"].upper() == cod.upper() and (f.get("fijo") or not any(
                        g.get("fijo") for g in formaciones if g["modo"]["codigo"] == f["modo"]["codigo"])):
                    intocables.update(x.id for x in f["equipo"])
            intocables.update(x.id for x in cuenta.campeones if nombre_en(x.nombre, [cod]))
        intocables.update(cuenta.raw.get("_bloqueados_rsl") or [])   # bloqueados en RSL Helper: no se tocan
        intocables.discard(c.id)
        # mínimos medidos en la zona del modo (bonos de zona del Gran Salón, reliquia del modo, talentos): como el juego
        codigos = {m["codigo"].upper() for m in conf.modos}
        modo = next((x.upper() for x in no_tocar if x.upper() in codigos), None)
        zona = {s: 0.0 for s in STATS}
        if modo:
            z = conf.stats_en_zona(c, modo)
            zona = {s: z[s] - c.stats[s] for s in STATS}
        # mínimos relativos a otro campeón («VEL>Androc»): su stat en la misma zona + 1
        for x in str(fila["minimos"] or "").replace(",", ";").split(";"):
            m = re.match(r"^\s*([A-Za-z]+)\s*>\s*([^=0-9].*?)\s*$", x)
            if m and m.group(1).upper() in STATS:
                otro = next((y for y in cuenta.campeones if nombre_en(y.nombre, [m.group(2)])), None)
                if otro:
                    so = conf.stats_en_zona(otro, modo) if modo else otro.stats
                    minimos[m.group(1).upper()] = max(minimos.get(m.group(1).upper(), 0), int(so[m.group(1).upper()]) + 1)
                    referencias.append("%s > %s (%d en %s)" % (m.group(1).upper(), otro.nombre,
                                                              round(so[m.group(1).upper()]), modo or "su ficha"))
        pesos = {s: 1.0 / (i + 1) for i, s in enumerate([x for x in objetivo if x in STATS])} or {"HP": 1.0}
        if fila.get("pesos"):   # pesos propios (pueden ser negativos: menos VIDA es mejor para Titus)
            pesos = dict(fila["pesos"])
        base = c.base

        danio = fila.get("danio")   # {"escala": "ATQ", "crit": True}: maximiza el daño esperado por golpe

        def valor_obj(st):
            if danio and danio.get("formula"):
                return danio_formula(danio, {k: st[k] + zona[k] for k in STATS}) / 100.0
            if danio:
                m = st[danio["escala"]] + zona[danio["escala"]]
                if danio.get("crit"):
                    m *= 1 + min(100.0, st["PCRIT"] + zona["PCRIT"]) / 100.0 * (st["DCRIT"] + zona["DCRIT"]) / 100.0
                return m / max(1.0, base[danio["escala"]]) * 100
            return sum(w * (st[s] / max(1.0, base[s]) * 100 if s in ("HP", "ATQ", "DEF") else st[s])
                       for s, w in pesos.items())

        def falta(st):
            return (sum(max(0.0, m - st[s] - zona[s]) for s, m in minimos.items())
                    + sum(max(0.0, st[s] + zona[s] - m) for s, m in maximos.items()))

        def puntos(v, lam):
            return sum(w * (v[s] / max(1.0, base[s]) * 100 if s in ("HP", "ATQ", "DEF") else v[s])
                       for s, w in pesos.items()) + sum(lam[s] * v[s] for s in minimos)

        libres = {r: [] for r in RANURAS}
        for a in cuenta.artefactos.values():
            if a.get("kind") not in libres or a.get("_portador") in intocables:
                continue
            if a.get("id") in reservadas.get(fila.get("grupo"), ()):
                continue
            if a["kind"] in ACCESORIOS and a.get("requiredFraction") not in (None, "", "Unknown", c.faccion):
                continue
            libres[a["kind"]].append((a, vector_artefacto(a, base)))

        # set obligatorio (p. ej. Protection de 9 piezas): solo piezas de ese set en cada ranura que lo admita
        aviso_set, set_oblig = "", None
        if fila.get("set"):
            from .modelo import texto
            from .config import normalizar
            set_oblig = next((k for k, v in cuenta.sets.items()
                              if normalizar(texto(v.get("name"))) == normalizar(fila["set"])), None)
            if set_oblig is None:
                aviso_set = "Set «%s» no reconocido" % fila["set"]
            else:
                variable = bool(cuenta.info_set(set_oblig).get("variable"))
                for r in libres:
                    if r in ACCESORIOS and not variable:
                        continue
                    del_set = [x for x in libres[r] if str(x[0].get("setKind")) == str(set_oblig)]
                    if del_set:
                        libres[r] = del_set
                    else:
                        aviso_set += ("; " if aviso_set else "") + "no tienes pieza de %s libre para %s" % (fila["set"], r)
        # conservar su set: si ya lleva 4 o más piezas de un set (p. ej. 6 de Merciless: ignora DEF, reduce
        # enfriamientos), en las ranuras que lleva de ese set solo entran piezas del mismo set. Los efectos de los
        # sets (ignorar DEF, turno extra…) no los calcula la app, así que no los rompe
        set_conservado = None
        if fila.get("conservar_set"):
            cuenta_sets = {}
            for i in c.ids_artefactos:
                a = cuenta.artefactos.get(i)
                if a and a.get("setKind") not in (None, "", 0, "0", "None"):
                    cuenta_sets[str(a["setKind"])] = cuenta_sets.get(str(a["setKind"]), 0) + 1
            if cuenta_sets:
                sk, n = max(cuenta_sets.items(), key=lambda kv: kv[1])
                if n >= 4:
                    set_conservado = (sk, n)
                    for i in c.ids_artefactos:
                        a = cuenta.artefactos.get(i)
                        if a and str(a.get("setKind")) == sk and a.get("kind") in libres:
                            libres[a["kind"]] = [x for x in libres[a["kind"]] if str(x[0].get("setKind")) == sk]
        mejor = None   # (artefactos, stats)
        # punto de partida: lo que ya lleva (las piezas que sigan libres); el plan nunca queda peor que eso
        ids_libres = {a.get("id") for lst in libres.values() for a, _v in lst}
        propias = [cuenta.artefactos[i] for i in c.ids_artefactos
                   if i in cuenta.artefactos and cuenta.artefactos[i].get("id") in ids_libres]
        if propias:
            st0, _ = stats_con_artefactos(base, propias, cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
            st0 = c.con_ajuste(st0)
            mejor = (propias, st0, (-falta(st0), valor_obj(st0)))
        # Lagrange: cada mínimo vale lam puntos por unidad; se prueban varios precios y se queda la mejor que cumple
        rejilla = [{}]
        for s_ in minimos:
            rejilla = [dict(g, **{s_: p_}) for g in rejilla for p_ in precios]
        for lam in rejilla:
            cand = {}
            for r, lst in libres.items():
                orden = sorted(lst, key=lambda x: -puntos(x[1], lam))
                cand[r] = orden[:por_ranura]
            haz = [([], dict(base))]
            for r in RANURAS:
                nuevo = []
                for el, st in haz:
                    if not cand[r]:
                        nuevo.append((el, st))
                    for a, v in cand[r]:
                        nuevo.append((el + [a], {k: st[k] + v[k] for k in st}))
                nuevo.sort(key=lambda x: -(valor_obj(x[1]) + sum(lam[k] * x[1][k] for k in minimos)))
                haz = nuevo[:ancho // 4]
            for el, _ in haz[:60]:
                st, _ = stats_con_artefactos(base, el, cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
                st = c.con_ajuste(st)
                clave = (-falta(st), valor_obj(st))
                if mejor is None or clave > mejor[2]:
                    mejor = (el, st, clave)
        # Mejora local: cambiar de una en una las piezas por cualquier otra libre (stats completas con sets)
        if mejor:
            def total(el):
                st, _ = stats_con_artefactos(base, el, cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
                return c.con_ajuste(st)
            el = list(mejor[0])
            clave = mejor[2]
            for _ in range(6):
                mejoro = False
                for r in RANURAS:
                    pos = next((k for k, a in enumerate(el) if a["kind"] == r), None)
                    for a, _v in libres[r]:
                        prueba = el[:pos] + [a] + el[pos + 1:] if pos is not None else el + [a]
                        st = total(prueba)
                        k = (-falta(st), valor_obj(st))
                        if k > clave:
                            el, clave, mejoro = prueba, k, True
                            pos = next(k2 for k2, b in enumerate(el) if b["kind"] == r)
                if not mejoro:
                    break
            mejor = (el, total(el), clave)
        actuales = {cuenta.artefactos[i]["kind"]: cuenta.artefactos[i] for i in c.ids_artefactos if i in cuenta.artefactos}
        cumple = bool(mejor) and falta(mejor[1]) <= 0
        if mejor:
            reservadas.setdefault(fila.get("grupo"), set()).update(a.get("id") for a in mejor[0])
        planes.append({"fila": fila, "campeon": c, "piezas": mejor[0] if mejor else [], "stats": mejor[1] if mejor else {},
                       "antes": dict(c.stats), "actuales": actuales, "cumple": cumple, "minimos": minimos,
                       "maximos": maximos, "set_conservado": set_conservado,
                       "modo": modo, "referencias": referencias, "aviso_set": aviso_set,
                       "piezas_set": sum(1 for a in (mejor[0] if mejor else []) if set_oblig is not None
                                         and str(a.get("setKind")) == str(set_oblig)), "zona": {k: v for k, v in zona.items() if round(v)}})
    return planes

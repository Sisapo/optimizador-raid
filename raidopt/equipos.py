"""Búsqueda de formaciones por modo de juego.

Puntuación de un equipo = daño estimado x multiplicadores de los efectos que
aporta el equipo + supervivencia + utilidad - penalizaciones por requisitos que
faltan. Los pesos salen de configuracion.xlsx.
"""
from itertools import combinations

SUPERVIVENCIA = {"CURACION", "REVIVIR", "ESCUDO", "PROTEGER_ALIADO", "INMORTAL", "BLOQ_DEBUFFS", "LIMPIAR",
                 "SUBE_DEF", "BLOQ_DANIO", "VELO", "REDUC_DANIO", "PIEL_PIEDRA", "SUBE_RES", "BURLA"}


class Evaluador:
    def __init__(self, conf, modo, campeones):
        self.conf = conf
        self.modo = modo
        self.pesos = conf.pesos.get(modo["perfil"], {})
        self.req = conf.requisitos_de(modo["codigo"])
        self.mult = conf.multiplicadores
        jefe = modo["perfil"] in ("CB", "HYDRA", "QUIMERA", "DRAGON")
        def d(c):
            rel = conf.reliquia(c.nombre, modo["codigo"])
            extra = 1 + (rel["bonos"]["JEFES"] / 100.0 if rel and jefe else 0)
            return c.indice_danio * extra
        maxd = max([d(c) for c in campeones] + [1.0])
        self.danio_norm = {c.id: d(c) / maxd for c in campeones}

    def factor_stats(self, c):
        f = 1.0
        st = self.conf.stats_en_zona(c, self.modo["codigo"])
        if c.necesita_prec and self.modo["prec"] and st["PREC"] < self.modo["prec"]:
            f *= 0.85
        if self.modo["vel"] and st["VEL"] < self.modo["vel"]:
            f *= 0.9
        f *= 0.7 + 0.3 * min(1.0, (c.estrellas / 6.0) * (c.nivel / 60.0))
        return f

    def individual(self, c):
        s = 0.0
        for et, d in c.etiquetas.items():
            w = self.pesos.get(et, 0)
            s += w * (1.3 if d["todos"] else 1.0) / 10.0
        return (s + 3.0 * self.modo["p_danio"] * self.danio_norm.get(c.id, 0)) * self.factor_stats(c)

    def equipo(self, eq, detalle=False):
        fuentes = {}
        for c in eq:
            f = self.factor_stats(c)
            for et, d in c.etiquetas.items():
                fuentes.setdefault(et, []).append((1.3 if d["todos"] else 1.0) * f)
        util = superv = 0.0
        for et, vals in fuentes.items():
            w = self.pesos.get(et, 0)
            if not w:
                continue
            v = max(vals) * (1.25 if len(vals) > 1 else 1.0) * w / 10.0
            if et in SUPERVIVENCIA:
                superv += v
            else:
                util += v
        m = 1.0
        for et, k in self.mult.items():
            if et in fuentes and self.pesos.get(et, 0) > 0:
                m *= k
        danio = sum(self.danio_norm.get(c.id, 0) * self.factor_stats(c) for c in eq) * m
        pen, faltan = 0.0, []
        for tags, p in self.req:
            if not any(t in fuentes for t in tags):
                pen += p / 10.0
                faltan.append(" o ".join(tags))
        total = (3.0 * self.modo["p_danio"] * danio + self.modo["p_superv"] * superv
                 + self.modo["p_util"] * util - pen)
        if detalle:
            return {"total": total, "danio": danio, "multiplicador": m, "superv": superv, "util": util,
                    "penal": pen, "faltan": faltan, "efectos": sorted(fuentes)}
        return total


def _preseleccion(ev, pool, n):
    orden = sorted(pool, key=ev.individual, reverse=True)
    elegidos = orden[:n]
    ids = {c.id for c in elegidos}
    for tags, _ in ev.req:  # asegurar candidatos para cada requisito
        portadores = [c for c in orden if any(t in c.etiquetas for t in tags) and c.id not in ids][:2]
        for c in portadores:
            elegidos.append(c)
            ids.add(c.id)
    return elegidos


def mejor_equipo(ev, pool, tamano, n_candidatos):
    if not pool:
        return None
    tamano = min(tamano, len(pool))
    cand = _preseleccion(ev, pool, n_candidatos)
    # limitar explosión combinatoria
    while len(cand) > tamano and _comb(len(cand), tamano) > 150000:
        cand = cand[:-1]
    mejor, mejor_p = None, -1e9
    for eq in combinations(cand, tamano):
        p = ev.equipo(eq)
        if p > mejor_p:
            mejor, mejor_p = eq, p
    return list(mejor)


def mazo_greedy(ev, pool, tamano):
    mazo = []
    resto = sorted(pool, key=ev.individual, reverse=True)
    while resto and len(mazo) < tamano:
        mejor = max(resto[:40], key=lambda c: ev.equipo(mazo + [c]))
        mazo.append(mejor)
        resto.remove(mejor)
    return mazo


def _comb(n, k):
    from math import comb
    return comb(n, k)


def orden_en_equipo(eq):
    """Líder sugerido y orden: primero el de más daño-soporte, después por velocidad."""
    return sorted(eq, key=lambda c: -c.stats["VEL"])


DIFICULTAD = {"normal": "NORMAL", "1": "NORMAL", "hard": "DIFICIL", "2": "DIFICIL", "brutal": "BRUTAL", "3": "BRUTAL",
              "nightmare": "PESADILLA", "insane": "PESADILLA", "4": "PESADILLA"}
ORDEN_DIF = ["NORMAL", "DIFICIL", "BRUTAL", "PESADILLA"]


def detectar_equipos(cuenta):
    """Lee los equipos guardados por el juego en cada fase (stagePresets) y los asigna a modos."""
    from .modelo import texto
    detectados, listado = {}, []
    por_id = {c.id: c for c in cuenta.campeones}
    todos = {h["id"]: h.get("name") for h in cuenta.raw.get("heroes", [])}
    for sid, ids in cuenta.equipos_guardados.items():
        fase = cuenta.fases.get(sid, {})
        jefe = texto(fase.get("bossName")) if fase else ""
        dif = DIFICULTAD.get(str(fase.get("difficulty", "")).lower(), "")
        j = jefe.lower()
        modo = None
        if "hydra" in j or "hidra" in j:
            modo = "HYDRA_" + dif if dif else None
        elif "chimera" in j or "quimera" in j:
            modo = "QUIMERA"
        elif "demon" in j or "clan boss" in j or "demonio" in j:
            modo = "CB_UNM"
        nombres = [todos.get(i, "?") for i in ids]
        listado.append({"fase": sid, "jefe": jefe, "dificultad": fase.get("difficulty", ""), "modo": modo or "",
                        "campeones": nombres})
        if modo:
            eq = [por_id[i] for i in ids if i in por_id]
            previo = detectados.get(modo)
            rango = ORDEN_DIF.index(dif) if dif in ORDEN_DIF else 0
            if eq and (previo is None or rango >= previo[0]):
                detectados[modo] = (rango, eq)
    return {k: v[1] for k, v in detectados.items()}, listado


def sustituciones(ev, equipo, pool, maximo=5):
    """Mejores cambios de UN campeón en un equipo fijo, con la ganancia de puntuación."""
    base = ev.equipo(equipo)
    ids = {c.id for c in equipo}
    cand = sorted([c for c in pool if c.id not in ids], key=ev.individual, reverse=True)[:30]
    cambios = []
    for i, sale in enumerate(equipo):
        for entra in cand:
            nuevo = equipo[:i] + [entra] + equipo[i + 1:]
            g = ev.equipo(nuevo) - base
            if g > 0.3:
                cambios.append({"sale": sale, "entra": entra, "ganancia": g,
                                "aporta": sorted(set(entra.etiquetas) - set(sale.etiquetas))})
    cambios.sort(key=lambda x: -x["ganancia"])
    out, usados = [], set()
    for c in cambios:
        if c["entra"].id in usados:
            continue
        usados.add(c["entra"].id)
        out.append(c)
        if len(out) >= maximo:
            break
    return base, out


def optimizar_formaciones(cuenta, conf, log=print):
    resultados = []
    camps = cuenta.campeones
    n = conf.ajuste_int("candidatos_por_modo", 16)
    detectados, listado = detectar_equipos(cuenta)
    cuenta.listado_equipos = listado
    if detectados:
        log("  Equipos detectados en el juego: " + ", ".join(sorted(detectados)))
    for modo in conf.modos:
        if not modo["activo"]:
            continue
        log("  · %s" % modo["nombre"])
        if modo["tipo"] == "FACCION":
            facciones = {}
            for c in camps:
                facciones.setdefault(c.faccion, []).append(c)
            for fac, miembros in sorted(facciones.items()):
                if len(miembros) < 2 or fac in ("Unknown", "Desconocida"):
                    continue
                ev = Evaluador(conf, modo, miembros)
                eq = mejor_equipo(ev, miembros, modo["tamano"], min(n, 12))
                resultados.append(_resultado(modo, "%s — %s" % (modo["nombre"], fac), eq, ev, fac))
        elif modo["tipo"] == "MAZO":
            ev = Evaluador(conf, modo, camps)
            mazo = mazo_greedy(ev, camps, modo["tamano"])
            r = _resultado(modo, modo["nombre"], mazo, ev)
            r["jefes"] = []
            efectos = set(r["detalle"]["efectos"])
            for jefe, tags, nota in conf.grim:
                ok = any(t in efectos for t in tags)
                quien = [c.nombre for c in mazo if any(t in c.etiquetas for t in tags)]
                r["jefes"].append({"jefe": jefe, "necesita": " o ".join(tags), "cubierto": ok,
                                   "quien": ", ".join(quien), "nota": nota})
            resultados.append(r)
        else:
            ev = Evaluador(conf, modo, camps)
            fijo = conf.fijos.get(modo["codigo"])
            eq_det = detectados.get(modo["codigo"])
            if eq_det or fijo:
                from .config import normalizar
                eq, no_encontrados, origen = [], [], "detectado en el juego"
                if eq_det:
                    eq = list(eq_det)
                else:
                    origen = "hoja Equipos_Fijos"
                    por_nombre = {normalizar(c.nombre): c for c in camps}
                    for nom in fijo:
                        c = por_nombre.get(normalizar(nom)) or next(
                            (x for k, x in por_nombre.items() if normalizar(nom) in k), None)
                        (eq.append(c) if c else no_encontrados.append(nom))
                r = _resultado(modo, modo["nombre"] + " — TU EQUIPO (%s)" % origen, eq, ev)
                r["fijo"] = True
                r["puntuacion_actual"], r["sustituciones"] = sustituciones(ev, eq, camps)
                if no_encontrados:
                    r["detalle"]["faltan"].insert(0, "No encontrados en la cuenta: " + ", ".join(no_encontrados)
                                                  + " (revisa el nombre en Equipos_Fijos)")
                resultados.append(r)
                prop = mejor_equipo(ev, camps, modo["tamano"], n)
                if prop:
                    rp = _resultado(modo, modo["nombre"] + " — propuesta alternativa", prop, ev)
                    rp["alternativa"] = True
                    resultados.append(rp)
                continue
            veces = conf.ajuste_int("equipos_hydra", 1) if modo["codigo"].startswith("HYDRA") else 1
            usados = set()
            for k in range(max(1, veces)):
                pool = [c for c in camps if c.id not in usados]
                eq = mejor_equipo(ev, pool, modo["tamano"], n)
                if not eq:
                    break
                usados.update(c.id for c in eq)
                nombre = modo["nombre"] + (" — equipo %d" % (k + 1) if veces > 1 else "")
                resultados.append(_resultado(modo, nombre, eq, ev))
    return resultados


def _resultado(modo, nombre, eq, ev, faccion=None):
    eq = orden_en_equipo(eq or [])
    return {"modo": modo, "nombre": nombre, "faccion": faccion, "equipo": eq,
            "detalle": ev.equipo(eq, detalle=True) if eq else {"total": 0, "faltan": ["sin campeones"],
                                                                "efectos": [], "danio": 0, "multiplicador": 1,
                                                                "superv": 0, "util": 0, "penal": 0}}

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
        self.req = conf.requisitos_de(modo["codigo"], modo.get("perfil"))
        self.mult = conf.multiplicadores
        jefe = modo["perfil"] in ("CB", "HYDRA", "QUIMERA", "DRAGON", "ABISMO")
        def d(c):
            rel = conf.reliquia(c.nombre, modo["codigo"])
            extra = 1 + (rel["bonos"]["JEFES"] / 100.0 if rel and jefe else 0)
            extra *= 1 + conf.talento(c.faccion, modo["codigo"]).get("DANIO", 0) / 100.0   # Talent Tree
            return c.indice_danio * extra
        maxd = max([d(c) for c in campeones] + [1.0])
        self.danio_norm = {c.id: d(c) / maxd for c in campeones}

    def factor_stats(self, c):
        # Caché por campeón: las stats no cambian mientras se buscan equipos de un modo (antes se recalculaban
        # millones de veces y eran el 60 % del tiempo de ejecución)
        cache = self.__dict__.setdefault("_cache_factor", {})
        f = cache.get(c.id)
        if f is None:
            f = cache[c.id] = self._factor_stats(c)
        return f

    def _factor_stats(self, c):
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

    def _pre(self, c):
        """Datos fijos de un campeón para puntuar equipos rápido: aportes de las etiquetas con peso (en su orden),
        todas sus etiquetas y su daño ya multiplicado por el factor de stats."""
        cache = self.__dict__.setdefault("_cache_pre", {})
        p = cache.get(c.id)
        if p is None:
            f = self.factor_stats(c)
            aportes = tuple((et, (1.3 if d["todos"] else 1.0) * f) for et, d in c.etiquetas.items()
                            if self.pesos.get(et, 0))
            p = cache[c.id] = (aportes, frozenset(c.etiquetas), self.danio_norm.get(c.id, 0) * f,
                               self._escudo_que_da(c), self._escala_escudo(c), self._escudo_que_da(c, "MagmaShield"))
        return p

    # --- Sinergia de escudos (Titus: daño x (1 + suma de escudos / su VIDA)) -------------------------------
    # Cuentan los escudos que se ponen a todo el equipo. Varios del MISMO tipo no se suman (el juego deja el último),
    # así que de cada tipo vale el mayor; tipos distintos sí se acumulan. El Escudo de magma (Pelops) es de la misma
    # clase interna de Escudo que el normal (la que mira la fórmula), y se comprobó en juego: con él en el equipo de
    # Titus el daño de Hydra Pesadilla pasó de 4.430 M a 4.880 M (23/12/2026).
    def _escudo_que_da(self, c, tipo_buscado="Shield"):
        from .modelo import evaluar_multiplicador
        mejor = 0.0
        st = None
        for tipo, mult, cd in getattr(c, "escudos_aliados", []):
            if tipo != tipo_buscado:
                continue
            st = st or self.conf.stats_en_zona(c, self.modo["codigo"])
            var = {"ATK": st["ATQ"], "DEF": st["DEF"], "HP": st["HP"], "SPD": st["VEL"]}
            mejor = max(mejor, evaluar_multiplicador(mult, var))
        return mejor

    def _escala_escudo(self, c):
        parte = getattr(c, "parte_escudo", 0.0) if getattr(c, "habs_escudo", None) else 0.0
        if not parte:
            return None
        return parte, max(1.0, self.conf.stats_en_zona(c, self.modo["codigo"])["HP"])

    def bono_escudos(self, eq):
        """Daño extra (en unidades de danio_norm) por los escudos que el equipo pone a quien escala con ellos."""
        pres = [self._pre(c) for c in eq]
        return _bono_escudos(pres)

    def equipo(self, eq, detalle=False):
        if not detalle:
            return self._equipo_rapido(eq)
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
        base_d = sum(self.danio_norm.get(c.id, 0) * self.factor_stats(c) for c in eq)
        extra_esc = self.bono_escudos(eq)
        danio = (base_d + extra_esc if extra_esc else base_d) * m
        pen, faltan = 0.0, []
        for tags, p in self.req:
            if not any(t in fuentes for t in tags):
                pen += p / 10.0
                faltan.append(" o ".join(tags))
        total = (3.0 * self.modo["p_danio"] * danio + self.modo["p_superv"] * superv
                 + self.modo["p_util"] * util - pen)
        if detalle:
            prec = self.modo["prec"]
            cortos = [c.nombre for c in eq if c.necesita_prec and prec
                      and "SIN_PREC" not in (self.conf.especial(c.nombre, self.modo["codigo"]) or {}).get("priorizar", [])
                      and self.conf.stats_en_zona(c, self.modo["codigo"])["PREC"] < prec]
            if cortos:
                faltan = faltan + ["PREC < %d con su equipo actual: %s (ver Equipamiento)" % (prec, ", ".join(cortos))]
            notas = []
            esc = [c for c in eq if getattr(c, "habs_escudo", None)]
            if esc and extra_esc:
                notas.append("Sinergia de escudos: el escudo del equipo sube el daño de %s (+%d %% en su habilidad de "
                             "escudo, sin contar el crecimiento de escudos)" % (", ".join(c.nombre for c in esc), round(
                                 100 * (max(self._pre(c)[3] for c in eq) + max(self._pre(c)[5] for c in eq)) / self._pre(esc[0])[4][1])))
            sin_esc = [c.nombre for c in eq if getattr(c, "prec_solo_sin_escudo", False)]
            if sin_esc and not any(self._pre(c)[3] for c in eq) and prec:
                faltan.append("%s: sus perjuicios solo son irresistibles con Escudo y en este equipo nadie se lo pone "
                              "(necesitaría PREC %d)" % (", ".join(sin_esc), prec))
            viejos = [c for c in eq if getattr(c, "rebalanceo", None)]
            if viejos:
                faltan.append("Habilidades desfasadas en la app (el juego las cambió después de los datos de RSL "
                              "Helper): %s" % ", ".join("%s (%s)" % (c.nombre, c.rebalanceo[0]) for c in viejos))
            if self.modo["codigo"].startswith("QUIMERA") and eq:
                # Carnero: «Lock Horns» pone Duelo (irresistible, ignora Burla y Velo) al de MENOR daño crítico y le
                # pega un 50 % más. Víbora: cada muerte da Necrosis al resto y solo se quita resucitando
                dc = {c.nombre: self.conf.stats_en_zona(c, self.modo["codigo"])["DCRIT"] for c in eq}
                duelo = min(dc, key=dc.get)
                notas.append("Carnero: el Duelo cae en %s (menor daño crítico, %d %%); recibe +50 %% de daño. Que sea "
                             "el de más VIDA y RES, o que alguien pueda resucitarlo" % (duelo, round(dc[duelo])))
                from .quimera import capacidades
                if not any("REVIVIR_ALIADOS" in capacidades(c)["otros"] for c in eq):
                    falsos = [c.nombre for c in eq if "REVIVIR_NO_QUIMERA" in capacidades(c)["otros"]]
                    faltan.append("Nadie resucita a otros: si cae alguien (el del Duelo del Carnero), la Víbora da "
                                  "Necrosis al resto y solo se quita resucitando" + (
                                      ". %s: su resurrección no salta contra la Quimera (necesita matar a un enemigo o "
                                      "que el enemigo intente resucitar)" % ", ".join(falsos) if falsos else ""))
            return {"total": total, "danio": danio, "multiplicador": m, "superv": superv, "util": util,
                    "penal": pen, "faltan": faltan, "notas": notas, "efectos": sorted(fuentes)}
        return total


def _equipo_rapido_impl(self, eq):
    # Mismo cálculo que equipo(detalle=False), en el mismo orden de operaciones (resultado idéntico al bit)
    mejor, cuenta, todas, pres = {}, {}, set(), []
    for c in eq:
        p = self._pre(c)
        pres.append(p)
        todas |= p[1]
        for et, v in p[0]:
            if et in mejor:
                cuenta[et] += 1
                if v > mejor[et]:
                    mejor[et] = v
            else:
                mejor[et] = v
                cuenta[et] = 1
    util = superv = 0.0
    pesos = self.pesos
    for et, mx in mejor.items():
        v = mx * (1.25 if cuenta[et] > 1 else 1.0) * pesos[et] / 10.0
        if et in SUPERVIVENCIA:
            superv += v
        else:
            util += v
    m = 1.0
    for et, k in self.mult.items():
        if et in todas and pesos.get(et, 0) > 0:
            m *= k
    base_d = sum(p[2] for p in pres)
    extra_esc = _bono_escudos(pres)
    danio = (base_d + extra_esc if extra_esc else base_d) * m
    pen = 0.0
    for tags, pp in self.req:
        if not any(t in todas for t in tags):
            pen += pp / 10.0
    return (3.0 * self.modo["p_danio"] * danio + self.modo["p_superv"] * superv
            + self.modo["p_util"] * util - pen)


Evaluador._equipo_rapido = _equipo_rapido_impl


def _bono_escudos(pres):
    # de cada tipo de escudo vale el mayor; los tipos distintos se suman (normal + magma)
    escudo = max((p[3] for p in pres), default=0.0) + max((p[5] for p in pres), default=0.0)
    if not escudo:
        return 0.0
    extra = 0.0
    for p in pres:
        if p[4]:
            parte, hp = p[4]
            extra += p[2] * parte * escudo / hp
    return extra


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




def buscar_campeon(nombre, campeones, heroes_raw=None):
    """Busca un campeón por nombre aproximado: exacto, contenido o parecido (erratas, nombre corto)."""
    import difflib
    from .config import normalizar
    if heroes_raw is not None:
        nombres = {normalizar(h.get("name") or ""): h for h in heroes_raw}
    else:
        # con varias copias del mismo campeón, la más trabajada: más piezas, estrellas, nivel y VEL
        def peso(c):
            return (len(c.ids_artefactos), c.estrellas, c.nivel, c.stats.get("VEL", 0))
        nombres = {}
        for c in campeones:
            k = normalizar(c.nombre)
            if k not in nombres or peso(c) > peso(nombres[k]):
                nombres[k] = c
    q = normalizar(nombre)
    if not q:
        return None
    if q in nombres:
        return nombres[q]
    cont = [k for k in nombres if q in k]
    if cont:
        return nombres[min(cont, key=len)]
    # por palabras: "Wixmel" ~ "Vault Keeper Wixwell", "Lamatsu" ~ "Authoratrix Lamasu"
    mejor, punt = None, 0.0
    for k in nombres:
        for palabra in [k] + k.split():
            r = difflib.SequenceMatcher(None, q, palabra).ratio()
            if r > punt:
                mejor, punt = k, r
    return nombres[mejor] if mejor and punt >= 0.75 else None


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


def _cifra(x):
    x = float(x or 0)
    for lim, suf in ((1e9, " mil M"), (1e6, " M"), (1e3, " mil")):
        if x >= lim:
            return ("%.1f" % (x / lim)).replace(".", ",") + suf
    return str(int(x))


def equipos_de_batallas(cuenta, codigo, maximo=3):
    """Tus equipos de un modo según las batallas grabadas por RSL Helper: los distintos equipos completos del
    último día en que jugaste ese modo (hasta 3 en Hydra, 1 en el resto), de más a menos daño. Se ignoran los
    intentos con menos campeones (reinicios o equipos incompletos) si hay alguno completo."""
    bats = [b for b in cuenta.raw.get("_batallas_rsl") or [] if b.get("codigo") == codigo and b.get("equipo")]
    if not bats:
        return []
    bats.sort(key=lambda b: str(b.get("StartedAt") or ""), reverse=True)
    dia = str(bats[0].get("StartedAt") or "")[:10]
    del_dia = [b for b in bats if str(b.get("StartedAt") or "")[:10] == dia]
    tam = max(len(b["equipo"]) for b in del_dia)
    mejores = {}
    for b in del_dia:
        if len(b["equipo"]) < tam:
            continue
        ids = tuple(sorted(h["id"] for h in b["equipo"]))
        if ids not in mejores or (b.get("TotalDamage") or 0) > (mejores[ids].get("TotalDamage") or 0):
            mejores[ids] = b
    orden = sorted(mejores.values(), key=lambda b: -(b.get("TotalDamage") or 0))
    n = maximo if codigo.startswith("HYDRA") else 1
    return [{"ids": [h["id"] for h in b["equipo"]], "fecha": dia, "danio": b.get("TotalDamage"),
             "minimo": bool(b.get("danio_minimo"))} for b in orden[:n]]


def optimizar_formaciones(cuenta, conf, log=print):
    resultados = []
    conf._abismo_propuestos = set()   # Abyss Devourer: campeones ya propuestos en otra dificultad
    todos = cuenta.campeones
    n = conf.ajuste_int("candidatos_por_modo", 16)
    for modo in conf.modos:
        camps = [c for c in todos if c.faccion == modo["faccion"]] if modo.get("faccion") else todos
        # Los equipos tuyos se buscan entre todos; las propuestas y sustituciones, solo entre campeones equipados
        # (un campeón sin piezas no rinde como dicen sus habilidades: falsos positivos como Brogni sin equipo)
        camps_todos = camps
        min_piezas = conf.ajuste_int("piezas_minimas_propuesta", 6)
        principales = ("Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots")
        camps = [c for c in camps if sum(1 for i in c.ids_artefactos if i in cuenta.artefactos
                                         and cuenta.artefactos[i].get("kind") in principales) >= min_piezas
                 and not getattr(c, "rebalanceo", None)]   # habilidades desfasadas: no se proponen
        if not modo["activo"]:
            continue
        if not modo.get("auto"):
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
        elif modo["tipo"] in ("PAREJAS", "AFINIDAD"):
            resultados.extend(_parejas_por_afinidad(conf, modo, camps, n))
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
            tuyos = []   # (etiqueta, campeones, avisos)
            fijo = conf.fijos.get(modo["codigo"])
            if fijo:
                from .config import nombre_coincide
                eq, no_encontrados, aprox = [], [], []
                for nom in fijo:
                    c = buscar_campeon(nom, camps_todos)
                    if c:
                        eq.append(c)
                        if not nombre_coincide(nom, c.nombre):
                            aprox.append("«%s» → %s" % (nom, c.nombre))
                    else:
                        fuera = buscar_campeon(nom, [], cuenta.raw.get("heroes", []))
                        no_encontrados.append(nom + (" (está en el almacén o por debajo del nivel mínimo)" if fuera else ""))
                avisos = []
                if no_encontrados:
                    avisos.append("No encontrados en la cuenta: " + ", ".join(no_encontrados)
                                  + " (revisa el nombre en Equipos_Fijos)")
                if aprox:
                    avisos.append("Nombres interpretados (corrígelos en Equipos_Fijos si no son): " + ", ".join(aprox))
                tuyos.append(("TU EQUIPO (Equipos_Fijos)", eq, avisos))
            else:
                por_id = {c.id: c for c in camps_todos}
                for b in equipos_de_batallas(cuenta, modo["codigo"]):
                    eq = [por_id[i] for i in b["ids"] if i in por_id]
                    fuera = len(b["ids"]) - len(eq)
                    if modo["tipo"] == "GRANJA":   # los de nivel bajo son los que estabas subiendo
                        avisos = ["+ %d campeón(es) subiendo de nivel" % fuera] if fuera else []
                    else:
                        avisos = ["%d del equipo están en el almacén o por debajo del nivel mínimo" % fuera] if fuera else []
                    if b.get("minimo"):
                        avisos = avisos + ["RSL Helper deja de contar el daño tras 16 cabezas: el real es mayor. "
                                           "Apúntalo en Batallas_Manuales"]
                    tuyos.append(("TU EQUIPO (batalla del %s%s)" % (b["fecha"], ", %s%s de daño" % (
                        "al menos " if b.get("minimo") else "", _cifra(b["danio"])) if b["danio"] else ""), eq, avisos))
            if tuyos:
                record = 0
                for etiqueta, eq, avisos in tuyos:
                    # mejor resultado real (batallas grabadas o anotadas a mano) de ESE equipo en ese modo
                    ids = {c.id for c in eq}
                    real = max([b.get("TotalDamage") or 0 for b in cuenta.raw.get("_batallas_rsl") or []
                                if b.get("codigo") == modo["codigo"] and b.get("equipo")
                                and {h.get("id") for h in b["equipo"]} == ids] + [0])
                    record = max(record, real)
                    if real and "de daño" not in etiqueta:
                        etiqueta += " · récord real %s de daño" % _cifra(real)
                    r = _resultado(modo, modo["nombre"] + " — " + etiqueta, eq, ev)
                    r["fijo"] = True
                    r["puntuacion_actual"], r["sustituciones"] = sustituciones(ev, eq, camps)
                    r["detalle"]["faltan"][:0] = avisos
                    resultados.append(r)
                prop = mejor_equipo(ev, camps, modo["tamano"], n)
                if prop:
                    rp = _resultado(modo, modo["nombre"] + (" — propuesta alternativa (teórica, sin probar)" if record
                                                             else " — propuesta alternativa"), prop, ev)
                    rp["alternativa"] = True
                    if record:
                        rp["detalle"]["faltan"].insert(0, "Puntuación teórica de la app: NO es comparable con el "
                                                          "resultado real de tu equipo (%s de daño). Manda tu equipo; "
                                                          "esta solo sirve para experimentar." % _cifra(record))
                    resultados.append(rp)
                continue
            veces = conf.ajuste_int("equipos_hydra", 1) if modo["codigo"].startswith("HYDRA") else 1
            if modo["tipo"] == "GRANJA":
                veces = 2   # dos opciones de granja, con campeones distintos
            usados = set()
            for k in range(max(1, veces)):
                pool = [c for c in camps if c.id not in usados]
                eq = mejor_equipo(ev, pool, modo["tamano"], n)
                if not eq:
                    break
                usados.update(c.id for c in eq)
                nombre = modo["nombre"] + (" — equipo %d" % (k + 1) if veces > 1 else "")
                if modo["tipo"] == "GRANJA":
                    nombre = modo["nombre"] + " — opción %d (+ %d huecos para subir de nivel)" % (
                        k + 1, max(0, 5 - modo["tamano"]))
                resultados.append(_resultado(modo, nombre, eq, ev))
    return resultados


AFINIDADES = {"force": "Fuerza", "magic": "Magia", "spirit": "Espíritu", "void": "Vacío"}


def _parejas_por_afinidad(conf, modo, camps, n):
    """Abyss Devourer. El escudo (20 % de la VIDA del jefe, se renueva cada 5 turnos) sale de una afinidad al azar y
    quien no coincide hace la mitad de daño, sus perjuicios se vuelven mejoras del jefe y no activa reliquias. Con 2
    campeones, dos afinidades distintas dan un 50 % de que uno coincida (HellHades recomienda mezclar). Varias parejas
    sin repetir campeón: cada uno vale una vez por rotación (Ajustes → abismo_usados)."""
    from .config import nombre_en
    usados = [x.strip() for x in str(conf.ajustes.get("abismo_usados") or "").split(";") if x.strip()]
    # bloqueo por rotación: lo que ya propuso una dificultad más alta no se repite en las siguientes
    ocupados = conf.__dict__.setdefault("_abismo_propuestos", set())
    libres = [c for c in camps if not nombre_en(c.nombre, usados) and c.id not in ocupados]
    veces = max(1, conf.ajuste_int("equipos_abismo", 3))
    if len(libres) < 2:
        return []
    ev = Evaluador(conf, modo, libres)
    ya, out = set(), []
    for k in range(veces):
        pool = [c for c in libres if c.id not in ya]
        cand = _preseleccion(ev, pool, max(30, min(n, 60)))
        mejor, mejor_p = None, -1e9
        for a_, b_ in combinations(cand, 2):
            if a_.afinidad == b_.afinidad:
                continue
            p = ev.equipo((a_, b_))
            if p > mejor_p:
                mejor, mejor_p = [a_, b_], p
        if not mejor:
            break
        ya.update(c.id for c in mejor)
        ocupados.update(c.id for c in mejor)
        afs = " + ".join(AFINIDADES.get(c.afinidad, c.afinidad) for c in mejor)
        r = _resultado(modo, "%s — pareja %d (%s)" % (modo["nombre"], k + 1, afs), mejor, ev)
        if k == 0:
            r["detalle"]["faltan"].append(
                "Afinidades distintas: uno de los dos coincide con el escudo la mitad de las veces. Mira el escudo antes "
                "de curar o meter perjuicios con el que no coincide (se vuelven mejoras del jefe). Cada campeón vale una "
                "vez por rotación: apúntalo en Ajustes → abismo_usados. No gastes los mejores en Fácil (HellHades)")
            if usados:
                r["detalle"]["faltan"].append("Excluidos por usados en esta rotación (abismo_usados): %d" % len(usados))
        out.append(r)
    return out


def _resultado(modo, nombre, eq, ev, faccion=None):
    eq = orden_en_equipo(eq or [])
    return {"modo": modo, "nombre": nombre, "faccion": faccion, "equipo": eq,
            "detalle": ev.equipo(eq, detalle=True) if eq else {"total": 0, "faltan": ["sin campeones"],
                                                                "efectos": [], "danio": 0, "multiplicador": 1,
                                                                "superv": 0, "util": 0, "penal": 0}}

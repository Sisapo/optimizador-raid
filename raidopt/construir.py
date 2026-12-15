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


def construir(cuenta, conf, formaciones, ancho=500, por_ranura=25):
    """Lista de planes, uno por fila de la hoja Construir."""
    from .config import nombre_en
    planes = []
    for fila in getattr(conf, "construir", []):
        nombre, objetivo, minimos, no_tocar = fila["campeon"], fila["objetivo"], _minimos(fila["minimos"]), fila["no_tocar"]
        c = next((x for x in cuenta.campeones if nombre_en(x.nombre, [nombre])), None)
        if not c:
            planes.append({"fila": fila, "error": "No está en la cuenta (o está en el almacén / por debajo del nivel mínimo)"})
            continue
        # piezas que no se tocan: las de los campeones de esos modos (equipo propuesto o fijado) o con esos nombres
        intocables = set()
        for cod in no_tocar:
            for f in formaciones:
                if f["modo"]["codigo"].upper() == cod.upper() and (f.get("fijo") or not any(
                        g.get("fijo") for g in formaciones if g["modo"]["codigo"] == f["modo"]["codigo"])):
                    intocables.update(x.id for x in f["equipo"])
            intocables.update(x.id for x in cuenta.campeones if nombre_en(x.nombre, [cod]))
        intocables.discard(c.id)
        pesos = {s: 1.0 / (i + 1) for i, s in enumerate([x for x in objetivo if x in STATS])} or {"HP": 1.0}
        base = c.base

        def valor(st):
            v = sum(w * (st[s] / max(1.0, base[s]) * 100 if s in ("HP", "ATQ", "DEF") else st[s])
                    for s, w in pesos.items())
            return v - sum(max(0, m - st[s]) * 50 for s, m in minimos.items())

        cand = {r: [] for r in RANURAS}
        for a in cuenta.artefactos.values():
            if a.get("kind") not in cand or a.get("_portador") in intocables:
                continue
            if a["kind"] in ACCESORIOS and a.get("requiredFraction") not in (None, c.faccion):
                continue
            cand[a["kind"]].append(a)

        def punt(a):
            v = vector_artefacto(a, base)
            return sum(w * (v[s] / max(1.0, base[s]) * 100 if s in ("HP", "ATQ", "DEF") else v[s] * 3)
                       for s, w in pesos.items()) + sum(v[s] * 2 for s in minimos)

        for r in cand:
            cand[r] = sorted(cand[r], key=punt, reverse=True)[:por_ranura]
        haz = [([], dict(base))]
        for r in RANURAS:
            nuevo = []
            for el, st in haz:
                for a in cand[r] or [None]:
                    if a is None:
                        nuevo.append((el, st))
                        continue
                    v = vector_artefacto(a, base)
                    nuevo.append((el + [a], {s: st[s] + v[s] for s in st}))
            nuevo.sort(key=lambda x: -valor(x[1]))
            haz = nuevo[:ancho]
        mejor = None
        for el, _ in haz:
            st, _ = stats_con_artefactos(base, el, cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
            st = c.con_ajuste(st)
            if mejor is None or valor(st) > valor(mejor[1]):
                mejor = (el, st)
        actuales = {cuenta.artefactos[i]["kind"]: cuenta.artefactos[i] for i in c.ids_artefactos if i in cuenta.artefactos}
        cumple = all(mejor[1][s] >= m for s, m in minimos.items()) if mejor else False
        planes.append({"fila": fila, "campeon": c, "piezas": mejor[0] if mejor else [], "stats": mejor[1] if mejor else {},
                       "antes": dict(c.stats), "actuales": actuales, "cumple": cumple, "minimos": minimos})
    return planes

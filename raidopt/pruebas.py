"""Campo de Pruebas (Champion Proving Grounds, actualización 11.70, agosto de 2026).

Cómo funciona (guía de HellHades, datos del servidor de pruebas):
  · Rotaciones de unas 4 semanas con 27 fases: 9 combinaciones de DOS jefes que ya existen (Diablo de Arena, Rey
    Escarabajo, Gemelos de Hierro, Grifo, Bommal, Hada Oscura…), repetidas 3 veces con más dificultad.
  · La puntuación depende sobre todo de lo rápido que caen los jefes y de los campeones que lleves: los del grupo
    PRINCIPAL de la rotación multiplican x9, los del SECUNDARIO x1,5 (el secundario es el principal de la rotación
    anterior) y el resto no multiplican.
Los grupos y los jefes de cada rotación no están en los datos del juego que trae RSL Helper, así que los apuntas tú
en la hoja Campo_Pruebas de tu configuración. La app busca, para cada pareja de jefes, el equipo de tu cuenta con
más campeones de los grupos que sobreviva y pegue (mismos requisitos que la app usa para esos jefes en sus modos).
"""
from .config import normalizar

MULT = {"PRINCIPAL": 9.0, "SECUNDARIO": 1.5}
# nombre del jefe (inglés o castellano) → código del modo de la app con sus requisitos
JEFES = [
    (("sand devil", "diablo de arena", "necropolis"), "SAND_DEVIL_25"),
    (("scarab", "escarabajo", "borgoth"), "DT_BORGOTH"),
    (("griffin", "grifo", "grythion"), "DT_GRYTHION"),
    (("bommal", "cuernoatroz"), "DT_BOMMAL"),
    (("dark fae", "hada oscura", "astranyx"), "DT_ASTRANYX"),
    (("iron twins", "gemelos"), "GEMELOS_HIERRO"),
    (("frost spider", "arana de escarcha", "sorath"), "DT_SORATH"),
    (("magma dragon", "dragon de magma", "kuldath"), "DT_KULDATH"),
    (("eternal dragon", "dragon eterno", "iragoth"), "DT_IRAGOTH"),
    (("nether spider", "arana abisal", "agreth"), "DT_AGRETH"),
    (("fire knight", "caballero de fuego"), "CABALLERO_FUEGO"),
    (("ice golem", "golem"), "GOLEM_HIELO"),
    (("dragon",), "DRAGON"),
    (("spider", "arana"), "ARANA"),
    (("minotaur", "minotauro"), "MINOTAURO_15"),
    (("shogun",), "SHOGUN_25"),
]


def modo_de_jefe(nombre, conf):
    n = normalizar(nombre)
    modos = {m["codigo"].upper(): m for m in conf.modos}
    for claves, cod in JEFES:
        if any(normalizar(k) in n for k in claves) and cod in modos:
            return modos[cod]
    for m in conf.modos:   # por el nombre del modo
        if n and n in normalizar(m["nombre"]):
            return m
    return None


def analizar(cuenta, conf, log=print):
    cp = getattr(conf, "campo_pruebas", None)
    if not cp or not (cp["principal"] or cp["secundario"]) or not cp["jefes"]:
        return None
    from .equipos import Evaluador, buscar_campeon
    mult = {}
    no_tiene = []
    for grupo in ("PRINCIPAL", "SECUNDARIO"):
        for n in cp[grupo.lower()]:
            c = buscar_campeon(n, cuenta.campeones)
            if c is None:
                no_tiene.append((grupo, n))
            elif mult.get(c.id, 0) < MULT[grupo]:
                mult[c.id] = MULT[grupo]
    por_id = {c.id: c for c in cuenta.campeones}
    resultados = []
    for j1, j2 in cp["jefes"]:
        modos = [m for m in (modo_de_jefe(j1, conf), modo_de_jefe(j2, conf)) if m]
        if not modos:
            resultados.append({"jefes": (j1, j2), "error": "No reconozco esos jefes"})
            continue
        evs = [Evaluador(conf, m, cuenta.campeones) for m in modos]
        tam = 5

        def base(eq):
            return sum(ev.equipo(eq) for ev in evs) / len(evs)

        # candidatos: los de los grupos + los 40 mejores sin multiplicador para esos jefes
        resto = sorted((c for c in cuenta.campeones if c.id not in mult),
                       key=lambda c: -sum(ev.equipo([c]) for ev in evs))[:40]
        cands = [por_id[i] for i in mult] + resto

        def haz(clave, ancho=200):
            estados = [[]]
            for _ in range(tam):
                nuevos, vistos = [], set()
                for e in estados:
                    ids = {c.id for c in e}
                    for c in cands:
                        if c.id in ids:
                            continue
                        k = frozenset(ids | {c.id})
                        if k not in vistos:
                            vistos.add(k)
                            nuevos.append(e + [c])
                nuevos.sort(key=clave, reverse=True)
                estados = nuevos[:ancho]
            return estados

        ref = haz(base)[0]
        r_base = max(base(ref), 1e-9)
        # con multiplicadores: que aguante y pegue al menos el 60 % del mejor equipo sin ellos
        opciones = haz(lambda e: (base(e) >= 0.6 * r_base if len(e) == tam else True,
                                  sum(mult.get(c.id, 1.0) for c in e) + base(e) / r_base))
        mejor = next((e for e in opciones if base(e) >= 0.6 * r_base), ref)
        faltan = []
        for ev in evs:
            d = ev.equipo(mejor, detalle=True)
            faltan += [x for x in d.get("faltan", []) if x not in faltan]
        resultados.append({"jefes": (j1, j2), "modos": [m["nombre"] for m in modos], "equipo": mejor,
                           "mult": {c.id: mult.get(c.id, 1.0) for c in mejor}, "ratio": base(mejor) / r_base,
                           "referencia": ref, "faltan": faltan})
    log("  Campo de Pruebas: %d parejas de jefes; %d campeones de los grupos en tu cuenta, %d que no tienes" % (
        len(cp["jefes"]), len(mult), len(no_tiene)))
    return {"resultados": resultados, "mult": mult, "no_tiene": no_tiene,
            "grupos": {"PRINCIPAL": cp["principal"], "SECUNDARIO": cp["secundario"]}}

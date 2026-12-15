"""Datos de juego de campeones que faltan en rslSim.dat de RSL Helper (archivo de febrero de 2026).

RSL Helper lee bien la cuenta (campeones, equipo, stats totales), pero su archivo de datos del juego no se ha
actualizado desde febrero de 2026: los campeones publicados después no tienen habilidades y la app no podía
evaluarlos. Aquí están, escritos a mano, en el mismo formato que rslSim.dat, para que entren por el mismo camino.

Fuentes (consultadas el 15/12/2026): gestal.gg (stats base y multiplicadores de Pelops), ayumilove.net
(habilidades y multiplicadores del resto) y hellhades.com (comprobación de los kits). Las stats base de los
demás se calculan con las stats totales que guarda RSL Helper (ver base_desde_totales).

Cómo añadir uno: una entrada en CAMPEONES con el nombre exacto del juego en inglés. Cada habilidad es
(nombre, enfriamiento, [efectos], [mejoras]). Efectos:
  ("D", "multiplicador", objetivo, golpes)       daño
  ("B", estado, objetivo, "multiplicador"|None)  mejora (estado = TypeId del juego, ver enums.STATUSEFFECTTYPEID)
  ("X", estado, objetivo, resistible)            perjuicio
  ("E", tipo_efecto, objetivo)                    otro efecto (enums.EFFECTKINDID: 4001 subir TM, 4003 limpiar…)
Objetivos: 0 un enemigo · 8 todos los enemigos · 7 todos los aliados · 4 él mismo · 2 un aliado · 9 aliados muertos
Mejoras: ("dano", 0.10) · ("cd", 1) · ("prob", 0.10) (libros de habilidad).
"""
Q = 2 ** 32

# Estados que no están en las tablas del juego de febrero (TypeId propios de la app, por encima de 9000)
MAGMA = 9001          # Escudo de magma: no es el mismo tipo que el Escudo normal (280), así que se suma aparte
FERVOR = 9002
STRENGTHEN = 511      # Fortalecer = Reducción de daño recibido 25 %
WEAKEN = 351          # Debilitar 15 % (25 % en el juego: misma etiqueta)
LEECH = 460
TRUE_FEAR = 491
PERFECT_VEIL = 481
SHATTER = 9003
FATIGUE = 9004
HEX = 9005
TAUNT = 780

CAMPEONES = {
    "Pelops the Victor": {
        "base6": {"HP": 22800, "ATK": 749, "DEF": 1310, "SPD": 97, "CR": 15, "CD": 50, "RES": 50, "ACC": 10},
        "skills": [
            ("Triumphant Blow", 0, [("D", "0.25*HP", 0, 1), ("X", 131, 0, True)],
             [("dano", 0.10), ("prob", 0.10), ("dano", 0.15), ("prob", 0.15)]),
            ("Gorgoa's Bane", 4, [("D", "0.4*HP", 0, 1), ("E", 5002, 0), ("X", 10, 0, True)],
             [("dano", 0.10), ("dano", 0.10), ("cd", 1)]),
            # Escudo de magma = 30 % de su VIDA (+10 % y +10 % con libros); Burla para él
            ("Victor's Bounty", 4, [("B", 121, 7, None), ("B", MAGMA, 7, "0.3*HP"), ("B", TAUNT, 4, None),
                                    ("B", 510, 7, None)],
             [("escudo", 0.10), ("escudo", 0.10), ("cd", 1)]),
            ("Master of Games", 0, [("X", 470, 0, True), ("X", 630, 0, True)], []),
        ],
    },
    "Tartarus the Oarsman": {
        "skills": [
            ("Oar Pummel", 0, [("D", "3.7*DEF", 0, 1), ("X", 10, 0, True)],
             [("dano", 0.10), ("dano", 0.10), ("prob", 0.10), ("prob", 0.15)]),
            ("Deemed Unworthy", 5, [("B", 141, 7, None), ("B", TAUNT, 4, None), ("D", "4.5*DEF", 0, 1)],
             [("dano", 0.10), ("dano", 0.10), ("cd", 1), ("cd", 1)]),
            ("Unfit to Live", 5, [("D", "4*DEF", 0, 1), ("E", 4007, 4)], [("dano", 0.10), ("dano", 0.10), ("cd", 1)]),
        ],
    },
    "Valeria": {
        "skills": [
            ("Nimble Swordswoman", 0, [("D", "2.7*ATK", 0, 2), ("B", 161, 7, None)], [("dano", 0.10), ("dano", 0.10)]),
            ("Beguiling Skill", 5, [("E", 5004, 8), ("E", 5001, 8), ("X", 171, 8, True)],
             [("prob", 0.10), ("prob", 0.15), ("cd", 1), ("cd", 1)]),
            ("Selfless Love", 6, [("E", 4003, 2), ("B", SHATTER, 2, None), ("E", 4001, 2)],
             [("cd", 1), ("cd", 1), ("cd", 1)]),
        ],
    },
    "Varkos Headsplitter": {
        "skills": [
            ("Hulking Killer", 0, [("D", "2*DEF", 0, 2)], [("dano", 0.10), ("dano", 0.10), ("dano", 0.10)]),
            ("Murderous Fighter", 4, [("D", "2.8*DEF", 0, 2), ("E", 4006, 0)],
             [("dano", 0.10), ("dano", 0.10), ("dano", 0.10), ("cd", 1)]),
            ("Brutish Dominance", 6, [("B", 141, 4, None), ("B", 50, 4, None), ("B", SHATTER, 4, None),
                                      ("E", 4007, 4)], [("cd", 1), ("cd", 1)]),
        ],
    },
    "Dorothy Gale": {
        "skills": [
            ("Emerald Blast", 0, [("D", "6*ATK", 0, 1), ("E", 5003, 0), ("X", WEAKEN, 0, True)],
             [("dano", 0.10), ("prob", 0.10), ("prob", 0.15)]),
            ("Windstorm", 5, [("X", 151, 8, True), ("X", 231, 8, True)], [("prob", 0.10), ("prob", 0.15), ("cd", 1), ("cd", 1)]),
            ("Furious Tornado", 6, [("D", "6.5*ATK", 8, 1), ("E", 5002, 8), ("X", 10, 8, True)], []),
        ],
    },
    "Khamir Scald-eye": {
        "skills": [
            ("Dark Restoration", 0, [("D", "5.5*ATK", 0, 2), ("E", 1000, 7)],
             [("dano", 0.05), ("dano", 0.05), ("dano", 0.05), ("dano", 0.05)]),
            ("Gloom-Powered", 5, [("E", 4001, 7), ("B", 121, 7, None), ("B", 161, 7, None)], [("cd", 1), ("cd", 1)]),
            ("Death Is Weakness", 6, [("E", 0, 9), ("B", 141, 7, None), ("B", STRENGTHEN, 7, None)], [("cd", 1), ("cd", 1)]),
        ],
    },
    "Mavara the Web Diviner": {
        "skills": [
            ("Strike on My Mark", 0, [("D", "5*ATK", 0, 1), ("B", FERVOR, 2, None), ("E", 4006, 0)],
             [("dano", 0.05), ("dano", 0.05), ("dano", 0.05), ("dano", 0.05)]),
            ("Nexus of Silk", 5, [("B", STRENGTHEN, 7, None), ("B", 711, 7, None)], [("cd", 1), ("cd", 1)]),
            ("The Webs Whisper", 5, [("E", 0, 9), ("B", PERFECT_VEIL, 7, None), ("B", 320, 4, None)], [("cd", 1), ("cd", 1)]),
        ],
    },
    "Solanar the Gleaming": {
        "skills": [
            ("Solar Surge", 0, [("D", "2.5*ATK", 8, 1), ("X", FATIGUE, 8, True)],
             [("dano", 0.10), ("prob", 0.10), ("dano", 0.10), ("prob", 0.10)]),
            ("Blazing Force", 4, [("D", "6*ATK", 0, 1)], [("dano", 0.10), ("dano", 0.10), ("cd", 1)]),
            ("Unfettered Radiance", 4, [("E", 5002, 0), ("E", 5001, 0), ("D", "6*ATK", 0, 1)],
             [("dano", 0.10), ("dano", 0.10), ("dano", 0.20)]),
        ],
    },
    "The Cowardly Lion": {
        "skills": [
            ("Leonine Pounce", 0, [("D", "1.3*DEF", 0, 3), ("E", 5001, 0)], [("dano", 0.10), ("dano", 0.10), ("dano", 0.10)]),
            ("Primal Roar", 4, [("B", 141, 7, None), ("B", FERVOR, 7, None), ("D", "4*DEF", 8, 1), ("X", TRUE_FEAR, 8, True)],
             [("dano", 0.10), ("dano", 0.10), ("prob", 0.10), ("prob", 0.15), ("cd", 1)]),
            ("Strength in the Pack", 5, [("B", 50, 7, None), ("B", 411, 7, None)], [("cd", 1), ("cd", 1)]),
        ],
    },
    "The Scarecrow": {
        "skills": [
            ("Crow Hunter", 0, [("D", "2.85*ATK", 0, 2), ("X", 721, 0, True), ("X", 231, 0, True)],
             [("dano", 0.05), ("dano", 0.05), ("prob", 0.10), ("prob", 0.15)]),
            ("Smart Thinking", 5, [("E", 4009, 7), ("B", 711, 7, None), ("B", 221, 7, None)], [("cd", 1), ("cd", 1)]),
            ("All Stitched Up", 6, [("E", 0, 9), ("B", 60, 2, None), ("B", STRENGTHEN, 7, None)], [("cd", 1), ("cd", 1)]),
            ("True Brains", 4, [("E", 4003, 7)], [("cd", 1)]),
        ],
    },
    "Theimios the Everdrinker": {
        "skills": [
            ("Don't Be Boring!", 0, [("D", "1.8*ATK", 8, 2), ("X", 40, 8, True)], [("dano", 0.10), ("prob", 0.10), ("prob", 0.15)]),
            ("What's Your Poison?", 5, [("D", "5*ATK", 8, 1), ("E", 5003, 8), ("X", 80, 8, True), ("B", 280, 4, "0.1*HP")],
             [("dano", 0.10), ("prob", 0.10), ("prob", 0.15), ("cd", 1), ("cd", 1)]),
            ("Potent Libation", 6, [("B", 221, 7, None), ("B", PERFECT_VEIL, 7, None), ("E", 4007, 4)], [("cd", 1), ("cd", 1)]),
        ],
    },
    "Vallaryn the Equalizer": {
        "skills": [
            ("Violent Harmony", 0, [("D", "1.9*ATK", 0, 2), ("X", 70, 0, True)],
             [("dano", 0.05), ("dano", 0.05), ("prob", 0.10), ("prob", 0.15)]),
            ("Precise Intervention", 4, [("D", "3.9*ATK", 8, 1), ("X", WEAKEN, 8, True), ("X", LEECH, 8, True)],
             [("dano", 0.10), ("dano", 0.10), ("prob", 0.10), ("prob", 0.15), ("cd", 1)]),
            ("Outcome Assured", 5, [("E", 4003, 4), ("D", "2.8*ATK", 0, 2)], [("dano", 0.10), ("dano", 0.10), ("cd", 1)]),
        ],
    },
    "Lionsguard Galatea": {
        "skills": [
            ("Pride Strike", 0, [("D", "1*ATK", 0, 1), ("E", 5001, 0)], [("dano", 0.05), ("dano", 0.05), ("dano", 0.10)]),
            ("Apex Slice", 5, [("D", "1*ATK", 0, 1), ("X", 360, 0, False), ("E", 4001, 4)],
             [("dano", 0.10), ("dano", 0.10), ("cd", 1), ("cd", 1)]),
            ("Aspirant of Theosomi", 6, [("D", "1*ATK", 8, 1)], [("dano", 0.10), ("dano", 0.10), ("cd", 1), ("cd", 1)]),
        ],
        "nota": "ayumilove no da los multiplicadores de Galatea: el daño es solo orientativo",
    },
    "Stonebound Thisbe": {
        "skills": [
            ("Eyes of Granite", 0, [("D", "4.95*ATK", 0, 1), ("X", 131, 0, True), ("E", 5001, 0)],
             [("dano", 0.10), ("dano", 0.10), ("prob", 0.10), ("prob", 0.15)]),
            ("Fangs of Quarts", 5, [("D", "4.6*ATK", 8, 1), ("X", HEX, 8, True), ("X", 110, 8, True)],
             [("dano", 0.20), ("prob", 0.10), ("prob", 0.15), ("cd", 1), ("cd", 1)]),
            ("Heart of Flint", 5, [("E", 1000, 7), ("E", 4010, 7), ("E", 4001, 7)], [("cura", 0.05), ("cura", 0.05), ("cd", 1), ("cd", 1)]),
        ],
    },
    "Horned Viper": {
        "skills": [
            ("Viper's Bite", 0, [("D", "5*ATK", 0, 1), ("E", 4003, 2)], [("dano", 0.05), ("dano", 0.05), ("prob", 0.10), ("prob", 0.10)]),
            ("Below the Belt", 5, [("D", "3.5*ATK", 0, 2), ("X", 40, 0, True), ("X", 230, 0, True), ("B", 280, 4, "0.2*HP")],
             [("dano", 0.05), ("dano", 0.05), ("prob", 0.10), ("prob", 0.15), ("cd", 1), ("cd", 1)]),
            ("Warrior Society", 4, [("B", 100, 7, None), ("B", 220, 7, None)], [("cd", 1), ("cd", 1)]),
        ],
    },
}

TIPO_MEJORA = {"dano": 0, "prob": 1, "cd": 3, "escudo": 5, "cura": 2}


def _efecto(i, e):
    tipo = e[0]
    base = {"Id": i, "Count": 1, "TargetParams": {"TargetType": e[2]}}
    if tipo == "D":
        base.update({"KindId": 6000, "Count": int(e[3] or 1), "MultiplierFormula": e[1],
                     "DamageParams": {"IsFixed": 0}})
    elif tipo == "B":
        base.update({"KindId": 4000, "ApplyStatusEffectParams": {"StatusEffectInfos": [{"TypeId": e[1], "Duration": 2}]}})
        if e[3]:
            base["MultiplierFormula"] = e[3]
    elif tipo == "X":
        inf = {"TypeId": e[1], "Duration": 2}
        if not e[3]:
            inf["ApplyMode"] = 0
        base.update({"KindId": 5000, "ApplyStatusEffectParams": {"StatusEffectInfos": [inf]}})
    else:
        base.update({"KindId": e[1]})
    return base


def tipos_sim(nombre, type_id):
    """(HeroType, [SkillType]) en formato rslSim.dat para un campeón de CAMPEONES, o None."""
    spec = CAMPEONES.get(nombre)
    if not spec:
        return None
    skills, ids = [], []
    for k, (n, cd, efs, mejoras) in enumerate(spec["skills"], 1):
        sid = 900000000 + type_id * 10 + k
        ids.append(sid)
        skills.append({"Id": sid, "Name": {"DefaultValue": n}, "Cooldown": cd,
                       "Effects": [_efecto(sid * 10 + j, e) for j, e in enumerate(efs)],
                       "SkillLevelBonuses": [{"SkillBonusType": TIPO_MEJORA.get(t, 0), "Value": round(v * Q)}
                                             for t, v in mejoras]})
    heroe = {"Id": type_id, "Name": {"DefaultValue": nombre}, "_extra": True,
             "Forms": [{"SkillTypeIds": ids, "BaseStats": {}}]}
    return heroe, skills


def base_desde_totales(c, arts, sets):
    """Stats base aproximadas de un campeón sin datos del juego, a partir del TOTAL que guarda RSL Helper.

    Si lleva equipo, RSL Helper suele guardar el total con equipo: se restan las piezas y los bonos de set
    (total = base x (1 + % de piezas y sets) + planos). Si no lleva, el total es la ficha sin equipo. La
    calibración posterior de la app corrige lo que falta (Gran Salón, maestrías…)."""
    from .modelo import STAT_RAID, pct, ACCESORIOS
    tot = {"HP": c.get("HP") or 0, "ATQ": c.get("ATK") or 0, "DEF": c.get("DEF") or 0, "VEL": c.get("SPD") or 0,
           "RES": c.get("RES") or 0, "PREC": c.get("ACC") or 0, "PCRIT": c.get("CritRate") or 0,
           "DCRIT": c.get("CritDamage") or 0}
    plano = dict.fromkeys(tot, 0.0)
    porc = {"HP": 0.0, "ATQ": 0.0, "DEF": 0.0, "VEL": 0.0}

    def sumar(kind, absoluto, v, es_pct_base=True):
        s_ = STAT_RAID.get(kind)
        if not s_:
            return
        if s_ in porc and not absoluto:
            porc[s_] += pct(v) / 100.0
        elif s_ in ("PCRIT", "DCRIT"):
            plano[s_] += pct(v)
        else:
            plano[s_] += v

    piezas = {}
    for a in arts:
        for b in [a.get("primaryBonus"), a.get("ascendBonus")] + list(a.get("secondaryBonuses") or []):
            if b:
                sumar(b.get("kind"), b.get("isAbsolute", True), float(b.get("value") or 0) + float(b.get("enhancement") or 0))
        sk = a.get("setKind")
        info = (sets or {}).get(str(sk)) or {}
        if sk and (a.get("kind") not in ACCESORIOS or info.get("variable")):
            piezas[str(sk)] = piezas.get(str(sk), 0) + 1
    for sk, n in piezas.items():
        info = (sets or {}).get(sk) or {}
        if info.get("variable"):
            tramo = [v for v in info["variable"] if v.get("piezas", 0) <= n]
            bonos = max(tramo, key=lambda v: v["piezas"])["statBonuses"] if tramo else []
            veces = 1
        else:
            bonos = info.get("statBonuses") or []
            veces = n // max(1, int(info.get("artifactCount") or 2))
        for _ in range(veces):
            for b in bonos:
                sumar(b.get("kind"), b.get("absolute", False), b.get("value", 0))
    if arts:
        b = {s_: (tot[s_] - plano[s_]) / (1 + porc.get(s_, 0.0)) for s_ in tot}
    else:
        b = dict(tot)
    return {"health": round(b["HP"]), "attack": round(b["ATQ"]), "defense": round(b["DEF"]), "speed": b["VEL"],
            "resistance": b["RES"], "accuracy": b["PREC"], "criticalChance": b["PCRIT"],
            "criticalDamage": b["DCRIT"]}

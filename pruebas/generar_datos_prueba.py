"""Genera una cuenta FICTICIA con el mismo formato que Raid Toolkit para probar el programa
sin tener el juego abierto:  python pruebas/generar_datos_prueba.py  y luego  python optimizador.py analizar
(sobrescribe la carpeta datos: no lo ejecutes si ya tienes tus datos reales extraídos)."""
import json
import os
import random

random.seed(7)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "datos")

FACCIONES = ["BannerLords", "HighElves", "SacredOrder", "DarkElves", "UndeadHordes", "Demonspawn", "OgrynTribes",
             "Barbarians", "Dwarves", "Samurai"]
AFIN = ["magic", "force", "spirit", "void"]
# (estado o efecto, kindId numérico, statusTypeId, a todos)
DEBUFFS = [(150, "BAJA_DEF"), (151, "BAJA_DEF"), (350, "DEBILITAR"), (131, "BAJA_ATQ"), (80, "VENENO"),
           (470, "QUEMADURA_HP"), (10, "CONTROL"), (40, "PROVOCAR"), (110, "BLOQ_BUFFS"), (71, "REDUC_CURA"),
           (171, "BAJA_VEL"), (231, "BAJA_PREC")]
BUFFS = [(100, "BLOQ_DEBUFFS"), (320, "INMORTAL"), (280, "ESCUDO"), (121, "SUBE_ATQ"), (141, "SUBE_DEF"),
         (161, "SUBE_VEL"), (310, "PROTEGER_ALIADO"), (90, "CURACION"), (60, "BLOQ_DANIO")]
INSTANT = [1000, 0, 4003, 4001, 5001, 4006, 4011, 5008, 5003]


def efecto_danio(esc, mult, n, aoe):
    return {"id": 1, "kindId": 6000, "count": n, "multiplier": "%s*%.2f" % (esc, mult),
            "targetParams": {"targetType": 8 if aoe else 0}, "damageParams": {"isFixed": False}, "chance": 1}


def efecto_estado(kind, tid, aoe):
    return {"id": 2, "kindId": kind, "count": 1, "multiplier": "", "chance": 0.75,
            "targetParams": {"targetType": (8 if kind == 5000 else 7) if aoe else (0 if kind == 5000 else 1)},
            "applyStatusEffectParams": {"statusEffectInfos": [{"typeId": tid, "duration": 2, "applyMode": 1}]}}


skill_types, hero_types, heroes, artifacts = {}, {}, [], []
sid = 1000
for h in range(45):
    tid = 100 * (h + 1) + 6
    esc = random.choice(["ATK", "ATK", "ATK", "DEF", "HP"])
    habs = []
    for k in range(3):
        sid += 1
        efs = []
        cd = 0 if k == 0 else random.choice([3, 4, 5])
        if k == 0 or random.random() < 0.7:
            efs.append(efecto_danio(esc, random.uniform(2, 6) if esc == "ATK" else random.uniform(0.2, 4),
                                    random.choice([1, 1, 2, 3]), k > 0 and random.random() < 0.4))
        for _ in range(random.choice([0, 1, 1, 2])):
            if random.random() < 0.55:
                tid_e, _n = random.choice(DEBUFFS)
                efs.append(efecto_estado(5000, tid_e, random.random() < 0.4))
            else:
                tid_e, _n = random.choice(BUFFS)
                efs.append(efecto_estado(4000, tid_e, random.random() < 0.6))
        if random.random() < 0.25:
            efs.append({"id": 3, "kindId": random.choice(INSTANT), "count": 1, "chance": 1,
                        "targetParams": {"targetType": 7}})
        skill_types[sid] = {"typeId": sid, "cooldown": cd, "name": {"localizedValue": "Habilidad %d" % (k + 1)},
                            "effects": efs, "upgrades": [{"type": "Attack", "value": 0.05}] * 3, "doesDamage": True}
        habs.append(sid)
    nombre = "Campeón %02d" % (h + 1)
    fac = FACCIONES[h % len(FACCIONES)]
    hero_types[tid] = {"typeId": tid, "name": {"localizedValue": nombre}, "faction": fac,
                       "affinity": random.choice(AFIN), "rarity": random.choice(["Epic", "Legendary", "Rare"]),
                       "forms": [{"skillTypeIds": habs}]}
    heroes.append({"id": h + 1, "typeId": tid, "grade": "Stars6", "level": 60, "inStorage": False,
                   "name": nombre, "fraction": fac, "element": hero_types[tid]["affinity"],
                   "rarity": hero_types[tid]["rarity"], "role": "Attack",
                   "health": random.randint(15000, 24000), "attack": random.randint(700, 1400),
                   "defense": random.randint(800, 1400), "speed": random.randint(90, 112), "resistance": 30,
                   "accuracy": 0, "criticalChance": 0.15, "criticalDamage": 0.5,
                   "skills": [{"typeId": s, "level": 3} for s in habs], "artifacts": []})

SETS = ["AttackSpeed", "Accuracy", "Hp", "AttackPower", "Defense", "CriticalChance", "LifeDrain", "CriticalDamage"]
PRIN = {"Weapon": ["Attack"], "Helmet": ["Health"], "Shield": ["Defense"],
        "Gloves": ["Attack", "Defense", "Health", "CriticalChance", "CriticalDamage"],
        "Chest": ["Attack", "Defense", "Health", "Accuracy", "Resistance"],
        "Boots": ["Speed", "Attack", "Defense", "Health"], "Ring": ["Attack", "Health", "Defense"],
        "Cloak": ["Attack", "Health", "Defense", "CriticalDamage"],
        "Banner": ["Attack", "Health", "Defense", "Accuracy", "Resistance"]}
SUBS = [("Speed", True, (3, 18)), ("Accuracy", True, (8, 45)), ("Resistance", True, (8, 40)),
        ("CriticalChance", True, (0.04, 0.2)), ("CriticalDamage", True, (0.04, 0.2)),
        ("Attack", False, (0.04, 0.2)), ("Health", False, (0.04, 0.2)), ("Defense", False, (0.04, 0.2))]
aid = 0
for _ in range(520):
    aid += 1
    kind = random.choice(list(PRIN))
    p = random.choice(PRIN[kind])
    absol = kind in ("Weapon", "Helmet", "Shield") or p in ("Speed", "Accuracy", "Resistance", "CriticalChance",
                                                             "CriticalDamage")
    fijos = {"Speed": 45, "Accuracy": 64, "Resistance": 64, "CriticalChance": 0.5, "CriticalDamage": 0.8}
    val = fijos[p] if p in fijos else ({"Attack": 265, "Health": 4200, "Defense": 265}[p] if absol else 0.6)
    subs = []
    for s, ab, (lo, hi) in random.sample(SUBS, 4):
        if s == p:
            continue
        subs.append({"kind": s, "isAbsolute": ab, "value": round(random.uniform(lo, hi), 3),
                     "enhancement": round(random.uniform(0, lo), 3) if random.random() < 0.3 else 0, "level": 1})
    artifacts.append({"id": aid, "kind": kind, "rank": random.choice(["Five", "Six", "Six"]),
                      "rarity": "Legendary", "level": 16, "isActivated": True,
                      "setKind": None if kind in ("Ring", "Cloak", "Banner") else random.choice(SETS),
                      "requiredFraction": random.choice(FACCIONES) if kind in ("Ring", "Cloak", "Banner") else None,
                      "primaryBonus": {"kind": p, "isAbsolute": absol, "value": val, "enhancement": 0},
                      "secondaryBonuses": subs})
# equipar parte del inventario
libres = list(artifacts)
random.shuffle(libres)
for h in heroes:
    for kind in PRIN:
        for a in libres:
            if a["kind"] == kind and a.get("_u") is None and (kind not in ("Ring", "Cloak", "Banner")
                                                              or a["requiredFraction"] == h["fraction"]):
                a["_u"] = h["id"]
                h["artifacts"].append(a["id"])
                break
for a in artifacts:
    a.pop("_u", None)

set_kinds = {
    "AttackSpeed": {"setKindId": "AttackSpeed", "artifactCount": 4, "name": {"localizedValue": "Velocidad"},
                    "statBonuses": [{"kind": "Speed", "absolute": False, "value": 0.12}]},
    "Accuracy": {"setKindId": "Accuracy", "artifactCount": 2, "name": {"localizedValue": "Precisión"},
                 "statBonuses": [{"kind": "Accuracy", "absolute": True, "value": 40}]},
    "Hp": {"setKindId": "Hp", "artifactCount": 2, "name": {"localizedValue": "Vida"},
           "statBonuses": [{"kind": "Health", "absolute": False, "value": 0.15}]},
    "AttackPower": {"setKindId": "AttackPower", "artifactCount": 2, "name": {"localizedValue": "Ofensiva"},
                    "statBonuses": [{"kind": "Attack", "absolute": False, "value": 0.15}]},
    "Defense": {"setKindId": "Defense", "artifactCount": 2, "name": {"localizedValue": "Defensa"},
                "statBonuses": [{"kind": "Defense", "absolute": False, "value": 0.15}]},
    "CriticalChance": {"setKindId": "CriticalChance", "artifactCount": 2, "name": {"localizedValue": "Prob. crítica"},
                       "statBonuses": [{"kind": "CriticalChance", "absolute": True, "value": 0.12}]},
    "CriticalDamage": {"setKindId": "CriticalDamage", "artifactCount": 2, "name": {"localizedValue": "Destrucción"},
                       "statBonuses": [{"kind": "CriticalDamage", "absolute": True, "value": 0.2}]},
    "LifeDrain": {"setKindId": "LifeDrain", "artifactCount": 4, "name": {"localizedValue": "Robo de vida"},
                  "statBonuses": []},
}
os.makedirs(OUT, exist_ok=True)
json.dump({"heroes": heroes, "artifacts": artifacts, "greatHall": {"magic": {"Accuracy": 6, "Health": 5}},
           "shards": {"Ancient": {"count": 34, "summonData": [{"rarity": "Epic", "pullCount": 12},
                                                             {"rarity": "Legendary", "pullCount": 187}]},
                      "Sacred": {"count": 3, "summonData": [{"rarity": "Legendary", "pullCount": 14}]}},
           "stagePresets": {"9003": [13, 14, 15, 16, 17, 18]},
           "_ultima_batalla": {"battleKindId": "AllianceHydra", "turnCount": 300,
                               "givenDamage": {"hydra": 3512000000, "demonLord": None}},
           "_recursos": {"energia": 412, "plata": 15300000, "gemas": 1097},
           "_extraido": "DATOS DE PRUEBA", "_cuenta": {"name": "Cuenta de prueba", "level": 90}},
          open(os.path.join(OUT, "cuenta.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"heroTypes": hero_types, "skillTypes": skill_types, "artifactData": {"setKinds": set_kinds},
           "stageData": {"stages": {"9003": {"stageId": 9003, "difficulty": "Nightmare",
                                            "bossName": {"localizedValue": "Hydra"}}}}},
          open(os.path.join(OUT, "estatico.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("Datos de prueba generados en", OUT)

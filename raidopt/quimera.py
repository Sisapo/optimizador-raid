"""Quimera: logros (Trials) por forma, afinidad de la semana y equipos de la cuenta que los cubren.

Fuente: archivos del juego que trae RSL Helper (rslSim.dat).
  · Cada dificultad tiene 27 logros, 9 por forma (Carnero, León, Víbora). Son los mismos en todas las dificultades;
    solo cambian las cifras (nº de perjuicios, turnos, perjuicios a resistir). Ids 8000<dif><nn>.
  · Fase 130<a>900<d>: <a> = rotación de afinidad, <d> = dificultad (1 Fácil … 6 Ultra Pesadilla).
    Carnero, León y Víbora tienen una afinidad y la forma Definitiva, otra.
  · Inmunidades de cada forma: pasivas «Almighty Ram/Lion/Viper» (se leen del juego si está; si no, copia de abajo).
  · RES / PREC / VEL de cada forma: estadística base de la forma + modificadores de la fase.

Un logro se marca como cubierto cuando algún campeón del equipo tiene en sus habilidades (o en su set equipado, en
el caso del set Escudo) lo que pide. Que esté cubierto no garantiza completarlo: depende de que el perjuicio entre
(PREC), del orden de turnos y de cómo se juegue. Los que no se pueden comprobar por habilidades (vaciar la barra de
Duelo, sobrevivir 3 turnos) se dicen aparte, como hace RSL Helper («NOT CHECKABLE»).
"""
import json
import os
import re
from itertools import combinations

FORMAS = ("Carnero", "León", "Víbora")
AFIN = {1: "magic", 2: "force", 3: "spirit", 4: "void"}
AFIN_ES = {"magic": "Magia", "force": "Fuerza", "spirit": "Espíritu", "void": "Vacío"}
NOMBRE_DIF = {1: "Fácil", 2: "Normal", 3: "Difícil", 4: "Brutal", 5: "Pesadilla", 6: "Ultra Pesadilla"}
# Afinidad que GANA a cada una (golpes fuertes) y la que PIERDE (golpes débiles, más perjuicios fallados)
GANA_A = {"magic": "spirit", "spirit": "force", "force": "magic"}

# Rotación de afinidad (2.º dígito tras «130») → (afinidad de Carnero/León/Víbora, afinidad de la forma Definitiva)
# Comprobado en rslSim.dat (02/2026): 1301x Fuerza/Vacío · 1302x Magia/Fuerza · 1303x Espíritu/Magia · 1304x Vacío/Espíritu
ROTACION = {1: ("force", "void"), 2: ("magic", "force"), 3: ("spirit", "magic"), 4: ("void", "spirit")}

# Copia de las inmunidades (rslSim.dat 02/2026), por si no están los datos del juego
INMUNE_COPIA = {
    "Carnero": {"Petrification", "Stun", "Freeze", "Sleep", "Provoke", "Block Active Skills", "Block Passive Skills",
                "Berserk", "Enfeeble", "Nullify", "Ensnare", "Fatigue", "Hunter's Gaze"},
    "León": {"Petrification", "Stun", "Freeze", "Sleep", "Provoke", "Block Active Skills", "Block Passive Skills",
             "Fear", "True Fear", "Berserk", "Enfeeble", "Nullify", "Ensnare", "Fatigue", "Hunter's Gaze"},
    "Víbora": {"Petrification", "Stun", "Freeze", "Sleep", "Provoke", "Block Passive Skills", "Fear", "True Fear",
               "Berserk", "Enfeeble", "Nullify", "Ensnare", "Fatigue", "Hunter's Gaze"},
}
# Avisos de mecánica de cada forma (pasivas del juego) que afectan a los logros
MECANICA = {
    "Carnero": "Al recibir un perjuicio se lo devuelve a quien lo puso (salvo los que no se pueden quitar). "
               "El Duelo marca al campeón con menos DAÑO CRIT.",
    "León": "Pone Mirada del cazador al de más DEF; al quitársela, ataca a ese campeón.",
    "Víbora": "Niega 1 intento de resurrección. Al empezar su turno pasa sus Venenos al equipo. Los muertos dejan "
              "Necrosis en el resto, que solo se quita resucitando.",
}

# Familia de cada perjuicio / mejora del juego (nombre del estado → nombre en los logros)
PERJUICIO = {
    "DecreaseDefence30": "Decrease DEF", "DecreaseDefence60": "Decrease DEF",
    "IncreaseDamageTaken25": "Weaken", "IncreaseDamageTaken15": "Weaken",
    "DecreaseAttack25": "Decrease ATK", "DecreaseAttack50": "Decrease ATK",
    "DecreaseSpeed15": "Decrease SPD", "DecreaseSpeed30": "Decrease SPD",
    "DecreaseAccuracy25": "Decrease ACC", "DecreaseAccuracy50": "Decrease ACC",
    "DecreaseResistance25": "Decrease RES", "DecreaseResistance50": "Decrease RES",
    "DecreaseCriticalChance15": "Decrease C. RATE", "DecreaseCriticalChance30": "Decrease C. RATE",
    "DecreaseCriticalDamage15p": "Decrease C. DMG", "DecreaseCriticalDamage25p": "Decrease C. DMG",
    "ContinuousDamage5p": "Poison", "ContinuousDamage025p": "Poison",
    "IncreasePoisoning25": "Poison Sensitivity", "IncreasePoisoning50": "Poison Sensitivity",
    "Burn": "HP Burn", "Stun": "Stun", "Freeze": "Freeze", "Sleep": "Sleep", "Fear1": "Fear", "Fear2": "True Fear",
    "Petrification": "Petrification", "Polymorph": "Polymorph", "Provoke": "Provoke",
    "BlockBuffs": "Block Buffs", "BlockActiveSkills": "Block Active Skills", "BlockPassiveSkills": "Block Passive Skills",
    "BlockHeal100p": "Heal Reduction", "BlockHeal50p": "Heal Reduction", "BlockRevive": "Block Revive",
    "TimeBomb": "Bomb", "LifeDrainOnDamage10p": "Leech", "Enfeeble": "Enfeeble", "FireMark": "Smite",
    "MirrorDamage": "Pain Link",
}
MEJORA = {
    "IncreaseAttack25": "Increase ATK", "IncreaseAttack50": "Increase ATK",
    "IncreaseDefence30": "Increase DEF", "IncreaseDefence60": "Increase DEF",
    "IncreaseSpeed15": "Increase SPD", "IncreaseSpeed30": "Increase SPD",
    "IncreaseCriticalChance15": "Increase C. RATE", "IncreaseCriticalChance30": "Increase C. RATE",
    "IncreaseCriticalDamage15": "Increase C. DMG", "IncreaseCriticalDamage30": "Increase C. DMG",
    "IncreaseAccuracy25": "Increase ACC", "IncreaseAccuracy50": "Increase ACC",
    "IncreaseResistance25": "Increase RES", "IncreaseResistance50": "Increase RES",
    "Shield": "Shield", "BlockDebuff": "Block Debuffs", "Unkillable": "Unkillable", "BlockDamage": "Block Damage",
    "Invisible1": "Veil", "Invisible2": "Perfect Veil", "ContinuousHeal075p": "Continuous Heal",
    "ContinuousHeal15p": "Continuous Heal", "Counterattack": "Counterattack", "ReflectDamage15": "Reflect Damage",
    "ReflectDamage30": "Reflect Damage", "SimpleStoneSkin": "Stone Skin", "ReflectiveStoneSkin": "Stone Skin",
    "StoneSkin": "Stone Skin", "ShareDamage50": "Ally Protection", "ShareDamage25": "Ally Protection",
    "ReviveOnDeath": "Revive on Death", "ReduceDamageTaken15": "Strengthen", "ReduceDamageTaken25": "Strengthen",
    "Taunt": "Taunt", "MagmaShield": "Magma Shield", "BoneShield20": "Bone Shield", "BoneShield30": "Bone Shield",
}
ES = {  # nombres en castellano para los textos de la app
    "Decrease DEF": "Bajar DEF", "Weaken": "Debilitar", "Decrease ATK": "Bajar ATQ", "Decrease SPD": "Bajar VEL",
    "Decrease ACC": "Bajar PREC", "Decrease RES": "Bajar RES", "Decrease C. RATE": "Bajar PCRIT",
    "Decrease C. DMG": "Bajar DCRIT", "Poison": "Veneno", "Poison Sensitivity": "Sensibilidad al veneno",
    "HP Burn": "Quemadura de VIDA", "Fear": "Miedo", "True Fear": "Miedo verdadero", "Block Buffs": "Bloquear mejoras",
    "Block Active Skills": "Bloquear habilidades activas", "Heal Reduction": "Reducir curación", "Leech": "Sanguijuela",
    "Smite": "Castigo (Smite)", "Pain Link": "Vínculo de dolor", "Increase ATK": "Subir ATQ",
    "Increase DEF": "Subir DEF", "Increase SPD": "Subir VEL", "Increase C. RATE": "Subir PCRIT",
    "Increase C. DMG": "Subir DCRIT", "Increase ACC": "Subir PREC", "Increase RES": "Subir RES", "Shield": "Escudo",
    "Block Debuffs": "Bloquear perjuicios", "Unkillable": "Inmortal", "Block Damage": "Bloquear daño",
    "Perfect Veil": "Velo perfecto", "Veil": "Velo", "Counterattack": "Contraataque", "Reflect Damage": "Reflejar daño",
    "Stone Skin": "Piel de piedra", "REVIVIR": "Resucitar", "DANIO_VIDA": "Daño según la VIDA del jefe",
    "ATAQUE_ALIADO": "Ataque aliado", "REVIVIR_ALIADOS": "Resucitar aliados", "CONTRA_PASIVO": "Contraataque pasivo", "REFLEJO_PASIVO": "Reflejo pasivo",
}

# Cifras de cada logro por dificultad (1 Fácil … 6 Ultra Pesadilla), de rslSim.dat
N_RAM4 = (2, 3, 4, 5, 6, 7)            # perjuicios distintos con Subir PREC
N_RAM8 = (2, 3, 4, 5, 6, 6)            # perjuicios y mejoras distintos (en 3 turnos; 2 en Ultra Pesadilla)
N_RAM9 = (2, 3, 4, 5, 6, 7)            # Aturdimientos bloqueados
N_LEON1 = (1, 2, 3, 4, 5, 6)           # perjuicios con Subir DEF
N_LEON8 = (6, 8, 10, 10, 10, 10)       # perjuicios en 5/5/5/4/3/2 turnos, uno Bajar RES
T_LEON8 = (5, 5, 5, 4, 3, 2)
N_VIB3 = (5, 6, 7, 8, 9, 10)           # perjuicios a la vez, sin Bloquear habilidades activas
N_VIB9 = (10, 12, 14, 16, 18, 20)      # perjuicios resistidos con Bajar PREC + Subir RES


def _tiene(T, *nombres):
    return any(n in T["perj"] or n in T["mej"] or n in T["otros"] for n in nombres)


def _logros():
    """(forma, nº, texto en castellano, función(T, dif) → bool o None si no se puede comprobar, qué hace falta)."""
    L = []
    a = L.append
    a(("Carnero", 1, "Dañar con habilidades al jefe bajo Miedo o Miedo verdadero",
       lambda T, d: _tiene(T, "Fear", "True Fear"), "Miedo / Miedo verdadero"))
    a(("Carnero", 2, "Dañarlo en sus 5 turnos con daño según su VIDA, Veneno, Quemadura de VIDA o Castigo",
       lambda T, d: _tiene(T, "DANIO_VIDA", "Poison", "HP Burn", "Smite"), "Daño por VIDA del jefe / Veneno / Quemadura / Castigo"))
    a(("Carnero", 3, "Vaciar la barra de Duelo en 5 turnos", lambda T, d: None, "Daño del campeón en Duelo (no comprobable)"))
    a(("Carnero", 4, "Poner {n} perjuicios distintos en 5 turnos con el equipo bajo Subir PREC",
       lambda T, d: "Increase ACC" in T["mej"] and T["n_perj"] >= N_RAM4[d - 1], "Subir PREC + perjuicios distintos"))
    a(("Carnero", 5, "Dañar con habilidades bajo Debilitar con el equipo bajo Subir PCRIT o DCRIT",
       lambda T, d: "Weaken" in T["perj"] and _tiene(T, "Increase C. RATE", "Increase C. DMG"),
       "Debilitar + Subir PCRIT/DCRIT"))
    a(("Carnero", 6, "Dañar con una habilidad bajo Debilitar y Bajar DEF",
       lambda T, d: "Weaken" in T["perj"] and "Decrease DEF" in T["perj"], "Debilitar + Bajar DEF"))
    a(("Carnero", 7, "Dañar en 3 turnos bajo Bajar DEF con el equipo bajo Velo perfecto",
       lambda T, d: "Decrease DEF" in T["perj"] and "Perfect Veil" in T["mej"], "Bajar DEF + Velo perfecto"))
    a(("Carnero", 8, "Poner {n} perjuicios y {n} mejoras distintos en pocos turnos",
       lambda T, d: T["n_perj"] >= N_RAM8[d - 1] and T["n_mej"] >= N_RAM8[d - 1], "Perjuicios y mejoras distintos"))
    a(("Carnero", 9, "Bloquear {n} Aturdimientos con Bloquear perjuicios, Intercepción o Piel de piedra",
       lambda T, d: _tiene(T, "Block Debuffs", "Stone Skin", "Intercept"), "Bloquear perjuicios / Piel de piedra"))
    a(("León", 1, "Dañar con una habilidad bajo {n} perjuicios con el equipo bajo Subir DEF",
       lambda T, d: "Increase DEF" in T["mej"] and T["n_perj"] >= N_LEON1[d - 1], "Subir DEF + perjuicios"))
    a(("León", 2, "Absorber daño con Escudo", lambda T, d: "Shield" in T["mej"], "Escudo (habilidad o set Escudo)"))
    a(("León", 3, "Bloquear daño con Bloquear daño o Inmortal",
       lambda T, d: _tiene(T, "Block Damage", "Unkillable"), "Bloquear daño / Inmortal"))
    a(("León", 4, "Dañar en 3 turnos con el equipo bajo 5 mejoras distintas",
       lambda T, d: T["n_mej"] >= 5, "5 mejoras distintas"))
    a(("León", 5, "Dañar con habilidades bajo Bajar VEL y Bajar DEF",
       lambda T, d: "Decrease SPD" in T["perj"] and "Decrease DEF" in T["perj"], "Bajar VEL + Bajar DEF"))
    a(("León", 6, "Dañar con contraataques o ataques aliados",
       lambda T, d: _tiene(T, "Counterattack", "CONTRA_PASIVO", "ATAQUE_ALIADO"), "Contraataque / ataque aliado"))
    a(("León", 7, "Dañar bajo Sanguijuela", lambda T, d: "Leech" in T["perj"], "Sanguijuela"))
    a(("León", 8, "Poner {n} perjuicios en {t} turnos, uno Bajar RES",
       lambda T, d: "Decrease RES" in T["perj"] and T["colocaciones"] >= N_LEON8[d - 1], "Bajar RES + muchos perjuicios"))
    a(("León", 9, "Dañar con Reflejar daño, Vínculo de dolor o reflejo pasivo",
       lambda T, d: _tiene(T, "Reflect Damage", "Pain Link", "REFLEJO_PASIVO"), "Reflejar daño / Vínculo de dolor"))
    a(("Víbora", 1, "Dañar con habilidades bajo Bloquear habilidades activas",
       lambda T, d: "Block Active Skills" in T["perj"], "Bloquear habilidades activas"))
    a(("Víbora", 2, "Dañar en 2 turnos bajo Bloquear mejoras y Quemadura de VIDA",
       lambda T, d: "Block Buffs" in T["perj"] and "HP Burn" in T["perj"], "Bloquear mejoras + Quemadura de VIDA"))
    a(("Víbora", 3, "Dañar bajo {n} perjuicios a la vez (sin Bloquear habilidades activas)",
       lambda T, d: T["n_perj_sin_bha"] + T["extra_veneno"] >= N_VIB3[d - 1], "Muchos perjuicios a la vez"))
    a(("Víbora", 4, "Dañar con Veneno bajo Sensibilidad al veneno",
       lambda T, d: "Poison" in T["perj"] and "Poison Sensitivity" in T["perj"], "Veneno + Sensibilidad al veneno"))
    a(("Víbora", 5, "Mantener a todos vivos 3 turnos del jefe", lambda T, d: None, "Supervivencia (no comprobable)"))
    a(("Víbora", 6, "Resucitar con éxito (la Víbora niega el primer intento)",
       lambda T, d: "REVIVIR" in T["otros"], "Resucitar"))
    a(("Víbora", 7, "Dañar en 3 turnos bajo Bajar ATQ con el equipo bajo Subir VEL",
       lambda T, d: "Decrease ATK" in T["perj"] and "Increase SPD" in T["mej"], "Bajar ATQ + Subir VEL"))
    a(("Víbora", 8, "Dañar con una habilidad con el equipo bajo Subir ATQ y Bloquear perjuicios",
       lambda T, d: "Increase ATK" in T["mej"] and "Block Debuffs" in T["mej"], "Subir ATQ + Bloquear perjuicios"))
    a(("Víbora", 9, "Resistir {n} perjuicios bajo Bajar PREC con el equipo bajo Subir RES",
       lambda T, d: "Decrease ACC" in T["perj"] and "Increase RES" in T["mej"], "Bajar PREC + Subir RES"))
    return L


LOGROS = _logros()
# Logros que cuentan perjuicios/mejoras en pocos turnos: se estiman con el kit completo de cada campeón (una vez cada
# habilidad, sin enfriamientos ni la forma en la que esté), así que «cubierto» es aproximado
APROX = {("Carnero", 4), ("Carnero", 8), ("León", 1), ("León", 8), ("Víbora", 3)}


def texto_logro(lg, dif):
    f, n, t = lg[0], lg[1], lg[2]
    i = dif - 1
    cifras = {("Carnero", 4): N_RAM4, ("Carnero", 8): N_RAM8, ("Carnero", 9): N_RAM9, ("León", 1): N_LEON1,
              ("León", 8): N_LEON8, ("Víbora", 3): N_VIB3, ("Víbora", 9): N_VIB9}
    out = t
    if (f, n) in cifras:
        out = out.replace("{n}", str(cifras[(f, n)][i]))
    out = out.replace("{t}", str(T_LEON8[i]))
    if (f, n) == ("Carnero", 8):
        out = out.replace("en pocos turnos", "en %d turnos del jefe" % (2 if dif == 6 else 3))
    return out


# ------------------------------------------------------------------------------------------- capacidades
def capacidades(c):
    """Qué aporta un campeón a los logros: perjuicios que pone, mejoras que da, otros efectos y colocaciones."""
    from .modelo import nombre_enum, EFFECTKINDID, STATUSEFFECTTYPEID, EFFECTTARGETTYPE, texto
    if hasattr(c, "_cap_quimera"):
        return c._cap_quimera
    perj, mej, otros = {}, {}, {}
    colocaciones, veneno = 0, 0
    for idx, st, nivel, alt in habilidades_todas(c):
        hab = (texto(st.get("name")) or "A%d" % (idx + 1)) + (" (forma alternativa)" if alt else "")
        cd = int(st.get("cooldown") or 0)
        for ef in st.get("effects") or []:
            kind = nombre_enum(ef.get("kindId"), EFFECTKINDID)
            if kind == "Damage":
                if re.search(r"\b(TRG_HP|TRG_B_HP)\b", ef.get("multiplier") or ""):
                    otros.setdefault("DANIO_VIDA", hab)
                continue
            cond = str(ef.get("condition") or "")
            objetivo = nombre_enum((ef.get("targetParams") or {}).get("targetType"), EFFECTTARGETTYPE)
            if kind in ("Revive",):
                _revivir(otros, hab, cond, objetivo)
            elif kind == "TeamAttack":
                otros.setdefault("ATAQUE_ALIADO", hab)
            elif kind == "PassiveCounterattack":
                otros.setdefault("CONTRA_PASIVO", hab)
            elif kind in ("PassiveReflectDamage", "ReflectDamage"):
                otros.setdefault("REFLEJO_PASIVO", hab)
            infos = (ef.get("applyStatusEffectParams") or {}).get("statusEffectInfos") or []
            for inf in infos:
                est = nombre_enum(inf.get("typeId"), STATUSEFFECTTYPEID)
                if kind in ("ApplyDebuff", "ApplyOrProlongDebuff"):
                    fam = PERJUICIO.get(est, est)
                    perj.setdefault(fam, (hab, cd))
                    n = max(1, int(ef.get("count") or 1))
                    colocaciones += n
                    if fam == "Poison":
                        veneno += n
                elif kind == "ApplyBuff":
                    fam = MEJORA.get(est, est)
                    mej.setdefault(fam, (hab, cd))
                    if est == "ReviveOnDeath":
                        _revivir(otros, hab, cond, objetivo)
    # Set Escudo equipado (4 piezas): da Escudo al portador → cuenta para «Absorber daño con Escudo»
    for k, n in _piezas_por_set(c).items():
        info = c.cuenta.info_set(k) or {}
        nom = texto(info.get("name")).lower()
        if n >= 4 and nom.strip() in ("shield", "escudo"):
            mej.setdefault("Shield", ("set Escudo", 0))
        if n >= 4 and nom.strip() in ("stoneskin", "stone skin", "piel de piedra"):
            mej.setdefault("Stone Skin", ("set Piel de piedra", 0))
        if n >= 4 and nom.strip() in ("retaliation", "avenging", "represalia", "venganza"):
            otros.setdefault("CONTRA_PASIVO", "set %s" % texto(info.get("name")))
    c._cap_quimera = {"perj": perj, "mej": mej, "otros": otros, "colocaciones": colocaciones, "veneno": veneno}
    return c._cap_quimera


# Resurrecciones que nunca saltan contra la Quimera: las que necesitan matar a un enemigo (Vlad, Little Miss Annie)
# o que el enemigo intente resucitar (Lydia: Death Hold solo resucita al negar una resurrección enemiga)
NO_EN_QUIMERA = ("heroKilledByProducer", "deadEnemiesCount", "RelatedEffectCancelledByEffectId")
SOLO_PROPIO = {"Producer", "Owner"}


def _revivir(otros, hab, cond, objetivo):
    if any(x in cond for x in NO_EN_QUIMERA):
        otros.setdefault("REVIVIR_NO_QUIMERA", hab)
        return
    otros.setdefault("REVIVIR", hab)
    if objetivo not in SOLO_PROPIO:
        otros.setdefault("REVIVIR_ALIADOS", hab)


def habilidades_todas(c):
    """Habilidades de la ficha y, si el campeón tiene Metamorfosis, las de su otra forma (datos del juego)."""
    out = [(i, st, n, False) for i, st, n in c._habilidades()]
    vistos = {st.get("id") for _, st, _, _ in out}
    for f in (c.tipo.get("forms") or [])[1:]:
        for k, tid in enumerate(f.get("skillTypeIds") or []):
            st = c.cuenta.tipos_hab.get(int(tid))
            if st and st.get("id") not in vistos:
                out.append((k, st, 1, True))
    return out


def _piezas_por_set(c):
    from .modelo import ACCESORIOS
    piezas = {}
    for i in c.ids_artefactos:
        a = c.cuenta.artefactos.get(i)
        if a and a.get("kind") not in ACCESORIOS and a.get("setKind"):
            piezas[str(a["setKind"])] = piezas.get(str(a["setKind"]), 0) + 1
    return piezas


def resumen_equipo(eq, inmune):
    perj, mej, otros = {}, {}, {}
    col, ven = 0, 0
    for c in eq:
        cp = capacidades(c)
        for k, v in cp["perj"].items():
            if k not in inmune:
                perj.setdefault(k, []).append(c)
        for k in cp["mej"]:
            mej.setdefault(k, []).append(c)
        for k in cp["otros"]:
            otros.setdefault(k, []).append(c)
        col += sum(1 for k in cp["perj"] if k not in inmune) + max(0, cp["veneno"] - 1)
        ven += cp["veneno"]
    return {"perj": perj, "mej": mej, "otros": otros, "n_perj": len(perj), "n_mej": len(mej),
            "n_perj_sin_bha": len([k for k in perj if k != "Block Active Skills"]),
            "extra_veneno": max(0, ven - 1), "colocaciones": col}


# ------------------------------------------------------------------------------------------- jefe
def contexto(cuenta, dj, dif=None):
    """Afinidad, dificultad, inmunidades y RES/PREC/VEL de cada forma según la última Quimera grabada (o la dificultad
    pedida). Devuelve dict con 'fase', 'afinidad', 'afinidad_definitiva', 'dif', 'formas' {forma: {...}}."""
    fase, fecha = None, None
    for b in sorted(cuenta.raw.get("_batallas_rsl") or [], key=lambda x: str(x.get("StartedAt") or "")):
        s = int(b.get("StageId") or 0)
        if 13010000 <= s < 13050000 and (s // 1000) % 10 == 9:
            fase, fecha = s, str(b.get("StartedAt") or "")[:10]
    if not fase and cuenta.raw.get("_quimera_fase"):   # RSL Helper solo guarda las 20 últimas batallas
        fase, fecha = cuenta.raw["_quimera_fase"].get("fase"), cuenta.raw["_quimera_fase"].get("fecha")
    if dif is None and fase:
        dif = fase % 10
    dif = int(dif or 6)
    rot = (fase // 10000) % 10 if fase else None
    afin, afin_def = ROTACION.get(rot, (None, None))
    ctx = {"fase": fase, "fecha_fase": fecha, "dif": dif, "afinidad": afin, "afinidad_definitiva": afin_def, "formas": {},
           "conseguidos": conseguidos(cuenta, dif),
           "fuente": "datos del juego (RSL Helper)" if dj else "copia de la app (sin datos del juego)"}
    fase_dif = (fase - fase % 10 + dif) if fase else None
    jefe = None
    if dj and fase_dif and fase_dif in dj.fases:
        for f in dj.fases[fase_dif].get("Formations", []):
            for sl in f.get("HeroSlotsSetup", []):
                jefe = dj.heroes.get(sl.get("HeroTypeId"))
    for forma, modelo in zip(FORMAS, ("Ram", "Lion", "Snake")):
        info = {"inmune": set(INMUNE_COPIA[forma]), "RES": None, "PREC": None, "VEL": None,
                "afinidad": afin, "mecanica": MECANICA[forma]}
        if jefe:
            fm = next((x for x in jefe.get("Forms", []) if modelo in str(
                list((x.get("VisualInfosBySkinId") or {}).values())[:1])), None)
            if fm:
                info["afinidad"] = AFIN.get(fm.get("Element"), afin)
                info.update(_stats_forma(dj, dj.fases[fase_dif], fm))
                inm = _inmunidades(dj, fm)
                if inm:
                    info["inmune"] = inm
        ctx["formas"][forma] = info
    return ctx


def _stats_forma(dj, fase, forma):
    Q = 2 ** 32
    b = forma.get("BaseStats") or {}
    val = {k: b.get(k, 0) / Q for k in ("Speed", "Resistance", "Accuracy")}
    claves = {4: "Speed", 5: "Resistance", 6: "Accuracy"}
    for m in fase.get("Modifiers") or []:
        k = claves.get(m.get("KindId"))
        if not k:
            continue
        if m.get("IsAbsolute", 1):
            val[k] += float(m.get("Value", 0))
        else:
            val[k] += b.get(k, 0) / Q * float(m.get("Value", 0))
    return {"RES": round(val["Resistance"]), "PREC": round(val["Accuracy"]), "VEL": round(val["Speed"])}


def _inmunidades(dj, forma):
    sk = getattr(dj, "habilidades", None)
    if not sk:
        return None
    for i in forma.get("SkillTypeIds") or []:
        s = sk.get(i)
        if not s:
            continue
        d = s.get("Description")
        txt = dj.loc.get(d.get("Key"), d.get("DefaultValue", "")) if isinstance(d, dict) else str(d or "")
        txt = re.sub(r"<[^>]+>", "", txt)
        m = re.search(r"Immune to (.*?) debuffs", txt)
        if m:
            return set(re.findall(r"\[([^\]]+)\]", m.group(1)))
    return None


def afinidad_contra(c_af, jefe_af):
    """'debil' si el jefe gana a la afinidad del campeón, 'fuerte' si el campeón le gana, '' si neutra."""
    if not jefe_af or not c_af:
        return ""
    if GANA_A.get(jefe_af) == c_af:
        return "debil"
    if GANA_A.get(c_af) == jefe_af:
        return "fuerte"
    return ""


# ------------------------------------------------------------------------------------------- evaluación
NIVEL_JUEGO = ("Fácil", "Normal", "Difícil")


def etiqueta_juego(n):
    """Cómo lo llama el juego: los 9 logros de cada forma van en 3 grupos («Trials #1…#3») de 3 niveles
    (Easy/Normal/Hard) en el mismo orden. Comprobado el 01/01/2027: los 8 logros que conseguiste (Ram #1 Easy/Normal,
    Lion #1 Easy, Lion #2 Easy/Normal/Hard, Viper #1 Easy, Viper #3 Easy) son 1, 2, 1, 4, 5, 6, 1 y 7 de la lista."""
    return "#%d %s" % ((n - 1) // 3 + 1, NIVEL_JUEGO[(n - 1) % 3])


def conseguidos(cuenta, dif):
    """Logros conseguidos que apuntaste (o se apuntaron) de tu última Quimera de esa dificultad."""
    c = cuenta.raw.get("_quimera_conseguidos") or {}
    if int(c.get("dif") or 0) != int(dif):
        return None
    return c


def evaluar(eq, ctx):
    """Logros de cada forma: lista de dicts (forma, n, texto, estado 'SI'/'NO'/'?', quien, falta)."""
    out = []
    res = {f: resumen_equipo(eq, ctx["formas"][f]["inmune"]) for f in FORMAS}
    for lg in LOGROS:
        forma, n, _t, fn, falta = lg
        T = res[forma]
        r = fn(T, ctx["dif"])
        quien = _quien(lg, T)
        hecho = ctx.get("conseguidos")
        out.append({"forma": forma, "n": n, "juego": etiqueta_juego(n), "texto": texto_logro(lg, ctx["dif"]),
                    "estado": "?" if r is None else ("SI" if r else "NO"), "quien": quien, "necesita": falta,
                    "aprox": (forma, n) in APROX,
                    "conseguido": (("%s %d" % (forma, n)) in hecho["logros"]) if hecho else None})
    return out


def _quien(lg, T):
    nombres = []
    claves = {
        ("Carnero", 1): ["Fear", "True Fear"], ("Carnero", 2): ["DANIO_VIDA", "Poison", "HP Burn", "Smite"],
        ("Carnero", 4): ["Increase ACC"], ("Carnero", 5): ["Weaken", "Increase C. RATE", "Increase C. DMG"],
        ("Carnero", 6): ["Weaken", "Decrease DEF"], ("Carnero", 7): ["Decrease DEF", "Perfect Veil"],
        ("Carnero", 9): ["Block Debuffs", "Stone Skin"], ("León", 1): ["Increase DEF"], ("León", 2): ["Shield"],
        ("León", 3): ["Block Damage", "Unkillable"], ("León", 5): ["Decrease SPD", "Decrease DEF"],
        ("León", 6): ["Counterattack", "CONTRA_PASIVO", "ATAQUE_ALIADO"], ("León", 7): ["Leech"],
        ("León", 8): ["Decrease RES"], ("León", 9): ["Reflect Damage", "Pain Link", "REFLEJO_PASIVO"],
        ("Víbora", 1): ["Block Active Skills"], ("Víbora", 2): ["Block Buffs", "HP Burn"],
        ("Víbora", 4): ["Poison", "Poison Sensitivity"], ("Víbora", 6): ["REVIVIR"],
        ("Víbora", 7): ["Decrease ATK", "Increase SPD"], ("Víbora", 8): ["Increase ATK", "Block Debuffs"],
        ("Víbora", 9): ["Decrease ACC", "Increase RES"],
    }.get((lg[0], lg[1]))
    if not claves:
        return ""
    for k in claves:
        for src in (T["perj"], T["mej"], T["otros"]):
            if k in src:
                nombres.append("%s: %s" % (ES.get(k, k), ", ".join(dict.fromkeys(x.nombre for x in src[k]))))
    return " · ".join(nombres)


def puntos(eq, ctx):
    return sum(1 for x in evaluar(eq, ctx) if x["estado"] == "SI")


# ------------------------------------------------------------------------------------------- búsqueda
def _calidad(c, ctx, conf, codigo):
    """Desempate entre equipos con los mismos logros: afinidad, equipo puesto, nivel y daño."""
    q = 0.0
    af = afinidad_contra(c.afinidad, ctx.get("afinidad"))
    q += {"debil": -0.6, "fuerte": 0.3}.get(af, 0.0)
    principales = ("Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots")
    piezas = sum(1 for i in c.ids_artefactos if c.cuenta.artefactos.get(i, {}).get("kind") in principales)
    q += 0.4 * piezas / 6.0 + 0.2 * c.nivel / 60.0 + 0.1 * c.estrellas / 6.0
    prec = (ctx["formas"]["Carnero"].get("RES") or 0)
    if c.necesita_prec and prec:
        q += 0.3 * min(1.0, conf.stats_en_zona(c, codigo)["PREC"] / prec) if codigo else 0
    return q


SUPERVIVENCIA = ("REVIVIR", "CURACION", "REDUC_DANIO", "ESCUDO", "INMORTAL", "BLOQ_DANIO", "PROTEGER_ALIADO",
                 "BLOQ_DEBUFFS", "LIMPIAR")


def _superv(eq):
    """Lo que mantiene vivo al equipo. Resucitar solo cuenta si funciona contra la Quimera (ver NO_EN_QUIMERA)."""
    out = {t for c in eq for t in c.etiquetas if t in SUPERVIVENCIA and t != "REVIVIR"}
    for c in eq:
        o = capacidades(c)["otros"]
        if "REVIVIR_ALIADOS" in o:
            out.add("REVIVIR")
    return out


def _pool(cuenta, excluir):
    return [c for c in cuenta.campeones if c.id not in excluir and not getattr(c, "rebalanceo", None)
            and any(capacidades(c)[k] for k in ("perj", "mej", "otros"))]


def mejorar(ref, cuenta, conf, ctx, ev, codigo=None, maximo=5, umbral=0.9, protegidos=()):
    """Cambios de 1 o 2 campeones de un equipo que suman logros sin perder lo que lo mantiene vivo (resucitar,
    curar, reducir daño, escudos, inmortal…) ni bajar de un 90 % su puntuación en la app (daño + supervivencia).
    Devuelve lista de dicts (fuera, dentro, equipo, puntos, ganados, ratio) ordenada por logros ganados."""
    base_p = puntos(ref, ctx)
    base_v = max(1e-9, ev.equipo(ref))
    necesita = _superv(ref)
    ids = {c.id for c in ref}
    pool = _pool(cuenta, ids)
    calidad = {c.id: _calidad(c, ctx, conf, codigo) for c in pool}

    def valido(eq):
        return necesita <= _superv(eq) and ev.equipo(eq) >= umbral * base_v

    simples = []
    for i, m in enumerate(ref):
        if m.id in protegidos:
            continue
        resto = ref[:i] + ref[i + 1:]
        for c in pool:
            eq = resto + [c]
            p = puntos(eq, ctx)
            if p > base_p and valido(eq):
                simples.append((p, calidad[c.id], [m], [c], eq))
    simples.sort(key=lambda x: (x[0], x[1]), reverse=True)
    # parejas: entre los 40 mejores cambios simples y los campeones que aportan algo distinto
    top = list(dict.fromkeys(x[3][0] for x in simples))[:40]
    dobles = []
    for a, b in combinations(range(len(ref)), 2):
        if ref[a].id in protegidos or ref[b].id in protegidos:
            continue
        resto = [c for k, c in enumerate(ref) if k not in (a, b)]
        for x, y in combinations(top, 2):
            eq = resto + [x, y]
            p = puntos(eq, ctx)
            if p > base_p + 1 and valido(eq):
                dobles.append((p, calidad[x.id] + calidad[y.id], [ref[a], ref[b]], [x, y], eq))
    dobles.sort(key=lambda x: (x[0], x[1]), reverse=True)
    out, vistos = [], set()
    for p, q, fuera, dentro, eq in simples[:maximo] + dobles[:maximo]:
        k = frozenset(c.id for c in eq)
        if k in vistos:
            continue
        vistos.add(k)
        out.append({"fuera": fuera, "dentro": dentro, "equipo": eq, "puntos": p, "ganados": p - base_p,
                    "ratio": ev.equipo(eq) / base_v})
    out.sort(key=lambda x: (x["puntos"], -len(x["dentro"]), x["ratio"]), reverse=True)
    return out[:maximo * 2]


def sustitutos(eq, cuenta, conf, ctx, ev, codigo=None, maximo=3, umbral=0.9):
    """Para cada miembro: quién lo sustituye sin perder logros ni supervivencia (y sin bajar del 90 % en la app)."""
    base = puntos(eq, ctx)
    base_v = max(1e-9, ev.equipo(eq))
    necesita = _superv(eq)
    pool = _pool(cuenta, {c.id for c in eq})
    out = {}
    for i, m in enumerate(eq):
        resto = eq[:i] + eq[i + 1:]
        cands = []
        for c in pool:
            e2 = resto + [c]
            p = puntos(e2, ctx)
            if p >= base and necesita <= _superv(e2) and ev.equipo(e2) >= umbral * base_v:
                cands.append((p, _calidad(c, ctx, conf, codigo), c))
        cands.sort(key=lambda x: (x[0], x[1]), reverse=True)
        out[m.id] = cands[:maximo]
    return base, out


def danio_real(cuenta, eq, dif):
    """Mejor partida grabada de Quimera de esa dificultad con estos campeones (reparto del daño por campeón)."""
    from .objetivos import reparto_real
    mejor = None
    for cod in {str(b.get("codigo") or "") for b in cuenta.raw.get("_batallas_rsl") or []
                if 13010000 <= int(b.get("StageId") or 0) < 13050000 and int(b.get("StageId") or 0) % 10 == dif}:
        r = reparto_real(cuenta, eq, cod) if cod else None
        if r and (mejor is None or r["total"] > mejor["total"]):
            mejor = r
    return mejor


def cargar_conseguidos(cuenta, carpeta):
    """Lee cuentas/<cuenta>/quimera_conseguidos.json (logros conseguidos en tu última Quimera, del resultado del juego)."""
    ruta = os.path.join(carpeta, "quimera_conseguidos.json")
    try:
        with open(ruta, encoding="utf-8") as fh:
            cuenta.raw["_quimera_conseguidos"] = json.load(fh)
    except (OSError, ValueError):
        cuenta.raw["_quimera_conseguidos"] = None
    return cuenta.raw["_quimera_conseguidos"]


def recordar_fase(cuenta, carpeta):
    """Guarda (o recupera) la última Quimera grabada en la carpeta de la cuenta: RSL Helper solo conserva las 20
    últimas batallas y sin ella no se sabe la afinidad de la semana."""
    ruta = os.path.join(carpeta, "quimera.json")
    ultima = None
    for b in cuenta.raw.get("_batallas_rsl") or []:
        s = int(b.get("StageId") or 0)
        if 13010000 <= s < 13050000 and (s // 1000) % 10 == 9:
            f = str(b.get("StartedAt") or "")[:10]
            if ultima is None or f >= ultima["fecha"]:
                ultima = {"fase": s, "fecha": f}
    guardada = None
    if os.path.exists(ruta):
        try:
            with open(ruta, encoding="utf-8") as fh:
                guardada = json.load(fh)
        except (OSError, ValueError):
            guardada = None
    if ultima and (not guardada or ultima["fecha"] >= str(guardada.get("fecha") or "")):
        try:
            with open(ruta, "w", encoding="utf-8") as fh:
                json.dump(ultima, fh)
        except OSError:
            pass
        guardada = ultima
    if guardada:
        cuenta.raw["_quimera_fase"] = guardada
    return guardada


def analizar(cuenta, conf, dj, formaciones, log=print):
    """Logros de Quimera para cada dificultad activa en Modos: tu equipo (o el que propone la app), qué cubre, qué
    cambios suman logros sin perder supervivencia y quién puede sustituir a cada uno. Lista de bloques para el informe."""
    from .equipos import Evaluador
    bloques, vistas, difs = [], set(), set()
    fijos = {k.upper() for k in conf.fijos}
    for m in sorted(conf.modos, key=lambda x: x["codigo"].upper() not in fijos):   # primero tus equipos fijos
        cod = m["codigo"].upper()
        if not m["activo"] or not cod.startswith("QUIMERA"):
            continue
        dif = 6 if "ULTRA" in cod else 5 if "PESADILLA" in cod else None
        ctx = contexto(cuenta, dj, dif)
        # tu equipo fijo de ESE modo; si no hay, el que propone la app (uno por dificultad)
        propias = [x for x in formaciones if x["modo"]["codigo"].upper() == cod and x.get("equipo")]
        ref = next((x for x in propias if x.get("fijo")), None)
        if ref is None:
            if ctx["dif"] in difs:
                continue
            ref = next((x for x in propias if not x.get("alternativa")), None)
        if not ref:
            continue
        clave = (ctx["dif"], frozenset(c.id for c in ref["equipo"]))
        if clave in vistas:
            continue
        vistas.add(clave)
        difs.add(ctx["dif"])
        ev = Evaluador(conf, ref["modo"], cuenta.campeones)
        eq = list(ref["equipo"])
        real = danio_real(cuenta, eq, ctx["dif"])
        # Quien hace al menos el 15 % del daño en tus partidas grabadas con este equipo no se propone cambiar:
        # la puntuación de la app no ve bien el daño de la Quimera (Gnut: 69 % real el 31/12/2026)
        protegidos = {i for i, x in (real or {}).get("reparto", {}).items() if x >= 0.15}
        from .config import nombre_en
        imp = [x.strip() for x in str(conf.ajustes.get("quimera_imprescindibles") or "").split(";") if x.strip()]
        protegidos |= {c.id for c in eq if nombre_en(c.nombre, imp)}
        pt, subs = sustitutos(eq, cuenta, conf, ctx, ev, cod)
        cod_ref = ref["modo"]["codigo"].upper()
        b = {"codigo": cod_ref, "nombre": ref["modo"]["nombre"], "ctx": ctx, "equipo": eq,
             "fijo": bool(ref.get("fijo")) and cod_ref in {k.upper() for k in conf.fijos},
             "origen": ref["nombre"], "logros": evaluar(eq, ctx), "puntos": pt, "sustitutos": subs,
             "real": real, "protegidos": protegidos,
             "mejoras": mejorar(eq, cuenta, conf, ctx, ev, cod, protegidos=protegidos)}
        log("  %s (%s): %d logros comprobables cubiertos; %d cambios que suman logros" % (
            ref["modo"]["nombre"], AFIN_ES.get(ctx["afinidad"], "afinidad sin datos"), pt, len(b["mejoras"])))
        bloques.append(b)
    return bloques

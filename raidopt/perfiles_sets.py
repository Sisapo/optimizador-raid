"""Secundarias que importan según el set de la pieza (para las reglas de venta).

Cada set sirve a un tipo de campeón, y para ese tipo unas secundarias son las que se buscan y otras solo son
bienvenidas. La puntuación de una pieza (artefactos.puntuar) multiplica el peso de cada secundaria por el factor del
papel de su set: 1 = se busca, menos de 1 = bienvenida (cuenta menos), 0 = no sirve.

Fuentes (se indican por set en la hoja Perfil_Sets):
  · HellHades, «Best Sets and Stat Combinations for Every Champion Role» (13/10/2026): sets por papel.
      Daño: Savage, Lethal, Merciless, Cruel, Zeal → C.RATE 100 %, VEL, C.DMG y la stat con la que pega.
      Perjuicios: Speed, Accuracy, Perception, Feral, Reflex → PREC y VEL, luego VIDA o DEF.
      Apoyo (mejoras): Speed, Regeneration, Protection, Reflex, Relentless → VEL; luego RES, VIDA o DEF.
      Control: Speed, Accuracy, Perception, Supersonic, Reflex → PREC suficiente y el resto VEL.
      Stone Skin y Mercurial aparecen en todos los papeles.
  · HellHades, «Zero 2 Hero – Step 1: The Big Cleanse»: Shield «ATK no se quiere en este set»; Stalwart «crit
    rate, accuracy, sustain y speed»; Toxic «speed, accuracy, crit rate»; «speed set = speed».
  · Datos del juego (rslSim.dat de RSL Helper): para los demás sets, el papel sale de lo que da el propio set
    (bonos de ATQ/crítico/ignorar DEF → daño; PREC o perjuicio al golpear → perjuicios; VIDA/DEF/RES, curas o
    escudos → aguante). Los que no encajan claramente quedan en «general» (todas las secundarias cuentan igual).
"""
from .config import normalizar

STATS = ("PCRIT", "DCRIT", "ATQ%", "DEF%", "HP%", "VEL", "PREC", "RES")

# factor por secundaria para cada papel (1 = se busca; 0,5 = bienvenida; 0 = no sirve). Editable en Perfil_Roles
PERFILES = {
    "DANIO":      {"PCRIT": 1, "DCRIT": 1, "ATQ%": 1, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 0.5, "RES": 0.3},
    "PERJUICIOS": {"PCRIT": 0.4, "DCRIT": 0.4, "ATQ%": 0.4, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 1, "RES": 0.5},
    "APOYO":      {"PCRIT": 0.3, "DCRIT": 0.3, "ATQ%": 0.3, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 0.6, "RES": 1},
    "CONTROL":    {"PCRIT": 0.3, "DCRIT": 0.3, "ATQ%": 0.3, "DEF%": 0.8, "HP%": 0.8, "VEL": 1, "PREC": 1, "RES": 0.5},
    "AGUANTE":    {"PCRIT": 0.3, "DCRIT": 0.3, "ATQ%": 0.3, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 0.6, "RES": 1},
    "ESCUDO":     {"PCRIT": 0.3, "DCRIT": 0.3, "ATQ%": 0, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 0.6, "RES": 1},
    "STALWART":   {"PCRIT": 1, "DCRIT": 0.6, "ATQ%": 0.6, "DEF%": 1, "HP%": 1, "VEL": 1, "PREC": 1, "RES": 0.6},
    "VENENO":     {"PCRIT": 1, "DCRIT": 0.6, "ATQ%": 0.6, "DEF%": 0.6, "HP%": 0.6, "VEL": 1, "PREC": 1, "RES": 0.6},
    "VELOCIDAD":  {"PCRIT": 1, "DCRIT": 1, "ATQ%": 1, "DEF%": 1, "HP%": 1, "VEL": 1.5, "PREC": 1, "RES": 1},
    "GENERAL":    {s: 1 for s in STATS},
}
# las planas (ATQ, DEF, VIDA) siguen el factor de su porcentaje
PLANAS = {"ATQ": "ATQ%", "DEF": "DEF%", "HP": "HP%"}

HH_ROLES = "HellHades, Best Sets and Stat Combinations for Every Champion Role (13/10/2026)"
HH_CLEANSE = "HellHades, Zero 2 Hero – The Big Cleanse"
JUEGO = "Datos del juego: lo que da el propio set"

# set (nombre en inglés del juego) -> (papel, fuente)
SETS = {
    # HellHades: papeles
    "Savage": ("DANIO", HH_ROLES), "Lethal": ("DANIO", HH_ROLES), "Merciless": ("DANIO", HH_ROLES),
    "Cruel": ("DANIO", HH_ROLES), "Zeal": ("DANIO", HH_ROLES),
    "Accuracy": ("PERJUICIOS", HH_ROLES), "Perception": ("PERJUICIOS", HH_ROLES), "Feral": ("PERJUICIOS", HH_ROLES),
    "Protection": ("APOYO", HH_ROLES), "Regeneration": ("APOYO", HH_ROLES), "Relentless": ("APOYO", HH_ROLES),
    "Supersonic": ("CONTROL", HH_ROLES),
    "Reflex": ("GENERAL", HH_ROLES + ": sirve a perjuicios, apoyo y control"),
    "Stone Skin": ("GENERAL", HH_ROLES + ": en todos los papeles"),
    "Mercurial": ("GENERAL", HH_ROLES + ": en todos los papeles"),
    # HellHades: limpieza
    "Speed": ("VELOCIDAD", HH_CLEANSE + ": «speed set = speed»"),
    "Shield": ("ESCUDO", HH_CLEANSE + ": el ATQ no se quiere en este set"),
    "Stalwart": ("STALWART", HH_CLEANSE + ": crítico, PREC, aguante y VEL"),
    "Toxic": ("VENENO", HH_CLEANSE + ": VEL, PREC y crítico"),
    # datos del juego
    "Offense": ("DANIO", JUEGO + ": ATQ +15 %"), "Critical Rate": ("DANIO", JUEGO + ": C. RATE +12 %"),
    "Crit Damage": ("DANIO", JUEGO + ": C. DMG +20 %"), "Fury": ("DANIO", JUEGO + ": más daño con menos VIDA"),
    "Destroy": ("DANIO", JUEGO + ": destruye VIDA máx. con el daño"), "Lifesteal": ("DANIO", JUEGO + ": cura con el daño"),
    "Divine Offense": ("DANIO", JUEGO + ": ATQ +15 %"), "Divine Critical Rate": ("DANIO", JUEGO + ": C. RATE +12 %"),
    "Fatal": ("DANIO", JUEGO + ": ATQ +15 %, C. RATE +5 %"), "Affinitybreaker": ("DANIO", JUEGO + ": C. DMG +30 %"),
    "Bloodthirst": ("DANIO", JUEGO + ": C. RATE +12 %, cura con el daño"),
    "Instinct": ("DANIO", JUEGO + ": VEL +12 %, ignora 20 % DEF"), "Killstroke": ("DANIO", JUEGO + ": C. DMG +20 %, VEL +5 %"),
    "Swift Parry": ("DANIO", JUEGO + ": VEL +18 %, C. DMG +30 %"),
    "Slayer": ("DANIO", JUEGO + ": C. RATE, C. DMG, VEL e ignora DEF"),
    "Stonecleaver": ("DANIO", JUEGO + ": ATQ, C. DMG, VEL e ignora DEF"),
    "Daze": ("PERJUICIOS", JUEGO + ": Sueño al golpear"), "Cursed": ("PERJUICIOS", JUEGO + ": Maleficio al golpear"),
    "Stun": ("PERJUICIOS", JUEGO + ": Aturdir al golpear"), "Provoke": ("PERJUICIOS", JUEGO + ": Provocar al golpear"),
    "Pinpoint": ("PERJUICIOS", JUEGO + ": PREC +60, VEL +32 %"),
    "Impulse": ("VELOCIDAD", JUEGO + ": VEL +12 %"), "Divine Speed": ("VELOCIDAD", JUEGO + ": VEL +12 %"),
    "Life": ("AGUANTE", JUEGO + ": VIDA +15 %"), "Defense": ("AGUANTE", JUEGO + ": DEF +15 %"),
    "Resistance": ("AGUANTE", JUEGO + ": RES +40"), "Immortal": ("AGUANTE", JUEGO + ": VIDA +15 %, cura"),
    "Divine Life": ("AGUANTE", JUEGO + ": VIDA +15 %"), "Resilience": ("AGUANTE", JUEGO + ": VIDA y DEF +10 %"),
    "Fortitude": ("AGUANTE", JUEGO + ": RES +40, DEF +10 %"), "Defiant": ("AGUANTE", JUEGO + ": DEF +10 %"),
    "Deflection": ("AGUANTE", JUEGO + ": VIDA y DEF +20 %"), "Guardian": ("AGUANTE", JUEGO + ": absorbe daño, cura"),
    "Bolster": ("AGUANTE", JUEGO + ": escudo a aliados, cura"), "Immunity": ("AGUANTE", JUEGO + ": Inmunidad"),
    "Untouchable": ("AGUANTE", JUEGO + ": Inmunidad, RES +40"), "Curing": ("APOYO", JUEGO + ": +20 % curación"),
    "Righteous": ("AGUANTE", JUEGO + ": VEL +10 %, RES +40"), "Rebirth": ("APOYO", JUEGO + ": VEL, RES, revivir"),
    "Chronophage": ("AGUANTE", JUEGO + ": RES +60, VEL +32 %"),
}


def tabla_sets():
    """Filas por defecto de la hoja Perfil_Sets: (set, papel, fuente)."""
    return [(s, r, f) for s, (r, f) in sorted(SETS.items())]


def factores(nombre_set, perfil_sets=None, perfiles=None):
    """Factor de cada secundaria para un set (el papel sale de la hoja Perfil_Sets o de la tabla de la app)."""
    perfiles = perfiles or PERFILES
    rol = None
    if nombre_set:
        clave = normalizar(nombre_set)
        if perfil_sets:
            rol = perfil_sets.get(clave)
        if not rol:
            rol = next((r for s, (r, _f) in SETS.items() if normalizar(s) == clave), None)
    rol = (rol or "GENERAL").upper()
    f = dict(perfiles.get(rol) or perfiles["GENERAL"])
    for plana, porc in PLANAS.items():
        f.setdefault(plana, f.get(porc, 1))
    return rol, f

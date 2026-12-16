"""Modelo de cuenta: carga, stats totales, etiquetas de habilidades e índice de daño.

Todo se calcula a partir de la cuenta leída de RSL Helper (raidopt/fuente_rsl.py) y de los datos
estáticos del juego (rslSim.dat). Nada se toma de memoria ni
de listas externas: las etiquetas salen de los efectos reales de cada habilidad.
"""
import ast
import json
import math
import os
import re

from .enums import EFFECTKINDID, STATUSEFFECTTYPEID, EFFECTTARGETTYPE

STATS = ["HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"]
STAT_RAID = {  # nombre en datos del juego -> nombre interno
    "Health": "HP", "Attack": "ATQ", "Defense": "DEF", "Speed": "VEL",
    "Resistance": "RES", "Accuracy": "PREC", "CriticalChance": "PCRIT", "CriticalDamage": "DCRIT",
}
RANURAS = ["Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots", "Ring", "Cloak", "Banner"]
RANURA_ES = {"Weapon": "Arma", "Helmet": "Casco", "Shield": "Escudo", "Gloves": "Guantes",
             "Chest": "Pechera", "Boots": "Botas", "Ring": "Anillo", "Cloak": "Amuleto", "Banner": "Estandarte"}
ACCESORIOS = {"Ring", "Cloak", "Banner"}

# ----------------------------------------------------------------------------
# Etiquetas: efecto de estado -> etiqueta (y si es mejora o perjuicio)
# ----------------------------------------------------------------------------
ESTADO_A_ETIQUETA = {
    "DecreaseDefence30": "BAJA_DEF", "DecreaseDefence60": "BAJA_DEF",
    "IncreaseDamageTaken25": "DEBILITAR", "IncreaseDamageTaken15": "DEBILITAR",
    "DecreaseAttack25": "BAJA_ATQ", "DecreaseAttack50": "BAJA_ATQ",
    "DecreaseSpeed15": "BAJA_VEL", "DecreaseSpeed30": "BAJA_VEL",
    "DecreaseAccuracy25": "BAJA_PREC", "DecreaseAccuracy50": "BAJA_PREC",
    "DecreaseResistance25": "BAJA_RES", "DecreaseResistance50": "BAJA_RES",
    "DecreaseCriticalChance15": "BAJA_CRIT", "DecreaseCriticalChance30": "BAJA_CRIT",
    "DecreaseCriticalDamage15p": "BAJA_CRIT", "DecreaseCriticalDamage25p": "BAJA_CRIT",
    "ContinuousDamage5p": "VENENO", "ContinuousDamage025p": "VENENO",
    "IncreasePoisoning25": "SENSIB_VENENO", "IncreasePoisoning50": "SENSIB_VENENO",
    "Burn": "QUEMADURA_HP",
    "Stun": "CONTROL", "Freeze": "CONTROL", "Sleep": "CONTROL", "Fear1": "CONTROL", "Fear2": "CONTROL",
    "Petrification": "CONTROL", "Polymorph": "CONTROL",
    "Provoke": "PROVOCAR",
    "BlockBuffs": "BLOQ_BUFFS", "BlockActiveSkills": "BLOQ_HAB", "BlockPassiveSkills": "BLOQ_PASIVAS",
    "BlockHeal100p": "REDUC_CURA", "BlockHeal50p": "REDUC_CURA",
    "BlockRevive": "BLOQ_REVIVIR", "TimeBomb": "BOMBA", "LifeDrainOnDamage10p": "SANGUIJUELA",
    "Mark": "MARCA", "Enfeeble": "DEBILIDAD_ENF", "MarkOfMadness": "MARCA", "ElectricMark": "MARCA",
    "FireMark": "MARCA",
    # Mejoras
    "BlockDebuff": "BLOQ_DEBUFFS", "Unkillable": "INMORTAL",
    "Shield": "ESCUDO", "ArtifactSet_Shield": "ESCUDO", "BoneShield20": "ESCUDO", "BoneShield30": "ESCUDO",
    "IncreaseAttack25": "SUBE_ATQ", "IncreaseAttack50": "SUBE_ATQ",
    "IncreaseDefence30": "SUBE_DEF", "IncreaseDefence60": "SUBE_DEF",
    "IncreaseSpeed15": "SUBE_VEL", "IncreaseSpeed30": "SUBE_VEL",
    "IncreaseCriticalChance15": "SUBE_CRIT", "IncreaseCriticalChance30": "SUBE_CRIT",
    "IncreaseCriticalDamage15": "SUBE_CRIT", "IncreaseCriticalDamage30": "SUBE_CRIT",
    "IncreaseAccuracy25": "SUBE_PREC", "IncreaseAccuracy50": "SUBE_PREC",
    "IncreaseResistance25": "SUBE_RES", "IncreaseResistance50": "SUBE_RES",
    "ShareDamage50": "PROTEGER_ALIADO", "ShareDamage25": "PROTEGER_ALIADO",
    "ReviveOnDeath": "REVIVIR", "ContinuousHeal075p": "CURACION", "ContinuousHeal15p": "CURACION",
    "Counterattack": "CONTRAATAQUE", "ReflectDamage15": "REFLEJAR", "ReflectDamage30": "REFLEJAR",
    "BlockDamage": "BLOQ_DANIO", "Invisible1": "VELO", "Invisible2": "VELO",
    "ReduceDamageTaken15": "REDUC_DANIO", "ReduceDamageTaken25": "REDUC_DANIO",
    "StoneSkin": "PIEL_PIEDRA", "SimpleStoneSkin": "PIEL_PIEDRA", "ReflectiveStoneSkin": "PIEL_PIEDRA",
    "Taunt": "BURLA",
    # Estados posteriores a los datos del juego de febrero de 2026 (TypeId propios, ver campeones_extra.py)
    "MagmaShield": "ESCUDO", "Fervor": "REDUC_DANIO",
}
from .enums import STATUSEFFECTTYPEID as _SET
_SET.update({9001: "MagmaShield", 9002: "Fervor", 9003: "Shatter", 9004: "Fatigue", 9005: "Hex"})
EFECTO_A_ETIQUETA = {
    "Heal": "CURACION", "Revive": "REVIVIR", "RemoveDebuff": "LIMPIAR",
    "IncreaseStamina": "SUBE_TM", "ReduceStamina": "BAJA_TM", "ReduceCooldown": "REDUCE_CD",
    "IncreaseBuffLifetime": "EXTIENDE_BUFFS", "IncreaseDebuffLifetime": "EXTIENDE_DEBUFFS",
    "ApplyOrProlongDebuff": "EXTIENDE_DEBUFFS",
    "RemoveBuff": "QUITA_BUFFS", "StealBuff": "QUITA_BUFFS", "TeamAttack": "ATAQUE_ALIADO",
    "ExtraTurn": "TURNO_EXTRA", "DestroyHp": "DESTRUYE_HP", "Detonate": "DETONAR",
    "IncreaseCooldown": "AUMENTA_CD", "ReduceBuffLifetime": "ACORTA_BUFFS",
    "PassiveCounterattack": "CONTRAATAQUE", "PassiveUnkillable": "INMORTAL",
    "PassiveBlockDebuff": "BLOQ_DEBUFFS", "ForceStatusEffectTick": "ACTIVAR_DOT",
    "ReduceDebuffLifetime": "ACORTA_DEBUFFS", "TransferDebuff": "LIMPIAR", "IncreaseShield": "ESCUDO",
    "ReturnDebuffs": "DEVUELVE_DEBUFFS", "Summon": "INVOCA",
}
ETIQUETAS_PERJUICIO = {"BAJA_DEF", "DEBILITAR", "BAJA_ATQ", "BAJA_VEL", "BAJA_PREC", "BAJA_RES", "BAJA_CRIT",
                       "VENENO", "SENSIB_VENENO", "QUEMADURA_HP", "CONTROL", "PROVOCAR", "BLOQ_BUFFS",
                       "BLOQ_HAB", "BLOQ_PASIVAS", "REDUC_CURA", "BLOQ_REVIVIR", "BOMBA", "SANGUIJUELA",
                       "MARCA", "DEBILIDAD_ENF"}
OBJETIVO_TODOS = {"AllEnemies", "AllAllies", "OwnerAllies", "AllHeroes"}

DESCRIPCION_ETIQUETA = {
    "CONGELAR": "Congelar (controla al Caballero de Fuego en Difícil)",
    "MULTIGOLPE": "Habilidad de 3 o más golpes (rompe escudos por golpes)",
    "ROBO_VIDA": "Robo de vida por equipo (set Lifesteal)",
    "BAJA_DEF": "Reducción de defensa", "DEBILITAR": "Debilitar (más daño recibido)", "BAJA_ATQ": "Reducción de ataque",
    "BAJA_VEL": "Reducción de velocidad", "BAJA_PREC": "Reducción de precisión", "BAJA_RES": "Reducción de resistencia",
    "BAJA_CRIT": "Reducción de crítico", "VENENO": "Veneno", "SENSIB_VENENO": "Sensibilidad al veneno",
    "QUEMADURA_HP": "Quemadura de HP", "CONTROL": "Aturdir/Congelar/Dormir/Miedo", "PROVOCAR": "Provocar",
    "BLOQ_BUFFS": "Bloquear mejoras", "BLOQ_HAB": "Bloquear habilidades activas", "BLOQ_PASIVAS": "Bloquear pasivas",
    "REDUC_CURA": "Reducción de curación", "BLOQ_REVIVIR": "Bloquear revivir", "BOMBA": "Bomba", "SANGUIJUELA": "Sanguijuela",
    "MARCA": "Marcas", "DEBILIDAD_ENF": "Enfeeble", "BLOQ_DEBUFFS": "Bloquear perjuicios", "INMORTAL": "Inmortal",
    "ESCUDO": "Escudo", "SUBE_ATQ": "Aumento de ataque", "SUBE_DEF": "Aumento de defensa", "SUBE_VEL": "Aumento de velocidad",
    "SUBE_CRIT": "Aumento de crítico", "SUBE_PREC": "Aumento de precisión", "SUBE_RES": "Aumento de resistencia",
    "PROTEGER_ALIADO": "Protección de aliado", "REVIVIR": "Revivir", "CURACION": "Curación", "CONTRAATAQUE": "Contraataque",
    "REFLEJAR": "Reflejar daño", "BLOQ_DANIO": "Bloquear daño", "VELO": "Velo", "REDUC_DANIO": "Reducción de daño",
    "PIEL_PIEDRA": "Piel de piedra", "BURLA": "Burla", "LIMPIAR": "Limpiar perjuicios", "SUBE_TM": "Subir medidor de turno",
    "BAJA_TM": "Bajar medidor de turno", "REDUCE_CD": "Reducir enfriamientos", "EXTIENDE_BUFFS": "Extender mejoras",
    "EXTIENDE_DEBUFFS": "Extender perjuicios", "QUITA_BUFFS": "Quitar/robar mejoras", "ATAQUE_ALIADO": "Ataque aliado",
    "TURNO_EXTRA": "Turno extra", "DESTRUYE_HP": "Destruir HP máx.", "DETONAR": "Detonar", "AUMENTA_CD": "Aumentar enfriamientos",
    "ACORTA_BUFFS": "Acortar mejoras", "ACORTA_DEBUFFS": "Acortar perjuicios", "ACTIVAR_DOT": "Activar venenos/quemaduras",
    "DEVUELVE_DEBUFFS": "Devolver perjuicios", "INVOCA": "Invocación", "AOE": "Ataque en área", "DANIO_VIDA_ENEMIGA": "Daño por VIDA del enemigo", "DANIO_FIJO": "Daño fijo",
}


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def nombre_enum(valor, tabla):
    if valor is None:
        return None
    if isinstance(valor, str):
        return valor
    return tabla.get(int(valor), str(valor))


def texto(t):
    if isinstance(t, dict):
        return t.get("localizedValue") or t.get("defaultValue") or t.get("key") or ""
    return t or ""


def pct(v):
    """Normaliza un porcentaje: 0.06 -> 6 ; 6 -> 6."""
    v = float(v or 0)
    return v * 100 if abs(v) <= 1.5 else v


def _clave_int(d):
    return {int(k): v for k, v in (d or {}).items()} if isinstance(d, dict) else {int(x["typeId"]): x for x in (d or [])}


# ----------------------------------------------------------------------------
# Evaluador seguro de multiplicadores de daño ("ATK*3.6", "DEF*2+HP*0.1"...)
# ----------------------------------------------------------------------------
_FUNCS = {"min": min, "max": max, "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round,
          "sqrt": math.sqrt, "pow": pow}


def evaluar_multiplicador(expr, variables):
    if not expr or not isinstance(expr, str):
        return 0.0
    e = expr.replace("Math.", "").replace("&&", " and ").replace("||", " or ")
    e = re.sub(r"\bMin\(", "min(", e)
    e = re.sub(r"\bMax\(", "max(", e)
    e = re.sub(r"(?<![<>=!])=(?!=)", "==", e) if "?" not in e else e
    if "?" in e:  # ternarios de C#: nos quedamos con la rama "verdadera" como aproximación
        e = e.split("?")[1].split(":")[0]
    try:
        arbol = ast.parse(e, mode="eval")
    except SyntaxError:
        return 0.0

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return float(n.value) if isinstance(n.value, (int, float)) else 0.0
        if isinstance(n, ast.Name):
            return float(variables.get(n.id, 0.0))
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            op = type(n.op)
            if op is ast.Add: return a + b
            if op is ast.Sub: return a - b
            if op is ast.Mult: return a * b
            if op is ast.Div: return a / b if b else 0.0
            if op is ast.Pow: return a ** b if abs(b) < 10 else 0.0
            if op is ast.Mod: return a % b if b else 0.0
            return 0.0
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id.lower() in _FUNCS:
            args = [ev(a) for a in n.args]
            try:
                return float(_FUNCS[n.func.id.lower()](*args))
            except Exception:
                return 0.0
        if isinstance(n, ast.Compare) or isinstance(n, ast.BoolOp):
            return 0.0
        if isinstance(n, ast.IfExp):
            return ev(n.body)
        return 0.0

    try:
        return max(0.0, ev(arbol))
    except Exception:
        return 0.0


# ----------------------------------------------------------------------------
# Carga
# ----------------------------------------------------------------------------
class Cuenta:
    def __init__(self, volcado, estatico, conf):
        self.conf = conf
        self.raw = volcado
        self.tipos_heroe = _clave_int(estatico.get("heroTypes"))
        self.tipos_hab = _clave_int(estatico.get("skillTypes"))
        sk = (estatico.get("artifactData") or {}).get("setKinds", {})
        self.sets = {str(k): v for k, v in sk.items()} if isinstance(sk, dict) else {s["setKindId"]: s for s in sk}
        from .campeones_extra import corregir_sets
        self.sets_corregidos = corregir_sets(self.sets)
        self.artefactos = {}
        for a in volcado.get("artifacts", []):
            a = dict(a)
            a["_portador"] = None
            self.artefactos[a["id"]] = a
        # Portador real de cada artefacto: CUALQUIER campeón (también los del almacén o de nivel bajo que la app no
        # analiza), para no proponer nunca como libre algo que está equipado.
        self.nombre_de = {}
        for h in volcado.get("heroes", []):
            self.nombre_de[h["id"]] = h.get("name") or str(h.get("typeId"))
            for aid in h.get("artifacts") or []:
                if aid in self.artefactos:
                    self.artefactos[aid]["_portador"] = h["id"]
        self.campeones = []
        from .config import nombre_en
        excl = [x.strip() for x in conf.ajustes.get("excluir_campeones", "").split(";") if x.strip()]
        for h in volcado.get("heroes", []):
            c = Campeon(h, self)
            if nombre_en(c.nombre, excl) or h.get("inStorage") and conf.ajustes.get("ignorar_almacen", "SI") == "SI":
                continue
            if c.nivel < int(conf.ajustes.get("nivel_minimo", 50)):
                continue
            self.campeones.append(c)
        # Habilidades cambiadas en el juego después de los datos de RSL Helper
        from .campeones_extra import REBALANCEOS
        fecha_datos = str(volcado.get("_datos_juego_fecha") or "")[:10]
        # La fecha del archivo puede cambiar al copiarlo: se acota con campeones que faltan en los datos del juego
        # (si falta uno, los datos son anteriores a su lanzamiento). Las habilidades que añade la app llevan ids ≥ 9e8
        from .campeones_extra import LANZAMIENTOS
        reales = set()
        for t in self.tipos_heroe.values():
            n = t.get("name")
            n = n.get("localizedValue") if isinstance(n, dict) else n
            ids = [x for f in (t.get("forms") or [{}]) for x in (f.get("skillTypeIds") or [])]
            if n and not any(int(x) >= 900000000 for x in ids):
                reales.add(n)
        for nombre, fecha in LANZAMIENTOS.items():
            if nombre not in reales and (not fecha_datos or fecha <= fecha_datos):
                fecha_datos = fecha   # datos anteriores a ese lanzamiento (cota: el día del lanzamiento)
        self.fecha_datos_juego = fecha_datos
        for c in self.campeones:
            r = REBALANCEOS.get(c.nombre)
            c.rebalanceo = r if r and (not fecha_datos or r[1] >= fecha_datos) and not c.raw.get("_datos_juego") \
                else None
        for c in self.campeones:
            c.calcular()

    def info_set(self, set_kind):
        return self.sets.get(str(set_kind))


def cargar(carpeta_datos, conf):
    with open(os.path.join(carpeta_datos, "cuenta.json"), encoding="utf-8") as f:
        volcado = json.load(f)
    with open(os.path.join(carpeta_datos, "estatico.json"), encoding="utf-8") as f:
        estatico = json.load(f)
    return Cuenta(volcado, estatico, conf)


# ----------------------------------------------------------------------------
# Stats a partir de base + artefactos + sets + Gran Salón
# ----------------------------------------------------------------------------
def sumar_bono(total, base, kind, absoluto, valor):
    s = STAT_RAID.get(kind)
    if not s:
        return
    if s in ("HP", "ATQ", "DEF", "VEL"):
        if absoluto:
            total[s] += float(valor)
        else:
            total[s] += base[s] * pct(valor) / 100.0
    elif s in ("PCRIT", "DCRIT"):
        total[s] += pct(valor)
    else:  # PREC, RES
        total[s] += float(valor)


def stats_con_artefactos(base, artefactos, cuenta, afinidad, extra_gs=True, faccion=None, rareza=None):
    total = dict(base)
    piezas = {}
    for a in artefactos:
        for b in [a.get("primaryBonus"), a.get("ascendBonus")] + list(a.get("secondaryBonuses") or []):
            if b:
                sumar_bono(total, base, b.get("kind"), b.get("isAbsolute", True),
                           float(b.get("value") or 0) + float(b.get("enhancement") or 0))
        sk = a.get("setKind")
        if sk and sk != "None":
            info = cuenta.info_set(sk) or {}
            if a.get("kind") not in ACCESORIOS or info.get("variable"):  # los accesorios solo cuentan en sets variables
                piezas[sk] = piezas.get(sk, 0) + 1
    for sk, n in piezas.items():
        info = cuenta.info_set(sk)
        if not info:
            continue
        if info.get("variable"):
            tramo = [v for v in info["variable"] if v.get("piezas", 0) <= n]
            if tramo:
                for b in max(tramo, key=lambda v: v["piezas"])["statBonuses"]:
                    sumar_bono(total, base, b.get("kind"), b.get("absolute", False), b.get("value", 0))
            continue
        veces = n // max(1, int(info.get("artifactCount") or 2))
        for _ in range(veces):
            for b in info.get("statBonuses") or []:
                sumar_bono(total, base, b.get("kind"), b.get("absolute", False), b.get("value", 0))
    g = cuenta.conf.guardian(faccion, rareza) if faccion else None
    if g:
        for stat, val in g["bonos"].items():
            if stat in ("HP", "ATQ", "DEF"):
                total[stat] += base[stat] * val / 100.0
            else:
                total[stat] += val
    if extra_gs:
        for stat, val in cuenta.conf.bono_gran_salon(afinidad).items():
            if stat in ("HP", "ATQ", "DEF"):
                total[stat] += base[stat] * val / 100.0
            else:
                total[stat] += val
    return total, piezas


class Campeon:
    def __init__(self, h, cuenta):
        self.cuenta = cuenta
        self.raw = h
        self.id = h["id"]
        self.tipo = cuenta.tipos_heroe.get(int(h.get("typeId", 0)), {})
        self.nombre = h.get("name") or texto(self.tipo.get("name")) or "Campeón %s" % self.id
        self.faccion = h.get("fraction") or self.tipo.get("faction") or "Desconocida"
        self.afinidad = (h.get("element") or self.tipo.get("affinity") or "").lower()
        self.rareza = h.get("rarity") or self.tipo.get("rarity") or ""
        self.rol = h.get("role") or ""
        self.nivel = int(h.get("level") or 0)
        g = str(h.get("grade") or "")
        self.estrellas = int(re.sub(r"\D", "", g) or 0)
        self.ids_artefactos = list(h.get("artifacts") or [])
        self.base = {
            "HP": float(h.get("health") or 0), "ATQ": float(h.get("attack") or 0),
            "DEF": float(h.get("defense") or 0), "VEL": float(h.get("speed") or 0),
            "RES": float(h.get("resistance") or 0), "PREC": float(h.get("accuracy") or 0),
            "PCRIT": pct(h.get("criticalChance") or 0), "DCRIT": pct(h.get("criticalDamage") or 0),
        }
        if not self.base["ATQ"] and self.tipo.get("forms"):
            u = self.tipo["forms"][0].get("unscaledStats", {})
            for k, s in STAT_RAID.items():
                self.base[s] = pct(u.get(k, 0)) if s in ("PCRIT", "DCRIT") else float(u.get(k, 0))
            self.base_aproximada = True
        else:
            self.base_aproximada = False

    # ------------------------------------------------------------------
    def calcular(self):
        arts = [self.cuenta.artefactos[i] for i in self.ids_artefactos if i in self.cuenta.artefactos]
        self.stats, self.sets_actuales = stats_con_artefactos(self.base, arts, self.cuenta, self.afinidad,
                                                                     faccion=self.faccion, rareza=self.rareza)
        self._analizar_habilidades()
        piezas = {}
        for a in arts:
            if a.get("kind") not in ACCESORIOS and a.get("setKind"):
                piezas[str(a["setKind"])] = piezas.get(str(a["setKind"]), 0) + 1
        for k, n in piezas.items():
            info = self.cuenta.info_set(k) or {}
            if n >= 4 and "lifesteal" in texto(info.get("name")).lower().replace(" ", ""):
                self._etiquetar("ROBO_VIDA", False, 0, "Set Lifesteal", False)

    def _habilidades(self):
        hs = []
        ids = [s.get("typeId") for s in (self.raw.get("skills") or [])]
        niveles = {s.get("typeId"): int(s.get("level") or 1) for s in (self.raw.get("skills") or [])}
        if not ids and self.tipo.get("forms"):
            ids = self.tipo["forms"][0].get("skillTypeIds", [])
        for i, tid in enumerate(ids):
            st = self.cuenta.tipos_hab.get(int(tid))
            if st:
                hs.append((i, st, niveles.get(tid, 1)))
        return hs

    def _analizar_habilidades(self):
        self.etiquetas = {}       # etiqueta -> dict(aoe, equipo, cd, hab, resistible)
        self.danio_habs = []      # (nombre, cd, multiplicador evaluado, aoe)
        self.escala = {"ATK": 0.0, "DEF": 0.0, "HP": 0.0}
        self.necesita_prec = False
        self.escudos_aliados = []   # (tipo de escudo, multiplicador, enfriamiento): escudos que pone a todo el equipo
        self.habs_escudo = set()    # habilidades cuyo daño sube con la suma de escudos propios (p. ej. Titus)
        # Perjuicios que el juego hace irresistibles cuando el campeón tiene Escudo (Titus): si existe en la misma
        # habilidad una variante sin resistencia, no necesita PRECISIÓN mientras el equipo le ponga escudo
        self.prec_solo_sin_escudo = False
        irresistibles_con_escudo = {}
        for idx, st, nivel in self._habilidades():
            efs = st.get("effects") or []
            if any("OwnerHasEffectOfKind(Shield_KindId)" in str(ef.get("condition") or "") for ef in efs):
                for ef in efs:
                    for inf in (ef.get("applyStatusEffectParams") or {}).get("statusEffectInfos") or []:
                        if str(inf.get("applyMode")) in ("0", "Unresistable"):
                            irresistibles_con_escudo.setdefault(id(st), set()).add(inf.get("typeId"))
        for idx, st, nivel in self._habilidades():
            nombre_h = texto(st.get("name")) or "A%d" % (idx + 1)
            irr_escudo = irresistibles_con_escudo.get(id(st), set())
            cd = int(st.get("cooldown") or 0)
            bono_danio = 0.0
            for i, up in enumerate(st.get("upgrades") or []):
                if i < nivel - 1 and str(up.get("type")) in ("Attack", "0"):
                    bono_danio += pct(up.get("value", 0)) / 100.0
                elif i < nivel - 1 and str(up.get("type")) in ("CooldownReduction", "3"):
                    cd = max(0, cd - int(round(up.get("value", 1) or 1)))  # libros que reducen el enfriamiento
            danio_hab, aoe_hab, golpes = 0.0, False, 0
            for ef in st.get("effects") or []:
                kind = nombre_enum(ef.get("kindId"), EFFECTKINDID)
                tp = ef.get("targetParams") or {}
                objetivo = nombre_enum(tp.get("targetType"), EFFECTTARGETTYPE)
                a_todos = objetivo in OBJETIVO_TODOS
                if kind == "Damage":
                    mult = ef.get("multiplier") or ""
                    for v in self.escala:
                        if re.search(r"\b%s\b" % v, mult):
                            self.escala[v] += 1
                    var = {"ATK": self.stats["ATQ"], "DEF": self.stats["DEF"], "HP": self.stats["HP"],
                           "SPD": self.stats["VEL"], "ACC": self.stats["PREC"], "RES": self.stats["RES"]}
                    golpes += max(1, int(ef.get("count") or 1))
                    if "SHIELDS_SUM_VALUE" in mult:
                        self.habs_escudo.add(nombre_h)
                    val = evaluar_multiplicador(mult, var) * max(1, int(ef.get("count") or 1))
                    danio_hab += val
                    aoe_hab = aoe_hab or a_todos
                    if re.search(r"\b(TRG_HP|TRG_B_HP|TRG_DSTR_HP)\b", mult):
                        self._etiquetar("DANIO_VIDA_ENEMIGA", a_todos, cd, nombre_h, False)
                    if (ef.get("damageParams") or {}).get("isFixed"):
                        self._etiquetar("DANIO_FIJO", a_todos, cd, nombre_h, False)
                    continue
                if kind in ("ApplyDebuff", "ApplyBuff", "ApplyOrProlongDebuff"):
                    infos = (ef.get("applyStatusEffectParams") or {}).get("statusEffectInfos") or []
                    for inf in infos:
                        est = nombre_enum(inf.get("typeId"), STATUSEFFECTTYPEID)
                        if est in ("Shield", "MagmaShield") and a_todos and ef.get("multiplier"):
                            self.escudos_aliados.append((est, ef.get("multiplier"), cd))
                        et = ESTADO_A_ETIQUETA.get(est)
                        if not et:
                            continue
                        resistible = et in ETIQUETAS_PERJUICIO and str(inf.get("applyMode")) not in ("0", "Unresistable")
                        if resistible and inf.get("typeId") in irr_escudo:
                            resistible = False
                            self.prec_solo_sin_escudo = True
                        if resistible:
                            self.necesita_prec = True
                        self._etiquetar(et, a_todos, cd, nombre_h, resistible)
                        if est == "Freeze":
                            self._etiquetar("CONGELAR", a_todos, cd, nombre_h, resistible)
                    if kind == "ApplyOrProlongDebuff":
                        self._etiquetar("EXTIENDE_DEBUFFS", a_todos, cd, nombre_h, False)
                    continue
                et = EFECTO_A_ETIQUETA.get(kind)
                if et:
                    self._etiquetar(et, a_todos, cd, nombre_h, kind in ("ReduceStamina", "RemoveBuff",
                                                                      "StealBuff", "IncreaseCooldown"))
                    if kind in ("ReduceStamina", "RemoveBuff", "StealBuff", "IncreaseCooldown"):
                        self.necesita_prec = True
            if golpes >= 3:
                self._etiquetar("MULTIGOLPE", aoe_hab, cd, nombre_h, False)
            if danio_hab > 0:
                self.danio_habs.append((nombre_h, cd, danio_hab * (1 + bono_danio), aoe_hab))
                if aoe_hab:
                    self._etiquetar("AOE", True, cd, nombre_h, False)
        self.escala_principal = max(self.escala, key=self.escala.get) if any(self.escala.values()) else "ATK"
        self.indice_danio = self._indice_danio(self.stats)

    def _etiquetar(self, et, a_todos, cd, hab, resistible):
        prev = self.etiquetas.get(et)
        nuevo = {"todos": a_todos, "cd": cd, "hab": hab, "resistible": resistible}
        if prev is None or (a_todos and not prev["todos"]) or (cd < prev["cd"] and a_todos == prev["todos"]):
            self.etiquetas[et] = nuevo

    def _indice_danio(self, stats):
        """Daño medio por turno x turnos relativos (velocidad/100). Valor RELATIVO para comparar."""
        if not self.danio_habs:
            return 0.0
        # Recalcular multiplicadores con las stats indicadas
        factor = {"ATK": stats["ATQ"] / max(1.0, self.stats["ATQ"]),
                  "DEF": stats["DEF"] / max(1.0, self.stats["DEF"]),
                  "HP": stats["HP"] / max(1.0, self.stats["HP"])}[self.escala_principal]
        a1 = self.danio_habs[0][2] if self.danio_habs[0][1] == 0 else 0.0
        tasa = a1
        for nombre, cd, d, aoe in self.danio_habs:
            if cd > 0:
                tasa += max(0.0, d - a1) / cd
        crit = 1 + min(stats["PCRIT"], 100) / 100.0 * stats["DCRIT"] / 100.0
        if getattr(self, "habs_escudo", None) and tasa > 0:
            parte = sum(max(0.0, d - a1) / cd for nombre, cd, d, aoe in self.danio_habs
                        if cd > 0 and nombre in self.habs_escudo)
            if self.danio_habs[0][0] in self.habs_escudo and self.danio_habs[0][1] == 0:
                parte += a1
            self.parte_escudo = parte / tasa
        return tasa * factor * crit * stats["VEL"] / 100.0

    def aplicar_ajuste(self, dif):
        """Ajuste de calibración (stats del juego - stats calculadas): maestrías, bendiciones, etc."""
        self.ajuste = dict(dif)
        for k, v in dif.items():
            self.stats[k] += v
        self.indice_danio = self._indice_danio(self.stats)

    def fijar_stats(self, objetivo):
        """Stats totales vistas en la ficha del juego (con equipo y reliquia, sin zona): sustituyen a la
        calibración de RSL Helper. Devuelve el ajuste aplicado."""
        previo = getattr(self, "ajuste", None) or {}
        for k, v in previo.items():
            self.stats[k] -= v
        dif = {k: objetivo[k] - self.stats[k] for k in objetivo if k in self.stats}
        self.reliquia_en_stats = True
        self.aplicar_ajuste(dif)
        return dif

    def con_ajuste(self, stats):
        aj = getattr(self, "ajuste", None)
        if not aj:
            return stats
        return {k: v + aj.get(k, 0) for k, v in stats.items()}

    def indice_danio_con(self, stats):
        return self._indice_danio(stats)

    def resumen_etiquetas(self):
        out = []
        for et, d in sorted(self.etiquetas.items()):
            out.append(et + ("*" if d["todos"] else ""))
        return ", ".join(out)

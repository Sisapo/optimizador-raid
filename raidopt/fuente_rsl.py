"""Lectura de la cuenta desde RSL Helper (solo lectura; trabaja sobre una copia de su base de datos).

Construye datos/cuenta.json y datos/estatico.json:
  - Campeones, artefactos (con ascensión) y registro de batallas: base de datos de RSL Helper
    (%APPDATA%\\RslHelper\\Config\\<cuenta>_RSLHelper.db)
  - Habilidades, tipos de campeón y sets (también los variables, con accesorios): rslSim.dat de RSL Helper
Lo que RSL Helper no guarda se cubre así: Area Bonuses, reliquias y equipos en la configuración; habilidades
al nivel máximo; Gran Salón, guardianes, maestrías, bendición y empoderamiento mediante la calibración con las
stats sin equipo que sí guarda RSL Helper.
"""
import json
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime

from .rslhelper import carpeta_por_defecto
import glob

Q = 2 ** 32
STAT = {1: "Health", 2: "Attack", 3: "Defense", 4: "Speed", 5: "Resistance", 6: "Accuracy", 7: "CriticalChance",
        8: "CriticalDamage", 9: "CriticalHeal"}
RANURA = {1: "Helmet", 2: "Chest", 3: "Gloves", 4: "Boots", 5: "Weapon", 6: "Shield", 7: "Ring", 8: "Cloak", 9: "Banner"}
RAREZA = {1: "Common", 2: "Uncommon", 3: "Rare", 4: "Epic", 5: "Legendary", 6: "Mythic"}
AFINIDAD = {1: "magic", 2: "force", 3: "spirit", 4: "void"}
FACCION = {0: "Unknown", 1: "BannerLords", 2: "HighElves", 3: "SacredOrder", 4: "CovenOfMagi", 5: "OgrynTribes",
           6: "LizardMen", 7: "Skinwalkers", 8: "Orcs", 9: "Demonspawn", 10: "UndeadHordes", 11: "DarkElves",
           12: "KnightsRevenant", 13: "Barbarians", 14: "NyresanElves", 15: "Samurai", 16: "Dwarves", 17: "Argonites"}
SETS = ["None", "Hp", "AttackPower", "Defense", "AttackSpeed", "CriticalChance", "CriticalDamage", "Accuracy",
        "Resistance", "LifeDrain", "DamageIncreaseOnHpDecrease", "SleepChance", "BlockHealChance",
        "FreezeRateOnDamageReceived", "Stamina", "Heal", "BlockDebuff", "Shield", "GetExtraTurn", "IgnoreDefense",
        "DecreaseMaxHp", "StunChance", "DotRate", "ProvokeChance", "Counterattack", "CounterattackOnCrit",
        "AoeDamageDecrease", "CooldownReductionChance", "CriticalHealMultiplier"]
# Multiplicador de stats (ATQ/DEF/HP) a 6★ niveles 50 y 60 (valores del juego); el resto se aproxima y la
# calibración con las stats reales de RSL Helper corrige la diferencia.
MULT_6 = {50: 10.0633, 60: 11.0117}


def _mult(estrellas, nivel):
    if estrellas >= 6:
        if nivel >= 60:
            return MULT_6[60]
        return MULT_6[50] + (MULT_6[60] - MULT_6[50]) * max(0, nivel - 50) / 10.0 if nivel >= 50 else \
            MULT_6[50] * nivel / 50.0
    return max(1.0, MULT_6[60] * (estrellas / 6.0) * (nivel / 60.0) ** 0.5)


def _camel(x):
    if isinstance(x, dict):
        return {(k[:1].lower() + k[1:]): _camel(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_camel(v) for v in x]
    return x


def _habilidad(sk, nombre):
    s = _camel(sk)
    for ef in s.get("effects", []) or []:
        if "multiplierFormula" in ef:
            ef["multiplier"] = ef.pop("multiplierFormula")
        dp = ef.get("damageParams")
        if isinstance(dp, dict):
            dp["isFixed"] = bool(dp.get("isFixed"))
    s["upgrades"] = [{"type": u.get("skillBonusType"), "value": float(u.get("value", 0)) / Q}
                     for u in s.pop("skillLevelBonuses", []) or []]
    s["typeId"] = s.get("id")
    s["name"] = {"localizedValue": nombre}
    s["cooldown"] = s.get("cooldown", 0)
    return s


def ruta_registro(nombre, carpeta_rsl, player):
    """Ruta del archivo de registro de una batalla (battlelogs/<cuenta>/…) o None si ya no está."""
    if not nombre:
        return None
    ruta = nombre if os.path.exists(str(nombre)) else os.path.join(
        os.path.dirname(os.path.abspath(carpeta_rsl)), "battlelogs", player, os.path.basename(str(nombre).replace("\\", "/")))
    return ruta if os.path.exists(ruta) else None


def leer_registro_batalla(nombre, carpeta_rsl, player):
    """Equipo y stats reales en combate de una batalla grabada por RSL Helper (battlelogs/<cuenta>/*.jsonl.z).
    Devuelve {} si el archivo no está. Cada héroe: id (= id del campeón), tipo, stats en batalla (con zona,
    reliquia, aura y pasivas de inicio) y enfriamientos reales de sus habilidades (para ver los libros)."""
    import zlib
    if not nombre:
        return {}
    ruta = nombre if os.path.exists(str(nombre)) else os.path.join(
        os.path.dirname(os.path.abspath(carpeta_rsl)), "battlelogs", player, os.path.basename(str(nombre).replace("\\", "/")))
    if not os.path.exists(ruta):
        return {}
    try:
        datos = open(ruta, "rb").read()
        for _ in range(12):   # RSL Helper a veces comprime varias veces el mismo archivo (nombre .z.z.z…)
            try:
                datos = zlib.decompress(datos)
            except zlib.error:
                break
        lineas = datos.decode("utf-8", "replace").splitlines()
    except Exception:
        return {}
    con_stats, ultimo = None, None
    # Daño de cada campeón al enemigo: cada golpe se apunta al que lanzó la habilidad en ese momento. Los golpes
    # en el turno del enemigo (Veneno, Quemadura, contraataques…) van a «otros». La suma cuadra con el daño
    # recibido que graba RSL Helper (comprobado: Quimera 31/12/2026, 109.452.538 de 109.453.137)
    danio_id, propios, enemigos_id = {}, set(), set()
    # Curva de daño: daño acumulado por turno (turno del contador del juego), para comparar el ritmo con tu récord
    curva, acum = [], 0
    rec_prev = None
    for ln in lineas:
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("type") != "battleLiveState":
            continue
        ultimo = d
        if con_stats is None and d.get("hasStats"):
            con_stats = d
        for t in d.get("teams") or []:
            for h in t.get("heroes") or []:
                (propios if t.get("isPlayer") else enemigos_id).add(h.get("id"))
        prod = (d.get("cast") or {}).get("producer")
        ev_linea = 0
        for e in d.get("events") or []:
            if e.get("k") == "dmg" and e.get("t") in enemigos_id and e.get("t") not in propios:
                ev_linea += e.get("v") or 0
        rec_linea = sum(h.get("dmgTaken") or 0 for t in d.get("teams") or [] if not t.get("isPlayer")
                        for h in t.get("heroes") or [])
        if rec_prev is not None and rec_linea - rec_prev > ev_linea:
            # Daño que RSL Helper no apunta como golpe (Veneno, Quemadura de VIDA y otros al empezar un turno): va a
            # «otros» para que el reparto cuadre con el daño total (comprobado: Quimera 01/01/2027)
            danio_id["otros"] = danio_id.get("otros", 0) + (rec_linea - rec_prev - ev_linea)
        if rec_linea:
            rec_prev = rec_linea
        for e in d.get("events") or []:
            if e.get("k") == "skill" and e.get("producer") is not None:
                prod = e["producer"]
            elif e.get("k") == "dmg" and e.get("t") in enemigos_id and e.get("t") not in propios:
                clave = prod if prod in propios else "otros"
                danio_id[clave] = danio_id.get(clave, 0) + (e.get("v") or 0)
                acum += e.get("v") or 0
        recibido = sum(h.get("dmgTaken") or 0 for t in d.get("teams") or [] if not t.get("isPlayer")
                       for h in t.get("heroes") or [])
        turno = d.get("turn") or 0
        if turno and (not curva or turno - curva[-1][0] >= 5 or d.get("finished")):
            curva.append([turno, d.get("bossTurns") or 0, max(recibido, acum)])
    if not ultimo:
        return {}
    stats_por_id = {}
    for t in (con_stats or {}).get("teams") or []:
        if t.get("isPlayer"):
            for h in t.get("heroes") or []:
                st = h.get("stats") or {}
                stats_por_id[h.get("inv")] = {"HP": h.get("maxHp"), "ATQ": st.get("atk"), "DEF": st.get("def"),
                                              "VEL": st.get("spd"), "RES": st.get("res"), "PREC": st.get("acc"),
                                              "PCRIT": st.get("critCh"), "DCRIT": st.get("critDmg")}
    equipo = []
    for t in ultimo.get("teams") or []:
        if not t.get("isPlayer"):
            continue
        for h in sorted(t.get("heroes") or [], key=lambda x: x.get("slot") or 0):
            habs = [{"tipo": x.get("t"), "cd_base": x.get("base"), "cd_real": x.get("max")}
                    for x in h.get("skills") or [] if (x.get("t") or 0) < 100000]
            equipo.append({"id": h.get("inv"), "tipo": h.get("typeId"), "nivel": h.get("lvl"),
                           "muerto": bool(h.get("dead")), "stats": stats_por_id.get(h.get("inv")), "habilidades": habs,
                           "danio": danio_id.get(h.get("id"), 0)})
    # Hydra: RSL Helper solo sigue las 16 primeras cabezas. Si caen todas, el combate sigue (las nuevas no salen
    # en el registro) y su daño total se queda corto: se marca como mínimo (comprobado el 15/12/2026)
    enemigos = [h for t in ultimo.get("teams") or [] if not t.get("isPlayer") for h in t.get("heroes") or []]
    minimo = bool(enemigos) and len(enemigos) >= 16 and all(h.get("dead") for h in enemigos)
    # Rivales (en Arena son campeones de otro jugador; se guardan su tipo y nivel, no más)
    rivales = [{"tipo": h.get("typeId"), "nivel": h.get("lvl"), "muerto": bool(h.get("dead"))}
               for h in sorted(enemigos, key=lambda x: x.get("slot") or 0)][:6] if len(enemigos) <= 6 else []
    # Stats REALES de los enemigos en esta batalla (con los modificadores de la semana/temporada que rslSim.dat no
    # trae): la PREC y la RES que pide cada modo se miden contra ellas
    enem_stats, vistos = [], set()
    for t in (con_stats or {}).get("teams") or []:
        if t.get("isPlayer"):
            continue
        for h in t.get("heroes") or []:
            st = h.get("stats") or {}
            if not st or h.get("typeId") in vistos:
                continue
            vistos.add(h.get("typeId"))
            enem_stats.append({"tipo": h.get("typeId"), "nivel": h.get("lvl"), "HP": h.get("maxHp"),
                               "RES": st.get("res"), "PREC": st.get("acc"), "VEL": st.get("spd"),
                               "jefe": bool(h.get("boss"))})
    if minimo and curva:
        # Cuando caen las 16 cabezas que sigue RSL Helper, el daño a las nuevas ya no se ve: la curva se corta en el
        # último turno en que subió (más allá sería falsa: plana mientras en el juego sigue subiendo)
        tope = max(p[2] for p in curva)
        curva = curva[:next(i for i, p in enumerate(curva) if p[2] >= tope) + 1]
    return {"equipo": equipo, "danio_otros": danio_id.get("otros", 0), "enemigos_stats": enem_stats,
            "region": ultimo.get("regionTypeId"), "terminada": bool(ultimo.get("finished")),
            "fase_archivo": ultimo.get("stageId"), "danio_minimo": minimo, "rivales": rivales, "curva": curva}


def reliquias_de_batallas(carpeta_rsl, player, d):
    """Reliquia y piedras que llevaba cada campeón en sus batallas grabadas (battlelogs/<cuenta>/*.jsonl.z).

    RSL Helper guarda la reliquia en el registro como una habilidad más del campeón: los ids 3.000.000+ son
    habilidades de reliquia y los 4.000.000+ de piedras (RelicData de rslSim.dat). El nivel y el rango NO se
    graban: se toman de la hoja Reliquias. Devuelve {id_campeón: {...}} con la batalla más reciente de cada uno."""
    import glob
    import zlib
    txt0 = _txt_de(d)
    txt = lambda o: txt0(o).replace("\ufffd", "'")
    rd = d.get("RelicData", {})
    rel = {s: r for r in rd.get("RelicTypes", []) for s in r.get("SkillIds") or []}
    pie = {s: p for p in rd.get("RelicStoneTypes", []) for s in p.get("SkillIds") or []}
    carpeta = os.path.join(os.path.dirname(os.path.abspath(carpeta_rsl)), "battlelogs", player)
    out = {}
    for ruta in sorted(glob.glob(os.path.join(carpeta, "*.jsonl*"))):
        fecha = os.path.basename(ruta)[:15]  # AAAAMMDD_HHMMSS del nombre del archivo
        try:
            datos = open(ruta, "rb").read()
            for _ in range(12):
                try:
                    datos = zlib.decompress(datos)
                except zlib.error:
                    break
            primera = next((json.loads(x) for x in datos.decode("utf-8", "replace").splitlines()
                            if '"battleLiveState"' in x), None)
        except Exception:
            continue
        for t in (primera or {}).get("teams") or []:
            if not t.get("isPlayer"):
                continue
            for h in t.get("heroes") or []:
                habs = [x.get("t") for x in h.get("skills") or []]
                r = next((rel[x] for x in habs if x in rel), None)
                if h.get("inv") is None:
                    continue
                piedras = [txt(pie[x].get("Name", {})) for x in habs if x in pie]
                out[h["inv"]] = {"campeon_id": h["inv"], "fecha": fecha, "reliquia_id": r["Id"] if r else None,
                                 "reliquia": txt(r.get("Name", {})) if r else "",
                                 "rareza": RAREZA.get(r.get("Rarity"), "") if r else "", "piedras": piedras}
    return out


def _registro_valido(b, carpeta_rsl, player):
    """Solo se acepta el registro si es de la misma fase que la batalla (RSL Helper a veces reutiliza un archivo
    de otra batalla con el nombre terminado en .z.z…: en ese caso el equipo no se conoce)."""
    r = leer_registro_batalla(b.get("FileName"), carpeta_rsl, player)
    if r and r.get("fase_archivo") not in (None, b.get("StageId")):
        return {"equipo": [], "aviso": "registro de RSL Helper dañado (archivo de otra batalla)"}
    return r


def _con_nombres(b, tipos, txt):
    """Pone el nombre (datos del juego) a cada enemigo con stats de la batalla."""
    for e in b.get("enemigos_stats") or []:
        t = tipos.get(e.get("tipo"))
        if t:
            e["nombre"] = txt(t.get("Name", {}))
    return b


def cargar_sim(ruta):
    """Lee rslSim.dat de RSL Helper o la copia reducida que trae la app (recursos/datos_juego_base.json.gz)."""
    if ruta.endswith(".gz"):
        import gzip
        with gzip.open(ruta, "rb") as fh:
            raw = fh.read()
    else:
        with open(ruta, "rb") as fh:
            raw = fh.read()
    d, _ = json.JSONDecoder().raw_decode(raw.decode("utf-8", "replace"))
    return d


def _txt_de(d):
    loc = d.get("StaticDataLocalization", {})
    return lambda o: loc.get(o.get("Key"), o.get("DefaultValue", "")) if isinstance(o, dict) else str(o)


def stats_base(t, estrellas, nivel):
    """Stats sin equipo de un tipo de campeón a sus estrellas y nivel (datos del juego)."""
    forma = (t.get("Forms") or [{}])[0]
    b = forma.get("BaseStats", {})
    m = _mult(int(estrellas or 6), int(nivel or 60))
    return {"health": round(b.get("Health", 0) / Q * m * 15),
            "attack": round(b.get("Attack", 0) / Q * m), "defense": round(b.get("Defence", 0) / Q * m),
            "speed": b.get("Speed", 0) / Q, "resistance": b.get("Resistance", 0) / Q,
            "accuracy": b.get("Accuracy", 0) / Q, "criticalChance": b.get("CriticalChance", 0) / Q,
            "criticalDamage": b.get("CriticalDamage", 0) / Q}


def estatico_desde_sim(d, usados):
    """Datos estáticos en el formato de la app (tipos de campeón, habilidades usadas y sets)."""
    txt = _txt_de(d)
    tipos = {h["Id"]: h for h in d["HeroData"]["HeroTypes"]}
    habil = {s["Id"]: s for s in d["SkillData"]["SkillTypes"]}
    hero_types = {}
    usados = set(usados)
    for i, t in tipos.items():
        formas = t.get("Forms") or [{}]
        forma = formas[0]
        hero_types[i] = {"typeId": i, "name": {"localizedValue": txt(t.get("Name", {}))},
                         "faction": FACCION.get(t.get("Fraction"), "Unknown"), "rarity": RAREZA.get(t.get("Rarity"), ""),
                         "affinity": AFINIDAD.get(forma.get("Element"), ""),
                         # todas las formas (Metamorfosis: Androc, Mavara…); la primera es la de la ficha
                         "forms": [{"skillTypeIds": f.get("SkillTypeIds", [])} for f in formas]}
        # habilidades de la forma alternativa de los campeones de la cuenta
        if len(formas) > 1 and usados & set(forma.get("SkillTypeIds", [])):
            for f in formas[1:]:
                usados.update(f.get("SkillTypeIds", []))
    skill_types = {i: _habilidad(habil[i], txt(habil[i].get("Name", {}))) for i in usados if i in habil}
    set_kinds = {}
    for s in d["ArtifactData"].get("SetInfos", []):
        sid = s.get("ArtifactSetKindId")
        sb = s.get("StatBonus")
        bonos = sb if isinstance(sb, list) else ([sb] if sb else [])
        set_kinds[str(sid)] = {"setKindId": str(sid), "artifactCount": s.get("ArtifactCount", 2),
                               "name": {"localizedValue": txt(s.get("Name", {})) or (SETS[sid] if sid < len(SETS) else str(sid))},
                               "statBonuses": [{"kind": STAT.get(x.get("StatKindId")), "absolute": bool(x.get("IsAbsolute")),
                                                "value": float(x.get("Value", 0)) / Q} for x in bonos if x],
                               # Sets variables (Stone Skin, Feral…): bonos acumulados según nº de piezas, accesorios incluidos
                               "variable": [{"piezas": sub.get("ArtifactCount", 0),
                                             "statBonuses": [{"kind": STAT.get(x.get("StatKindId")),
                                                              "absolute": bool(x.get("IsAbsolute")),
                                                              "value": float(x.get("Value", 0)) / Q}
                                                             for x in sub.get("StatBonuses") or [] if x]}
                                            for sub in s.get("SubSetInfos") or []]}
    return {"heroTypes": hero_types, "skillTypes": skill_types, "artifactData": {"setKinds": set_kinds}}


def nivel_max_habilidad(d):
    habil = {s["Id"]: s for s in d["SkillData"]["SkillTypes"]}
    return lambda i: len(habil.get(i, {}).get("SkillLevelBonuses") or []) + 1


def guardar_base_juego(ruta_sim, destino):
    """Copia reducida de los datos del juego (para quien no tenga RSL Helper): tipos de campeón, habilidades,
    fases, sets y reliquias, sin textos traducidos. La genera el mantenedor con RSL Helper instalado."""
    import gzip
    d = cargar_sim(ruta_sim)
    sub = {k: d[k] for k in ("HeroData", "SkillData", "StageData", "ArtifactData", "RelicData") if k in d}
    txt0 = _txt_de(d)
    txt = lambda o: txt0(o).replace("\ufffd", "'")
    rd = d.get("RelicData", {})
    for grupo in (d["HeroData"]["HeroTypes"], d["SkillData"]["SkillTypes"], d["ArtifactData"].get("SetInfos", []),
                  rd.get("RelicTypes", []), rd.get("RelicStoneTypes", [])):
        for x in grupo:  # textos ya traducidos (inglés) para no depender de la tabla de textos
            for k in ("Name", "Description"):
                if isinstance(x.get(k), dict):
                    x[k] = {"DefaultValue": txt(x[k])}
    sub["HeroData"] = {"HeroTypes": d["HeroData"]["HeroTypes"]}
    sub["SkillData"] = {"SkillTypes": d["SkillData"]["SkillTypes"]}
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with gzip.open(destino, "wb", compresslevel=9) as fh:
        fh.write(json.dumps(sub, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    return destino


def construir(carpeta_datos, carpeta_rsl=None, ruta_sim=None):
    """Genera cuenta.json y estatico.json desde RSL Helper. Devuelve (n_campeones, n_artefactos)."""
    from .datosjuego import buscar_rslsim
    carpeta_rsl = carpeta_rsl or carpeta_por_defecto()
    dbs = sorted(glob.glob(os.path.join(carpeta_rsl, "*_RSLHelper.db")), key=os.path.getmtime)
    if not dbs:
        raise FileNotFoundError("No se encuentra la base de datos de RSL Helper en %s" % carpeta_rsl)
    ruta_sim = ruta_sim or buscar_rslsim()
    if not ruta_sim:
        raise FileNotFoundError("No se encuentra rslSim.dat (carpeta de instalación de RSL Helper). "
                                "Indícala en Ajustes > rslhelper_instalacion")
    player = os.path.basename(dbs[-1]).split("_RSLHelper.db")[0]
    tmp = os.path.join(tempfile.gettempdir(), "optimizador_rsl_fuente.db")
    shutil.copy2(dbs[-1], tmp)
    d = cargar_sim(ruta_sim)
    txt = _txt_de(d)
    tipos = {h["Id"]: h for h in d["HeroData"]["HeroTypes"]}
    habil = {s["Id"]: s for s in d["SkillData"]["SkillTypes"]}

    con = sqlite3.connect("file:%s?mode=ro" % tmp, uri=True)
    try:
        cc = [r[1] for r in con.execute("pragma table_info(Champs)")]
        champs = [dict(zip(cc, r)) for r in con.execute("select * from Champs")]
        ca = [r[1] for r in con.execute("pragma table_info(Artifacts)")]
        arts = [dict(zip(ca, r)) for r in con.execute("select * from Artifacts")]
        try:  # fases que has jugado (récord de turnos por fase): sirve para saber hasta dónde llegas en cada modo
            records = [{"fase": int(r[0]), "turnos": r[2]} for r in con.execute("select ID, Time, Turns from AccRecords")
                       if r[0]]
        except sqlite3.Error:
            records = []
        # Datos que el jugador guarda en RSL Helper (si los usa): campeones bloqueados, último uso de cada pieza y
        # equipos guardados (Champion Index > Save Preset: campeones + sus 9 piezas + stats en el momento de guardar)
        def _tabla(sql):
            try:
                return list(con.execute(sql))
            except sqlite3.Error:
                return []
        bloqueados = [r[0] for r in _tabla("select id from LockedChampions") if r[0]]
        ultimo_uso = {r[0]: str(r[1])[:19] for r in _tabla("select id, lastUse from LastUsedArtifacts") if r[0]}
        cp = [r[1] for r in _tabla("pragma table_info(TeamNameChampionPresets)")]
        presets_rsl = [dict(zip(cp, r)) for r in _tabla("select * from TeamNameChampionPresets order by TeamName, SortOrder")]
        try:  # registro de batallas de RSL Helper (si lo tienes activado)
            cb = [r[1] for r in con.execute("pragma table_info(BattleLogs)")]
            batallas = [dict(zip(cb, r)) for r in con.execute(
                "select * from BattleLogs order by StartedAt desc limit 300")]
        except sqlite3.Error:
            batallas = []
    finally:
        con.close()

    # ---- artefactos
    artefactos, por_campeon = [], {}
    for a in arts:
        def bono(i, fl, v, g, m=0):
            if not i or i <= 0 or i not in STAT:
                return None
            # m: bono extra de las piezas míticas en esa secundaria (columna s*mlvlid; p. ej. +4 % de crítico, +6 VEL);
            # cuenta igual que un glifo (comprobado en el probador del juego con las piezas de Titus, 02/01/2027)
            return {"kind": STAT[i], "isAbsolute": bool(fl), "value": float(v or 0) / Q,
                    "enhancement": (float(g or 0) + float(m or 0)) / Q, "level": 0}
        subs = [bono(a.get("s%did" % k), a.get("s%dfl" % k), a.get("s%dlvlid" % k), a.get("s%dgv" % k),
                     a.get("s%dmlvlid" % k)) for k in range(1, 5)]
        kind = RANURA.get(a.get("type"), "UnknownArtifact")
        accesorio = kind in ("Ring", "Cloak", "Banner")
        art = {"id": a["ID"], "kind": kind, "rank": "Stars%d" % (a.get("rank") or 0), "rarity": RAREZA.get(a.get("rarity"), ""),
               "level": a.get("lvl") or 0, "setKind": str(a.get("aset")) if a.get("aset") else None,
               "requiredFraction": FACCION.get(a.get("accset")) if accesorio and a.get("accset") else None,
               "sellPrice": a.get("price") or 0,
               "primaryBonus": bono(a.get("mid"), a.get("mfl"), a.get("mlvlid"), a.get("mgv")),
               "secondaryBonuses": [b for b in subs if b],
               "ascendLevel": max(0, a.get("ASCLEVEL") or 0),  # -1 = sin ascender
               "ascendBonus": bono(a.get("ASCID"), a.get("ASCFL"), a.get("ASCLVLID"), a.get("ASCGV"))
               if (a.get("ASCLEVEL") or 0) > 0 else None,
               "_ultimo_uso": ultimo_uso.get(a["ID"])}
        artefactos.append(art)
        if a.get("cID"):
            por_campeon.setdefault(a["cID"], []).append(a["ID"])

    # Las ranuras de la tabla Champs son lo que lleva el campeón ahora. El dueño (cID) de cada artefacto puede ir
    # retrasado tras cambiar piezas en el juego (RSL Helper no siempre lo reescribe): con ranuras, mandan ellas
    ranuras_db = ("Weapon", "Helmet", "Shield", "Glouves", "Chest", "Shoes", "Ring", "Amulett", "Banner")
    por_ranuras = {}
    if champs and all(k in champs[0] for k in ranuras_db):
        ids_art = {a["id"] for a in artefactos}
        por_ranuras = {c["ID"]: [c[k] for k in ranuras_db if c.get(k) and c[k] in ids_art] for c in champs}
        por_ranuras = {cid: lst for cid, lst in por_ranuras.items() if lst}
    # 1.º En vivo desde RSL Helper (ArtifactByHeroID): es lo que llevan ahora mismo, sin retrasos de su base de datos
    por_vivo, vivo_info = {}, None
    try:
        from . import rsl_vivo
        puerto = rsl_vivo.buscar_puerto(os.environ.get("RAIDOPT_RSL_PUERTO"))
        if not puerto:
            vivo_info = ("RSL Helper en vivo: su canal local no está abierto (ábrelo con el Sellfile Creator de RSL "
                         "Helper, botón del robot); se usa su base de datos")
        else:
            v = rsl_vivo.sincronizar(puerto)
            if v.get("player") and str(v["player"]) != str(player):
                vivo_info = "RSL Helper en vivo tiene abierta otra cuenta (%s): se usa su base de datos" % v["player"]
            elif v.get("equipo"):
                ids_art = {a["id"] for a in artefactos}
                por_vivo = {h: [i for _, i in sorted(r.items()) if i in ids_art] for h, r in v["equipo"].items()}
                por_vivo = {h: l for h, l in por_vivo.items() if l}
                vivo_info = "Equipo puesto leído en vivo de RSL Helper: %d campeones" % len(por_vivo)
    except Exception as ex:  # sin RSL Helper abierto o sin su canal: se sigue con la base de datos
        vivo_info = "Sin conexión en vivo con RSL Helper (%s): se usa su base de datos" % ex
    if vivo_info:
        print("  " + vivo_info)
    if por_vivo:
        por_campeon = por_vivo
    elif por_ranuras:
        por_campeon = por_ranuras
    else:
        # Algunas versiones de RSL Helper dejan las ranuras a 0 (visto el 01/01/2027): se usa el dueño (cID) de cada
        # artefacto. Si un campeón aparece con dos piezas en la misma ranura (dueño retrasado), se queda la usada
        # más recientemente y, a igualdad, la de más nivel
        art_por_id_ = {a["id"]: a for a in artefactos}
        limpio = {}
        for cid, lst in por_campeon.items():
            por_tipo = {}
            for i in lst:
                a = art_por_id_.get(i)
                if not a:
                    continue
                clave = (str(a.get("_ultimo_uso") or ""), a.get("level") or 0)
                if a["kind"] not in por_tipo or clave > por_tipo[a["kind"]][0]:
                    por_tipo[a["kind"]] = (clave, i)
            limpio[cid] = [v[1] for v in por_tipo.values()]
        por_campeon = limpio

    # ---- campeones
    heroes = []
    # Campeones que no están en rslSim.dat (posteriores a sus datos): habilidades de campeones_extra.py y stats
    # base aproximadas a partir del total que guarda RSL Helper. Sin ninguna de las dos, se avisan en el informe.
    from . import campeones_extra
    art_por_id = {a["id"]: a for a in artefactos}
    sets_juego = estatico_desde_sim(d, set())["artifactData"]["setKinds"]
    for c in champs:
        if c["HeroID"] in tipos:
            continue
        extra = campeones_extra.tipos_sim(c.get("Name") or "", c["HeroID"])
        if extra:
            heroe, habs = extra
            tipos[c["HeroID"]] = heroe
            d["HeroData"]["HeroTypes"].append(heroe)
            for h_ in habs:
                habil[h_["Id"]] = h_
                d["SkillData"]["SkillTypes"].append(h_)
    for c in champs:
        t = tipos.get(c["HeroID"]) or {}
        forma = (t.get("Forms") or [{}])[0]
        b = forma.get("BaseStats", {})
        m = _mult(int(c.get("Rang") or 6), int(c.get("Lvl") or 60))
        ids_hab = forma.get("SkillTypeIds", [])
        sin_tipo = not b
        if sin_tipo:
            spec = campeones_extra.CAMPEONES.get(c.get("Name") or "", {})
            if spec.get("base6"):
                f = m / MULT_6[60]
                b6 = spec["base6"]
                base_ = {"health": round(b6["HP"] * f), "attack": round(b6["ATK"] * f), "defense": round(b6["DEF"] * f),
                         "speed": b6["SPD"], "resistance": b6["RES"], "accuracy": b6["ACC"],
                         "criticalChance": b6["CR"], "criticalDamage": b6["CD"]}
            else:
                base_ = campeones_extra.base_desde_totales(
                    c, [art_por_id[i] for i in por_campeon.get(c["ID"], []) if i in art_por_id], sets_juego)
        heroes.append({
            "id": c["ID"], "typeId": c["HeroID"], "name": c.get("Name") or txt(t.get("Name", {})),
            "grade": "Stars%d" % (c.get("Rang") or 0), "level": c.get("Lvl") or 0,
            "fraction": FACCION.get(c.get("Fraction") or t.get("Fraction"), "Unknown"),
            "rarity": RAREZA.get(c.get("Rarity") or t.get("Rarity"), ""),
            "element": AFINIDAD.get(c.get("Affinity") or forma.get("Element"), ""),
            "role": str(forma.get("Role", "")), "empowerLevel": c.get("EmpLvl") or 0, "blessingGrade": c.get("BGrade") or 0,
            "inStorage": bool(c.get("Vault") or c.get("RVault")), "locked": False, "marker": "None",
            "health": round(b.get("Health", 0) / Q * m * 15),
            "attack": round(b.get("Attack", 0) / Q * m), "defense": round(b.get("Defence", 0) / Q * m),
            "speed": b.get("Speed", 0) / Q, "resistance": b.get("Resistance", 0) / Q,
            "accuracy": b.get("Accuracy", 0) / Q, "criticalChance": b.get("CriticalChance", 0) / Q,
            "criticalDamage": b.get("CriticalDamage", 0) / Q,
            "skills": [{"typeId": i, "level": len(habil.get(i, {}).get("SkillLevelBonuses") or []) + 1} for i in ids_hab],
            "artifacts": por_campeon.get(c["ID"], []), "masteries": [],
        })
        if sin_tipo:
            heroes[-1].update(base_)
            heroes[-1]["_datos_juego"] = "extra" if ids_hab else "faltan"
            heroes[-1]["_rsl_total"] = {k: c.get(k) for k in ("HP", "ATK", "DEF", "SPD", "RES", "ACC", "CritRate", "CritDamage")}

    usados = {s for h in heroes for s in [x["typeId"] for x in h["skills"]]}
    estatico = estatico_desde_sim(d, usados)

    os.makedirs(carpeta_datos, exist_ok=True)
    volcado = {"heroes": heroes, "artifacts": artefactos,
               "_extraido": datetime.now().isoformat(timespec="seconds"), "_fuente": "RSL Helper",
               "_datos_juego_fecha": datetime.fromtimestamp(os.path.getmtime(ruta_sim)).strftime("%Y-%m-%d")
               if os.path.exists(ruta_sim) else "",
               "_cuenta": {"name": player, "id": player},
               "_records": records,
               "_bloqueados_rsl": bloqueados,
               "_equipos_rsl": [{"equipo": p.get("TeamName"), "contenido": p.get("ContentID"), "campeon": p.get("ChampionID"),
                                 "piezas": [p.get(k) for k in ("weapon_id", "helmet_id", "shield_id", "gloves_id",
                                                               "chest_id", "boots_id", "ring_id", "amulett_id",
                                                               "banner_id") if p.get(k)],
                                 "stats": {"HP": p.get("snap_hp"), "ATQ": p.get("snap_atk"), "DEF": p.get("snap_def"),
                                           "VEL": p.get("snap_spd"), "PCRIT": p.get("snap_crate"),
                                           "DCRIT": p.get("snap_cdmg"), "PREC": p.get("snap_acc"),
                                           "RES": p.get("snap_res")}} for p in presets_rsl],
               "_reliquias_rsl": list(reliquias_de_batallas(carpeta_rsl, player, d).values()),
               "_batallas_rsl": [_con_nombres(dict({k: b.get(k) for k in ("BattleId", "StartedAt", "ContentKind",
                                                                           "StageId", "Element", "Difficulty",
                                                                           "BossTurns", "TeamTurns", "TotalDamage",
                                                                           "Result", "DurationMs", "FileName")},
                                                    **_registro_valido(b, carpeta_rsl, player)), tipos, txt)
                                 for b in batallas]}
    with open(os.path.join(carpeta_datos, "cuenta.json"), "w", encoding="utf-8") as f:
        json.dump(volcado, f, ensure_ascii=False)
    with open(os.path.join(carpeta_datos, "estatico.json"), "w", encoding="utf-8") as f:
        json.dump(estatico, f, ensure_ascii=False)
    return len(heroes), len(artefactos)


def velocidades_batalla(carpeta_rsl=None, limite=40):
    """VEL real (con la zona) de cada campeón en sus últimas batallas grabadas: la primera foto del registro de RSL
    Helper trae sus stats. Devuelve {id_campeón: {"fecha": "AAAA-MM-DD", "spd": n, "fase": id}} (la más reciente)."""
    import zlib
    carpeta_rsl = carpeta_rsl or carpeta_por_defecto()
    dbs = sorted(glob.glob(os.path.join(carpeta_rsl, "*_RSLHelper.db")), key=os.path.getmtime)
    if not dbs:
        return {}
    player = os.path.basename(dbs[-1]).split("_RSLHelper.db")[0]
    carpeta = os.path.join(os.path.dirname(os.path.abspath(carpeta_rsl)), "battlelogs", player)
    out = {}
    for ruta in sorted(glob.glob(os.path.join(carpeta, "*.jsonl*")), reverse=True)[:limite]:
        nombre = os.path.basename(ruta)
        fecha = "%s-%s-%s" % (nombre[:4], nombre[4:6], nombre[6:8])
        try:
            datos = open(ruta, "rb").read()
            for _ in range(12):
                try:
                    datos = zlib.decompress(datos)
                except zlib.error:
                    break
            primera = None
            for x in datos.decode("utf-8", "replace").splitlines():
                if '"battleLiveState"' in x and '"stats"' in x:
                    primera = json.loads(x)
                    break
        except Exception:
            continue
        for t in (primera or {}).get("teams") or []:
            if not t.get("isPlayer"):
                continue
            for h in t.get("heroes") or []:
                spd = (h.get("stats") or {}).get("spd")
                if h.get("inv") and spd and h["inv"] not in out:
                    out[h["inv"]] = {"fecha": fecha, "spd": int(spd), "fase": primera.get("stageId")}
    return out


def batallas_recientes(carpeta_rsl=None, limite=60):
    """Últimas batallas grabadas por RSL Helper, leídas en el momento (para seguir las metas intento a intento)."""
    carpeta_rsl = carpeta_rsl or carpeta_por_defecto()
    dbs = sorted(glob.glob(os.path.join(carpeta_rsl, "*_RSLHelper.db")), key=os.path.getmtime)
    if not dbs:
        return []
    player = os.path.basename(dbs[-1]).split("_RSLHelper.db")[0]
    tmp = os.path.join(tempfile.gettempdir(), "optimizador_rsl_metas.db")
    shutil.copy2(dbs[-1], tmp)
    con = sqlite3.connect("file:%s?mode=ro" % tmp, uri=True)
    try:
        cb = [r[1] for r in con.execute("pragma table_info(BattleLogs)")]
        filas = [dict(zip(cb, r)) for r in con.execute(
            "select * from BattleLogs order by StartedAt desc limit %d" % int(limite))]
    except sqlite3.Error:
        filas = []
    finally:
        con.close()
    return [dict({k: b.get(k) for k in ("BattleId", "StartedAt", "ContentKind", "StageId", "Element", "Difficulty",
                                        "BossTurns", "TeamTurns", "TotalDamage", "Result", "DurationMs", "FileName")},
                 **_registro_valido(b, carpeta_rsl, player)) for b in filas]

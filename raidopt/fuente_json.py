"""Fuente alternativa: archivo de exportación de la cuenta (para quien no use RSL Helper).

Acepta el JSON «de cuenta» que comparten las herramientas de extracción de Raid: el formato de RaidExtractor
(heroes + artifacts), que es el que usan Gestal Raid Extractor, Xtender y otras al exportar o guardar la cuenta,
con variaciones en los nombres de los campos (heroes/champions, artifacts/gear, faction/fraction, stars/grade…).
También vale un .zip que contenga ese JSON.

Dónde ponerlo: la carpeta «importar» de la app (se usa el archivo más reciente) o la ruta de Ajustes →
archivo_importacion. La app solo LEE ese archivo: no se conecta al juego ni usa funciones de batalla automática
de ninguna herramienta.

Los datos del juego (habilidades, sets, fases) salen de rslSim.dat si tienes RSL Helper instalado o, si no, de la
copia reducida que trae la app (recursos/datos_juego_base.json.gz).
"""
import glob
import json
import os
import re
import zipfile
from datetime import datetime

from . import fuente_rsl as fr

EXTENSIONES = (".json", ".zip", ".txt")

STAT_ALIAS = {
    "health": "Health", "hp": "Health", "vida": "Health", "attack": "Attack", "atk": "Attack", "ataque": "Attack",
    "attackpower": "Attack", "defense": "Defense", "defence": "Defense", "def": "Defense", "defensa": "Defense",
    "speed": "Speed", "spd": "Speed", "velocidad": "Speed", "attackspeed": "Speed", "resistance": "Resistance",
    "res": "Resistance", "resistencia": "Resistance", "accuracy": "Accuracy", "acc": "Accuracy", "precision": "Accuracy",
    "criticalchance": "CriticalChance", "critchance": "CriticalChance", "critrate": "CriticalChance",
    "crate": "CriticalChance", "cr": "CriticalChance", "criticaldamage": "CriticalDamage", "critdamage": "CriticalDamage",
    "cdmg": "CriticalDamage", "cd": "CriticalDamage", "criticalheal": "CriticalHeal"}
PORCENTUALES = {"Speed": False, "Resistance": False, "Accuracy": False}  # siempre planas
SOLO_PCT = {"CriticalChance", "CriticalDamage", "CriticalHeal"}
RANURA_ALIAS = {"helmet": "Helmet", "helm": "Helmet", "casco": "Helmet", "chest": "Chest", "armor": "Chest",
                "armour": "Chest", "gloves": "Gloves", "gauntlets": "Gloves", "boots": "Boots", "botas": "Boots",
                "weapon": "Weapon", "arma": "Weapon", "shield": "Shield", "escudo": "Shield", "ring": "Ring",
                "anillo": "Ring", "cloak": "Cloak", "amulet": "Cloak", "amuleto": "Cloak", "banner": "Banner",
                "estandarte": "Banner"}
RAREZAS = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
ESTRELLAS_TXT = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
FACCION_ALIAS = {"sylvanwatchers": "NyresanElves", "shadowkin": "Samurai", "bannerlords": "BannerLords",
                 "banner lords": "BannerLords"}


def _n(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def _get(d, *claves, defecto=None):
    """Valor de la primera clave presente, sin distinguir mayúsculas, guiones ni espacios."""
    if not isinstance(d, dict):
        return defecto
    idx = {_n(k): v for k, v in d.items()}
    for c in claves:
        v = idx.get(_n(c))
        if v is not None:
            return v
    return defecto


def _num(x, defecto=0.0):
    try:
        if isinstance(x, str):
            x = x.replace("%", "").replace(",", ".").strip()
        return float(x)
    except (TypeError, ValueError):
        return defecto


def _estrellas(x):
    if isinstance(x, (int, float)):
        return int(x)
    t = _n(x).replace("stars", "")
    if t in ESTRELLAS_TXT:
        return ESTRELLAS_TXT[t]
    m = re.search(r"\d", t)
    return int(m.group()) if m else 0


def _rareza(x):
    if isinstance(x, (int, float)):
        return RAREZAS[int(x) - 1] if 1 <= int(x) <= 6 else ""
    return next((r for r in RAREZAS if _n(r) == _n(x)), str(x or ""))


def buscar_exportacion(base, ajustes=None):
    """Archivo a importar: el de Ajustes → archivo_importacion o el más reciente de la carpeta «importar»."""
    ruta = ((ajustes or {}).get("archivo_importacion") or "").strip().strip('"')
    if ruta and os.path.isfile(ruta):
        return ruta
    carpeta = ruta if ruta and os.path.isdir(ruta) else os.path.join(base, "importar")
    cands = [p for p in glob.glob(os.path.join(carpeta, "*")) if p.lower().endswith(EXTENSIONES)]
    return max(cands, key=os.path.getmtime) if cands else None


def _leer(ruta):
    if ruta.lower().endswith(".zip"):
        with zipfile.ZipFile(ruta) as z:
            nombres = [n for n in z.namelist() if n.lower().endswith(".json")]
            if not nombres:
                raise ValueError("El .zip no contiene ningún archivo .json")
            nombre = max(nombres, key=lambda n: z.getinfo(n).file_size)
            raw = z.read(nombre)
    else:
        with open(ruta, "rb") as fh:
            raw = fh.read()
    txt = raw.decode("utf-8-sig", "replace")
    d, _ = json.JSONDecoder().raw_decode(txt.strip())
    return d


def _buscar_listas(d):
    """Localiza las listas de campeones y artefactos aunque vengan anidadas (p. ej. {"account": {...}})."""
    heroes = _get(d, "heroes", "champions", "champs", "campeones")
    arts = _get(d, "artifacts", "artefacts", "gear", "equipment", "items", "artefactos")
    if heroes is None and isinstance(d, dict):
        for v in d.values():
            if isinstance(v, dict):
                h, a = _buscar_listas(v)
                if h is not None:
                    return h, a
    if isinstance(heroes, dict):
        heroes = list(heroes.values())
    if isinstance(arts, dict):
        arts = list(arts.values())
    return heroes, arts


def _bono(b, principal=False):
    if not isinstance(b, dict):
        return None
    kind = STAT_ALIAS.get(_n(_get(b, "kind", "stat", "statKind", "type", "name")))
    if not kind:
        return None
    absoluto = _get(b, "isAbsolute", "absolute", "flat", "isFlat")
    valor = _num(_get(b, "value", "val", "amount"))
    if absoluto is None:  # sin indicación: % si el valor es pequeño (0,15) o la stat solo existe en %
        absoluto = kind not in SOLO_PCT and (kind in PORCENTUALES or valor > 1.5)
        if isinstance(_get(b, "value"), str) and "%" in _get(b, "value"):
            absoluto = False
    absoluto = bool(absoluto) and kind not in SOLO_PCT
    if kind in PORCENTUALES:
        absoluto = True
    if not absoluto and valor > 1.5:  # «15» = 15 %
        valor /= 100.0
    mejora = _num(_get(b, "enhancement", "glyph", "glyphValue", "rolled", defecto=0))
    if not absoluto and mejora > 1.5:
        mejora /= 100.0
    return {"kind": kind, "isAbsolute": absoluto, "value": valor, "enhancement": 0.0 if principal else mejora,
            "level": int(_num(_get(b, "level", "rolls", defecto=0)))}


def _sets_por_nombre(estatico):
    out = {}
    for sid, s in estatico["artifactData"]["setKinds"].items():
        out[_n(s["name"]["localizedValue"])] = sid
        i = int(sid) if str(sid).isdigit() else -1
        if 0 <= i < len(fr.SETS):
            out[_n(fr.SETS[i])] = sid
    out.update({_n(k): v for k, v in {"Speed": "4", "Life": "1", "Offense": "2", "Defense": "3",
                                       "CriticalRate": "5", "CritRate": "5", "CritDamage": "6", "Lifesteal": "9",
                                       "Destroy": "10", "Frost": "13", "Immortal": "15", "Immunity": "16",
                                       "Relentless": "18", "Cruel": "19", "Savage": "19", "Stun": "21",
                                       "Toxic": "22", "Taunting": "23", "Retaliation": "24", "Avenging": "25",
                                       "Stalwart": "26", "Reflex": "27", "Curing": "28"}.items()})
    return out


def _artefacto(a, sets, portador=None):
    aid = _get(a, "id", "artifactId", "uid")
    if aid is None:
        return None, portador
    kind = RANURA_ALIAS.get(_n(_get(a, "kind", "slot", "type", "artifactType")), "UnknownArtifact")
    sraw = _get(a, "setKind", "set", "setId", "artifactSet")
    sid = None
    if sraw not in (None, "", 0, "None"):
        sid = str(int(sraw)) if str(sraw).isdigit() else sets.get(_n(sraw))
    fac = _get(a, "requiredFraction", "requiredFaction", "faction", "fraction")
    fac = FACCION_ALIAS.get(_n(fac), fac) if fac not in (None, "", "None", "Unknown") else None
    asc_lv = int(_num(_get(a, "ascendLevel", "ascension", "ascendedLevel", defecto=0)))
    subs = _get(a, "secondaryBonuses", "substats", "subStats", "secondary", defecto=[]) or []
    art = {"id": int(_num(aid)) if str(aid).isdigit() else aid, "kind": kind,
           "rank": "Stars%d" % _estrellas(_get(a, "rank", "stars", "grade")), "rarity": _rareza(_get(a, "rarity")),
           "level": int(_num(_get(a, "level", "lvl"))), "setKind": sid,
           "requiredFraction": fac if kind in ("Ring", "Cloak", "Banner") else None,
           "sellPrice": int(_num(_get(a, "sellPrice", "price", defecto=0))),
           "primaryBonus": _bono(_get(a, "primaryBonus", "mainStat", "primary", "main"), principal=True),
           "secondaryBonuses": [b for b in (_bono(x) for x in subs) if b],
           "ascendLevel": max(0, asc_lv),
           "ascendBonus": _bono(_get(a, "ascendBonus", "ascensionBonus")) if asc_lv > 0 else None}
    duenio = _get(a, "heroId", "championId", "ownerId", "equippedBy", "wearer")
    return art, (duenio if duenio not in (None, 0, "", -1) else portador)


def construir(carpeta_datos, ruta_archivo, ruta_sim=None):
    """Genera cuenta.json y estatico.json desde un archivo de exportación. Devuelve (n_campeones, n_artefactos)."""
    from .datosjuego import buscar_rslsim
    ruta_sim = ruta_sim or buscar_rslsim()
    if not ruta_sim:
        raise FileNotFoundError("Faltan los datos del juego (ni rslSim.dat ni recursos/datos_juego_base.json.gz)")
    d = _leer(ruta_archivo)
    heroes_in, arts_in = _buscar_listas(d)
    if not heroes_in:
        raise ValueError("El archivo no tiene una lista de campeones reconocible (heroes / champions)")
    sim = fr.cargar_sim(ruta_sim)
    txt = fr._txt_de(sim)
    tipos = {h["Id"]: h for h in sim["HeroData"]["HeroTypes"]}
    por_nombre = {}  # nombre → id base del tipo (los ids van de 10 en 10: base + nº de ascensiones)
    for i, t in sorted(tipos.items()):
        if i % 10 == 0 and not t.get("IsLocationOnly"):
            por_nombre.setdefault(_n(txt(t.get("Name", {}))), i)
    nivel_max = fr.nivel_max_habilidad(sim)
    estatico_sets = fr.estatico_desde_sim(sim, set())
    sets = _sets_por_nombre(estatico_sets)

    artefactos, por_campeon, vistos = [], {}, set()

    def meter(a, portador=None):
        art, duenio = _artefacto(a, sets, portador)
        if art and art["id"] not in vistos:
            vistos.add(art["id"])
            artefactos.append(art)
            if duenio is not None:
                por_campeon.setdefault(str(duenio), []).append(art["id"])

    for a in arts_in or []:
        meter(a)
    heroes = []
    for h in heroes_in:
        hid = _get(h, "id", "heroId", "championId", "uid")
        if hid is None:
            continue
        nombre = _get(h, "name", "heroName", "championName")
        if isinstance(nombre, dict):
            nombre = nombre.get("localizedValue") or nombre.get("DefaultValue")
        tid = _get(h, "typeId", "heroTypeId", "type", "championTypeId")
        tid = int(_num(tid)) if tid is not None and str(tid).lstrip("-").isdigit() else None
        est = _estrellas(_get(h, "grade", "stars", "rank", defecto=6))
        if tid not in tipos:
            # Id de tipo = base + nº de ascensiones; sin dato de ascensión se supone igual a las estrellas
            asc = _get(h, "ascension", "ascendLevel", "awakenLevel", "ascended")
            asc = min(6, int(_num(asc))) if asc is not None else min(6, est)
            base_id = (tid - tid % 10) if tid else por_nombre.get(_n(nombre))
            tid = next((x for x in ((base_id or 0) + asc, (base_id or 0) + 6, base_id) if x in tipos), None)
        t = tipos.get(tid) or {}
        datos_juego = None
        if not t:   # posterior a los datos del juego: habilidades de campeones_extra.py si las hay
            from . import campeones_extra as cx
            extra = cx.tipos_sim(nombre or "", tid or (900000 + len(heroes)))
            if extra:
                t, habs = extra
                tid = t["Id"]
                tipos[tid] = t
                sim["HeroData"]["HeroTypes"].append(t)
                sim["SkillData"]["SkillTypes"].extend(habs)
                datos_juego = "extra"
            else:
                datos_juego = "faltan"
        forma = (t.get("Forms") or [{}])[0]
        niv = int(_num(_get(h, "level", "lvl", defecto=60)))
        stats = fr.stats_base(t, est, niv)
        b6 = (cx.CAMPEONES.get(nombre or "", {}).get("base6") if datos_juego else None)
        if b6:
            f_ = fr._mult(est, niv) / fr.MULT_6[60]
            stats.update({"health": round(b6["HP"] * f_), "attack": round(b6["ATK"] * f_),
                          "defense": round(b6["DEF"] * f_), "speed": b6["SPD"], "resistance": b6["RES"],
                          "accuracy": b6["ACC"], "criticalChance": b6["CR"], "criticalDamage": b6["CD"]})
        for clave, alias in (("health", ("health", "hp")), ("attack", ("attack", "atk")),
                             ("defense", ("defense", "defence", "def")), ("speed", ("speed", "spd")),
                             ("resistance", ("resistance", "res")), ("accuracy", ("accuracy", "acc")),
                             ("criticalChance", ("criticalChance", "critRate", "critChance")),
                             ("criticalDamage", ("criticalDamage", "critDamage"))):
            v = _get(h, *alias)
            if isinstance(v, (int, float)) and v > 0:
                stats[clave] = float(v) * (100 if clave in ("criticalChance", "criticalDamage") and v < 3 else 1)
        hab = _get(h, "skills", "skillLevels", defecto=None)
        ids_hab = forma.get("SkillTypeIds", [])
        if isinstance(hab, list) and hab and isinstance(hab[0], dict):
            skills = [{"typeId": int(_num(_get(s, "typeId", "id", "skillTypeId"))),
                       "level": int(_num(_get(s, "level", defecto=0))) or nivel_max(int(_num(_get(s, "typeId", "id"))))}
                      for s in hab]
            if not all(s["typeId"] in {x for x in ids_hab} for s in skills) and ids_hab:
                skills = [{"typeId": i, "level": nivel_max(i)} for i in ids_hab]
        else:
            skills = [{"typeId": i, "level": nivel_max(i)} for i in ids_hab]
        # artefactos: lista de ids o de objetos dentro del campeón
        propios = _get(h, "artifacts", "gear", "equipment", "equippedArtifacts", defecto=[]) or []
        if isinstance(propios, dict):
            propios = list(propios.values())
        ids_art = []
        for a in propios:
            if isinstance(a, dict):
                meter(a, hid)
                ids_art.append(_get(a, "id", "artifactId", "uid"))
            elif a not in (None, 0, -1):
                ids_art.append(int(_num(a)) if str(a).isdigit() else a)
        ids_art = list(dict.fromkeys([x for x in ids_art if x is not None] + por_campeon.get(str(hid), [])))
        fac = _get(h, "fraction", "faction", "facción") or t.get("Fraction")
        fac = fr.FACCION.get(fac, fac) if isinstance(fac, int) else FACCION_ALIAS.get(_n(fac), fac)
        heroes.append(dict({
            "id": int(_num(hid)) if str(hid).isdigit() else hid, "typeId": tid or 0,
            "name": nombre or txt(t.get("Name", {})) or "Campeón %s" % hid,
            "grade": "Stars%d" % est, "level": niv, "fraction": fac or "Unknown",
            "rarity": _rareza(_get(h, "rarity") or t.get("Rarity")),
            "element": str(_get(h, "element", "affinity") or fr.AFINIDAD.get(forma.get("Element"), "")).lower(),
            "role": str(forma.get("Role", "")),
            "empowerLevel": int(_num(_get(h, "empowerLevel", "empower", "empowerment", defecto=0))),
            "blessingGrade": int(_num(_get(h, "blessingGrade", "blessing", defecto=0))) if not isinstance(
                _get(h, "blessing"), dict) else 0,
            "inStorage": bool(_get(h, "inStorage", "inVault", "vault", "storage", defecto=False)),
            "locked": bool(_get(h, "locked", defecto=False)), "marker": "None",
            "skills": skills, "artifacts": ids_art,
            "masteries": [m for m in (_get(h, "masteries", defecto=[]) or []) if isinstance(m, int)],
        }, **stats))
        if datos_juego:
            heroes[-1]["_datos_juego"] = datos_juego
    usados = {x["typeId"] for h in heroes for x in h["skills"]}
    estatico = fr.estatico_desde_sim(sim, usados)
    jugador = None
    for nivel in [d] + [v for v in (d.values() if isinstance(d, dict) else []) if isinstance(v, dict)]:
        v = _get(nivel, "accountName", "playerName", "userName", "playerId", "userId", "name")
        if isinstance(v, (str, int)) and str(v).strip():
            jugador = v
            break
    jugador = str(jugador or os.path.splitext(os.path.basename(ruta_archivo))[0])
    jugador = re.sub(r"[^\w\-]", "_", jugador)[:40] or "importada"
    os.makedirs(carpeta_datos, exist_ok=True)
    volcado = {"heroes": heroes, "artifacts": artefactos,
               "_extraido": datetime.fromtimestamp(os.path.getmtime(ruta_archivo)).isoformat(timespec="seconds"),
               "_fuente": "Archivo de exportación (%s)" % os.path.basename(ruta_archivo),
               "_cuenta": {"name": jugador, "id": jugador}, "_records": [], "_batallas_rsl": []}
    with open(os.path.join(carpeta_datos, "cuenta.json"), "w", encoding="utf-8") as f:
        json.dump(volcado, f, ensure_ascii=False)
    with open(os.path.join(carpeta_datos, "estatico.json"), "w", encoding="utf-8") as f:
        json.dump(estatico, f, ensure_ascii=False)
    return len(heroes), len(artefactos)


def comprobar(ruta_archivo, ruta_sim=None):
    """Prueba un archivo de exportación SIN tocar tus datos: qué formato parece, cuántos campeones, artefactos y piezas
    equipadas reconoce y qué avisos hay. Para que quien pruebe con Gestal/Xtender sepa en el momento si vale."""
    import shutil
    import tempfile
    res = {"archivo": os.path.basename(ruta_archivo), "ok": False, "avisos": []}
    try:
        d = _leer(ruta_archivo)
    except Exception as ex:
        res["error"] = "No es un JSON válido (%s)" % ex
        return res
    heroes_in, arts_in = _buscar_listas(d)
    claves = sorted(d.keys())[:12] if isinstance(d, dict) else []
    res["claves"] = claves
    txt_claves = " ".join(claves).lower()
    res["formato"] = ("Gestal" if "gestal" in txt_claves else "Xtender" if "xtender" in txt_claves else
                      "RaidExtractor / compatible" if heroes_in else "desconocido")
    if not heroes_in:
        res["error"] = "No encuentro la lista de campeones (heroes / champions). Claves del archivo: %s" % ", ".join(claves)
        return res
    tmp = tempfile.mkdtemp(prefix="raidopt_prueba_")
    try:
        n_c, n_a = construir(tmp, ruta_archivo, ruta_sim)
        with open(os.path.join(tmp, "cuenta.json"), encoding="utf-8") as f:
            c = json.load(f)
        hs = c.get("heroes") or []
        res.update(ok=True, campeones=n_c, artefactos=n_a,
                   con_equipo=sum(1 for h in hs if h.get("artifacts")),
                   piezas_equipadas=sum(len(h.get("artifacts") or []) for h in hs),
                   sin_habilidades=sum(1 for h in hs if not h.get("skills")),
                   seis_estrellas=sum(1 for h in hs if h.get("grade") in ("Stars6", 6)))
        if n_a == 0:
            res["avisos"].append("El archivo no trae artefactos: sin ellos no se pueden calcular stats ni equipo")
        elif res["piezas_equipadas"] == 0:
            res["avisos"].append("Ningún artefacto aparece equipado: revisa que el archivo diga quién lleva cada pieza")
        if res["sin_habilidades"] > n_c * 0.2:
            res["avisos"].append("%d campeones sin habilidades reconocidas (nombres distintos a los del juego)"
                                 % res["sin_habilidades"])
    except Exception as ex:
        res["error"] = "Lo reconozco pero falla al leerlo: %s" % ex
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res

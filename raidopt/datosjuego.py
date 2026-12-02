"""Datos estáticos del juego que trae RSL Helper (rslSim.dat).

Con ellos la app calcula SOLA lo que hace el Stages Tool de HellHades:
  RES/PREC/VEL de los enemigos de cada fase = stats base del tipo de enemigo + modificadores
  porcentuales y planos de esa fase (valores en coma fija /2^32, como en el juego).
Precisión necesaria = RES máxima de la fase + 25 (+50 si está la Cabeza del Sufrimiento).
  El +25 está contrastado con las 4 dificultades de Hydra que publica HellHades
  (215 / 265 / 330 / 410 = RES 140 / 190 / 255 / 335 + 25 + 50).
También aporta el catálogo de reliquias y piedras (nombre, stats por nivel, descripción).
"""
import glob
import json
import os
import string

Q = 2 ** 32
MARGEN_PREC = 25
SUFRIMIENTO = 50
STAT_ID = {1: "HP", 2: "ATQ", 3: "DEF", 4: "VEL", 5: "RES", 6: "PREC", 7: "PCRIT", 8: "DCRIT"}
NOMBRE_DIF = {"9": "Normal", "2": "Difícil"}


def buscar_rslsim(carpeta=None):
    cands = []
    if carpeta:
        cands.append(os.path.join(carpeta, "rslSim.dat"))
    for base in [os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")]:
        if base:
            cands += glob.glob(os.path.join(base, "*RSL*Helper*", "rslSim.dat"))
    if os.name == "nt":
        for letra in string.ascii_uppercase[2:6]:
            raiz = "%s:\\" % letra
            if os.path.exists(raiz):
                cands += glob.glob(os.path.join(raiz, "*RSL*Helper*", "rslSim.dat"))
                cands += glob.glob(os.path.join(raiz, "*", "*RSL*Helper*", "rslSim.dat"))
    for c in cands:
        if os.path.exists(c):
            return c
    return None


class DatosJuego:
    def __init__(self, ruta):
        raw = open(ruta, "rb").read().decode("utf-8", "replace")
        d, _ = json.JSONDecoder().raw_decode(raw)
        self.loc = d.get("StaticDataLocalization", {})
        self.heroes = {h["Id"]: h for h in d["HeroData"]["HeroTypes"]}
        self.fases = {s["Id"]: s for s in d["StageData"]["Stages"]}
        self.areas = {a["Name"]["DefaultValue"]: a for a in d["StageData"]["Areas"]}
        rd = d.get("RelicData", {})
        self.reliquias = rd.get("RelicTypes", [])
        self.piedras = rd.get("RelicStoneTypes", [])
        self.valor_por_nivel = {int(k): [x["Value"] / Q for x in v] for k, v in rd.get("StatValueByLevel", {}).items()}
        self.porcentaje = {int(k): not v[0].get("IsAbsolute", 1) for k, v in rd.get("StatValueByLevel", {}).items() if v}
        self.niveles_apertura = rd.get("StatBonusOpeningLevels", [0, 9, 15])
        self.ruta = ruta

    def txt(self, obj):
        return self.loc.get(obj.get("Key"), obj.get("DefaultValue", "")) if isinstance(obj, dict) else str(obj)

    # ------------------------------------------------------------------ enemigos
    def enemigos(self, fase_id):
        """Stats de cada enemigo: base del tipo + modificadores del hueco + modificadores de la fase."""
        fase = self.fases.get(fase_id, {})
        claves = {4: "Speed", 5: "Resistance", 6: "Accuracy"}
        out = []
        for f in fase.get("Formations", []):
            for sl in f.get("HeroSlotsSetup", []):
                h = self.heroes.get(sl.get("HeroTypeId"))
                if not h:
                    continue
                jefe = bool(sl.get("IsMainBoss") or sl.get("IsHeroBoss") or h.get("BossData"))
                b = h["Forms"][0]["BaseStats"]
                m = sl.get("Modifiers") or {}
                fl, pc = m.get("FlatBonus", {}), m.get("PercentBonus", {})
                val = {}
                for k in ("Speed", "Resistance", "Accuracy"):
                    base = b.get(k, 0) / Q
                    val[k] = base * (1 + pc.get(k, 0) / Q) + fl.get(k, 0) / Q
                mods = [mm for mm in (fase.get("Modifiers") or [])
                        if claves.get(mm.get("KindId")) and mm.get("Round") in (None, 0, sl.get("Round"))]
                # El jefe usa su modificador «solo jefe» EN LUGAR del general de esa ronda (no se suman)
                con_jefe = {mm["KindId"] for mm in mods if mm.get("BossOnly")}
                for mod in mods:  # modificadores de la fase (p. ej. RES/PREC del jefe)
                    k = claves.get(mod.get("KindId"))
                    if mod.get("BossOnly") and not jefe:
                        continue
                    if jefe and not mod.get("BossOnly") and mod["KindId"] in con_jefe:
                        continue
                    if mod.get("IsAbsolute", 1):
                        val[k] += float(mod.get("Value", 0))
                    else:
                        val[k] += b.get(k, 0) / Q * float(mod.get("Value", 0))
                out.append({"nombre": self.txt(h["Name"]), "nivel": sl.get("Level"), "ronda": sl.get("Round"),
                            "RES": round(val["Resistance"]), "PREC": round(val["Accuracy"]), "VEL": round(val["Speed"]),
                            "jefe": jefe})
        return out

    def resumen_fase(self, fase_id, etiqueta):
        en = self.enemigos(fase_id)
        if not en:
            return None
        res = max(e["RES"] for e in en)
        suf = any("Suffering" in e["nombre"] or "Sufrimiento" in e["nombre"] for e in en)
        return {"fase": fase_id, "etiqueta": etiqueta, "enemigos": en, "res_max": res,
                "prec_max": max(e["PREC"] for e in en), "vel_max": max(e["VEL"] for e in en),
                "sufrimiento": suf, "prec_necesaria": res + MARGEN_PREC + (SUFRIMIENTO if suf else 0)}

    def _ids(self, area, filtro_region=None, dif=None):
        a = self.areas.get(area)
        out = []
        for r in (a or {}).get("Regions", []):
            nombre = r["Name"]["DefaultValue"]
            if filtro_region and not filtro_region(nombre):
                continue
            for k, ids in r.get("StageIdsByDifficulty", {}).items():
                if dif is None or k == dif:
                    out.append((r["Id"], nombre, k, ids))
        return out

    def _peor(self, lista, etiqueta):
        mejores = [self.resumen_fase(i, etiqueta) for i in lista]
        mejores = [x for x in mejores if x]
        return max(mejores, key=lambda x: x["prec_necesaria"]) if mejores else None

    # ------------------------------------------------------------------ modos
    def minimos(self, presets=()):
        """Devuelve {codigo_modo: resumen} con la fase de referencia de cada modo."""
        presets = {int(p) for p in presets if str(p).isdigit()}
        out = {}
        # Hydra: fase guardada por el usuario; si no, la temporada más reciente
        regiones = self._ids("Hydra")
        dif_hydra = {1: "HYDRA_NORMAL", 2: "HYDRA_DIFICIL", 3: "HYDRA_BRUTAL", 4: "HYDRA_PESADILLA"}
        todas = [i for _, _, _, ids in regiones for i in ids]
        for n, cod in dif_hydra.items():
            usadas = [i for i in todas if i in presets and i % 10 == n]
            if usadas:
                out[cod] = self.resumen_fase(usadas[0], "Tu fase guardada")
            elif regiones:
                ult = max(regiones, key=lambda r: r[0])
                cand = [i for i in ult[3] if i % 10 == n]
                if cand:
                    out[cod] = self.resumen_fase(cand[0], "%s (temporada más reciente)" % ult[1])
        # Quimera
        quim = [i for _, _, _, ids in self._ids("Chimera") for i in ids]
        usadas = [i for i in quim if i in presets]
        if usadas:
            out["QUIMERA"] = self._peor(usadas, "Tu fase guardada")
        elif quim:
            niv = {i: max((e["nivel"] or 0) for e in self.enemigos(i)) if self.enemigos(i) else 0 for i in quim}
            top = max(niv.values())
            out["QUIMERA"] = self._peor([i for i in quim if niv[i] == top], "Dificultad máxima")
        # Clan Boss Ultra Pesadilla = fases con el nivel de jefe más alto (las 4 afinidades)
        cb = [i for _, _, _, ids in self._ids("AllianceBoss") for i in ids]
        if cb:
            niv = {i: max((e["nivel"] or 0) for e in self.enemigos(i)) if self.enemigos(i) else 0 for i in cb}
            top = max(niv.values())
            out["CB_UNM"] = self._peor([i for i in cb if niv[i] == top], "Ultra Pesadilla (peor afinidad)")
        # Dungeons (fase 25 Normal)
        for cod, clave in (("DRAGON", "Dragon"), ("ARANA", "Spider"), ("CABALLERO_FUEGO", "Fire Golem"),
                           ("GOLEM_HIELO", "Ice Golem")):
            regs = self._ids("Dungeon", lambda n, c=clave: c.lower() in n.lower(), "9")
            if regs:
                out[cod] = self.resumen_fase(regs[0][3][-1], "%s fase %d" % (regs[0][1], len(regs[0][3])))
        regs = self._ids("Dungeon", lambda n: "DoubleAscend" in n, "9")
        if regs:
            out["GEMELOS_HIERRO"] = self._peor([r[3][-1] for r in regs], "Gemelos de Hierro, última fase (peor afinidad)")
        # Guerras de Facción fase 21
        for cod, dif in (("FW_NORMAL", "9"), ("FW_DIFICIL", "2")):
            regs = self._ids("Fractions", None, dif)
            if regs:
                out[cod] = self._peor([r[3][-1] for r in regs], "Fase 21 %s (facción más exigente)" % NOMBRE_DIF[dif])
        return {k: v for k, v in out.items() if v}

    def faccion_wars_detalle(self):
        filas = []
        for dif in ("9", "2"):
            for _, nombre, _, ids in self._ids("Fractions", None, dif):
                r = self.resumen_fase(ids[-1], "%s · %s" % (nombre.replace("Fraction_", ""), NOMBRE_DIF[dif]))
                if r:
                    filas.append(r)
        return filas

    # ------------------------------------------------------------------ reliquias
    def catalogo_reliquias(self):
        out = []
        for r in self.reliquias:
            stats = [STAT_ID.get(s, str(s)) for s in r.get("StatsBonus", [])]
            out.append({"id": r["Id"], "nombre": self.txt(r["Name"]), "rareza": r.get("Rarity"),
                        "stats": stats, "stat_ids": r.get("StatsBonus", []), "huecos": len(r.get("Sockets", [])),
                        "descripcion": _limpio(self.txt(r["Description"]))})
        return out

    def catalogo_piedras(self):
        return [{"id": p["Id"], "nombre": self.txt(p["Name"]), "rareza": p.get("Rarity"),
                 "descripcion": _limpio(self.txt(p["Description"]))} for p in self.piedras]

    def bonos_reliquia(self, nombre, nivel):
        """Stats que da una reliquia a un nivel (las ranuras de stat se abren en los niveles 0, 9 y 15)."""
        from .config import normalizar
        r = next((x for x in self.catalogo_reliquias() if normalizar(x["nombre"]) == normalizar(nombre)), None)
        if not r or nivel is None:
            return None
        nivel = int(nivel)
        out = {}
        for i, sid in enumerate(r["stat_ids"]):
            if i < len(self.niveles_apertura) and nivel >= self.niveles_apertura[i]:
                tabla = self.valor_por_nivel.get(sid, [])
                if tabla:
                    v = tabla[min(nivel, len(tabla) - 1)]
                    s = STAT_ID.get(sid)
                    if s:
                        out[s] = out.get(s, 0) + (v * 100 if self.porcentaje.get(sid) else v)
        return out


def _limpio(t):
    import re
    return re.sub(r"<[^>]+>", "", t or "")


def reliquias_en_volcado(heroes, catalogo):
    """Si Raid Toolkit incluye las reliquias equipadas en los campeones, las devuelve como filas de la hoja
    Reliquias (campeón, nombre, nivel). Busca cualquier clave que contenga 'relic'."""
    por_id = {r["id"]: r["nombre"] for r in catalogo}
    out = []
    for h in heroes:
        for k, v in h.items():
            if "relic" not in str(k).lower() or not v:
                continue
            items = v if isinstance(v, list) else [v]
            for it in items:
                if not isinstance(it, dict):
                    continue
                tid = it.get("typeId") or it.get("TypeId") or it.get("relicTypeId")
                nivel = it.get("level") if it.get("level") is not None else it.get("Level")
                if tid in por_id:
                    out.append({"campeon": h.get("name"), "nombre": por_id[tid], "nivel": nivel})
    return out

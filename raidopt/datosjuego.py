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
NOMBRE_DIF = {"9": "Normal", "1": "Normal", "2": "Difícil"}


def buscar_rslsim(carpeta=None, incluir_base=True):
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
    return base_incluida() if incluir_base else None


BASE_JUEGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recursos",
                          "datos_juego_base.json.gz")


def base_incluida():
    """Copia reducida de los datos del juego que trae la app, para quien no tiene RSL Helper instalado."""
    return BASE_JUEGO if os.path.exists(BASE_JUEGO) else None


class DatosJuego:
    def __init__(self, ruta):
        if ruta.endswith(".gz"):
            import gzip
            with gzip.open(ruta, "rb") as fh:
                raw = fh.read()
        else:
            with open(ruta, "rb") as fh:
                raw = fh.read()
        d, _ = json.JSONDecoder().raw_decode(raw.decode("utf-8", "replace").replace("\ufffd", "'"))
        self.loc = d.get("StaticDataLocalization", {})
        self.heroes = {h["Id"]: h for h in d["HeroData"]["HeroTypes"]}
        self.fases = {s["Id"]: s for s in d["StageData"]["Stages"]}
        self.areas = {a["Name"]["DefaultValue"]: a for a in d["StageData"]["Areas"]}
        self.habilidades = {s["Id"]: s for s in (d.get("SkillData") or {}).get("SkillTypes", []) or []}
        rd = d.get("RelicData", {})
        self.reliquias = rd.get("RelicTypes", [])
        self.piedras = rd.get("RelicStoneTypes", [])
        self.valor_por_nivel = {int(k): [x["Value"] / Q for x in v] for k, v in rd.get("StatValueByLevel", {}).items()}
        self.porcentaje = {int(k): not v[0].get("IsAbsolute", 1) for k, v in rd.get("StatValueByLevel", {}).items() if v}
        self.niveles_apertura = rd.get("StatBonusOpeningLevels", [0, 9, 15])
        self.rango_base = {int(k): v for k, v in (rd.get("BasicRelicRankByRarity") or {}).items()}
        self.nivel_max_rango = {int(k): v for k, v in (rd.get("MaxRelicLevelByRank") or {}).items()}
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
        jefes = [e for e in en if e["jefe"]]
        return {"fase": fase_id, "etiqueta": etiqueta, "enemigos": en, "res_max": res,
                "vel_jefe": max((e["VEL"] for e in jefes), default=0),
                "equipo": int(self.fases.get(fase_id, {}).get("UserHeroesCount") or 0),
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

    def info_fase(self, fase_id):
        """Zona, región, dificultad y código de modo de la app para una fase (o código None si no es un modo de la app)."""
        if not hasattr(self, "_indice_fases"):
            self._indice_fases = {}
            for area, a in self.areas.items():
                for r in a.get("Regions", []):
                    for dif, ids in r.get("StageIdsByDifficulty", {}).items():
                        for n, i in enumerate(ids, 1):
                            self._indice_fases[i] = (area, r["Name"]["DefaultValue"], dif, n, len(ids))
        x = self._indice_fases.get(int(fase_id or 0))
        if not x:
            return {"fase": fase_id, "zona": "?", "region": "?", "dificultad": "", "codigo": None,
                    "nombre": "Fase %s" % fase_id}
        area, region, dif, n, total = x
        nd = NOMBRE_DIF.get(dif, "dif. %s" % dif)
        codigo = None
        reg = region.lower()
        if area == "Hydra":
            codigo = {1: "HYDRA_NORMAL", 2: "HYDRA_DIFICIL", 3: "HYDRA_BRUTAL", 4: "HYDRA_PESADILLA"}.get(int(fase_id) % 10)
        elif area == "AllianceBoss":
            codigo = "CB_UNM" if n == total else None
        elif area == "Chimera":
            codigo = {5: "QUIMERA_PESADILLA", 6: "QUIMERA_ULTRA"}.get(int(fase_id) % 10, "QUIMERA")
        elif area == "Dungeon":
            for cod, clave in (("DRAGON", "dragon"), ("ARANA", "spider"), ("CABALLERO_FUEGO", "fire golem"),
                               ("GOLEM_HIELO", "ice golem"), ("GEMELOS_HIERRO", "doubleascend")):
                if clave in reg:
                    codigo = cod
        elif area == "Fractions":
            codigo = {"9": "FW_NORMAL", "2": "FW_DIFICIL"}.get(dif)
        elif area == "CursedCity" and "mainboss" in reg:
            codigo = {"1": "AMIUS_NORMAL", "2": "AMIUS_DIFICIL"}.get(dif)
        elif area == "DoomTower":
            codigo = "DOOM_TOWER"
        fase = self.fases.get(int(fase_id), {})
        jefe = next((e["nombre"] for e in self.enemigos(int(fase_id)) if e["jefe"]), None) if fase else None
        nombre = "%s · %s%s · fase %d" % (area, region.replace("Fraction_", ""), (" · " + nd) if nd else "", n)
        if jefe:
            nombre += " (%s)" % jefe
        return {"fase": fase_id, "zona": area, "region": region, "dificultad": nd, "codigo": codigo, "nombre": nombre,
                "numero": n}

    def _peor(self, lista, etiqueta):
        mejores = [self.resumen_fase(i, etiqueta) for i in lista]
        mejores = [x for x in mejores if x]
        return max(mejores, key=lambda x: x["prec_necesaria"]) if mejores else None

    # ------------------------------------------------------------------ modos
    REGIONES_CODIGO = (("SAND_DEVIL", "artifactascend"), ("SHOGUN", "accessoryascend"), ("FK", "fire golem"),
                       ("CABALLERO_FUEGO", "fire golem"), ("GOLEM_HIELO", "ice golem"), ("GOLEM", "ice golem"),
                       ("DRAGON", "dragon"), ("ARANA", "spider"), ("MINOTAURO", "minotaur"))

    def fase_de_codigo(self, codigo):
        """Fase de dungeon indicada en el código de modo: «FK_DIFICIL_10», «GRANJA_DRAGON_20», «SAND_DEVIL_25»…"""
        import re
        cod = codigo.upper()
        m = re.search(r"_(\d+)$", cod)
        if not m:
            return None
        n = int(m.group(1))
        dif = "2" if "DIFICIL" in cod else "9"
        for clave, region in self.REGIONES_CODIGO:
            if clave in cod:
                regs = self._ids("Dungeon", lambda x, r=region: r in x.lower().replace("doubleascend", ""), dif)
                for _, _, _, ids in regs:
                    if 1 <= n <= len(ids):
                        return ids[n - 1]
        return None

    def minimos(self, jugadas=None, codigos=()):
        """Devuelve {codigo_modo: resumen} con la fase de referencia de cada modo.
        jugadas: {codigo: [fases jugadas, la más reciente primero]} (de las batallas grabadas).
        codigos: modos de tu configuración; los que indican fase en el código se calculan con esa fase."""
        jugadas = jugadas or {}
        out = {}
        for cod in codigos:
            fid = self.fase_de_codigo(cod)
            if fid:
                r = self.resumen_fase(fid, self.info_fase(fid)["nombre"])
                if r:
                    out[cod] = r
        # Cursed City: jefe principal (Amius) por dificultad
        for cod, dif in (("AMIUS_NORMAL", "1"), ("AMIUS_DIFICIL", "2")):
            regs = self._ids("CursedCity", lambda n: "mainboss" in n.lower(), dif)
            if regs:
                out[cod] = self._peor([i for r in regs for i in r[3]], "Jefe principal de Cursed City")
        # Doom Tower: el último piso grabado; si no hay, el piso más exigente de Difícil
        if jugadas.get("DOOM_TOWER"):
            out["DOOM_TOWER"] = self.resumen_fase(int(jugadas["DOOM_TOWER"][0]), "Último piso jugado (%s)"
                                                  % self.info_fase(jugadas["DOOM_TOWER"][0])["nombre"])
        else:
            dt = [i for r in self._ids("DoomTower", None, "2") for i in r[3][:120]]
            if dt:
                out["DOOM_TOWER"] = self._peor(dt, "Piso más exigente de Difícil")
        # Hydra: las cabezas rotan cada semana y los datos no dicen cuál está activa, así que se toma la rotación
        # más exigente de cada dificultad (como hace HellHades: 215 / 265 / 330 / 410).
        regiones = self._ids("Hydra")
        dif_hydra = {1: "HYDRA_NORMAL", 2: "HYDRA_DIFICIL", 3: "HYDRA_BRUTAL", 4: "HYDRA_PESADILLA"}
        for n, cod in dif_hydra.items():
            cand = [i for _, _, _, ids in regiones for i in ids if i % 10 == n]
            if cand:
                r = self._peor(cand, "Rotación más exigente")
                if r:
                    out[cod] = r
        # Quimera
        quim = [i for _, _, _, ids in self._ids("Chimera") for i in ids]
        if quim:
            niv = {i: max((e["nivel"] or 0) for e in self.enemigos(i)) if self.enemigos(i) else 0 for i in quim}
            top = max(niv.values())
            out["QUIMERA"] = self._peor([i for i in quim if niv[i] == top], "Dificultad máxima")
            for n, cod in ((5, "QUIMERA_PESADILLA"), (6, "QUIMERA_ULTRA")):
                cand = [i for i in quim if i % 10 == n]
                if cand:
                    out[cod] = self._peor(cand, "Peor rotación de la dificultad")
                    out[cod + "_LOGROS"] = out[cod]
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
        for cod in codigos:   # los modos con fase en el código mandan sobre los genéricos
            fid = self.fase_de_codigo(cod)
            if fid:
                out[cod] = self.resumen_fase(fid, self.info_fase(fid)["nombre"])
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
                        "formas_huecos": ", ".join(__import__("raidopt.config", fromlist=["x"]).FORMAS_PIEDRA.get(k, str(k))
                                                   for k in r.get("Sockets", [])),
                        "descripcion": _limpio(self.txt(r["Description"]))})
        return out

    def catalogo_piedras(self):
        from .config import FORMAS_PIEDRA
        return [{"id": p["Id"], "nombre": self.txt(p["Name"]).replace("\ufffd", "'"), "rareza": p.get("Rarity"),
                 "forma": FORMAS_PIEDRA.get(p.get("Shape"), ""),
                 "descripcion": _limpio(self.txt(p["Description"]))} for p in self.piedras]

    def nivel_estimado_reliquia(self, reliquia_id):
        """Nivel máximo del rango con el que sale la reliquia según su rareza (épica 6, legendaria 9, mítica 12).
        Es solo una estimación: si la has subido de rango, su nivel real es mayor."""
        r = next((x for x in self.reliquias if x["Id"] == reliquia_id), None)
        if not r:
            return None
        return self.nivel_max_rango.get(self.rango_base.get(r.get("Rarity")))

    def bonos_reliquia(self, nombre, nivel):
        """Stats que da una reliquia a un nivel. Las ranuras de stat se abren en los niveles 0, 9 y 15 y cada una
        empieza en su valor inicial al abrirse (nivel 12: 1.ª stat al nivel 12, 2.ª al nivel 3)."""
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
                    # cada stat crece desde el nivel en que se abre (contrastado con el Relic Index de RSL Helper)
                    v = tabla[min(nivel - self.niveles_apertura[i], len(tabla) - 1)]
                    s = STAT_ID.get(sid)
                    if s:
                        out[s] = out.get(s, 0) + (v * 100 if self.porcentaje.get(sid) else v)
        return out


def _limpio(t):
    import re
    return re.sub(r"<[^>]+>", "", t or "")

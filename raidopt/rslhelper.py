"""Integración con RSL Helper (solo lectura de sus archivos + envío de la venta YA APROBADA).

RSL Helper guarda en %APPDATA%\\RslHelper\\Config:
  - <cuenta>_RSLHelper.db : SQLite con campeones (stats totales del juego, bóvedas), artefactos y
    fecha de último uso de cada artefacto.
  - <cuenta>_RSLHelper.ini: contadores de mercy que lleva RSL Helper.
  - fusions.json          : fusiones/eventos que sigue RSL Helper (para reservar su material).
Además abre un servidor WebSocket local (por defecto ws://localhost:8080/) con el protocolo
JSON-RPC documentado en su carpeta SellfileCreator/dev/websocket-jsonrpc.md. Por ese canal la app
SOLO envía la selección de artefactos que el usuario ha aprobado (método selectArtifacts) para que
el usuario confirme la venta dentro de RSL Helper.
"""
import configparser
import glob
import json
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime

STATS_DB = {"HP": "HP", "ATQ": "ATK", "DEF": "DEF", "VEL": "SPD", "RES": "RES", "PREC": "ACC",
            "PCRIT": "CritRate", "DCRIT": "CritDamage"}


def carpeta_por_defecto():
    return os.path.join(os.environ.get("APPDATA", ""), "RslHelper", "Config")


class DatosRSL:
    def __init__(self, carpeta=None):
        self.carpeta = carpeta or carpeta_por_defecto()
        self.ok = False
        self.campeones, self.ultimo_uso, self.mercy, self.reservados = {}, {}, [], set()
        self.fusiones_activas = []
        self.art_bloqueados, self.camp_bloqueados = set(), set()
        self.player_id = None
        dbs = sorted(glob.glob(os.path.join(self.carpeta, "*_RSLHelper.db")), key=os.path.getmtime)
        if not dbs:
            return
        db = dbs[-1]
        self.player_id = os.path.basename(db).split("_RSLHelper.db")[0]
        self.fecha_db = datetime.fromtimestamp(os.path.getmtime(db)).isoformat(timespec="minutes")
        tmp = os.path.join(tempfile.gettempdir(), "optimizador_rsl_copia.db")
        shutil.copy2(db, tmp)  # copia: nunca se abre la base de RSL Helper mientras la usa
        con = sqlite3.connect("file:%s?mode=ro" % tmp, uri=True)
        try:
            cols = [r[1] for r in con.execute("pragma table_info(Champs)")]
            for row in con.execute("select * from Champs"):
                d = dict(zip(cols, row))
                self.campeones[d["ID"]] = {
                    "nombre": d.get("Name"), "stats": {k: float(d.get(v) or 0) for k, v in STATS_DB.items()},
                    "almacen": bool(d.get("Vault")), "boveda_reserva": bool(d.get("RVault")),
                    "bendicion": d.get("BGrade"), "empoderamiento": d.get("EmpLvl")}
            try:
                for i, lu in con.execute("select id, lastUse from LastUsedArtifacts"):
                    self.ultimo_uso[int(i)] = _fecha(lu)
            except sqlite3.Error:
                pass
            for tabla, destino in (("LockedArtifacts", self.art_bloqueados), ("LockedChampions", self.camp_bloqueados)):
                try:  # bloqueos que hayas puesto en RSL Helper: la limpieza nunca los propone
                    destino.update(int(r[0]) for r in con.execute("select id from %s" % tabla))
                except sqlite3.Error:
                    pass
        finally:
            con.close()
        ini = os.path.join(self.carpeta, "%s_RSLHelper.ini" % self.player_id)
        if os.path.exists(ini):
            cp = configparser.ConfigParser(strict=False)
            cp.optionxform = str
            try:
                cp.read(ini, encoding="utf-8-sig")
                if cp.has_section("MercySystem"):
                    for k, v in cp.items("MercySystem"):
                        self.mercy.append((k.split("_", 1)[-1], v))
            except configparser.Error:
                pass
        fus = os.path.join(self.carpeta, "fusions.json")
        if os.path.exists(fus):
            try:
                with open(fus, encoding="utf-8-sig") as f:
                    datos = json.load(f)
                hoy = datetime.utcnow().isoformat()
                for fu in datos.get("fusions", []) if isinstance(datos, dict) else []:
                    if str(fu.get("endsAt") or "9999") >= hoy[:10]:  # solo fusiones en curso o futuras
                        self.reservados |= _nombres_receta(fu)
                        self.fusiones_activas.append(fu.get("championName"))
            except (ValueError, OSError):
                pass
        self.ok = True


def _fecha(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):  # día juliano
        try:
            return datetime.fromordinal(int(v - 1721424.5)).date().isoformat()
        except ValueError:
            return None
    return str(v)[:10]


def _nombres_receta(x, dentro=False):
    """Nombres de campeones usados como material en las fusiones que sigue RSL Helper."""
    out = set()
    if isinstance(x, dict):
        if dentro and isinstance(x.get("name"), str) and "rarity" in x:
            out.add(x["name"].strip().lower())
        for k, v in x.items():
            out |= _nombres_receta(v, dentro or k.lower() in ("recipe", "ingredients", "materials", "tiers", "steps"))
    elif isinstance(x, list):
        for v in x:
            out |= _nombres_receta(v, dentro)
    return out


def _distancia(a, b, claves=("HP", "ATQ", "DEF", "VEL")):
    return max(abs(a[k] - b[k]) / max(1.0, abs(b[k])) for k in claves)


def calibrar(cuenta, rsl, tolerancia=0.12, con_reliquia=()):
    """Ajusta las stats de cada campeón a las que guarda RSL Helper.

    RSL Helper no siempre guarda lo mismo: según cuándo leyó al campeón, sus stats son las de la ficha SIN equipo
    (con Gran Salón, guardianes, maestrías, bendición y empoderamiento) o el TOTAL de la ficha (con equipo y
    reliquia). La app compara con sus dos cálculos (sin equipo y con el equipo actual) y usa el más parecido; si
    ninguno se parece (dato antiguo de RSL Helper, p. ej. con otro equipo), no ajusta ese campeón.
    En modo «total» el ajuste ya incluye la reliquia, así que no se vuelve a sumar la de la hoja Reliquias."""
    from .modelo import stats_con_artefactos
    filas = []
    for c in cuenta.campeones:
        r = rsl.campeones.get(c.id)
        if not r:
            continue
        sin_equipo, _ = stats_con_artefactos(c.base, [], cuenta, c.afinidad, faccion=c.faccion, rareza=c.rareza)
        con_equipo = dict(c.stats)
        # La VELOCIDAD distingue los dos casos: casi toda viene del equipo (lo demás suma unos pocos puntos)
        d_sin, d_con = _distancia(r["stats"], sin_equipo, ("VEL",)), _distancia(r["stats"], con_equipo, ("VEL",))
        if min(d_sin, d_con) > tolerancia:
            modo, ref = "no aplicado (dato de RSL Helper desactualizado)", con_equipo
            dif = {s_: r["stats"][s_] - ref[s_] for s_ in STATS_DB}
            filas.append({"campeon": c, "juego": r["stats"], "app": ref, "dif": dif, "mismo_equipo": False,
                          "modo": modo})
            continue
        if d_con <= d_sin:
            modo, ref = "total con equipo", con_equipo
            c.reliquia_en_stats = True
        else:
            modo, ref = "sin equipo", sin_equipo
        dif = {s_: r["stats"][s_] - ref[s_] for s_ in STATS_DB}
        # La VEL de la ficha nunca baja por nada que no sea el equipo: si RSL Helper da menos que las piezas, su dato es
        # de antes de un cambio de equipo (comprobado el 02/01/2027: Lamasu 246 en RSL Helper, 250 en el juego = sus
        # piezas). No se resta.
        if dif.get("VEL", 0) < 0:
            dif["VEL"] = 0.0
        filas.append({"campeon": c, "juego": r["stats"], "app": ref, "dif": dif, "mismo_equipo": True, "modo": modo})
        c.aplicar_ajuste(dif)
    _estimar_desactualizados(filas, set(con_reliquia))
    return filas


def _mediana(v):
    v = sorted(v)
    n = len(v)
    return (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0) if n else 0.0


def _estimar_desactualizados(filas, con_reliquia=frozenset()):
    """Campeones con dato de RSL Helper desactualizado: sin ajuste les faltarían Gran Salón, guardianes, arena y
    maestrías (p. ej. Mad Hatter salía con 210 de PREC y en el juego tiene 380 sin zona). Se estima ese extra con
    la mediana de los campeones bien calibrados SIN reliquia de la misma afinidad (y facción y rareza si hay
    al menos 3): HP/ATQ/DEF como % de su base y el resto en puntos. No incluye la reliquia (va aparte)."""
    pares = [f for f in filas if f["mismo_equipo"] and f["campeon"].id not in con_reliquia]
    for f in filas:
        if f["mismo_equipo"]:
            continue
        c = f["campeon"]
        grupo = []
        for clave in (lambda x: (x.afinidad, x.faccion, x.rareza), lambda x: (x.afinidad, x.rareza),
                      lambda x: x.afinidad):
            grupo = [p for p in pares if clave(p["campeon"]) == clave(c)]
            if len(grupo) >= 3:
                break
        if len(grupo) < 3:
            continue
        est = {}
        for s_ in STATS_DB:
            if s_ in ("HP", "ATQ", "DEF"):
                est[s_] = c.base[s_] * _mediana([p["dif"][s_] / max(1.0, p["campeon"].base[s_]) for p in grupo])
            else:
                est[s_] = _mediana([p["dif"][s_] for p in grupo])
        c.aplicar_ajuste(est)
        f["modo"] = "estimado con %d campeones parecidos (dato de RSL Helper desactualizado)" % len(grupo)
        f["dif"] = est


def enviar_seleccion(ids, player_id=None, puerto=8080, timeout=10):
    """Envía a RSL Helper la lista de artefactos APROBADOS como selección en modo venta.
    RSL Helper es quien muestra la selección y donde el usuario confirma la venta."""
    import websocket  # websocket-client
    ws = websocket.create_connection("ws://localhost:%d/" % puerto, timeout=timeout)
    try:
        ws.send(json.dumps({"jsonrpc": "2.0", "method": "capabilities",
                            "params": {"capabilities": ["autoSellSupported"], "clientName": "Optimizador RAID"}}))
        params = {"artifactIds": [int(i) for i in ids], "multiSelect": True}
        if player_id:
            params["playerId"] = player_id
        ws.send(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "selectArtifacts", "params": params}))
        try:
            ws.settimeout(3)
            return ws.recv()
        except Exception:
            return None
    finally:
        ws.close()

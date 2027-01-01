"""Fotos (snapshots) de la cuenta, cambios entre ejecuciones e historial de daño.

Todo es de solo lectura: se guarda una foto de la cuenta (leída de RSL Helper) en cada ejecución y se
compara con la anterior. El daño viene del registro de batallas de RSL Helper (tabla BattleLogs), si lo
tienes activado.
"""
import json
import os
from datetime import datetime


def _foto(volcado):
    heroes = {}
    for h in volcado.get("heroes", []):
        heroes[str(h["id"])] = {
            "nombre": h.get("name") or str(h.get("typeId")), "tipo": h.get("typeId"), "rareza": h.get("rarity"),
            "nivel": h.get("level"), "grado": h.get("grade"), "empoderamiento": h.get("empowerLevel") or 0,
            "bendicion": h.get("blessingGrade") or 0,
            "almacen": bool(h.get("inStorage")), "artefactos": sorted(h.get("artifacts") or []),
        }
    return {"fecha": datetime.now().isoformat(timespec="seconds"), "fuente": volcado.get("_fuente", ""),
            "heroes": heroes, "n_artefactos": len(volcado.get("artifacts", []))}


def guardar_foto(carpeta_cuenta, volcado):
    """Guarda la foto si cambió algo. Devuelve (foto_anterior, foto_actual)."""
    d = os.path.join(carpeta_cuenta, "historial")
    os.makedirs(d, exist_ok=True)
    fotos = sorted(f for f in os.listdir(d) if f.startswith("foto_") and f.endswith(".json"))
    anterior = None
    if fotos:
        with open(os.path.join(d, fotos[-1]), encoding="utf-8") as f:
            anterior = json.load(f)
    actual = _foto(volcado)
    sin_fecha = lambda x: {k: v for k, v in (x or {}).items() if k != "fecha"}
    if anterior is None or sin_fecha(anterior) != sin_fecha(actual):
        nombre = "foto_%s.json" % datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(os.path.join(d, nombre), "w", encoding="utf-8") as f:
            json.dump(actual, f, ensure_ascii=False)
    elif len(fotos) >= 2:  # sin cambios: comparar con la penúltima para seguir mostrando lo último que cambió
        with open(os.path.join(d, fotos[-2]), encoding="utf-8") as f:
            anterior = json.load(f)
    return anterior, actual


def comparar(anterior, actual):
    """Lista de cambios legibles entre dos fotos."""
    if not anterior:
        return [{"tipo": "Inicio", "campeon": "", "detalle": "Primera foto de la cuenta: a partir de ahora verás los cambios",
                 "desde": ""}]
    if anterior.get("fuente") != actual.get("fuente"):
        return [{"tipo": "Inicio", "campeon": "", "detalle": "Nueva fuente de datos (%s): los cambios se verán desde "
                 "la próxima ejecución" % (actual.get("fuente") or "?"), "desde": anterior.get("fecha", "")}]
    cambios = []
    a, b = anterior["heroes"], actual["heroes"]
    for i, h in b.items():
        if i not in a:
            cambios.append({"tipo": "Campeón nuevo", "campeon": h["nombre"],
                            "detalle": "%s · nivel %s" % (h["rareza"], h["nivel"]), "desde": anterior["fecha"]})
            continue
        p = a[i]
        if (p["grado"], p["nivel"]) != (h["grado"], h["nivel"]):
            cambios.append({"tipo": "Subida", "campeon": h["nombre"],
                            "detalle": "%s nv %s → %s nv %s" % (p["grado"], p["nivel"], h["grado"], h["nivel"]),
                            "desde": anterior["fecha"]})
        for clave, tipo in (("empoderamiento", "Empoderamiento"), ("bendicion", "Bendición (grado)")):
            if (p.get(clave) or 0) != (h.get(clave) or 0):
                cambios.append({"tipo": tipo, "campeon": h["nombre"],
                                "detalle": "%s → %s" % (p.get(clave) or 0, h.get(clave) or 0), "desde": anterior["fecha"]})
        if p["artefactos"] != h["artefactos"]:
            pone = len(set(h["artefactos"]) - set(p["artefactos"]))
            quita = len(set(p["artefactos"]) - set(h["artefactos"]))
            cambios.append({"tipo": "Equipo cambiado", "campeon": h["nombre"],
                            "detalle": "%d pieza(s) puesta(s), %d quitada(s)" % (pone, quita), "desde": anterior["fecha"]})
        if p["almacen"] != h["almacen"]:
            cambios.append({"tipo": "Almacén", "campeon": h["nombre"],
                            "detalle": "Guardado en almacén" if h["almacen"] else "Sacado del almacén",
                            "desde": anterior["fecha"]})
    for i, h in a.items():
        if i not in b:
            cambios.append({"tipo": "Ya no está", "campeon": h["nombre"],
                            "detalle": "Usado en fusión, como alimento o como guardián", "desde": anterior["fecha"]})
    d = actual["n_artefactos"] - anterior["n_artefactos"]
    if d:
        cambios.append({"tipo": "Inventario", "campeon": "", "detalle": "%+d artefactos" % d, "desde": anterior["fecha"]})
    return cambios


def _nombre_tipo(tipos, t):
    """Nombre de un tipo de campeón (los ids de ascensión terminan en 1-6: se prueba también la base)."""
    if t is None:
        return "?"
    for k in (t, t // 10 * 10 + 6, t // 10 * 10 + 1, t // 10 * 10):
        h = tipos.get(k) or tipos.get(str(k))
        if h:
            n = h.get("name")
            return (n.get("localizedValue") if isinstance(n, dict) else n) or str(t)
    return str(t)


def registrar_batalla(carpeta_cuenta, volcado, tipos=None):
    """Añade al historial las batallas nuevas grabadas por RSL Helper (fase, equipo, daño, turnos y resultado).
    Devuelve el historial completo."""
    ruta = os.path.join(carpeta_cuenta, "historial", "danio.json")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    hist = []
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            hist = json.load(f)
    nombres = {h["id"]: h.get("name") or str(h.get("typeId")) for h in volcado.get("heroes", [])}
    por_id = {h.get("id_batalla"): h for h in hist}
    for b in reversed(volcado.get("_batallas_rsl") or []):
        fila = {"fecha": str(b.get("StartedAt") or "").replace("T", " ")[:19], "modo": b.get("fase_nombre")
                or "Fase %s" % b.get("StageId"), "codigo": b.get("codigo"), "danio": b.get("TotalDamage") or 0,
                "turnos": b.get("TeamTurns"), "resultado": b.get("Result"),
                "equipos": ", ".join(nombres.get(h["id"], str(h["tipo"])) for h in b.get("equipo") or [])
                or b.get("aviso") or "", "id_batalla": b.get("BattleId"),
                # para reconstruir la batalla cuando RSL Helper ya no la tenga (solo guarda las 20 últimas)
                "fase": b.get("StageId"), "inicio": b.get("StartedAt"),
                "ids": [h["id"] for h in b.get("equipo") or []],
                "zona": (b.get("fase_nombre") or "").split(" · ")[0]}
        if b.get("enemigos_stats"):  # stats reales de los jefes (PREC y RES que pide el modo)
            fila["enemigos_stats"] = b["enemigos_stats"]
        if b.get("curva"):  # daño por turno: el ritmo de tu récord sigue disponible cuando RSL Helper ya no la tenga
            fila["curva"] = b["curva"]
        if b.get("rivales"):
            fila["rivales"] = ", ".join(_nombre_tipo(tipos or {}, r.get("tipo")) for r in b["rivales"])
        if b.get("BattleId") in por_id:
            ant = por_id[b["BattleId"]]
            if not fila["ids"] and ant.get("ids"):   # no perder un equipo que ya se conocía
                fila["ids"], fila["equipos"] = ant["ids"], ant.get("equipos", "")
            if not fila.get("enemigos_stats") and ant.get("enemigos_stats"):
                fila["enemigos_stats"] = ant["enemigos_stats"]
            if not fila.get("curva") and ant.get("curva"):
                fila["curva"] = ant["curva"]
            if not fila.get("rivales") and ant.get("rivales"):
                fila["rivales"] = ant["rivales"]
            ant.update(fila)   # completa datos de versiones anteriores
        else:
            hist.append(fila)
    hist.sort(key=lambda h: h.get("fecha") or "")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False)
    return hist


def batallas_guardadas(carpeta_cuenta):
    """Batallas del historial de la app con el formato de RSL Helper (para las que RSL Helper ya no guarda)."""
    ruta = os.path.join(carpeta_cuenta, "historial", "danio.json")
    if not os.path.exists(ruta):
        return []
    try:
        hist = json.load(open(ruta, encoding="utf-8"))
    except Exception:
        return []
    out = []
    for h in hist:
        if not h.get("id_batalla") or str(h["id_batalla"]).startswith("manual-"):
            continue
        out.append({"BattleId": h["id_batalla"], "StartedAt": h.get("inicio") or h.get("fecha"),
                    "StageId": h.get("fase"), "TotalDamage": h.get("danio"), "TeamTurns": h.get("turnos"),
                    "Result": h.get("resultado"), "curva": h.get("curva") or [],
                    "enemigos_stats": h.get("enemigos_stats") or [],
                    "equipo": [{"id": i, "tipo": None, "stats": None, "habilidades": []} for i in h.get("ids") or []]})
    return out

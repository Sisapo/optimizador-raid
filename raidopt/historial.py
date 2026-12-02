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


def registrar_batalla(carpeta_cuenta, volcado, nombres_equipos):
    """Añade al historial las batallas nuevas del registro de RSL Helper. Devuelve el historial completo."""
    ruta = os.path.join(carpeta_cuenta, "historial", "danio.json")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    hist = []
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            hist = json.load(f)
    # Registro de batallas de RSL Helper
    vistos = {h.get("id_batalla") for h in hist}
    for b in reversed(volcado.get("_batallas_rsl") or []):
        if b.get("BattleId") in vistos:
            continue
        tipo = str(b.get("ContentKind") or "")
        t = tipo.lower()
        modo = ("Hydra" if "hydra" in t else "Clan Boss" if ("demon" in t or "clan" in t or "boss" in t)
                else "Quimera" if "chim" in t else tipo or "Batalla")
        hist.append({"fecha": str(b.get("StartedAt") or ""), "modo": modo, "danio": b.get("TotalDamage"),
                     "turnos": b.get("TeamTurns") or b.get("BossTurns"), "tipo_batalla": tipo,
                     "equipos": nombres_equipos.get(modo, ""), "id_batalla": b.get("BattleId"),
                     "dificultad": b.get("Difficulty")})
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False)
    return hist

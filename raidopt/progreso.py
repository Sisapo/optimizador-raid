"""Todo el juego: modos automáticos a partir de los datos del juego y de tu progreso.

Para cada «familia» de fases del juego (campaña por dificultad, cada dungeon normal y difícil, cada facción de
Guerras de Facción normal y difícil, Doom Tower, distritos de Cursed City…) mira hasta qué fase has jugado
(récords que guarda RSL Helper) y crea:
  - un modo de PROGRESO: la siguiente fase que te falta (o la última, si ya la has completado), con la PREC y la
    VEL que pide (datos del juego) y el tamaño de equipo de esa fase;
  - un modo de GRANJA (subir de nivel): la fase más alta que ya pasas, con 1 campeón que haga el trabajo y el
    resto de huecos para subir de nivel a otros.
Hydra, Clan Boss, Quimera, Grim Forest y los modos que tengas en la hoja Modos se siguen tratando aparte.
"""
from .datosjuego import NOMBRE_DIF

DIF_CAMPANA = {"1": "Normal", "2": "Difícil", "3": "Brutal", "4": "Pesadilla"}
NOMBRE_DUNGEON = {
    "dragons lair": "Guarida del Dragón", "spider cave": "Guarida de la Araña", "fire golem cave": "Castillo del "
    "Caballero de Fuego", "ice golem cave": "Pico del Gólem de Hielo", "minotaurcave": "Laberinto del Minotauro",
    "artifactascenddungeon": "Necrópolis del Diablo de Arena", "accessoryascenddungeon": "Arboleda del Shogun",
    "forcedoubleascenddungeon": "Gemelos de Hierro (Fuerza)", "magicdoubleascenddungeon": "Gemelos de Hierro (Magia)",
    "spiritdoubleascenddungeon": "Gemelos de Hierro (Espíritu)", "voiddoubleascenddungeon": "Gemelos de Hierro (Vacío)",
    "arcanekeep": "Fortaleza Arcana", "eventdungeon": "Dungeon de evento"}
ALIAS_FACCION = {"SylvanWatchers": "NyresanElves", "Shadowkin": "Samurai"}
ZONAS = ("Story", "Dungeon", "Fractions", "DoomTower", "CursedCity")


def _perfil(zona, region, dif):
    r = region.lower()
    dificil = dif == "2"
    if zona == "Dungeon":
        if "dragon" in r:
            return "DRAGON"
        if "spider" in r:
            return "ARANA_DIFICIL" if dificil else "ARANA"
        if "fire golem" in r:
            return "FK_DIFICIL" if dificil else "FASES"
    if zona == "CursedCity" and "mainboss" in r:
        return "CB"
    return "FASES"


def _nombre(zona, region, dif):
    if zona == "Story":
        return "Campaña cap. %s %s" % (region.replace("Region", ""), DIF_CAMPANA.get(dif, dif))
    nd = NOMBRE_DIF.get(dif, "dif. %s" % dif)
    if zona == "Dungeon":
        return "%s %s" % (NOMBRE_DUNGEON.get(region.lower(), region), nd)
    if zona == "Fractions":
        return "Guerras de Facción · %s %s" % (region.replace("Fraction_", ""), nd)
    if zona == "DoomTower":
        return "Doom Tower %s %s" % (region.replace("DoomTower", ""), nd)
    if zona == "CursedCity":
        return "Cursed City %s %s" % (region.replace("CursedCity", "").replace("District", "distrito "), nd)
    return "%s %s %s" % (zona, region, nd)


def familias(dj, jugadas):
    """Familias de fases con tu progreso. jugadas = conjunto de ids de fase con récord."""
    out = []
    for zona in ZONAS:
        for rid, region, dif, ids in dj._ids(zona):
            if not ids:
                continue
            hechas = [n for n, i in enumerate(ids, 1) if i in jugadas]
            maxima = max(hechas) if hechas else 0
            out.append({"zona": zona, "region": region, "dif": dif, "ids": ids, "maxima": maxima,
                        "total": len(ids), "nombre": _nombre(zona, region, dif), "jugada": bool(hechas)})
    return out


def _incluir(f):
    """Qué familias se proponen aunque no las hayas jugado todavía."""
    if f["jugada"]:
        return True
    r = f["region"].lower()
    if f["zona"] == "Fractions":
        return True                                   # todas las facciones, normal y difícil
    if f["zona"] == "Dungeon" and any(k in r for k in ("dragon", "spider", "fire golem", "ice golem")):
        return True                                   # dungeons principales, también en Difícil
    return False


def generar_modos(dj, records, fases_ocupadas=()):
    """Lista de modos automáticos (mismo formato que los de la hoja Modos) + tabla de progreso."""
    jugadas = {int(r["fase"]) for r in records or [] if r.get("fase")}
    ocupadas = dict(fases_ocupadas) if isinstance(fases_ocupadas, dict) else dict.fromkeys(fases_ocupadas)
    modos, tabla = [], []
    for f in familias(dj, jugadas):
        if not _incluir(f):
            continue
        n_obj = min(f["maxima"] + 1, f["total"])
        estado = "completada" if f["maxima"] >= f["total"] else ("siguiente" if f["jugada"] else "empezar")
        if f["zona"] == "Story" and f["maxima"] < f["total"]:
            estado = "siguiente"
        fase = f["ids"][n_obj - 1]
        info = dj.resumen_fase(fase, "")
        tam = (info or {}).get("equipo") or 5
        faccion = None
        if f["zona"] == "Fractions":
            faccion = f["region"].replace("Fraction_", "")
            faccion = ALIAS_FACCION.get(faccion, faccion)
        cod = "AUTO_%s_%s_%s_%d" % (f["zona"].upper(), f["region"].replace(" ", "").upper(), f["dif"], n_obj)
        fila = {"familia": f["nombre"], "zona": f["zona"], "hecha": f["maxima"], "total": f["total"],
                "objetivo": n_obj, "estado": estado, "codigo": cod, "fase": fase, "granja": None,
                "cubierto": ocupadas.get(fase) or ("(tu configuración)" if fase in ocupadas else None)}
        if fase not in ocupadas and info:
            dificil = f["dif"] == "2" and f["zona"] != "Story"
            modos.append({"codigo": cod, "nombre": "%s %d (%s)" % (f["nombre"], n_obj, estado), "tipo": "EQUIPO",
                          "tamano": tam, "activo": True, "prec": info["prec_necesaria"],
                          "vel": info.get("vel_jefe") if dificil else 0, "res": 0, "p_danio": 1.0,
                          "p_superv": 1.1 if f["zona"] in ("DoomTower", "CursedCity", "Fractions") else 1.0,
                          "p_util": 1.0, "perfil": _perfil(f["zona"], f["region"], f["dif"]),
                          "fuente": "Automático: datos del juego y tu progreso (récords de RSL Helper)",
                          "auto": True, "faccion": faccion, "familia": f["nombre"], "fase_id": fase})
        # Granja para subir de nivel: la fase más alta que ya pasas, con 1 campeón (campaña y dungeons normales)
        if f["jugada"] and f["maxima"] and (f["zona"] == "Story" or (f["zona"] == "Dungeon" and f["dif"] != "2")):
            fg = f["ids"][f["maxima"] - 1]
            ig = dj.resumen_fase(fg, "")
            if ig and fg not in ocupadas:
                cg = "AUTO_GRANJA_%s_%s_%s_%d" % (f["zona"].upper(), f["region"].replace(" ", "").upper(), f["dif"],
                                                  f["maxima"])
                modos.append({"codigo": cg, "nombre": "Granja · %s %d (1 campeón)" % (f["nombre"], f["maxima"]),
                              "tipo": "GRANJA", "tamano": 1, "activo": True, "prec": ig["prec_necesaria"],
                              "vel": ig.get("vel_jefe") or 0, "res": 0, "p_danio": 1.0, "p_superv": 1.2,
                              "p_util": 0.6, "perfil": "GRANJA", "fuente": "Automático: fase más alta que ya pasas",
                              "auto": True, "faccion": None, "familia": f["nombre"], "fase_id": fg})
                fila["granja"] = cg
        tabla.append(fila)
    return modos, tabla

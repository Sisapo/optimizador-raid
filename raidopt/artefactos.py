"""Revisión del inventario de artefactos (propuesta de VENDER / MEJORAR / GUARDAR).

Solo propone: la venta o la mejora la haces tú en el juego. Las reglas están en la hoja
«Reglas_Artefactos» de la configuración.
"""
from .modelo import STAT_RAID, ACCESORIOS, pct

PRINCIPAL_BUENA = {  # ranura -> principales que merecen la pena
    "Gloves": {"PCRIT", "DCRIT", "ATQ%", "DEF%", "HP%"},
    "Chest": {"ATQ%", "DEF%", "HP%", "PREC", "RES"},
    "Boots": {"VEL", "ATQ%", "DEF%", "HP%"},
    "Ring": {"ATQ", "HP", "DEF"}, "Cloak": {"ATQ", "HP", "DEF", "DCRIT"},
    "Banner": {"ATQ", "HP", "DEF", "PREC", "RES"},
}
RANGO = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5, "Six": 6}


def _clave(b):
    s = STAT_RAID.get(b.get("kind"), b.get("kind"))
    if s in ("HP", "ATQ", "DEF") and not b.get("isAbsolute", True):
        return s + "%"
    return s


def puntuar(a, reglas, nombre_set=None):
    """Puntuación de las secundarias. Cada una pesa según la hoja Reglas_Artefactos y, si se conoce el set, según el
    papel del set (hojas Perfil_Sets y Perfil_Roles: en un set de perjuicios la PREC y la VEL se buscan y el crítico
    solo es bienvenido)."""
    from .perfiles_sets import factores
    pesos = reglas["pesos"]
    _rol, fac = factores(nombre_set, reglas.get("perfil_sets"), reglas.get("perfiles")) if nombre_set else (None, {})
    sub = 0.0
    for b in a.get("secondaryBonuses") or []:
        k = _clave(b)
        v = float(b.get("value") or 0) + float(b.get("enhancement") or 0)
        if k in ("PCRIT", "DCRIT") or k.endswith("%"):
            v = pct(v)
        sub += pesos.get(k, 0) * v * fac.get(k, 1)
    return sub


def _nombre_set(cuenta, a):
    from .modelo import texto
    sk = a.get("setKind")
    if sk in (None, "", "0", 0):
        return None
    try:
        return texto((cuenta.info_set(sk) or {}).get("name")) or None
    except Exception:
        return None


PAPEL_ES = {"DANIO": "un set de daño", "PERJUICIOS": "un set de perjuicios", "APOYO": "un set de apoyo",
            "CONTROL": "un set de control", "AGUANTE": "un set de aguante", "ESCUDO": "el set Shield",
            "STALWART": "el set Stalwart", "VENENO": "el set Toxic", "VELOCIDAD": "un set de velocidad",
            "GENERAL": "su set"}


def _papel(nset, reglas):
    from .perfiles_sets import factores
    if not nset:
        return "su set"
    rol, _f = factores(nset, reglas.get("perfil_sets"), reglas.get("perfiles"))
    return "%s (%s)" % (nset, PAPEL_ES.get(rol, rol.lower()))


def _dias_desde(fecha):
    """Días desde una fecha «AAAA-MM-DD hh:mm:ss» (None si no hay)."""
    if not fecha:
        return None
    import datetime
    try:
        return (datetime.datetime.now() - datetime.datetime.strptime(str(fecha)[:19], "%Y-%m-%d %H:%M:%S")).days
    except ValueError:
        return None


def revisar_inventario(cuenta, reglas, en_planes=None, subir_equipados=None):
    """en_planes: {id de artefacto: texto} de las piezas que usa algún plan (Construir, Equipamiento): no se venden y,
    si no están a +16, se proponen MEJORAR. subir_equipados: {id de campeón: texto} de los campeones de tus equipos
    fijos: sus piezas de 5★ o más por debajo de +16 se proponen MEJORAR."""
    nombre_de = cuenta.nombre_de
    en_planes = en_planes or {}
    subir_equipados = subir_equipados or {}
    out = []
    for a in cuenta.artefactos.values():
        ranura = a.get("kind")
        r = str(a.get("rank") or "")
        rango = RANGO.get(r) or (int(r[-1]) if r[-1:].isdigit() else 0)
        nivel = int(a.get("level") or 0)
        prin = _clave(a.get("primaryBonus") or {})
        nset = _nombre_set(cuenta, a)
        punt = puntuar(a, reglas, nset)
        vel_sub = any(_clave(b) == "VEL" for b in a.get("secondaryBonuses") or [])
        if a.get("id") in en_planes and nivel < 16:
            decision, motivo = "MEJORAR", "Súbelo a +16: lo usa %s" % en_planes[a["id"]]
        elif a.get("id") in en_planes:
            decision, motivo = "GUARDAR", "Lo usa %s" % en_planes[a["id"]]
        elif a.get("_portador") in subir_equipados and nivel < 16 and rango >= 5 and ranura not in ACCESORIOS:
            decision, motivo = "MEJORAR", "Equipado en %s (%s) a +%d: súbelo a +16" % (
                nombre_de.get(a["_portador"], "un campeón"), subir_equipados[a["_portador"]], nivel)
        elif a.get("_portador"):
            decision, motivo = "GUARDAR", "Equipado en " + nombre_de.get(a["_portador"], "un campeón")
        elif _dias_desde(a.get("_ultimo_uso")) is not None and _dias_desde(a["_ultimo_uso"]) <= reglas.get("dias_uso_reciente", 30):
            decision, motivo = "GUARDAR", ("Usado hace %d días (RSL Helper): puede estar en un equipo guardado del "
                                           "juego" % _dias_desde(a["_ultimo_uso"]))
        elif int(a.get("ascendLevel") or 0) > 0:
            decision, motivo = "GUARDAR", "Ascendido (nivel %s): ya tiene inversión" % a.get("ascendLevel")
        elif rango < reglas["rango_minimo"]:
            decision, motivo = "VENDER", "Rango %d★ por debajo del mínimo" % rango
        elif ranura in PRINCIPAL_BUENA and prin not in PRINCIPAL_BUENA[ranura] and not (ranura == "Boots" and prin == "VEL"):
            decision, motivo = "VENDER", "Principal %s poco útil en %s" % (prin, ranura)
        elif punt >= reglas["umbral_guardar"] or (vel_sub and reglas["guardar_con_vel"] and nivel >= 12):
            decision, motivo = "GUARDAR", "Buenas secundarias para %s (%.0f)" % (_papel(nset, reglas), punt)
        elif nivel < 16 and (punt >= reglas["umbral_mejorar"] or (vel_sub and reglas["guardar_con_vel"])):
            decision, motivo = "MEJORAR", "Prometedor: súbelo y revisa las nuevas secundarias"
        else:
            decision, motivo = "VENDER", "Secundarias flojas para %s (%.0f)" % (_papel(nset, reglas), punt)
        out.append({"artefacto": a, "ranura": ranura, "rango": rango, "nivel": nivel, "principal": prin,
                    "puntuacion": punt, "decision": decision, "motivo": motivo, "en_plan": a.get("id") in en_planes,
                    "accesorio": ranura in ACCESORIOS})
    return out


FRAGMENTOS_RSL = {"Ancient": "Ancient", "Void": "Void", "Sacred": "Sacred", "Prime": "Primal", "Prism": "Prism",
                  "Remnant": "Remnant"}
RAREZAS_RSL = {"Epic": "Epic", "Leg": "Legendary", "Myth": "Mythic"}


def mercy(contadores_rsl, tabla):
    """Mercy por fragmento con los contadores que guarda RSL Helper (<Fragmento>Value<Rareza> en su .ini)."""
    import re
    out = []
    for clave, valor in contadores_rsl or []:
        m = re.fullmatch(r"([A-Za-z]+?)Valuet?(Epic|Leg|Myth)", str(clave), re.I)
        if not m or not str(valor).strip().lstrip("-").isdigit():
            continue
        frag = FRAGMENTOS_RSL.get(m.group(1).capitalize(), m.group(1).capitalize())
        rareza = RAREZAS_RSL[m.group(2).capitalize()]
        t = tabla.get((frag.lower(), rareza.lower()))
        from .config import MERCY
        defecto = next(((x[2], x[3], x[4]) for x in MERCY if (x[0].lower(), x[1].lower()) == (frag.lower(), rareza.lower())),
                       None)
        if defecto and (not t or any(v is None for v in t)):   # configuraciones antiguas con la regla a medias
            t = tuple(a if a is not None else b for a, b in zip(t or (None, None, None), defecto))
        umbral, base, inc = (t if t else (None, None, None))
        tir = int(valor)
        fila = {"fragmento": frag, "clave": clave, "rareza": rareza, "tiradas": tir,
                "umbral": umbral, "base": base, "incremento": inc, "prob_siguiente": None, "garantizado_en": None,
                "faltan_mercy": None, "faltan_garantizado": None}
        if umbral is not None and base is not None and inc:
            import math
            sig = tir + 1
            fila["prob_siguiente"] = min(100.0, base + inc * max(0, sig - umbral))
            fila["garantizado_en"] = int(umbral + math.ceil((100.0 - base) / inc))
            fila["faltan_mercy"] = max(0, int(umbral) - tir)
            fila["faltan_garantizado"] = max(0, fila["garantizado_en"] - tir)
        out.append(fila)
    orden = list(FRAGMENTOS_RSL.values())
    out.sort(key=lambda x: (orden.index(x["fragmento"]) if x["fragmento"] in orden else 99, x["rareza"]))
    return out

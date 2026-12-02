"""Asistente de configuración de la cuenta.

La primera vez (y cada 30 días o si tienes legendarios/épicos nuevos) te guía por las pantallas del juego
cuyos datos RSL Helper no guarda. La app no toca el juego: abres tú cada pantalla (en el PC o en el móvil),
copias los valores al Excel que se abre y pulsas Enter.

Lo que RSL Helper ya incluye en las stats de cada campeón (Gran Salón por afinidad, guardianes, maestrías,
bendición, empoderamiento) NO hace falta copiarlo: la calibración lo aplica solo.
"""
import json
import os
import sys
from datetime import date, datetime

DIAS_RECORDATORIO = 30

PASOS = [
    {"id": "zona", "titulo": "Gran Salón · Area Bonuses",
     "instruccion": "En el juego abre: Gran Salón > pestaña «Area Bonuses» y recorre las zonas que juegues "
                    "(Hydra, Quimera, Dragón, Caballero de Fuego…).",
     "rellenar": "En la hoja Bonos_Zona pon, por zona, el VALOR que muestra el juego (ej. HYDRA_* · PREC · 40)."},
    {"id": "guardianes", "titulo": "Guardianes que retiras antes de un modo",
     "instruccion": "Solo si quitas algún guardián antes de jugar un modo (ej. Banner Lords legendario antes de "
                    "Hydra para que Titus vaya con menos HP): en el juego abre Academia > Guardianes.",
     "rellenar": "En la hoja Guardianes, en la fila de esa facción y rareza, indica «Quitar en modos» "
                 "(ej. HYDRA_*:HP). El resto de guardianes ya viene incluido en las stats de RSL Helper."},
    {"id": "reliquias", "titulo": "Reliquias",
     "instruccion": "En el juego abre la ficha de cada campeón que lleve reliquia.",
     "rellenar": "En la hoja Reliquias pon campeón, nombre de la reliquia (en inglés, como en el juego) y nivel: "
                 "las stats salen solas del catálogo del juego. Añade el daño a jefes de las piedras. En "
                 "Ajustes_Campeon, las reglas especiales (ej. no subir HP)."},
    {"id": "equipos", "titulo": "Tus equipos actuales",
     "instruccion": "Mira los equipos que usas en Hydra, Quimera, Clan Boss, etc.",
     "rellenar": "En la hoja Equipos_Fijos pon el código del modo y los campeones de tu equipo: la app optimiza su "
                 "equipo, propone sustituciones y lo compara con una alternativa."},
]


def slug(nombre):
    import re
    import unicodedata
    t = unicodedata.normalize("NFD", str(nombre or "cuenta")).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_-]+", "_", t).strip("_") or "cuenta"


def preparar_cuenta(base, volcado, plantilla_fn):
    """Devuelve (carpeta_cuenta, ruta_config, es_nueva)."""
    cta = volcado.get("_cuenta") or {}
    carpeta = os.path.join(base, "cuentas", slug(cta.get("name") or cta.get("id")))
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "configuracion.xlsx")
    nueva = not os.path.exists(ruta)
    if nueva:
        plantilla_fn(ruta)
    return carpeta, ruta, nueva


def _firma(volcado):
    heroes = volcado.get("heroes", [])
    por_tipo = {}
    for h in heroes:
        if str(h.get("rarity")) in ("Legendary", "Epic", "Mythic"):
            k = str(h.get("typeId"))
            por_tipo[k] = por_tipo.get(k, 0) + 1
    return {"duplicados": por_tipo}


def _cambios(estado, firma):
    avisos = []
    if not estado:
        return ["primera vez"], [p["id"] for p in PASOS]
    pasos = set()
    antes = estado.get("duplicados", {})
    nuevos = [k for k, n in firma["duplicados"].items() if n > antes.get(k, 0)]
    if nuevos:
        avisos.append("tienes %d campeones legendarios/épicos nuevos o duplicados (posibles guardianes)" % len(nuevos))
        pasos.add("guardianes")
    try:
        dias = (date.today() - datetime.fromisoformat(estado.get("revisado")).date()).days
    except Exception:
        dias = 999
    if dias >= DIAS_RECORDATORIO:
        avisos.append("hace %d días que no revisas tus bonos" % dias)
        pasos.update(p["id"] for p in PASOS)
    return avisos, [p["id"] for p in PASOS if p["id"] in pasos]


def _abrir(ruta):
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)  # noqa
        elif sys.platform == "darwin":
            os.system('open "%s"' % ruta)
    except Exception:
        pass


def revisar(carpeta_cuenta, ruta_config, volcado, interactivo=True, forzar=False):
    ruta_estado = os.path.join(carpeta_cuenta, "estado.json")
    estado = None
    if os.path.exists(ruta_estado) and not forzar:
        with open(ruta_estado, encoding="utf-8") as f:
            estado = json.load(f)
    firma = _firma(volcado)
    avisos, pasos = _cambios(estado, firma) if not forzar else (["revisión solicitada"], [p["id"] for p in PASOS])
    if not pasos:
        return
    print("\n" + "=" * 70)
    print(" REVISIÓN DE BONOS DE TU CUENTA: " + "; ".join(avisos))
    print("=" * 70)
    print(" La app no toca el juego: abre tú cada pantalla (PC o móvil) y copia los valores al Excel.")
    if not interactivo:
        print(" Ejecuta «configurar_cuenta.bat» para hacer la revisión guiada. Mientras tanto se usarán los datos\n"
              " que haya en " + ruta_config)
        return
    for p in PASOS:
        if p["id"] not in pasos:
            continue
        print("\n ▶ %s\n   %s\n   %s" % (p["titulo"], p["instruccion"], p["rellenar"]))
        _abrir(ruta_config)
        input("     Cuando hayas guardado el Excel (o si no hay nada que cambiar), pulsa Enter… ")
    firma["revisado"] = date.today().isoformat()
    with open(ruta_estado, "w", encoding="utf-8") as f:
        json.dump(firma, f, ensure_ascii=False)
    print("\n ✔ Revisión guardada. Te volveré a avisar si cambian tus bonos o dentro de %d días.\n" % DIAS_RECORDATORIO)

"""Asistente de configuración de la cuenta.

La primera vez (y cada vez que detecta cambios) pide al jugador que ENTRE ÉL MISMO
en las pantallas del juego donde están sus bonos (Gran Salón, Guardianes, reliquias…).
La app no navega por el juego ni pulsa nada. Si Raid Toolkit funcionara, comprobaría a través de él
(solo lectura), en qué pantalla está el jugador y lee los datos que el juego expone.
"""
import json
import os
import shutil
import sys
import time
from datetime import date, datetime

from openpyxl import load_workbook

DIAS_RECORDATORIO = 30

PASOS = [
    {"id": "gran_salon", "titulo": "Gran Salón · Affinity Bonuses",
     "pantallas": ("CapitolDialog", "UpgradeCapitolBonusOverlay"),
     "instruccion": "En el juego abre: Gran Salón > pestaña «Affinity Bonuses».",
     "hoja": "GranSalon_Niveles",
     "rellenar": "La app intenta leer tus niveles automáticamente. Si la hoja GranSalon_Niveles queda vacía, "
                 "escribe el nivel (0-10) de cada stat y afinidad."},
    {"id": "zona", "titulo": "Gran Salón · Area Bonuses",
     "pantallas": ("CapitolDialog", "UpgradeCapitolBonusOverlay"),
     "instruccion": "En el juego abre: Gran Salón > pestaña «Area Bonuses» y recorre las zonas que juegues "
                    "(Hydra, Dragón, Caballero de Fuego…).",
     "hoja": "Bonos_Zona",
     "rellenar": "En la hoja Bonos_Zona pon, por zona, el VALOR que muestra el juego (ej. HYDRA_* · PREC · 40)."},
    {"id": "guardianes", "titulo": "Guardianes de facción",
     "pantallas": ("AcademyDialog", "AcademyGuardiansFactionOverlay", "AcademyGuardiansDuplicatesOverlay"),
     "instruccion": "En el juego abre: Academia > Guardianes y pasa por cada facción.",
     "hoja": "Guardianes",
     "rellenar": "En la hoja Guardianes pon una fila por facción y rareza con las ranuras ACTIVAS (texto verde). "
                 "Si retiras algún guardián antes de un modo, indícalo en «Quitar en modos» (ej. HYDRA_*:HP)."},
    {"id": "reliquias", "titulo": "Reliquias y casos especiales",
     "pantallas": ("HeroesInfoOverlay", "HeroesDevelopmentDialog", "HeroesStatusInfoDialog"),
     "instruccion": "En el juego abre la ficha de cada campeón que lleve reliquia.",
     "hoja": "Reliquias",
     "rellenar": "En la hoja Reliquias pon campeón, nombre de la reliquia (en inglés, como en el juego) y nivel: "
                 "las stats se calculan solas con el catálogo del juego de RSL Helper. Añade a mano el daño a jefes de "
                 "las piedras. En Ajustes_Campeon, las reglas especiales (ej. no subir HP)."},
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
    return {"gran_salon": volcado.get("greatHall") or {}, "duplicados": por_tipo}


def _cambios(estado, firma):
    avisos = []
    if not estado:
        return ["primera vez"], [p["id"] for p in PASOS]
    pasos = set()
    if json.dumps(estado.get("gran_salon"), sort_keys=True) != json.dumps(firma["gran_salon"], sort_keys=True):
        avisos.append("ha cambiado tu Gran Salón")
        pasos.update(["gran_salon", "zona"])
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


def _esperar_pantalla(cliente, cuenta_id, pantallas, segundos=180):
    if cliente is None:
        return None
    fin = time.time() + segundos
    print("     Esperando a que abras esa pantalla en el juego (máx. %d s, Ctrl+C para saltar)…" % segundos)
    try:
        while time.time() < fin:
            try:
                v = cliente.llamar("realtime-api", "getCurrentViewInfo", [cuenta_id]) or {}
            except Exception:
                return None
            if v.get("viewKey") in pantallas:
                return v.get("viewKey")
            time.sleep(2)
    except KeyboardInterrupt:
        print()
    return None


def _volcar_gran_salon(ruta_config, gran_salon):
    """Copia a la hoja GranSalon_Niveles los niveles que Raid Toolkit lee del juego."""
    if not gran_salon:
        return False
    mapa = {"Health": 1, "Attack": 2, "Defense": 3, "CriticalDamage": 4, "Resistance": 5, "Accuracy": 6}
    wb = load_workbook(ruta_config)
    ws = wb["GranSalon_Niveles"]
    for row in list(ws.iter_rows(min_row=2)):
        if str(row[0].value or "").startswith("EJEMPLO"):
            for c in row:
                c.value = None
    fila = 2
    for af, stats in gran_salon.items():
        while ws.cell(row=fila, column=1).value not in (None, ""):
            fila += 1
        ws.cell(row=fila, column=1, value=str(af).lower())
        for k, col in mapa.items():
            ws.cell(row=fila, column=1 + col, value=int((stats or {}).get(k, 0) or 0))
        ws.cell(row=fila, column=8, value="Leído del juego por Raid Toolkit el %s" % date.today().isoformat())
        fila += 1
    wb.save(ruta_config)
    return True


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
    print(" La app no toca el juego: tú abres cada pantalla y la app solo comprueba que estás en ella.")
    if not interactivo:
        print(" Ejecuta «configurar_cuenta.bat» para hacer la revisión guiada. Mientras tanto se usarán los datos\n"
              " que haya en " + ruta_config)
        return
    cliente, cuenta_id = None, (volcado.get("_cuenta") or {}).get("id")
    try:
        from .extraer import ClienteRTK
        cliente = ClienteRTK(timeout=10)
    except Exception:
        print(" Abre cada pantalla en el juego (PC o móvil), copia los valores al Excel que se abre y pulsa Enter.")
    try:
        for p in PASOS:
            if p["id"] not in pasos:
                continue
            print("\n ▶ %s\n   %s" % (p["titulo"], p["instruccion"]))
            vista = _esperar_pantalla(cliente, cuenta_id, p["pantallas"])
            if vista:
                print("     ✔ Detectado: estás en la pantalla «%s»." % vista)
            if p["id"] == "gran_salon":
                if _volcar_gran_salon(ruta_config, firma["gran_salon"]):
                    print("     ✔ Niveles del Gran Salón leídos del juego y guardados en GranSalon_Niveles.")
                    continue
            if p["id"] == "guardianes" and cliente is not None and cuenta_id:
                try:
                    acad = cliente.llamar("account-api", "getAcademy", [cuenta_id])
                    with open(os.path.join(carpeta_cuenta, "academia.json"), "w", encoding="utf-8") as f:
                        json.dump(acad, f, ensure_ascii=False)
                    print("     ✔ Datos de la Academia guardados (academia.json) para futuras versiones.")
                except Exception:
                    pass
            print("     %s" % p["rellenar"])
            _abrir(ruta_config)
            input("     Cuando hayas guardado el Excel, pulsa Enter para seguir… ")
    finally:
        if cliente is not None:
            cliente.cerrar()
    firma["revisado"] = date.today().isoformat()
    with open(ruta_estado, "w", encoding="utf-8") as f:
        json.dump(firma, f, ensure_ascii=False)
    print("\n ✔ Revisión guardada. Te volveré a avisar si cambian tus bonos o dentro de %d días.\n" % DIAS_RECORDATORIO)

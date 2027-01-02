"""Versión de móvil (web instalable en Android y iPhone, carpeta movil/ del repositorio).

En el PC, al terminar el análisis, exportar() crea «raid_movil.zip» con todo lo que el móvil necesita y lo copia a tu
carpeta de Google Drive (Google Drive para ordenador) si la encuentra:
  · informe.html — el informe para el móvil de esta ejecución
  · datos/cuenta.json, datos/estatico.json — tu cuenta tal como la leyó la app
  · configuracion.xlsx — tu configuración
  · pc.json — lo que solo sabe el PC: calibración con RSL Helper / fichas del juego y las formaciones calculadas
  · raidopt/*.py y recursos/ — el mismo código de la app, para que el móvil calcule igual que el PC
En el móvil, la web carga ese zip (desde Drive con el selector de archivos del teléfono) y usa las funciones de abajo
con Pyodide (Python dentro del navegador, sin conexión una vez cargado).

La app nunca lee el juego en el móvil: los datos salen siempre de RSL Helper / el extractor en el PC.
"""
import glob
import json
import os
import shutil
import string
import zipfile
from datetime import datetime

NOMBRE_ZIP = "raid_movil.zip"


# ------------------------------------------------------------------------------------------------ PC
# «Mi unidad» en los idiomas en que Google Drive para ordenador la monta
URL_MOVIL = "https://sisapo.github.io/optimizador-raid/movil/"

NOMBRES_MI_UNIDAD = ("Mi unidad", "My Drive", "Mon Drive", "Meine Ablage", "Il mio Drive", "Meu Drive", "Mijn Drive",
                     "Mój dysk", "Мой диск", "Drive'ım", "La meva unitat", "Nire unitatea", "A miña unidade",
                     "Můj disk", "Min enhet", "Mit drev", "Oma Drive", "Saját meghajtó", "Το Drive μου",
                     "マイドライブ", "내 드라이브", "我的云端硬盘", "我的雲端硬碟")
# Carpetas de la raíz de Drive que no son «Mi unidad»
NO_MI_UNIDAD = {"shared drives", "unidades compartidas", "drive partagés", "geteilte ablagen", "drive condivisi",
                "drives compartilhados", "gedeelde drives", "otros ordenadores", "other computers", "computers",
                "ordenadores", "$recycle.bin", "system volume information"}


def carpetas_drive():
    """Todas las «Mi unidad» de Google Drive para ordenador de este PC (una por cuenta conectada)."""
    cands = []
    if os.name == "nt":
        for letra in string.ascii_uppercase[3:]:
            raiz = "%s:\\" % letra
            if not os.path.isdir(raiz):
                continue
            for nombre in NOMBRES_MI_UNIDAD:
                cands.append(os.path.join(raiz, nombre))
            # Drive para ordenador deja .shortcut-targets-by-id en la raíz de su unidad: si el idioma no está en la
            # lista, «Mi unidad» es la carpeta visible que no es de unidades compartidas ni de otros ordenadores
            if os.path.isdir(os.path.join(raiz, ".shortcut-targets-by-id")):
                try:
                    for n in sorted(os.listdir(raiz)):
                        if not n.startswith((".", "$")) and n.lower() not in NO_MI_UNIDAD:
                            cands.append(os.path.join(raiz, n))
                except OSError:
                    pass
    casa = os.path.expanduser("~")
    for nombre in ("Google Drive", "GoogleDrive") + NOMBRES_MI_UNIDAD:
        cands += [os.path.join(casa, nombre, n) for n in NOMBRES_MI_UNIDAD] + [os.path.join(casa, nombre)]
    for cuenta in sorted(glob.glob(os.path.join(casa, "Library", "CloudStorage", "GoogleDrive-*"))):  # macOS
        cands += [os.path.join(cuenta, n) for n in NOMBRES_MI_UNIDAD]
        cands += [x for x in sorted(glob.glob(os.path.join(cuenta, "*")))
                  if os.path.basename(x).lower() not in NO_MI_UNIDAD]
    vistos, res = set(), []
    for c in cands:
        k = os.path.normcase(os.path.abspath(c))
        if k not in vistos and os.path.isdir(c):
            vistos.add(k)
            res.append(c)
    return res


def carpeta_drive(ajuste=None):
    """Carpeta de Google Drive donde dejar el zip del móvil: la de Ajustes → carpeta_movil o, en AUTO, la primera
    «Mi unidad» que encuentre (con varias cuentas conectadas, pon en Ajustes la que quieras). None si no hay."""
    if ajuste and str(ajuste).strip().upper() not in ("", "AUTO", "NO"):
        return str(ajuste).strip() if os.path.isdir(str(ajuste).strip()) else None
    todas = carpetas_drive()
    return todas[0] if todas else None


def datos_pc(cuenta, formaciones):
    """Lo que solo sabe el PC: ajustes de stats (calibración / fichas) y formaciones calculadas."""
    camps = {}
    for c in cuenta.campeones:
        d = {}
        if getattr(c, "ajuste", None):
            d["ajuste"] = c.ajuste
        if getattr(c, "reliquia_en_stats", False):
            d["reliquia_en_stats"] = True
        if getattr(c, "ficha_otro_equipo", False):
            d["ficha_otro_equipo"] = True
        if d:
            camps[str(c.id)] = d
    forms = [{"codigo": f["modo"]["codigo"], "nombre": f.get("nombre"), "fijo": bool(f.get("fijo")),
              "alternativa": bool(f.get("alternativa")), "equipo": [c.id for c in f.get("equipo") or []]}
             for f in formaciones if f.get("equipo")]
    # Batallas ya con su modo (código), las antiguas que guarda la app y las anotadas a mano: sin esto, el móvil y la
    # ventana no ven tus resultados reales (reparto de daño, récords, «TU EQUIPO»)
    bats = [{k: v for k, v in b.items() if k != "habilidades"} for b in cuenta.raw.get("_batallas_rsl") or []]
    return {"campeones": camps, "formaciones": forms, "quimera_fase": cuenta.raw.get("_quimera_fase"),
            "batallas": bats, "mercy": cuenta.raw.get("_mercy") or [], "mercy_fecha": cuenta.raw.get("_mercy_fecha"),
            "mercy_export": cuenta.raw.get("_mercy_export"), "mercy_ids": cuenta.raw.get("_mercy_ids") or [],
            "afinado": cuenta.raw.get("_afinado") or {}, "fusiones": cuenta.raw.get("_fusiones") or {},
            "quimera_conseguidos": cuenta.raw.get("_quimera_conseguidos"),
            "subir_danio": _subir_json(cuenta)}


def _subir_json(cuenta):
    try:
        from .subir_danio import a_json
        return a_json(cuenta.raw.get("_subir_danio") or [], cuenta)
    except Exception:   # no debe impedir la exportación
        return []


def exportar(base, datos, ruta_conf, htm, cuenta, formaciones, conf, version="", log=print):
    """Crea informes/raid_movil.zip y lo copia a Drive. Devuelve la ruta del zip."""
    carpeta = os.path.join(base, "informes")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, NOMBRE_ZIP)
    meta = {"fecha": datetime.now().strftime("%d/%m/%Y %H:%M"), "version": version,
            "cuenta": os.path.basename(os.path.dirname(ruta_conf)), "campeones": len(cuenta.campeones)}
    tmp = ruta + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("meta.json", json.dumps(meta, ensure_ascii=False))
        z.writestr("pc.json", json.dumps(datos_pc(cuenta, formaciones), ensure_ascii=False))
        if htm and os.path.exists(htm):
            z.write(htm, "informe.html")
        for n in ("cuenta.json", "estatico.json"):
            z.write(os.path.join(datos, n), "datos/" + n)
        z.write(ruta_conf, "configuracion.xlsx")
        for f in glob.glob(os.path.join(base, "raidopt", "*.py")):
            z.write(f, "raidopt/" + os.path.basename(f))
        for f in glob.glob(os.path.join(base, "recursos", "*")):
            z.write(f, "recursos/" + os.path.basename(f))
        # librerías de Python puras que usa la app (openpyxl lee tu configuración): van dentro para que el móvil
        # no tenga que descargarlas
        for mod in ("openpyxl", "et_xmlfile"):
            try:
                m = __import__(mod)
            except ImportError:
                continue
            raiz = os.path.dirname(m.__file__)
            for dp, _dn, fs in os.walk(raiz):
                for fn in fs:
                    if fn.endswith(".py"):
                        full = os.path.join(dp, fn)
                        z.write(full, "lib/" + os.path.relpath(full, os.path.dirname(raiz)).replace(os.sep, "/"))
    os.replace(tmp, ruta)
    log("  Móvil : %s" % ruta)
    destino = carpeta_drive(conf.ajustes.get("carpeta_movil"))
    if destino:
        try:
            shutil.copy2(ruta, os.path.join(destino, NOMBRE_ZIP))
            log("          copiado a %s" % destino)
            otras = [c for c in carpetas_drive() if os.path.normcase(c) != os.path.normcase(destino)]
            if otras and str(conf.ajustes.get("carpeta_movil") or "AUTO").strip().upper() == "AUTO":
                log("          (hay más cuentas de Drive: %s; si quieres otra, ponla en Ajustes → carpeta_movil)"
                    % ", ".join(otras))
        except OSError as ex:
            log("  [AVISO] No se pudo copiar %s a %s: %s" % (NOMBRE_ZIP, destino, ex))
    else:
        log("          No encuentro Google Drive para ordenador. Instálalo (https://www.google.com/drive/download/) "
            "con tu cuenta de Google, o sube tú el zip a Drive, o pon la carpeta en Ajustes → carpeta_movil")
    log("          En el móvil abre %s → «Cargar raid_movil.zip» → Drive" % URL_MOVIL)
    return ruta


# ------------------------------------------------------------------------------------------------ móvil
_E = {}


def preparar(raiz):
    """Carga la cuenta en el móvil (Pyodide) a partir del zip descomprimido en «raiz»."""
    from .config import Config
    from . import modelo, datosjuego
    conf = Config(os.path.join(raiz, "configuracion.xlsx"))
    cuenta = modelo.cargar(os.path.join(raiz, "datos"), conf)
    pc = {}
    if os.path.exists(os.path.join(raiz, "pc.json")):
        with open(os.path.join(raiz, "pc.json"), encoding="utf-8") as f:
            pc = json.load(f)
    por_id = {c.id: c for c in cuenta.campeones}
    for k, d in (pc.get("campeones") or {}).items():
        c = por_id.get(int(k)) if str(k).isdigit() else por_id.get(k)
        if not c:
            continue
        if d.get("ajuste"):
            c.aplicar_ajuste(d["ajuste"])
        c.reliquia_en_stats = d.get("reliquia_en_stats", False)
        if d.get("ficha_otro_equipo"):
            c.ficha_otro_equipo = True
    if pc.get("quimera_fase"):
        cuenta.raw["_quimera_fase"] = pc["quimera_fase"]
    if pc.get("batallas"):
        cuenta.raw["_batallas_rsl"] = pc["batallas"]
    cuenta.raw["_afinado"] = pc.get("afinado") or {}
    cuenta.raw["_fusiones"] = pc.get("fusiones") or {}
    cuenta.raw["_quimera_conseguidos"] = pc.get("quimera_conseguidos")
    cuenta.raw["_subir_json"] = pc.get("subir_danio") or []
    cuenta.raw["_mercy"] = pc.get("mercy") or []
    cuenta.raw["_mercy_fecha"] = pc.get("mercy_fecha")
    cuenta.raw["_mercy_export"] = pc.get("mercy_export")
    cuenta.raw["_mercy_ids"] = pc.get("mercy_ids") or []
    modos = {m["codigo"].upper(): m for m in conf.modos}
    forms = []
    for f in pc.get("formaciones") or []:
        m = modos.get(f["codigo"].upper())
        eq = [por_id[i] for i in f["equipo"] if i in por_id]
        if m and eq:
            forms.append({"modo": m, "nombre": f.get("nombre"), "fijo": f.get("fijo"),
                          "alternativa": f.get("alternativa"), "equipo": eq})
    base = datosjuego.base_incluida()
    dj = datosjuego.DatosJuego(base) if base else None
    if dj is not None:  # zip antiguo sin batallas del PC: el modo de cada batalla sale de los datos del juego
        for b in cuenta.raw.get("_batallas_rsl") or []:
            if not b.get("codigo") and b.get("StageId"):
                b["codigo"] = dj.info_fase(b["StageId"])["codigo"]
    _E.update(conf=conf, cuenta=cuenta, forms=forms, dj=dj, por_id=por_id)
    return json.dumps({"campeones": len(cuenta.campeones)})


def _camp(nombre):
    from .equipos import buscar_campeon
    return buscar_campeon(nombre, _E["cuenta"].campeones)


def _piezas(c):
    pr = ("Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots")
    return sum(1 for i in c.ids_artefactos if _E["cuenta"].artefactos.get(i, {}).get("kind") in pr)


def resumen():
    """Campeones (para buscar y elegir), modos activos y tus equipos fijos."""
    conf, cuenta = _E["conf"], _E["cuenta"]
    camps = []
    for c in sorted(cuenta.campeones, key=lambda x: (-x.estrellas, -x.nivel, x.nombre)):
        s = c.stats
        camps.append({"id": c.id, "nombre": c.nombre, "afinidad": c.afinidad, "rareza": c.rareza,
                      "estrellas": c.estrellas, "nivel": c.nivel, "piezas": _piezas(c),
                      "stats": {k: round(s.get(k, 0)) for k in ("HP", "ATQ", "DEF", "VEL", "PCRIT", "DCRIT", "RES",
                                                                 "PREC")}})
    modos = [{"codigo": m["codigo"], "nombre": m["nombre"]} for m in conf.modos if m["activo"]]
    fijos = [{"codigo": f["modo"]["codigo"], "modo": f["modo"]["nombre"], "nombre": f["nombre"],
              "equipo": [c.nombre for c in f["equipo"]]}
             for f in _E["forms"] if f.get("fijo")]
    return json.dumps({"campeones": camps, "modos": modos, "fijos": fijos, "mercy": cuenta.raw.get("_mercy") or [],
                       "mercy_fecha": cuenta.raw.get("_mercy_fecha"),
                       "mercy_export": cuenta.raw.get("_mercy_export"),
                       "mercy_ids": cuenta.raw.get("_mercy_ids") or [],
                       "fusiones": cuenta.raw.get("_fusiones") or {}}, ensure_ascii=False)


def logros(nombres, dif=6):
    """Logros de Quimera que cubre un equipo (nombres), con la afinidad de tu última Quimera grabada."""
    from . import quimera as Q
    eq = [c for c in (_camp(n) for n in nombres) if c]
    ctx = Q.contexto(_E["cuenta"], _E["dj"], int(dif))
    filas = Q.evaluar(eq, ctx)
    avisos = []
    for c in eq:
        a = Q.afinidad_contra(c.afinidad, ctx.get("afinidad"))
        if a == "debil":
            avisos.append("%s es débil contra la Quimera de esta semana (%s)" % (
                c.nombre, Q.AFIN_ES.get(ctx.get("afinidad"))))
    if eq and not any("REVIVIR_ALIADOS" in Q.capacidades(c)["otros"] for c in eq):
        avisos.append("Nadie resucita a otros contra la Quimera")
    return json.dumps({"equipo": [c.nombre for c in eq], "puntos": sum(1 for x in filas if x["estado"] == "SI"),
                       "afinidad": Q.AFIN_ES.get(ctx.get("afinidad"), "sin datos") + (
                           " (de tu Quimera del %s)" % ctx["fecha_fase"] if ctx.get("fecha_fase") else ""),
                       "dificultad": Q.NOMBRE_DIF.get(ctx["dif"]), "logros": filas, "avisos": avisos},
                      ensure_ascii=False)


def sustitutos(nombres, dif=6):
    """Para cada miembro: quién lo sustituye sin perder logros ni supervivencia."""
    from . import quimera as Q
    from .equipos import Evaluador
    eq = [c for c in (_camp(n) for n in nombres) if c]
    ctx = Q.contexto(_E["cuenta"], _E["dj"], int(dif))
    modo = next((m for m in _E["conf"].modos if m["codigo"].upper().startswith("QUIMERA")), None)
    ev = Evaluador(_E["conf"], modo, _E["cuenta"].campeones)
    _p, subs = Q.sustitutos(eq, _E["cuenta"], _E["conf"], ctx, ev, modo["codigo"], maximo=4)
    return json.dumps({c.nombre: [{"nombre": x.nombre, "logros": p, "afinidad": Q.afinidad_contra(
        x.afinidad, ctx.get("afinidad")), "piezas": _piezas(x)} for p, q, x in subs.get(c.id, [])] for c in eq},
        ensure_ascii=False)


def objetivos(nombres, codigo):
    """Estadísticas que necesita cada miembro del equipo en ese modo."""
    from . import objetivos as O, quimera as Q
    eq = [c for c in (_camp(n) for n in nombres) if c]
    modo = next(m for m in _E["conf"].modos if m["codigo"].upper() == codigo.upper())
    jefe, real = None, None
    if codigo.upper().startswith("QUIMERA"):
        dif = 6 if "ULTRA" in codigo.upper() else 5 if "PESADILLA" in codigo.upper() else None
        jefe = O.jefe_quimera(Q.contexto(_E["cuenta"], _E["dj"], dif))
    if jefe is None:
        jefe = O.jefe_real(_E["cuenta"], codigo)
    real = O.reparto_real(_E["cuenta"], eq, codigo)
    out = []
    for c in eq:
        for o in O.objetivos(c, eq, modo, _E["conf"], jefe, real):
            o = dict(o, campeon=c.nombre)
            out.append(o)
    return json.dumps(out, ensure_ascii=False, default=str)


def subir_danio():
    """Planes de piezas para subir el daño de los que pegan en cada modo (hoja Subir_Danio)."""
    return json.dumps(_E["cuenta"].raw.get("_subir_json") or [], ensure_ascii=False, default=str)


def afinado(codigo):
    """Afinado de tu última batalla grabada de ese modo (turnos por turno del jefe, protección, muertes)."""
    a = (_E["cuenta"].raw.get("_afinado") or {}).get(codigo.upper())
    return json.dumps(a or {}, ensure_ascii=False, default=str)


def construir(nombre, codigo, minimos="", objetivo="", de_todos=True, companeros=(), mantener_vel=True):
    """Plan pieza a pieza para un campeón en un modo (como la hoja Construir). mantener_vel: nunca le baja la VEL
    que tiene ahora en esa zona (salvo que pongas tú otro mínimo de VEL)."""
    from . import construir as K
    conf = _E["conf"]
    c = _camp(nombre)
    if not c:
        return json.dumps({"error": "No encuentro a «%s»" % nombre}, ensure_ascii=False)
    if mantener_vel and "VEL" not in (minimos or "").upper():
        v = int(conf.stats_en_zona(c, codigo)["VEL"])
        minimos = ((minimos + ";") if minimos else "") + "VEL>=%d" % v
    fila = {"campeon": c.nombre, "objetivo": [x.strip().upper() for x in (objetivo or "HP,DEF").split(",") if x.strip()],
            "minimos": minimos or "", "no_tocar": [codigo] + ([] if de_todos else [
                f["modo"]["codigo"] for f in _E["forms"] if f.get("fijo") and f["modo"]["codigo"] != codigo]),
            "nota": "Plan desde el móvil", "set": "", "grupo": codigo}
    forms = list(_E["forms"])
    comp = [x for x in (_camp(n) for n in companeros) if x and x.id != c.id]
    if comp:   # sus compañeros conservan sus piezas
        m = next(m for m in conf.modos if m["codigo"].upper() == codigo.upper())
        forms = [f for f in forms if f["modo"]["codigo"].upper() != codigo.upper()] + [
            {"modo": m, "nombre": "equipo del móvil", "fijo": True, "equipo": comp + [c]}]
    guardadas, conf.construir = conf.construir, [fila]
    try:
        planes = K.construir(_E["cuenta"], conf, forms)
    finally:
        conf.construir = guardadas
    if not planes:
        return json.dumps({"error": "Sin plan"}, ensure_ascii=False)
    p = planes[0]
    return json.dumps(_plan_json(p), ensure_ascii=False, default=str)


def _plan_json(p, cuenta=None):
    """Plan de construir.py en forma sencilla para la web (como la hoja Construir)."""
    from .informe import desc_artefacto
    from .modelo import RANURAS, RANURA_ES
    cuenta = cuenta or _E["cuenta"]
    if p.get("error"):
        return {"error": p["error"]}
    nombre_de = dict(cuenta.nombre_de)
    stats = ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT")
    out = {"campeon": p["campeon"].nombre, "cumple": bool(p["cumple"]), "minimos": p.get("minimos") or {},
           "modo": p.get("modo"), "antes": {s: round(p["antes"].get(s, 0)) for s in stats},
           "despues": {s: round(p["stats"].get(s, 0)) for s in stats}, "piezas": []}
    por_ranura = {a["kind"]: a for a in p["piezas"]}
    for ran in RANURAS:
        a = por_ranura.get(ran)
        if a is None:
            continue
        nset, prin, subs, rango = desc_artefacto(a, cuenta)
        act = p["actuales"].get(ran)
        if act is not None and act.get("id") == a.get("id"):
            origen = "ya la lleva"
        elif a.get("_portador"):
            origen = "quitar a " + str(nombre_de.get(a["_portador"], "otro campeón"))
        else:
            origen = "inventario"
        out["piezas"].append({"id": a.get("id"), "ranura": RANURA_ES.get(ran, ran), "set": nset, "principal": prin, "subs": subs,
                              "rango": rango, "origen": origen})
    return out

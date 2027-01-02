"""Optimizador RAID — punto de entrada.

Uso:
    python optimizador.py              -> lee la cuenta desde RSL Helper, revisa bonos y genera el informe
    python optimizador.py extraer      -> solo lee la cuenta desde RSL Helper
    python optimizador.py analizar     -> solo analiza los últimos datos guardados
    python optimizador.py configurar   -> revisión guiada de tu configuración (zonas, guardianes, reliquias, equipos)
    python optimizador.py reportar     -> abre el formulario para reportar un fallo o proponer una mejora
    python optimizador.py actualizar   -> comprueba si hay versión nueva de la app y actualiza si lo confirmas
    python optimizador.py actualizar --auto -> igual, sin preguntar (lo usan los .bat al arrancar; 1 vez al día)
    python optimizador.py vender       -> envía a RSL Helper SOLO lo aprobado en limpieza.xlsx (confirmas tú)

Cada cuenta tiene su propia configuración en  cuentas/<nombre_cuenta>/configuracion.xlsx
"""
import json
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from raidopt.config import Config, crear_configuracion, asegurar_hojas, normalizar  # noqa: E402
from raidopt import modelo, equipos, equipamiento, informe, asistente, historial, artefactos, limpieza  # noqa: E402
from raidopt import rslhelper, datosjuego  # noqa: E402

DATOS = os.path.join(BASE, "datos")
SALIDA = os.path.join(BASE, "informes")


def _danio_de_nota(nota, miembros):
    """Daño de cada campeón copiado en la nota de Batallas_Manuales («Titus 2.947,9 M, Wixwell 84,3 M…», de la
    pantalla Team Performance). Solo el texto antes de «Curación». {id: daño}; vacío si no hay cifras."""
    import re
    texto = re.split(r"(?i)curaci[oó]n", nota)[0]
    out = {}
    for i, nombre in miembros:
        toks = [nombre] + [t for t in re.split(r"[\s'-]+", nombre) if len(t) >= 4 and t.lower() not in ("the", "lord", "lady")]
        for t in toks:
            m = re.search(r"(?i)\b%s\b\s+([\d.]+(?:,\d+)?)\s*(mil M|B|M)\b" % re.escape(t), texto)
            if m:
                n = float(m.group(1).replace(".", "").replace(",", "."))
                out[i] = n * (1e9 if m.group(2) in ("B", "mil M") else 1e6)
                break
    return out if len(out) >= 2 else {}


def extraer():
    """Lee la cuenta (solo lectura): RSL Helper o, si no lo usas, un archivo de exportación (Gestal, Xtender…)."""
    aj = _ajustes_guardados()
    fuente = str(os.environ.get("RAIDOPT_FUENTE") or aj.get("fuente_datos") or "AUTO").upper()
    fallo = None
    if fuente != "ARCHIVO":
        print("Leyendo la cuenta desde RSL Helper…")
        try:
            from raidopt import fuente_rsl
            carpeta, inst = _rutas_rsl_guardadas()
            n_c, n_a = fuente_rsl.construir(DATOS, carpeta, datosjuego.buscar_rslsim(inst))
            print("  %d campeones y %d artefactos leídos." % (n_c, n_a))
            return True
        except Exception as e:
            fallo = e
            print("  No se pudo leer RSL Helper: %s" % e)
    if fuente != "RSLHELPER":
        from raidopt import fuente_json
        ruta = fuente_json.buscar_exportacion(BASE, aj)
        if ruta:
            print("Leyendo la cuenta desde el archivo de exportación %s…" % os.path.basename(ruta))
            try:
                n_c, n_a = fuente_json.construir(DATOS, ruta, datosjuego.buscar_rslsim(aj.get("rslhelper_instalacion") or None))
                print("  %d campeones y %d artefactos leídos." % (n_c, n_a))
                return True
            except Exception as e:
                fallo = e
                print("  No se pudo leer el archivo: %s" % e)
        elif fuente == "ARCHIVO":
            fallo = "no hay ningún archivo en la carpeta «importar»"
    print("\n[AVISO] No se pudo leer la cuenta (%s)." % fallo)
    print("Opciones: abre RSL Helper con tu cuenta cargada, o exporta la cuenta con Gestal Raid Extractor, Xtender o "
          "RaidExtractor (JSON) y deja el archivo en la carpeta «importar» de la app. Después vuelve a ejecutar.")
    if os.path.exists(os.path.join(DATOS, "cuenta.json")):
        print("Se usarán los últimos datos guardados.")
    return False


def _ajustes_guardados():
    import glob
    for ruta in sorted(glob.glob(os.path.join(BASE, "cuentas", "*", "configuracion.xlsx")), key=os.path.getmtime,
                       reverse=True):
        try:
            return Config(ruta).ajustes
        except Exception:
            continue
    return {}


def avisar_actualizaciones():
    """Aviso (no bloqueante) de versiones nuevas de la app."""
    from raidopt import actualizaciones
    try:
        avisos = actualizaciones.comprobar(BASE, DATOS, _ajustes_guardados())
    except Exception:
        return
    for a in avisos:
        print("[ACTUALIZACIÓN] " + a)


def _rutas_rsl_guardadas():
    """Rutas de RSL Helper indicadas en Ajustes de la última configuración de cuenta (si las hay)."""
    aj = _ajustes_guardados()
    return aj.get("rslhelper_carpeta") or None, aj.get("rslhelper_instalacion") or None


def _volcado():
    ruta = os.path.join(DATOS, "cuenta.json")
    if not os.path.exists(ruta):
        print("No hay datos de la cuenta. Abre RSL Helper con tu cuenta cargada y ejecuta de nuevo.")
        return None
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def enviar_venta():
    """Envía a RSL Helper SOLO los artefactos aprobados (SI) en limpieza.xlsx que siguen en la cuenta."""
    from openpyxl import load_workbook
    vol = _volcado()
    if vol is None:
        return 1
    carpeta, ruta_conf, _ = asistente.preparar_cuenta(BASE, vol, crear_configuracion)
    conf = Config(ruta_conf)
    ruta = os.path.join(carpeta, "limpieza.xlsx")
    if not os.path.exists(ruta):
        print("Aún no hay limpieza.xlsx: ejecuta primero ejecutar.bat")
        return 1
    presentes = {a["id"] for a in vol.get("artifacts", [])}
    ws = load_workbook(ruta, data_only=True)["Limpieza"]
    ids, plata = [], 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and str(row[0]).startswith("A:") and str(row[6] or "").strip().upper() == "SI":
            i = int(str(row[0])[2:])
            if i in presentes:
                ids.append(i)
                plata += int(row[5] or 0)
    if not ids:
        print("No hay artefactos aprobados (SI) pendientes de vender.")
        return 0
    print("\nArtefactos APROBADOS por ti en limpieza.xlsx: %d  (plata estimada: %s)" % (len(ids), "{:,}".format(plata)))
    print("Se enviarán a RSL Helper como selección en modo venta. La venta la confirmas TÚ dentro de RSL Helper.")
    if input("Escribe SI para enviarlos: ").strip().upper() != "SI":
        print("Cancelado. No se ha enviado nada.")
        return 0
    rsl = rslhelper.DatosRSL(conf.ajustes.get("rslhelper_carpeta") or None)
    try:
        r = rslhelper.enviar_seleccion(ids, rsl.player_id if rsl.ok else None,
                                       conf.ajuste_int("rslhelper_puerto", 8080))
        print("Enviado. Respuesta de RSL Helper: %s" % (r or "(sin respuesta)"))
        print("Revisa en RSL Helper que están seleccionados exactamente esos %d artefactos antes de confirmar." % len(ids))
    except Exception as ex:
        print("No se pudo conectar con RSL Helper (¿está abierto y escuchando en el puerto %s?): %s" % (
            conf.ajustes.get("rslhelper_puerto", 8080), ex))
        return 1
    return 0


def configurar(forzar=True):
    vol = _volcado()
    if vol is None:
        return 1
    carpeta, ruta_conf, _ = asistente.preparar_cuenta(BASE, vol, crear_configuracion)
    asistente.revisar(carpeta, ruta_conf, vol, interactivo=True, forzar=forzar)
    return 0


def analizar(interactivo):
    vol = _volcado()
    if vol is None:
        return 1
    carpeta, ruta_conf, nueva = asistente.preparar_cuenta(BASE, vol, crear_configuracion)
    if nueva:
        print("\nCuenta nueva: se ha creado su configuración en " + ruta_conf)
    asistente.revisar(carpeta, ruta_conf, vol, interactivo=interactivo)
    t0 = time.time()
    anterior, actual = historial.guardar_foto(carpeta, vol)
    cambios = historial.comparar(anterior, actual)
    try:
        for n in asegurar_hojas(ruta_conf):
            print("  Añadido a tu configuración: «%s»." % n)
    except PermissionError:
        print("  [AVISO] Cierra configuracion.xlsx para que la app pueda añadirle las hojas nuevas.")
    conf = Config(ruta_conf)
    print("Cargando cuenta…")
    cuenta = modelo.cargar(DATOS, conf)
    print("  %d campeones válidos, %d artefactos" % (len(cuenta.campeones), len(cuenta.artefactos)))
    try:
        from raidopt import quimera as _q
        _q.recordar_fase(cuenta, carpeta)
        _q.cargar_conseguidos(cuenta, carpeta)
    except Exception:
        pass
    rsl, calibracion = None, []
    if cuenta.raw.get("_fuente") != "RSL Helper":
        print("  Fuente: %s (sin RSL Helper: no hay calibración, récords ni batallas grabadas)." % cuenta.raw.get("_fuente"))
    else:
        try:
            rsl = rslhelper.DatosRSL(conf.ajustes.get("rslhelper_carpeta") or None)
        except Exception as ex:  # RSL Helper es opcional
            print("  [AVISO] No se pudieron leer los datos de RSL Helper: %s" % ex)
    if rsl is not None and rsl.ok:
        print("  RSL Helper: %d campeones, %d artefactos con fecha de uso, %d materiales de fusión reservados" % (
            len(rsl.campeones), len(rsl.ultimo_uso), len(rsl.reservados)))
        if conf.ajustes.get("rslhelper_calibrar", "SI").upper() == "SI":
            con_rel = {c.id for c in cuenta.campeones if any(r["campeon"] == normalizar(c.nombre) and r.get("nombre")
                                                                for r in conf.reliquias)}
            con_rel |= {r["campeon_id"] for r in cuenta.raw.get("_reliquias_rsl") or [] if r.get("reliquia")}
            calibracion = rslhelper.calibrar(cuenta, rsl, con_reliquia=con_rel)
            print("  Calibración con stats del juego: %d campeones ajustados" % sum(1 for f in calibracion if f["mismo_equipo"]))
    # Stats copiadas de la ficha del juego (hoja Stats_Juego): mandan sobre RSL Helper, salvo que una batalla grabada
    # después demuestre que son de antes de un cambio de equipo (su VEL en la batalla no cuadra con la de la ficha)
    vel_bat, _fase_cod = {}, None
    if conf.stats_juego and rsl is not None and rsl.ok:
        try:
            from raidopt import fuente_rsl as _frsl
            vel_bat = _frsl.velocidades_batalla(conf.ajustes.get("rslhelper_carpeta") or None)
            _r = datosjuego.buscar_rslsim(conf.ajustes.get("rslhelper_instalacion") or None)
            _dj0 = datosjuego.DatosJuego(_r) if _r else None
            _fase_cod = (lambda f: _dj0.info_fase(f)["codigo"]) if _dj0 else None
        except Exception:
            vel_bat = {}
    for c in cuenta.campeones:
        sj = conf.stats_juego.get(normalizar(c.nombre))
        vb = vel_bat.get(c.id)
        if sj and vb and _fase_cod and "VEL" in sj and vb["fecha"] > str(sj.get("_fecha") or ""):
            try:
                cod_b = _fase_cod(vb["fase"])
                zona_vel = conf.stats_en_zona(c, cod_b)["VEL"] - c.stats["VEL"] if cod_b else None
            except Exception:
                zona_vel = None
            if zona_vel is not None and abs(vb["spd"] - (sj["VEL"] + zona_vel)) > 1.5:
                print("  Stats_Juego de %s no aplicadas: son del %s y en su batalla del %s tenía VEL %d (la ficha daría %d). "
                      "Actualiza o borra su fila" % (c.nombre, sj.get("_fecha"), vb["fecha"], vb["spd"], sj["VEL"] + zona_vel))
                calibracion = [f for f in calibracion if f["campeon"].id != c.id] + [{
                    "campeon": c, "juego": {k: v for k, v in sj.items() if not k.startswith("_")},
                    "app": {k: c.stats[k] for k in sj if not k.startswith("_")}, "mismo_equipo": False, "dif": {},
                    "modo": "ficha del juego (Stats_Juego, %s) NO aplicada: una batalla posterior (%s) muestra otra VEL"
                            % (sj.get("_fecha"), vb["fecha"])}]
                continue
        if sj:
            objetivo = {k: v for k, v in sj.items() if not k.startswith("_")}
            app = {k: c.stats[k] - (getattr(c, "ajuste", None) or {}).get(k, 0) for k in objetivo}
            otro = "VEL" in objetivo and abs(objetivo["VEL"] - app["VEL"]) > 2
            presets = conf.ajustes.get("equipos_guardados_juego", "SI").upper() == "SI"
            if otro and not presets:
                # sin equipos guardados del juego, una VEL que no cuadra = ficha de un equipo que ya no lleva
                calibracion = [f for f in calibracion if f["campeon"].id != c.id] + [{
                    "campeon": c, "juego": objetivo, "app": app, "mismo_equipo": False,
                    "dif": {k: objetivo[k] - app[k] for k in objetivo},
                    "modo": "ficha del juego (Stats_Juego, %s) NO aplicada: su VEL no cuadra con el equipo que tiene "
                            "RSL Helper" % sj["_fecha"]}]
                print("  [AVISO] Stats_Juego de %s no aplicadas: VEL %d en la ficha y %d con su equipo actual" % (
                    c.nombre, objetivo["VEL"], app["VEL"]))
                continue
            if otro:
                # Equipos guardados del juego: la ficha es de su equipo para ese modo y ahora lleva otro (las piezas
                # están en otro campeón). Se usan las stats de la ficha y no se le propone equipo (falsearía el cálculo)
                c.ficha_otro_equipo = True
                print("  Stats_Juego de %s: ficha de otro equipo guardado (VEL %d; ahora lleva uno con VEL %d). Se usa la "
                      "ficha y no se le propone equipo" % (c.nombre, objetivo["VEL"], app["VEL"]))
            dif = c.fijar_stats(objetivo)
            calibracion = [f for f in calibracion if f["campeon"].id != c.id] + [{
                "campeon": c, "juego": objetivo, "app": app, "dif": dif, "mismo_equipo": True,
                "modo": "ficha del juego (hoja Stats_Juego, %s)%s" % (sj["_fecha"], " · equipo guardado distinto del que lleva "
                        "ahora: no se le propone equipo" if otro else "")}]
            print("  Stats de la ficha del juego aplicadas: %s (%s)" % (c.nombre, sj["_fecha"]))
    dj, fases_calc = None, {}
    ruta_sim = datosjuego.buscar_rslsim(conf.ajustes.get("rslhelper_instalacion") or None)
    if ruta_sim:
        try:
            dj = datosjuego.DatosJuego(ruta_sim)
        except Exception as ex:
            print("  [AVISO] No se pudieron leer los datos del juego de RSL Helper: %s" % ex)
    # Equipos guardados en RSL Helper (Champion Index > Save Preset). Si el nombre del equipo es el código o el nombre
    # de un modo y no tienes equipo fijo para ese modo, cuenta como tu equipo de ese modo
    from raidopt.config import normalizar as _norm
    eq_rsl = {}
    for p in cuenta.raw.get("_equipos_rsl") or []:
        eq_rsl.setdefault(p["equipo"] or "", []).append(p)
    nombre_de = {c.id: c.nombre for c in cuenta.campeones}
    cuenta.equipos_rsl = []
    for nom, lst in eq_rsl.items():
        modo = next((m for m in conf.modos if _norm(nom) in (_norm(m["codigo"]), _norm(m["nombre"]))), None)
        campeones = [nombre_de.get(p["campeon"]) for p in lst if nombre_de.get(p["campeon"])]
        usado = bool(modo and campeones and not conf.fijos.get(modo["codigo"]))
        if usado:
            conf.fijos[modo["codigo"]] = campeones[:modo["tamano"]]
        cambiadas = sum(1 for p in lst for i in p["piezas"]
                        if i not in set(next((c.ids_artefactos for c in cuenta.campeones if c.id == p["campeon"]), [])))
        cuenta.equipos_rsl.append({"nombre": nom, "modo": modo["codigo"] if modo else "", "usado": usado,
                                   "campeones": campeones, "piezas_cambiadas": cambiadas})
    if cuenta.equipos_rsl:
        print("  Equipos guardados en RSL Helper: %d (%d usados como tu equipo de su modo)" % (
            len(cuenta.equipos_rsl), sum(1 for e in cuenta.equipos_rsl if e["usado"])))
    # Batallas grabadas por RSL Helper (+ las antiguas que guarda la app: RSL Helper solo conserva las 20 últimas)
    actuales = cuenta.raw.setdefault("_batallas_rsl", [])
    ya = {b.get("BattleId") for b in actuales}
    actuales.extend(b for b in historial.batallas_guardadas(carpeta) if b["BattleId"] not in ya and b.get("StageId"))
    for b in cuenta.raw.get("_batallas_rsl") or []:
        info = dj.info_fase(b.get("StageId")) if dj is not None else {"codigo": None, "nombre": "Fase %s" % b.get("StageId")}
        b["codigo"], b["fase_nombre"] = info["codigo"], info["nombre"]
    # Batallas que anotaste a mano (hoja Batallas_Manuales)
    nombres_modo = {m["codigo"]: m["nombre"] for m in conf.modos}
    for bm in conf.batallas_manuales:
        ids, no = [], []
        for nom in bm["campeones"]:
            h = equipos.buscar_campeon(nom, [], cuenta.raw.get("heroes", []))
            (ids.append(h["id"]) if h else no.append(nom))
        if no:
            print("  [AVISO] Batallas_Manuales %s: no encuentro %s" % (bm["fecha"], ", ".join(no)))
        reparto = _danio_de_nota(bm.get("nota") or "", [(i, nombre_de.get(i, "")) for i in ids])
        cuenta.raw.setdefault("_batallas_rsl", []).append({
            "BattleId": "manual-%s-%s" % (bm["fecha"], bm["codigo"]), "StartedAt": bm["fecha"] + "T23:59:59",
            "TotalDamage": bm["danio"], "Result": "manual", "codigo": bm["codigo"],
            "fase_nombre": "%s (anotada a mano)" % nombres_modo.get(bm["codigo"], bm["codigo"]),
            "equipo": [dict({"id": i, "tipo": None, "stats": None, "habilidades": []},
                            **({"danio": reparto[i]} if i in reparto else {})) for i in ids]})
    # RSL Helper solo guarda las 20 últimas batallas: la app acumula la última reliquia vista de cada campeón
    ruta_rv = os.path.join(carpeta, "reliquias_vistas.json")
    try:
        guardadas = {str(r["campeon_id"]): r for r in json.load(open(ruta_rv, encoding="utf-8"))}
    except Exception:
        guardadas = {}
    for r in cuenta.raw.get("_reliquias_rsl") or []:
        if str(r.get("fecha", "")) >= str(guardadas.get(str(r["campeon_id"]), {}).get("fecha", "")):
            guardadas[str(r["campeon_id"])] = r
    if guardadas:
        try:
            with open(ruta_rv, "w", encoding="utf-8") as fh:
                json.dump(list(guardadas.values()), fh, ensure_ascii=False)
        except OSError:
            pass
    cuenta.raw["_reliquias_rsl"] = list(guardadas.values())
    reliquias_vistas = conf.aplicar_reliquias_detectadas(
        cuenta, dj.nivel_estimado_reliquia if dj is not None else None)
    if reliquias_vistas:
        print("  Reliquias vistas en batallas grabadas: %d campeones (%d con nivel estimado o pendiente: hoja Reliquias)" % (
            sum(1 for r in reliquias_vistas if r["reliquia"]), sum(1 for r in reliquias_vistas if "Falta" in r["estado"])))
    if dj is not None:
        # Reliquias de la hoja Reliquias: stats del catálogo del juego según nombre y nivel
        n_rel = 0
        for rel in conf.reliquias:
            niv = str(rel.get("nivel") or "").strip().upper()
            if niv.startswith("R") and niv[1:].isdigit():  # «R4» = rango 4 al nivel máximo (12)
                rel["nivel"] = dj.nivel_max_rango.get(int(niv[1:]))
            if not rel.get("manual") and rel.get("nivel") not in (None, ""):
                b = dj.bonos_reliquia(rel["nombre"], rel["nivel"])
                if b:
                    rel["bonos"].update(b)
                    rel["plano"] = True
                    n_rel += 1
        jugadas = {}
        for b in sorted(cuenta.raw.get("_batallas_rsl") or [], key=lambda x: str(x.get("StartedAt") or ""), reverse=True):
            if b.get("codigo") and b.get("StageId"):
                jugadas.setdefault(b["codigo"], []).append(b["StageId"])
        fases_calc = dj.minimos(jugadas, [m["codigo"] for m in conf.modos])
        # Batallas en una fase concreta de tus modos (p. ej. Araña Difícil 8): se asignan a ese modo. Si en el equipo
        # hay campeones de nivel bajo, es una granja (GRANJA_…)
        por_fase = {}
        for cod, c in fases_calc.items():
            if dj.fase_de_codigo(cod):
                por_fase.setdefault(c["fase"], []).append(cod)
        niveles = {h["id"]: int(h.get("level") or 0) for h in cuenta.raw.get("heroes", [])}
        for b in cuenta.raw.get("_batallas_rsl") or []:
            cands = por_fase.get(b.get("StageId"))
            if cands:
                granja = any(niveles.get(h["id"], 60) < 50 for h in b.get("equipo") or [])
                pref = [x for x in cands if x.startswith("GRANJA") == granja] or cands
                b["codigo"] = pref[0]
        if conf.ajustes.get("minimos_automaticos", "SI").upper() == "SI":
            for m in conf.modos:
                c = fases_calc.get(m["codigo"])
                if c:
                    m["prec"] = c["prec_necesaria"]
                    if c.get("equipo") and m["tipo"] == "EQUIPO":
                        m["tamano"] = c["equipo"]   # nº de campeones que admite la fase (dato del juego)
                    if c.get("vel_jefe") and ("DIFICIL" in m["codigo"] or m["tipo"] == "GRANJA"):
                        m["vel"] = c["vel_jefe"]    # actuar antes que el jefe
                    m["fuente"] = "Datos del juego (RSL Helper): %s, fase %s. RES máx. %d + 25%s" % (
                        c["etiqueta"], c["fase"], c["res_max"], " + 50 (Cabeza del Sufrimiento)" if c["sufrimiento"] else "")
        print("  Datos del juego: mínimos calculados para %d modos; %d reliquias con stats del catálogo" % (
            len(fases_calc), n_rel))
    else:
        print("  (No se encontró rslSim.dat de RSL Helper: se usan los mínimos de la hoja Fases_HellHades)")
    print("Buscando formaciones:")
    # Todo el juego: modos automáticos por familia de fases (progreso y granjas) según tu avance
    tabla_progreso = []
    if dj is not None and conf.ajustes.get("modos_automaticos", "SI").upper() == "SI":
        from raidopt import progreso
        ocupadas = {c["fase"]: cod for cod, c in fases_calc.items() if c}
        auto, tabla_progreso = progreso.generar_modos(dj, cuenta.raw.get("_records"), ocupadas)
        conf.modos.extend(auto)
        print("  %d modos automáticos (todas las fases del juego según tu progreso)." % len(auto))
    forms_todas = equipos.optimizar_formaciones(cuenta, conf)
    forms = [f for f in forms_todas if not f["modo"].get("auto")]
    forms_auto = [f for f in forms_todas if f["modo"].get("auto")]
    print("Optimizando equipamiento:")
    eqp = equipamiento.optimizar_equipamiento(
        cuenta, conf, forms + (forms_auto if conf.ajustes.get("optimizar_equipo_auto", "NO").upper() == "SI" else []))
    from raidopt import construir, quimera, objetivos
    planes_construir = construir.construir(cuenta, conf, forms) if conf.construir else []
    # Quimera: logros que cubre tu equipo, cambios que suman logros y piezas para quien no llega a sus mínimos
    bloques_q = []
    try:
        bloques_q = quimera.analizar(cuenta, conf, dj, forms)
    except Exception as ex:   # no debe tumbar el informe
        print("  [AVISO] Análisis de logros de Quimera no disponible: %s" % ex)
    if bloques_q and conf.ajustes.get("construir_quimera", "SI").upper() == "SI":
        filas_q = []
        modos_q = {m["codigo"].upper(): m for m in conf.modos}
        # solo tus equipos fijos y, si hay Quimeras grabadas, solo los de la dificultad que juegas
        dif_juegas = {b["ctx"]["fase"] % 10 for b in bloques_q if b["ctx"].get("fase")}
        for b in [x for x in bloques_q if x["fijo"] and (not dif_juegas or x["ctx"]["dif"] in dif_juegas)]:
            filas_q += objetivos.filas_construir(b["equipo"], modos_q[b["codigo"]], conf, cuenta,
                                                 objetivos.jefe_quimera(b["ctx"]), b.get("real"), list(conf.fijos),
                                                 de_todos=conf.ajustes.get("construir_quimera_de_todos", "NO").upper() == "SI")
        if filas_q:
            guardadas, conf.construir = conf.construir, filas_q
            try:
                planes_construir += construir.construir(cuenta, conf, forms)
            finally:
                conf.construir = guardadas
    # Objetivos de estadísticas de cada miembro de cada formación
    filas_obj, grupos_danio = [], []
    jefes_q = {b["codigo"]: (objetivos.jefe_quimera(b["ctx"]), b.get("real")) for b in bloques_q}
    for f in forms:
        cod = f["modo"]["codigo"].upper()
        if not f.get("equipo") or f["modo"].get("auto"):
            continue
        jefe, real = None, None
        if cod.startswith("QUIMERA"):
            dif = 6 if "ULTRA" in cod else 5 if "PESADILLA" in cod else None
            for b in bloques_q:
                if dif is None or b["ctx"]["dif"] == dif:
                    jefe, real = jefes_q[b["codigo"]]
                    if {c.id for c in b["equipo"]} != {c.id for c in f["equipo"]}:
                        real = None
                    break
        else:
            real = objetivos.reparto_real(cuenta, f["equipo"], f["modo"]["codigo"])
            jefe = objetivos.jefe_real(cuenta, f["modo"]["codigo"])   # stats reales de tu última batalla
            if jefe is None and cod.startswith(("HYDRA", "CB_", "DT_", "DOOM")) and fases_calc.get(f["modo"]["codigo"]):
                fc = fases_calc[f["modo"]["codigo"]]
                jefe = {"PREC": fc.get("prec_max"), "PREC_txt": fc.get("etiqueta")}
        grupos_danio.append((f, jefe, real))
        for c in f["equipo"]:
            for o in objetivos.objetivos(c, f["equipo"], f["modo"], conf, jefe, real):
                filas_obj.append(dict(o, formacion=f["nombre"], codigo=f["modo"]["codigo"], campeon=c))
    # Subir el daño: piezas para los que hacen el daño en cada modo (tu equipo fijo o, si no hay, el de la app)
    subir_danio = []
    if conf.ajustes.get("subir_danio", "SI").upper() == "SI":
        elegidos, hay_fijo = [], {f["modo"]["codigo"] for f, _, _ in grupos_danio if f.get("fijo")}
        for g in grupos_danio:   # un equipo por modo (en Guerras de Facción, uno por facción)
            cod_g = g[0]["modo"]["codigo"]
            clave = g[0].get("nombre") if cod_g.upper().startswith("FW_") else cod_g
            if (g[0].get("fijo") or cod_g not in hay_fijo) and clave not in {
                    (x[0].get("nombre") if x[0]["modo"]["codigo"].upper().startswith("FW_") else x[0]["modo"]["codigo"])
                    for x in elegidos}:
                elegidos.append(g)
        # primero tus equipos fijos; las Guerras de Facción al final (sus piezas de facción no compiten con nadie)
        elegidos.sort(key=lambda g: (not g[0].get("fijo"), g[0]["modo"]["codigo"].upper().startswith("FW_")))
        try:
            from raidopt import subir_danio as _sd
            subir_danio = _sd.planificar(cuenta, conf, forms, elegidos)
            utiles = [r for r in subir_danio if r["util"]]
            print("  Subir daño: %d planes de piezas (%d suben el daño un 3 %% o más)." % (len(subir_danio), len(utiles)))
        except Exception as ex:   # no debe tumbar el informe
            print("  [AVISO] Subir daño no disponible: %s" % ex)
    cuenta.raw["_subir_danio"] = subir_danio
    for p in planes_construir:
        print("  Construir %s: %s" % (p["fila"]["campeon"], p.get("error") or (
            "VIDA %d, VEL %d%s" % (p["stats"]["HP"], p["stats"]["VEL"], "" if p["cumple"] else " (NO llega a los mínimos)"))))
    # Piezas que usan tus planes (Construir y Equipamiento): no se venden y se proponen subir a +16
    en_planes = {}
    for p in planes_construir:
        for a in p.get("piezas") or []:
            en_planes.setdefault(a.get("id"), "el plan de %s (Construir)" % p["fila"]["campeon"])
    for r in subir_danio:
        if r["util"]:
            for a in r["plan"].get("piezas") or []:
                en_planes.setdefault(a.get("id"), "el plan para subir el daño de %s" % r["campeon"].nombre)
    for r in eqp or []:
        if r.get("cambia"):
            for mv in r.get("movimientos") or []:
                en_planes.setdefault(mv["artefacto"].get("id"), "la propuesta de equipo de %s (%s)" % (
                    r["campeon"].nombre, r["modo"]["nombre"] if isinstance(r.get("modo"), dict) else r.get("modo")))
    subir = {}
    for f in forms:
        if f.get("fijo"):
            for c in f["equipo"]:
                subir.setdefault(c.id, "tu equipo de %s" % f["modo"]["nombre"])
    # Campo de Pruebas (rotación que apuntas en la hoja Campo_Pruebas)
    from raidopt import pruebas
    try:
        campo = pruebas.analizar(cuenta, conf)
    except Exception as ex:
        print("  [AVISO] Campo de Pruebas no disponible: %s" % ex)
        campo = None
    extras = {
        "campo_pruebas": campo,
        "construir": planes_construir, "subir_danio": subir_danio, "quimera": bloques_q, "objetivos": filas_obj,
        "cambios": cambios,
        "danio": historial.registrar_batalla(carpeta, cuenta.raw, cuenta.tipos_heroe),
        "inventario": artefactos.revisar_inventario(cuenta, conf.reglas_art, en_planes, subir),
        "mercy": artefactos.mercy(rsl.mercy if rsl is not None and rsl.ok else [], conf.mercy),
        "calibracion": calibracion,
        "rsl": rsl if rsl is not None and rsl.ok else None,
        "datos_juego": dj, "fases_calc": fases_calc,
        "progreso": {"tabla": tabla_progreso, "formaciones": forms_auto}, "formaciones_modos": forms, "reliquias_vistas": reliquias_vistas, "piedras": conf.piedras, "cofres": conf.cofres,
    }
    # Afinado: qué pasó de verdad en tu última batalla grabada de cada modo (turnos por turno del jefe, protección)
    afin = {}
    try:
        from raidopt import afinado, fuente_rsl as _fr
        from raidopt.rslhelper import carpeta_por_defecto as _cpd
        carpeta_rsl = _rutas_rsl_guardadas()[0] or _cpd()
        player = (vol.get("_cuenta") or {}).get("id")
        hab = {}
        if dj is not None:
            hab = {i: ((h.get("Name") or {}).get("DefaultValue") or (h.get("Name") or {}).get("LocalizedValue"))
                   for i, h in getattr(dj, "habilidades", {}).items() if isinstance(h, dict)}
        por_modo = {}
        for b in cuenta.raw.get("_batallas_rsl") or []:
            if b.get("codigo") and b.get("FileName") and str(b.get("StartedAt") or "") > str(por_modo.get(b["codigo"], {}).get("StartedAt") or ""):
                por_modo[b["codigo"]] = b
        for cod, b in por_modo.items():
            ruta = _fr.ruta_registro(b["FileName"], os.path.join(carpeta_rsl, "x"), player) or _fr.ruta_registro(
                b["FileName"], carpeta_rsl, player)
            if not ruta:
                continue
            r = afinado.analizar(ruta, nombre_de, hab)
            if not r.get("error"):
                afin[cod] = {"fecha": str(b.get("StartedAt") or "")[:16].replace("T", " "), "texto": afinado.texto(r),
                             "campeones": r["campeones"], "primera_rotura": r.get("primera_rotura"),
                             "muertes": r["muertes"]}
        if afin:
            print("  Afinado de tu última batalla: %s" % ", ".join(sorted(afin)))
    except Exception as ex:
        print("  [AVISO] Afinado no disponible: %s" % ex)
    cuenta.raw["_afinado"] = afin
    try:   # fusión en curso o próxima (lista de RSL Helper)
        from raidopt import fusiones
        from raidopt.rslhelper import carpeta_por_defecto as _cpd2
        cuenta.raw["_fusiones"] = fusiones.planificar(_rutas_rsl_guardadas()[0] or _cpd2(),
                                                      [c.nombre for c in cuenta.campeones])
        extras["fusiones"] = cuenta.raw["_fusiones"]
    except Exception as ex:
        print("  [AVISO] Fusiones no disponibles: %s" % ex)
    extras["afinado"] = afin
    try:   # tiradas que abriste sin RSL Helper (anotadas en el móvil)
        from raidopt import mercy_movil, movil as _mv
        libro, ruta_mm = mercy_movil.juntar(carpeta, _mv.carpetas_drive())
        mercy_movil.aplicar(extras["mercy"], rsl.mercy if rsl is not None and rsl.ok else [], libro, ruta_mm)
        cuenta.raw["_mercy_ids"] = [e["id"] for e in libro["eventos"] if e.get("id")]
    except Exception as ex:   # no debe tumbar el análisis
        print("  [AVISO] Mercy del móvil no disponible: %s" % ex)
    cuenta.raw["_mercy"] = extras["mercy"]   # para el móvil y la ventana
    from datetime import datetime as _dt
    cuenta.raw["_mercy_export"] = _dt.now().isoformat(timespec="seconds")
    cuenta.raw["_mercy_fecha"] = getattr(rsl, "fecha_db", None) if rsl is not None else None
    ruta_limpieza = os.path.join(carpeta, "limpieza.xlsx")
    try:
        extras["limpieza"] = limpieza.actualizar(
            ruta_limpieza, limpieza.candidatos(cuenta, conf, extras["inventario"], forms, rsl), cuenta)
        print("  Limpieza: %d elementos en %s (tú apruebas; la app no vende nada)" % (
            len(extras["limpieza"]), ruta_limpieza))
    except PermissionError:
        print("  [AVISO] Cierra limpieza.xlsx en Excel para que la app pueda actualizarlo.")
        extras["limpieza"] = []
    print("  Cambios desde la última vez: %d · Artefactos a revisar: %d" % (
        len(cambios), sum(1 for x in extras["inventario"] if x["decision"] != "GUARDAR")))
    os.makedirs(SALIDA, exist_ok=True)
    sello = time.strftime("%Y%m%d_%H%M")
    nombre = asistente.slug((vol.get("_cuenta") or {}).get("name"))
    xlsx = os.path.join(SALIDA, "Informe_RAID_%s_%s.xlsx" % (nombre, sello))
    htm = os.path.join(SALIDA, "Informe_RAID_%s_movil.html" % nombre)
    informe.generar_excel(xlsx, cuenta, conf, forms, eqp, extras)
    informe.generar_html(htm, cuenta, conf, forms, eqp, extras)
    if conf.ajustes.get("exportar_movil", "SI").upper() == "SI":
        try:
            from raidopt import movil
            from raidopt import __version__ as _ver
            movil.exportar(BASE, DATOS, ruta_conf, htm, cuenta, forms, conf, _ver)
        except Exception as ex:   # no debe tumbar la ejecución
            print("  [AVISO] No se pudo preparar el archivo para el móvil: %s" % ex)
    print("\nListo en %.0f s." % (time.time() - t0))
    print("  Excel : " + xlsx)
    print("  Móvil : " + htm + "  (cópialo al móvil o súbelo a tu nube)")
    return 0


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "todo"
    interactivo = sys.stdin.isatty() and "--sin-asistente" not in sys.argv
    if orden == "reportar":
        from raidopt import reportar
        reportar.reportar(BASE, DATOS)
        sys.exit(0)
    if orden == "vender":
        sys.exit(enviar_venta())
    if orden == "base_juego":  # mantenimiento: refresca la copia de datos del juego para quien no tiene RSL Helper
        from raidopt import fuente_rsl
        ruta = datosjuego.buscar_rslsim(_rutas_rsl_guardadas()[1], incluir_base=False)
        if not ruta:
            print("No se encuentra rslSim.dat (hace falta RSL Helper instalado).")
            sys.exit(1)
        print("Guardado: %s" % fuente_rsl.guardar_base_juego(ruta, datosjuego.BASE_JUEGO))
        sys.exit(0)
    if orden == "actualizar":
        from raidopt import actualizaciones
        actualizaciones.actualizar(BASE, DATOS, _ajustes_guardados(), auto="--auto" in sys.argv)
        sys.exit(0)
    if orden in ("todo", "extraer", "configurar"):
        avisar_actualizaciones()
    if orden == "configurar":
        extraer()
        sys.exit(configurar())
    if orden in ("todo", "extraer"):
        extraer()
    if orden in ("todo", "analizar"):
        sys.exit(analizar(interactivo))

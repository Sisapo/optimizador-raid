"""Optimizador RAID — punto de entrada.

Uso:
    python optimizador.py              -> extrae datos (si RTK está abierto), revisa bonos y genera el informe
    python optimizador.py extraer      -> solo extrae datos de la cuenta
    python optimizador.py analizar     -> solo analiza los últimos datos guardados (sin RTK)
    python optimizador.py configurar   -> revisión guiada de los bonos de tu cuenta (Gran Salón, Guardianes…)
    python optimizador.py actualizar   -> comprueba Raid Toolkit y la app; descarga/abre el instalador si lo confirmas
    python optimizador.py vender       -> envía a RSL Helper SOLO lo aprobado en limpieza.xlsx (confirmas tú)

Cada cuenta tiene su propia configuración en  cuentas/<nombre_cuenta>/configuracion.xlsx
"""
import json
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from raidopt.config import Config, crear_configuracion  # noqa: E402
from raidopt import modelo, equipos, equipamiento, informe, asistente, historial, artefactos, limpieza  # noqa: E402
from raidopt import rslhelper, datosjuego  # noqa: E402

DATOS = os.path.join(BASE, "datos")
SALIDA = os.path.join(BASE, "informes")


def extraer():
    """Lee la cuenta con Raid Toolkit; si no está disponible, con los archivos de RSL Helper."""
    from raidopt.extraer import extraer as ext, ErrorRTK
    print("Leyendo la cuenta desde Raid Toolkit…")
    try:
        ext(DATOS)
        return True
    except ErrorRTK as e:
        print("  Raid Toolkit no disponible: %s" % str(e).splitlines()[0])
        print("  (Si da error al abrirlo, ejecuta actualizar.bat para ver si hay versión nueva.)")
    print("Leyendo la cuenta desde RSL Helper…")
    try:
        from raidopt import fuente_rsl
        carpeta, inst = _rutas_rsl_guardadas()
        n_c, n_a = fuente_rsl.construir(DATOS, carpeta, datosjuego.buscar_rslsim(inst))
        print("  %d campeones y %d artefactos leídos de RSL Helper." % (n_c, n_a))
        print("  Sin Raid Toolkit: el Gran Salón se toma de la hoja GranSalon_Niveles y tus equipos de la hoja "
              "Equipos_Fijos.")
        return True
    except Exception as e:
        print("\n[AVISO] Tampoco se pudo leer RSL Helper: %s" % e)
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
    """Aviso (no bloqueante) de versiones nuevas de Raid Toolkit y de la app."""
    from raidopt import actualizaciones
    try:
        avisos, _ = actualizaciones.comprobar(BASE, DATOS, _ajustes_guardados())
    except Exception:
        return
    for a in avisos:
        print("[ACTUALIZACIÓN] " + a)


def _rutas_rsl_guardadas():
    """Rutas de RSL Helper indicadas en Ajustes de alguna configuración de cuenta (si las hay)."""
    import glob
    for ruta in sorted(glob.glob(os.path.join(BASE, "cuentas", "*", "configuracion.xlsx")), key=os.path.getmtime,
                       reverse=True):
        try:
            aj = Config(ruta).ajustes
            return aj.get("rslhelper_carpeta") or None, aj.get("rslhelper_instalacion") or None
        except Exception:
            continue
    return None, None


def _volcado():
    ruta = os.path.join(DATOS, "cuenta.json")
    if not os.path.exists(ruta):
        print("No hay datos de la cuenta. Abre RAID en Plarium Play y Raid Toolkit, y ejecuta de nuevo.")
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
    conf = Config(ruta_conf)
    print("Cargando cuenta…")
    cuenta = modelo.cargar(DATOS, conf)
    print("  %d campeones válidos, %d artefactos" % (len(cuenta.campeones), len(cuenta.artefactos)))
    rsl, calibracion = None, []
    try:
        rsl = rslhelper.DatosRSL(conf.ajustes.get("rslhelper_carpeta") or None)
    except Exception as ex:  # RSL Helper es opcional
        print("  [AVISO] No se pudieron leer los datos de RSL Helper: %s" % ex)
    if rsl is not None and rsl.ok:
        print("  RSL Helper: %d campeones, %d artefactos con fecha de uso, %d materiales de fusión reservados" % (
            len(rsl.campeones), len(rsl.ultimo_uso), len(rsl.reservados)))
        if conf.ajustes.get("rslhelper_calibrar", "SI").upper() == "SI":
            calibracion = rslhelper.calibrar(cuenta, rsl)
            print("  Calibración con stats del juego: %d campeones ajustados" % sum(1 for f in calibracion if f["mismo_equipo"]))
    dj, fases_calc = None, {}
    ruta_sim = datosjuego.buscar_rslsim(conf.ajustes.get("rslhelper_instalacion") or None)
    if ruta_sim:
        try:
            dj = datosjuego.DatosJuego(ruta_sim)
        except Exception as ex:
            print("  [AVISO] No se pudieron leer los datos del juego de RSL Helper: %s" % ex)
    if dj is not None:
        from raidopt.config import normalizar
        # Reliquias: las que Raid Toolkit traiga + stats del catálogo para las filas con nombre y nivel
        ya = {r["campeon"] for r in conf.reliquias}
        for x in datosjuego.reliquias_en_volcado(vol.get("heroes", []), dj.catalogo_reliquias()):
            if normalizar(x["campeon"]) not in ya:
                conf.reliquias.append({"campeon": normalizar(x["campeon"]), "modos": ["*"], "nombre": x["nombre"],
                                       "nivel": x["nivel"], "bonos": {"JEFES": 0}, "manual": False, "plano": True})
        n_rel = 0
        for rel in conf.reliquias:
            if not rel.get("manual") and rel.get("nivel") not in (None, ""):
                b = dj.bonos_reliquia(rel["nombre"], rel["nivel"])
                if b:
                    rel["bonos"].update(b)
                    rel["plano"] = True
                    n_rel += 1
        fases_calc = dj.minimos(cuenta.equipos_guardados.keys())
        if conf.ajustes.get("minimos_automaticos", "SI").upper() == "SI":
            for m in conf.modos:
                c = fases_calc.get(m["codigo"])
                if c:
                    m["prec"] = c["prec_necesaria"]
                    m["fuente"] = "Datos del juego (RSL Helper): %s, fase %s. RES máx. %d + 25%s" % (
                        c["etiqueta"], c["fase"], c["res_max"], " + 50 (Cabeza del Sufrimiento)" if c["sufrimiento"] else "")
        print("  Datos del juego: mínimos calculados para %d modos; %d reliquias con stats del catálogo" % (
            len(fases_calc), n_rel))
    else:
        print("  (No se encontró rslSim.dat de RSL Helper: se usan los mínimos de la hoja Fases_HellHades)")
    print("Buscando formaciones:")
    forms = equipos.optimizar_formaciones(cuenta, conf)
    print("Optimizando equipamiento:")
    eqp = equipamiento.optimizar_equipamiento(cuenta, conf, forms)
    equipos_por_modo = {}
    for x in getattr(cuenta, "listado_equipos", []):
        clave = "Hydra" if x["modo"].startswith("HYDRA") else ("Clan Boss" if x["modo"] == "CB_UNM" else None)
        if clave:
            equipos_por_modo.setdefault(clave, []).append("%s: %s" % (x["dificultad"], ", ".join(x["campeones"])))
    extras = {
        "cambios": cambios,
        "danio": historial.registrar_batalla(carpeta, vol, {k: " | ".join(v) for k, v in equipos_por_modo.items()}),
        "inventario": artefactos.revisar_inventario(cuenta, conf.reglas_art),
        "mercy": artefactos.mercy(vol, conf.mercy),
        "recursos": vol.get("_recursos"),
        "calibracion": calibracion,
        "rsl": rsl if rsl is not None and rsl.ok else None,
        "datos_juego": dj, "fases_calc": fases_calc,
    }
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
    print("\nListo en %.0f s." % (time.time() - t0))
    print("  Excel : " + xlsx)
    print("  Móvil : " + htm + "  (cópialo al móvil o súbelo a tu nube)")
    return 0


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "todo"
    interactivo = sys.stdin.isatty() and "--sin-asistente" not in sys.argv
    if orden == "vender":
        sys.exit(enviar_venta())
    if orden == "actualizar":
        from raidopt import actualizaciones
        actualizaciones.actualizar(BASE, DATOS, _ajustes_guardados())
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

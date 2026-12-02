"""Optimizador RAID — punto de entrada.

Uso:
    python optimizador.py              -> extrae datos (si RTK está abierto), revisa bonos y genera el informe
    python optimizador.py extraer      -> solo extrae datos de la cuenta
    python optimizador.py analizar     -> solo analiza los últimos datos guardados (sin RTK)
    python optimizador.py configurar   -> revisión guiada de los bonos de tu cuenta (Gran Salón, Guardianes…)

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

DATOS = os.path.join(BASE, "datos")
SALIDA = os.path.join(BASE, "informes")


def extraer():
    from raidopt.extraer import extraer as ext, ErrorRTK
    print("Leyendo la cuenta desde Raid Toolkit…")
    try:
        ext(DATOS)
        return True
    except ErrorRTK as e:
        print("\n[AVISO] " + str(e))
        if os.path.exists(os.path.join(DATOS, "cuenta.json")):
            print("Se usarán los últimos datos guardados.")
        return False


def _volcado():
    ruta = os.path.join(DATOS, "cuenta.json")
    if not os.path.exists(ruta):
        print("No hay datos de la cuenta. Abre RAID en Plarium Play y Raid Toolkit, y ejecuta de nuevo.")
        return None
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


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
    }
    ruta_limpieza = os.path.join(carpeta, "limpieza.xlsx")
    try:
        extras["limpieza"] = limpieza.actualizar(
            ruta_limpieza, limpieza.candidatos(cuenta, conf, extras["inventario"], forms), cuenta)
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
    if orden == "configurar":
        extraer()
        sys.exit(configurar())
    if orden in ("todo", "extraer"):
        extraer()
    if orden in ("todo", "analizar"):
        sys.exit(analizar(interactivo))

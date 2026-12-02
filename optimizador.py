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
from raidopt import modelo, equipos, equipamiento, informe, asistente  # noqa: E402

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
    conf = Config(ruta_conf)
    print("Cargando cuenta…")
    cuenta = modelo.cargar(DATOS, conf)
    print("  %d campeones válidos, %d artefactos" % (len(cuenta.campeones), len(cuenta.artefactos)))
    print("Buscando formaciones:")
    forms = equipos.optimizar_formaciones(cuenta, conf)
    print("Optimizando equipamiento:")
    eqp = equipamiento.optimizar_equipamiento(cuenta, conf, forms)
    os.makedirs(SALIDA, exist_ok=True)
    sello = time.strftime("%Y%m%d_%H%M")
    nombre = asistente.slug((vol.get("_cuenta") or {}).get("name"))
    xlsx = os.path.join(SALIDA, "Informe_RAID_%s_%s.xlsx" % (nombre, sello))
    htm = os.path.join(SALIDA, "Informe_RAID_%s_movil.html" % nombre)
    informe.generar_excel(xlsx, cuenta, conf, forms, eqp)
    informe.generar_html(htm, cuenta, conf, forms, eqp)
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

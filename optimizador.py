"""Optimizador RAID — punto de entrada.

Uso:
    python optimizador.py            -> extrae datos (si RTK está abierto) y genera el informe
    python optimizador.py extraer    -> solo extrae datos de la cuenta
    python optimizador.py analizar   -> solo analiza los últimos datos guardados (sin RTK)
"""
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from raidopt.config import Config  # noqa: E402
from raidopt import modelo, equipos, equipamiento, informe  # noqa: E402

DATOS = os.path.join(BASE, "datos")
SALIDA = os.path.join(BASE, "informes")
CONFIG = os.path.join(BASE, "configuracion.xlsx")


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


def analizar():
    if not os.path.exists(os.path.join(DATOS, "cuenta.json")):
        print("No hay datos de la cuenta. Abre RAID en Plarium Play y Raid Toolkit, y ejecuta de nuevo.")
        return 1
    t0 = time.time()
    conf = Config(CONFIG)
    print("Cargando cuenta…")
    cuenta = modelo.cargar(DATOS, conf)
    print("  %d campeones válidos, %d artefactos" % (len(cuenta.campeones), len(cuenta.artefactos)))
    print("Buscando formaciones:")
    forms = equipos.optimizar_formaciones(cuenta, conf)
    print("Optimizando equipamiento:")
    eqp = equipamiento.optimizar_equipamiento(cuenta, conf, forms)
    os.makedirs(SALIDA, exist_ok=True)
    sello = time.strftime("%Y%m%d_%H%M")
    xlsx = os.path.join(SALIDA, "Informe_RAID_%s.xlsx" % sello)
    htm = os.path.join(SALIDA, "Informe_RAID_movil.html")
    informe.generar_excel(xlsx, cuenta, conf, forms, eqp)
    informe.generar_html(htm, cuenta, conf, forms, eqp)
    print("\nListo en %.0f s." % (time.time() - t0))
    print("  Excel : " + xlsx)
    print("  Móvil : " + htm + "  (cópialo al móvil o súbelo a tu nube)")
    return 0


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if orden in ("todo", "extraer"):
        extraer()
    if orden in ("todo", "analizar"):
        sys.exit(analizar())

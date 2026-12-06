"""Reportar fallos y mejoras: abre el formulario de GitHub ya rellenado con los datos técnicos.

Los datos técnicos NO incluyen nada de la cuenta (ni id de jugador, ni nombres, ni artefactos): solo versiones,
sistema y qué archivos encuentra. También se guarda una copia en informes/ para enviarla por Discord o correo
a quien no tenga cuenta de GitHub.
"""
import os
import platform
import sys
import urllib.parse
import webbrowser
from datetime import datetime

REPO = "Sisapo/optimizador-raid"


def diagnostico(base, carpeta_datos):
    from . import __version__
    lineas = ["Optimizador RAID %s" % __version__,
              "Instalación: %s" % ("git" if os.path.isdir(os.path.join(base, ".git")) else "zip"),
              "Windows/SO: %s %s" % (platform.system(), platform.release()),
              "Python: %s" % sys.version.split()[0]]
    try:
        import openpyxl
        lineas.append("openpyxl: %s" % openpyxl.__version__)
    except Exception:
        lineas.append("openpyxl: NO INSTALADO")
    try:
        from .rslhelper import carpeta_por_defecto
        from .datosjuego import buscar_rslsim
        car = carpeta_por_defecto()
        hay = bool(car) and os.path.isdir(car) and any(f.endswith("_RSLHelper.db") for f in os.listdir(car))
        lineas.append("Base de datos de RSL Helper: %s" % ("encontrada" if hay else "NO encontrada"))
        lineas.append("rslSim.dat (datos del juego): %s" % ("encontrado" if buscar_rslsim() else "NO encontrado"))
    except Exception as e:
        lineas.append("RSL Helper: error al comprobar (%s)" % type(e).__name__)
    lineas.append("Datos leídos: %s" % ("sí" if os.path.exists(os.path.join(carpeta_datos, "cuenta.json")) else "no"))
    lineas.append("Cuentas configuradas: %d" % len([d for d in os.listdir(os.path.join(base, "cuentas"))
                                                    if os.path.isdir(os.path.join(base, "cuentas", d))])
                  if os.path.isdir(os.path.join(base, "cuentas")) else "Cuentas configuradas: 0")
    return "\n".join(lineas)


def reportar(base, carpeta_datos, preguntar=input):
    print("=== Reportar un fallo o proponer una mejora ===")
    tipo = ""
    while tipo not in ("1", "2"):
        tipo = preguntar("¿Es un fallo (1) o una mejora (2)? ").strip()
    titulo = preguntar("Título corto: ").strip()
    texto = preguntar("Explícalo en una o dos frases (luego podrás ampliarlo en la web): ").strip()
    diag = diagnostico(base, carpeta_datos)
    plantilla = "fallo.yml" if tipo == "1" else "mejora.yml"
    campo = "que_pasa" if tipo == "1" else "idea"
    params = {"template": plantilla, "title": ("[Fallo] " if tipo == "1" else "[Mejora] ") + titulo,
              campo: texto, "diagnostico": diag}
    url = "https://github.com/%s/issues/new?%s" % (REPO, urllib.parse.urlencode(params))
    os.makedirs(os.path.join(base, "informes"), exist_ok=True)
    copia = os.path.join(base, "informes", "reporte_%s.txt" % datetime.now().strftime("%Y%m%d_%H%M%S"))
    with open(copia, "w", encoding="utf-8") as f:
        f.write("%s\n\n%s\n\n--- Datos técnicos ---\n%s\n" % (params["title"], texto, diag))
    print("\nDatos técnicos que se envían (no incluyen nada de tu cuenta):\n" + diag)
    print("\nSe abre el formulario en el navegador. Necesitas una cuenta de GitHub (gratis): revisa y pulsa «Create».")
    print("Si no tienes GitHub, envía este archivo por Discord o correo: %s" % copia)
    try:
        webbrowser.open(url)
    except Exception:
        print("Abre esta dirección en el navegador:\n" + url)
    return url

"""Comprobación de actualizaciones de la propia app.

Si la carpeta de la app es un clon de git (descargada con «git clone»), avisa de los cambios nuevos publicados
en GitHub y, con tu confirmación, los descarga con «git pull». Consulta como mucho una vez al día
(caché en datos/actualizaciones.json). Nunca toca el juego ni RSL Helper.
"""
import json
import os
import subprocess
import time

UN_DIA = 24 * 3600


def estado_app(base, forzar=False, carpeta_datos=None):
    """Commits pendientes de la app si es un clon de git. Devuelve n_pendientes o None si no se puede saber."""
    if not os.path.isdir(os.path.join(base, ".git")):
        return None
    cache = os.path.join(carpeta_datos, "actualizaciones.json") if carpeta_datos else None
    if cache and not forzar and os.path.exists(cache):
        try:
            d = json.load(open(cache, encoding="utf-8"))
            if time.time() - d.get("comprobado", 0) < UN_DIA:
                return d.get("pendientes")
        except Exception:
            pass
    try:
        subprocess.run(["git", "-C", base, "fetch", "--quiet"], capture_output=True, timeout=30)
        n = subprocess.run(["git", "-C", base, "rev-list", "--count", "HEAD..@{u}"], capture_output=True,
                           text=True, timeout=10).stdout.strip()
        pendientes = int(n) if n.isdigit() else None
    except Exception:
        return None
    if cache:
        os.makedirs(carpeta_datos, exist_ok=True)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"comprobado": time.time(), "pendientes": pendientes}, f)
    return pendientes


def comprobar(base, carpeta_datos, ajustes=None):
    """Avisos de actualización (lista de textos)."""
    if str((ajustes or {}).get("comprobar_actualizaciones", "SI")).upper() == "NO":
        return []
    n = estado_app(base, carpeta_datos=carpeta_datos)
    return ["Optimizador RAID: %d cambios nuevos en GitHub. Ejecuta actualizar.bat." % n] if n else []


def actualizar(base, carpeta_datos, preguntar=input):
    """Comprueba y, si escribes SI, actualiza la app con git pull. Devuelve True si actualizó."""
    n = estado_app(base, forzar=True, carpeta_datos=carpeta_datos)
    if n is None:
        print("Esta copia de la app no está descargada con git (o no hay conexión).")
        print("Descarga la última versión desde GitHub y sustituye los archivos; tus carpetas cuentas/, datos/ e "
              "informes/ no se tocan.")
        return False
    if n == 0:
        print("Optimizador RAID está al día.")
        return False
    if preguntar("Hay %d cambios nuevos de Optimizador RAID. ¿Actualizar (git pull)? Escribe SI: " % n
                 ).strip().upper() != "SI":
        return False
    r = subprocess.run(["git", "-C", base, "pull", "--ff-only"], capture_output=True, text=True)
    print(r.stdout or r.stderr)
    if r.returncode == 0:
        print("Si ha cambiado requirements.txt, ejecuta de nuevo instalar.bat.")
    return r.returncode == 0

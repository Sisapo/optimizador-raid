"""Actualización automática de la app desde GitHub (repositorio público Sisapo/optimizador-raid).

- Instalación desde zip: descarga el zip de la rama principal, compara archivo por archivo y sustituye SOLO los
  archivos de la app que han cambiado. Guarda una copia de los anteriores en datos/copia_actualizacion/<fecha>.
- Instalación con git: usa «git pull».
Nunca toca tus carpetas cuentas/, datos/ ni informes/, ni archivos que no sean de la app. Comprueba como mucho
una vez al día (caché en datos/actualizaciones.json). No toca el juego ni RSL Helper.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from datetime import datetime

REPO = "Sisapo/optimizador-raid"
RAMA = "main"
URL_ZIP = "https://codeload.github.com/%s/zip/refs/heads/%s" % (REPO, RAMA)
UN_DIA = 24 * 3600
PROTEGIDAS = ("cuentas", "datos", "informes", ".git")


def _descargar_zip(url=URL_ZIP, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "optimizador-raid"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def cambios_zip(base, datos_zip):
    """Archivos de la app que difieren del zip publicado: lista de (ruta relativa, bytes nuevos)."""
    z = zipfile.ZipFile(io.BytesIO(datos_zip))
    out = []
    for info in z.infolist():
        if info.is_dir():
            continue
        partes = info.filename.split("/", 1)  # el zip trae una carpeta raíz «optimizador-raid-main/»
        if len(partes) < 2 or not partes[1]:
            continue
        rel = partes[1]
        if rel.split("/")[0] in PROTEGIDAS:
            continue
        nuevo = z.read(info)
        destino = os.path.join(base, *rel.split("/"))
        actual = open(destino, "rb").read() if os.path.exists(destino) else None
        if actual is None or actual.replace(b"\r\n", b"\n") != nuevo.replace(b"\r\n", b"\n"):
            out.append((rel, nuevo))
    return out


def aplicar(base, cambios, carpeta_datos):
    """Sustituye los archivos cambiados guardando antes una copia de los anteriores."""
    copia = os.path.join(carpeta_datos, "copia_actualizacion", datetime.now().strftime("%Y%m%d_%H%M%S"))
    for rel, contenido in cambios:
        destino = os.path.join(base, *rel.split("/"))
        if os.path.exists(destino):
            dst_copia = os.path.join(copia, *rel.split("/"))
            os.makedirs(os.path.dirname(dst_copia), exist_ok=True)
            shutil.copy2(destino, dst_copia)
        os.makedirs(os.path.dirname(destino) or base, exist_ok=True)
        if rel.lower().endswith(".bat"):  # los .bat de Windows necesitan fin de línea CRLF
            contenido = contenido.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        tmp = destino + ".nuevo"
        with open(tmp, "wb") as f:
            f.write(contenido)
        os.replace(tmp, destino)
    return copia


def _cache(carpeta_datos):
    return os.path.join(carpeta_datos, "actualizaciones.json")


def _leer_cache(carpeta_datos):
    try:
        return json.load(open(_cache(carpeta_datos), encoding="utf-8"))
    except Exception:
        return {}


def _guardar_cache(carpeta_datos, d):
    os.makedirs(carpeta_datos, exist_ok=True)
    with open(_cache(carpeta_datos), "w", encoding="utf-8") as f:
        json.dump(d, f)


def _git(base, *args, timeout=30):
    return subprocess.run(["git", "-C", base] + list(args), capture_output=True, text=True, timeout=timeout)


def pendientes(base, carpeta_datos, forzar=False):
    """(n_cambios, detalle) o (None, motivo) si no se puede comprobar. Usa la caché diaria salvo forzar."""
    c = _leer_cache(carpeta_datos)
    if not forzar and time.time() - c.get("comprobado", 0) < UN_DIA:
        return c.get("pendientes"), c.get("detalle")
    try:
        if os.path.isdir(os.path.join(base, ".git")):
            _git(base, "fetch", "--quiet")
            n = _git(base, "rev-list", "--count", "HEAD..@{u}").stdout.strip()
            res = (int(n), "git") if n.isdigit() else (None, "git sin rama remota")
        else:
            cam = cambios_zip(base, _descargar_zip())
            res = (len(cam), [r for r, _ in cam])
    except Exception as e:
        return None, "sin conexión con GitHub (%s)" % e
    _guardar_cache(carpeta_datos, {"comprobado": time.time(), "pendientes": res[0], "detalle": res[1]})
    return res


def comprobar(base, carpeta_datos, ajustes=None):
    """Avisos de actualización (lista de textos)."""
    if str((ajustes or {}).get("comprobar_actualizaciones", "SI")).upper() == "NO":
        return []
    n, _ = pendientes(base, carpeta_datos)
    return ["Optimizador RAID: hay una versión nueva. Ejecuta actualizar.bat." ] if n else []


def actualizar(base, carpeta_datos, ajustes=None, auto=False, preguntar=input):
    """Comprueba y actualiza la app. auto=True (al arrancar desde los .bat): actualiza sin preguntar si
    Ajustes > actualizar_automaticamente = SI (por defecto) y solo comprueba una vez al día.
    Devuelve True si ha actualizado algo."""
    ajustes = ajustes or {}
    if auto and str(ajustes.get("actualizar_automaticamente", "SI")).upper() == "NO":
        return False
    try:
        if os.path.isdir(os.path.join(base, ".git")):
            n, _ = pendientes(base, carpeta_datos, forzar=not auto)
            if not n:
                if not auto:
                    print("Optimizador RAID está al día.")
                return False
            if not auto and preguntar("Hay %d cambios nuevos. ¿Actualizar (git pull)? Escribe SI: " % n
                                      ).strip().upper() != "SI":
                return False
            r = _git(base, "pull", "--ff-only", timeout=120)
            print(r.stdout or r.stderr)
            ok = r.returncode == 0
            cambios_req = ok and "requirements.txt" in (r.stdout or "")
        else:
            if auto:
                n, _ = pendientes(base, carpeta_datos)
                if not n:
                    return False
            datos_zip = _descargar_zip()
            cambios = cambios_zip(base, datos_zip)
            if not cambios:
                _guardar_cache(carpeta_datos, {"comprobado": time.time(), "pendientes": 0, "detalle": []})
                if not auto:
                    print("Optimizador RAID está al día.")
                return False
            print("Versión nueva de Optimizador RAID: %d archivo(s) cambiado(s): %s" % (
                len(cambios), ", ".join(r for r, _ in cambios[:8]) + (" …" if len(cambios) > 8 else "")))
            if not auto and preguntar("¿Actualizar ahora? Escribe SI: ").strip().upper() != "SI":
                return False
            copia = aplicar(base, cambios, carpeta_datos)
            _guardar_cache(carpeta_datos, {"comprobado": time.time(), "pendientes": 0, "detalle": []})
            print("Actualizada. Copia de los archivos anteriores en %s" % copia)
            ok, cambios_req = True, any(r == "requirements.txt" for r, _ in cambios)
    except Exception as e:
        print("No se pudo actualizar (%s). Se sigue con la versión actual." % e)
        return False
    if ok and cambios_req:
        print("Instalando dependencias nuevas…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", os.path.join(base, "requirements.txt")])
    return ok

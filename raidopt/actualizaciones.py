"""Comprobación de actualizaciones de Raid Toolkit y de la propia app.

- Raid Toolkit: compara la versión instalada con la última publicada en GitHub. Si hay una nueva, puede
  descargar el instalador oficial (RaidToolkitSetup.exe) y abrirlo; la instalación la confirmas tú.
- Optimizador RAID: si la carpeta es un clon de git, avisa de commits nuevos y puede hacer «git pull».

Solo consulta GitHub una vez al día (caché en datos/actualizaciones.json). Nunca toca el juego.
"""
import glob
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.request

API_RTK = "https://api.github.com/repos/raid-toolkit/raid-toolkit-sdk/releases/latest"
WEB_RTK = "https://github.com/raid-toolkit/raid-toolkit-sdk/releases/latest"
INSTALADOR = "RaidToolkitSetup.exe"
UN_DIA = 24 * 3600


def _version(txt):
    """'v2.8.22.23238' -> (2, 8, 22, 23238)."""
    nums = re.findall(r"\d+", str(txt or ""))
    return tuple(int(n) for n in nums[:4]) if nums else None


def es_mas_nueva(nueva, actual):
    """Compara mayor.menor.parche y, si ambas la tienen, la compilación (4.ª cifra)."""
    a, b = _version(nueva), _version(actual)
    if not a:
        return False
    if not b:
        return True
    n = 4 if len(a) >= 4 and len(b) >= 4 else 3
    return (a + (0,) * 4)[:n] > (b + (0,) * 4)[:n]


def version_instalada_rtk(ajuste=None):
    """Versión de Raid Toolkit instalada: la del ejecutable (Windows) o la indicada en Ajustes."""
    if os.name == "nt":
        bases = [os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""),
                 os.environ.get("ProgramFiles(x86)", "")]
        exes = []
        for b in filter(None, bases):
            for patron in ("RaidToolkit*\\**\\Raid.Toolkit*.exe", "Raid Toolkit*\\**\\Raid.Toolkit*.exe",
                           "raid-toolkit*\\**\\Raid.Toolkit*.exe"):
                exes += glob.glob(os.path.join(b, patron), recursive=True)
        mejor = None
        for exe in exes:
            try:
                out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                      "(Get-Item -LiteralPath '%s').VersionInfo.ProductVersion" % exe],
                                     capture_output=True, text=True, timeout=15).stdout.strip()
            except Exception:
                continue
            if _version(out) and (mejor is None or _version(out) > _version(mejor)):
                mejor = out
        if mejor:
            return mejor
        # Programas instalados de Windows (registro) y, si no, el instalador descargado
        ps = ("Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
              "'HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
              "'HKLM:\\Software\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*' "
              "-ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -like '*Raid Toolkit*' } | "
              "ForEach-Object { $_.DisplayVersion }")
        setups = glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "RaidToolkitSetup*.exe"))
        for cmd in [ps] + ["(Get-Item -LiteralPath '%s').VersionInfo.ProductVersion" % x for x in setups]:
            try:
                out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                                     text=True, timeout=15).stdout.split()
            except Exception:
                continue
            vers = [v for v in out if _version(v)]
            if vers:
                return max(vers, key=_version)
    return ajuste or None


def _get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "optimizador-raid"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ultima_rtk(carpeta_datos, forzar=False):
    """Última versión publicada de Raid Toolkit (con caché diaria). Devuelve dict o None."""
    cache = os.path.join(carpeta_datos, "actualizaciones.json")
    datos = {}
    if os.path.exists(cache):
        try:
            datos = json.load(open(cache, encoding="utf-8"))
        except Exception:
            datos = {}
    if not forzar and datos.get("rtk") and time.time() - datos.get("comprobado", 0) < UN_DIA:
        return datos["rtk"]
    try:
        rel = _get_json(API_RTK)
    except Exception:
        return datos.get("rtk")
    url = next((a.get("browser_download_url") for a in rel.get("assets") or []
                if a.get("name", "").lower() == INSTALADOR.lower()), None)
    info = {"version": rel.get("tag_name") or rel.get("name"), "fecha": (rel.get("published_at") or "")[:10],
            "notas": (rel.get("body") or "")[:600], "url_instalador": url,
            "web": rel.get("html_url") or WEB_RTK}
    os.makedirs(carpeta_datos, exist_ok=True)
    with open(cache, "w", encoding="utf-8") as f:
        json.dump({"comprobado": time.time(), "rtk": info}, f, ensure_ascii=False, indent=1)
    return info


def estado_app(base):
    """Commits pendientes de la app si es un clon de git. Devuelve (n_pendientes, rama) o None."""
    if not os.path.isdir(os.path.join(base, ".git")):
        return None
    try:
        subprocess.run(["git", "-C", base, "fetch", "--quiet"], capture_output=True, timeout=30)
        rama = subprocess.run(["git", "-C", base, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip()
        n = subprocess.run(["git", "-C", base, "rev-list", "--count", "HEAD..@{u}"], capture_output=True,
                           text=True, timeout=10).stdout.strip()
        return (int(n), rama) if n.isdigit() else None
    except Exception:
        return None


def comprobar(base, carpeta_datos, ajustes=None, forzar=False):
    """Resumen de actualizaciones disponibles (lista de avisos de texto)."""
    ajustes = ajustes or {}
    avisos = []
    if str(ajustes.get("comprobar_actualizaciones", "SI")).upper() == "NO" and not forzar:
        return avisos, None
    ult = ultima_rtk(carpeta_datos, forzar)
    inst = version_instalada_rtk(ajustes.get("raidtoolkit_version"))
    rtk = {"instalada": inst, "ultima": ult, "hay_nueva": bool(ult and es_mas_nueva(ult.get("version"), inst))}
    if rtk["hay_nueva"]:
        avisos.append("Raid Toolkit %s disponible (publicada %s; tienes %s). Ejecuta actualizar.bat." %
                      (ult["version"], ult.get("fecha", "?"), inst or "versión desconocida"))
    app = estado_app(base)
    if app and app[0] > 0:
        avisos.append("Optimizador RAID: %d cambios nuevos en GitHub. Ejecuta actualizar.bat." % app[0])
    return avisos, rtk


def descargar_instalador(url, destino=None):
    destino = destino or os.path.join(tempfile.gettempdir(), INSTALADOR)
    req = urllib.request.Request(url, headers={"User-Agent": "optimizador-raid"})
    with urllib.request.urlopen(req, timeout=120) as r, open(destino, "wb") as f:
        while True:
            trozo = r.read(1 << 16)
            if not trozo:
                break
            f.write(trozo)
    if os.path.getsize(destino) < 100_000:
        raise IOError("La descarga parece incompleta (%d bytes)" % os.path.getsize(destino))
    return destino


def actualizar(base, carpeta_datos, ajustes=None, preguntar=input):
    """Comprueba y, con tu confirmación, descarga el instalador de Raid Toolkit y actualiza la app."""
    avisos, rtk = comprobar(base, carpeta_datos, ajustes, forzar=True)
    ult = (rtk or {}).get("ultima")
    print("Raid Toolkit instalado : %s" % ((rtk or {}).get("instalada") or "no detectado"))
    print("Raid Toolkit publicado : %s" % (("%s (%s)" % (ult["version"], ult.get("fecha"))) if ult else
                                          "no se pudo consultar GitHub"))
    hecho = False
    if rtk and rtk["hay_nueva"]:
        if ult.get("notas"):
            print("\nNotas de la versión:\n" + ult["notas"] + "\n")
        if not ult.get("url_instalador"):
            print("No se encontró %s en la versión; descárgalo desde %s" % (INSTALADOR, ult.get("web")))
        elif preguntar("¿Descargar e iniciar el instalador oficial de Raid Toolkit? Escribe SI: ").strip().upper() == "SI":
            print("Descargando %s…" % ult["url_instalador"])
            ruta = descargar_instalador(ult["url_instalador"])
            print("Instalador guardado en %s. Se abre ahora: confirma tú la instalación." % ruta)
            print("Cierra Raid Toolkit antes. Si Norton lo bloquea, permite el instalador.")
            if os.name == "nt":
                os.startfile(ruta)  # noqa: S606 — instalador oficial, lo confirma el usuario
            hecho = True
    elif ult:
        print("Raid Toolkit está al día (o no se pudo detectar la versión instalada; indícala en Ajustes > "
              "raidtoolkit_version).")
    app = estado_app(base)
    if app is None:
        print("La app no es un clon de git: descarga la última versión desde GitHub si tu compañero la ha actualizado.")
    elif app[0] == 0:
        print("Optimizador RAID está al día.")
    elif preguntar("Hay %d cambios nuevos de Optimizador RAID. ¿Actualizar (git pull)? Escribe SI: " % app[0]
                   ).strip().upper() == "SI":
        r = subprocess.run(["git", "-C", base, "pull", "--ff-only"], capture_output=True, text=True)
        print(r.stdout or r.stderr)
        hecho = True
    return hecho

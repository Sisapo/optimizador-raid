"""Optimizador RAID · aplicación de escritorio.

Abre una ventana (Edge o Chrome en modo aplicación) con la misma interfaz que la versión de móvil, pero el cálculo
lo hace el Python del PC y tiene pestañas que solo existen en el PC:
  - Analizar : lanza el análisis completo (lee RSL Helper, calcula, crea el Excel y el zip del móvil).
  - Metas    : «consigue X en este modo»; sigue tus intentos en vivo hasta lograrlo y dice qué cambiar.
  - Limpieza : apruebas o rechazas cada propuesta aquí mismo y envías a RSL Helper solo lo aprobado.
  - Construir: cada pieza del plan se puede enseñar en RSL Helper para encontrarla al equipar.
La app no juega, no equipa y no vende sin tu SI: tú haces cada acción en el juego o en RSL Helper.
"""
import glob
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIL = os.path.join(BASE, "movil")
ZIP = os.path.join(BASE, "informes", "raid_movil.zip")

# El worker de la web llama al Python del PC en vez de a Pyodide
WORKER_PC = r'''
self.onmessage = async (ev) => {
  const { id, cmd, fn, args } = ev.data;
  try {
    const r = await fetch('/api', {method: 'POST', body: JSON.stringify({cmd, fn, args})});
    const j = await r.json();
    self.postMessage(j.ok ? { id, ok: true, data: j.data } : { id, ok: false, error: j.error });
  } catch (e) { self.postMessage({ id, ok: false, error: String(e) }); }
};'''

ESTADO = {"cargado": None, "analisis": None, "latido": None, "inicio": time.time()}
ARCHIVO_PUERTO = os.path.join(tempfile.gettempdir(), "optimizador_raid_puerto.txt")
BLOQUEO = threading.Lock()


# ---------------------------------------------------------------------------------------------- datos
def _cuenta_carpeta():
    """cuentas/<cuenta> de la última cuenta leída (o la única que haya)."""
    try:
        with open(os.path.join(BASE, "datos", "cuenta.json"), encoding="utf-8") as f:
            c = json.load(f).get("_cuenta") or {}
        ident = str(c.get("id") or c.get("name") or "")
        if ident and os.path.isdir(os.path.join(BASE, "cuentas", ident)):
            return os.path.join(BASE, "cuentas", ident)
    except (OSError, ValueError):
        pass
    cs = sorted(glob.glob(os.path.join(BASE, "cuentas", "*", "configuracion.xlsx")), key=os.path.getmtime)
    return os.path.dirname(cs[-1]) if cs else None


def cargar_datos():
    """Descomprime el último raid_movil.zip y prepara la cuenta (igual que el móvil, con el Python del PC)."""
    if not os.path.exists(ZIP):
        raise FileNotFoundError("Aún no hay análisis: pulsa «Analizar mi cuenta»")
    destino = os.path.join(tempfile.gettempdir(), "optimizador_raid_escritorio")
    shutil.rmtree(destino, ignore_errors=True)
    zipfile.ZipFile(ZIP).extractall(destino)
    from . import movil
    movil.preparar(destino)
    with open(os.path.join(destino, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    inf = os.path.join(destino, "informe.html")
    informe = open(inf, encoding="utf-8").read() if os.path.exists(inf) else ""
    ESTADO["cargado"] = os.path.getmtime(ZIP)
    return json.dumps({"meta": meta, "informe": informe, "resumen": json.loads(movil.resumen())}, ensure_ascii=False)


# ---------------------------------------------------------------------------------------------- análisis
class Analisis:
    def __init__(self, fuente=None):
        self.lineas, self.fin, self.codigo = [], False, None
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        if fuente in ("RSLHELPER", "ARCHIVO"):
            env["RAIDOPT_FUENTE"] = fuente
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW: sin ventana negra
        self.p = subprocess.Popen([sys.executable, "-u", os.path.join(BASE, "optimizador.py"), "todo",
                                   "--sin-asistente"], cwd=BASE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL, env=env, creationflags=flags)
        threading.Thread(target=self._leer, daemon=True).start()

    def _leer(self):
        for b in iter(self.p.stdout.readline, b""):
            self.lineas.append(b.decode("utf-8", errors="replace").rstrip())
        self.codigo = self.p.wait()
        self.fin = True


# ---------------------------------------------------------------------------------------------- limpieza
def _limpieza_ruta():
    c = _cuenta_carpeta()
    return os.path.join(c, "limpieza.xlsx") if c else None


def limpieza_leer():
    import openpyxl
    ruta = _limpieza_ruta()
    if not ruta or not os.path.exists(ruta):
        return {"filas": [], "aviso": "Todavía no hay propuestas de limpieza: analiza tu cuenta primero"}
    ws = openpyxl.load_workbook(ruta, read_only=True)["Limpieza"]
    filas = []
    for n, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not r or not r[0]:
            continue
        filas.append({"fila": n, "clave": r[0], "tipo": r[1], "elemento": r[2], "donde": r[3], "motivo": r[4],
                      "plata": r[5], "aprobar": (str(r[6]).strip().upper() if r[6] else "")})
    return {"filas": filas}


def limpieza_guardar(cambios):
    """cambios: {fila: "SI"|"NO"|""}. Solo toca la columna Aprobar (G)."""
    import openpyxl
    ruta = _limpieza_ruta()
    try:
        wb = openpyxl.load_workbook(ruta)
    except PermissionError:
        raise RuntimeError("Cierra limpieza.xlsx en Excel y vuelve a intentarlo")
    ws = wb["Limpieza"]
    for fila, v in cambios.items():
        v = str(v or "").strip().upper()
        ws.cell(row=int(fila), column=7).value = v if v in ("SI", "NO") else None
    try:
        wb.save(ruta)
    except PermissionError:
        raise RuntimeError("Cierra limpieza.xlsx en Excel y vuelve a intentarlo")
    return True


# ---------------------------------------------------------------------------------------------- importar (Gestal, Xtender…)
def importar_estado():
    """Archivo de exportación que se usaría (el más reciente de «importar») y su comprobación."""
    from . import fuente_json, datosjuego
    ruta = fuente_json.buscar_exportacion(BASE, {})
    if not ruta:
        return {"archivo": None}
    r = fuente_json.comprobar(ruta, datosjuego.buscar_rslsim(None))
    r["fecha"] = time.strftime("%d/%m/%Y %H:%M", time.localtime(os.path.getmtime(ruta)))
    return r


def importar_guardar(nombre, datos_b64):
    """Guarda en «importar» el archivo elegido en la ventana y lo comprueba en el momento."""
    import base64
    nombre = os.path.basename(str(nombre)).strip() or "cuenta.json"
    if not nombre.lower().endswith((".json", ".zip", ".txt")):
        return {"ok": False, "error": "Tiene que ser el .json (o .zip) que exporta Gestal, Xtender o RaidExtractor"}
    carpeta = os.path.join(BASE, "importar")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, nombre)
    with open(ruta, "wb") as f:
        f.write(base64.b64decode(datos_b64.split(",", 1)[-1]))
    os.utime(ruta, None)  # el más reciente es el que se usa
    return importar_estado()


# ---------------------------------------------------------------------------------------------- metas
def _codigo_de_fase():
    from . import datosjuego
    ruta = datosjuego.buscar_rslsim(None)
    dj = datosjuego.DatosJuego(ruta) if ruta else None
    cache = {}

    def f(fase):
        if fase not in cache:
            cache[fase] = dj.info_fase(fase)["codigo"] if dj and fase else None
        return cache[fase]
    return f


def metas_estado():
    from . import metas, fuente_rsl, movil
    carpeta = _cuenta_carpeta()
    if not carpeta:
        return {"metas": [], "aviso": "Analiza tu cuenta primero"}
    lista = metas.cargar(carpeta)
    try:
        bats = fuente_rsl.batallas_recientes(limite=80)
        aviso = None
    except Exception as ex:
        bats, aviso = [], "No puedo leer las batallas de RSL Helper: %s" % ex
    E = movil._E
    if E.get("conf"):  # récords apuntados a mano (Batallas_Manuales) también cuentan como intentos anteriores
        for bm in getattr(E["conf"], "batallas_manuales", []) or []:
            bats.append({"StartedAt": str(bm.get("fecha") or "")[:10], "codigo": bm.get("codigo"),
                         "TotalDamage": bm.get("danio") or 0, "Result": "win", "equipo": [], "manual": True})
    nombre_de = dict(E["cuenta"].nombre_de) if E.get("cuenta") else {}
    por_id = E.get("por_id") or {}

    def consejos(modo, ids):
        out = []
        if not E.get("cuenta"):
            return out
        nombres = [por_id[i].nombre for i in ids if i in por_id]
        if not nombres:
            return out
        try:
            for o in json.loads(movil.objetivos(nombres, modo)):
                if o.get("cumple") is False:
                    out.append("%s: %s %s (ahora %s)" % (o["campeon"], o.get("stat"), o.get("objetivo"),
                                                         o.get("actual")))
        except StopIteration:
            pass
        if modo.upper().startswith("QUIMERA"):
            dif = 6 if "ULTRA" in modo.upper() else 5
            lg = json.loads(movil.logros(nombres, dif))
            faltan = [x for x in lg["logros"] if x["estado"] == "NO"]
            if faltan:
                out.append("Logros sin cubrir con este equipo: %d (mira la pestaña Quimera → ¿Quién puede sustituir?)"
                           % len(faltan))
            out += lg.get("avisos") or []
        return out[:12]

    with BLOQUEO:
        res = metas.evaluar(lista, bats, _codigo_de_fase(), nombre_de, consejos)
    cambio = False
    for m, r in zip(lista, res):
        if r.get("conseguida") and not m.get("conseguida"):
            m["conseguida"] = r["conseguida"]
            cambio = True
    if cambio:
        metas.guardar(carpeta, lista)
    return {"metas": res, "aviso": aviso, "tipos": metas.TIPOS}


# ---------------------------------------------------------------------------------------------- servidor
class Manejador(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=MOVIL, **k)

    def log_message(self, *a):
        pass

    def _json(self, obj, codigo=200):
        b = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/worker.js":
            b = WORKER_PC.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.end_headers()
            self.wfile.write(b)
            return
        if ruta == "/sw.js":  # en el PC no hace falta trabajar sin conexión
            self.send_response(404)
            self.end_headers()
            return
        if ruta == "/pc.js":
            b = b"window.RAID_PC = true;"
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.end_headers()
            self.wfile.write(b)
            return
        if ruta == "/pc/latido":  # la ventana avisa de que sigue abierta; sin latidos, la app se cierra sola
            ESTADO["latido"] = time.time()
            return self._json({"ok": True})
        if ruta == "/pc/estado":
            from . import rsl_vivo
            from . import __version__ as ver
            a = ESTADO["analisis"]
            pv = rsl_vivo.buscar_puerto(os.environ.get("RAIDOPT_RSL_PUERTO"))
            return self._json({"version": ver, "rsl_vivo": pv is not None, "rsl_puerto": pv,
                               "zip": time.strftime("%d/%m/%Y %H:%M", time.localtime(os.path.getmtime(ZIP)))
                               if os.path.exists(ZIP) else None,
                               "analizando": bool(a and not a.fin)})
        if ruta == "/pc/analisis":
            a = ESTADO["analisis"]
            desde = int((self.path.split("desde=") + ["0"])[1].split("&")[0] or 0)
            if not a:
                return self._json({"lineas": [], "fin": True, "codigo": None})
            return self._json({"lineas": a.lineas[desde:], "total": len(a.lineas), "fin": a.fin, "codigo": a.codigo})
        if ruta == "/pc/importar":
            return self._json(importar_estado())
        if ruta == "/pc/limpieza":
            try:
                return self._json(limpieza_leer())
            except Exception as ex:
                return self._json({"filas": [], "aviso": str(ex)})
        if ruta == "/pc/metas":
            try:
                return self._json(metas_estado())
            except Exception as ex:
                return self._json({"metas": [], "aviso": "Error: %s" % ex})
        return super().do_GET()

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            d = {}
        ruta = self.path.split("?")[0]
        try:
            if ruta == "/api":
                with BLOQUEO:
                    if d.get("cmd") == "cargar":
                        return self._json({"ok": True, "data": cargar_datos()})
                    from . import movil
                    fn = d.get("fn")
                    if fn not in ("resumen", "logros", "sustitutos", "objetivos", "construir", "afinado", "subir_danio"):
                        return self._json({"ok": False, "error": "función no permitida"})
                    return self._json({"ok": True, "data": getattr(movil, fn)(*(d.get("args") or []))})
            if ruta == "/pc/analizar":
                a = ESTADO["analisis"]
                if a and not a.fin:
                    return self._json({"ok": False, "error": "Ya hay un análisis en marcha"})
                ESTADO["analisis"] = Analisis(str(d.get("fuente") or "AUTO").upper())
                return self._json({"ok": True})
            if ruta == "/pc/limpieza":
                limpieza_guardar(d.get("cambios") or {})
                return self._json({"ok": True})
            if ruta == "/pc/vender":
                r = subprocess.run([sys.executable, os.path.join(BASE, "optimizador.py"), "vender"], cwd=BASE,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   stdin=subprocess.DEVNULL, timeout=120,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                                   creationflags=0x08000000 if os.name == "nt" else 0)
                return self._json({"ok": r.returncode == 0, "salida": (r.stdout + r.stderr)[-3000:]})
            if ruta == "/pc/importar":
                return self._json(importar_guardar(d.get("nombre") or "cuenta.json", d.get("datos") or ""))
            if ruta == "/pc/actualizar":
                return self._json(actualizar_ahora(self.server))
            if ruta == "/pc/quimera_conseguidos":
                carpeta = _cuenta_carpeta()
                datos = {"fecha": time.strftime("%Y-%m-%d"), "dif": int(d.get("dif") or 6),
                         "equipo": d.get("equipo") or [], "logros": d.get("logros") or [],
                         "fuente": "marcados en la app (Completed Trials del resultado del juego)"}
                with open(os.path.join(carpeta, "quimera_conseguidos.json"), "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False)
                return self._json({"ok": True})
            if ruta == "/pc/abrir":
                return self._json({"ok": abrir_carpeta(d.get("que"))})
            if ruta == "/pc/ver_pieza":
                from . import rsl_vivo
                pv = rsl_vivo.buscar_puerto(os.environ.get("RAIDOPT_RSL_PUERTO"))
                if not pv:
                    return self._json({"ok": False, "error": "RSL Helper no tiene su canal abierto"})
                rsl_vivo.ver_pieza(int(d["id"]), pv)
                return self._json({"ok": True})
            if ruta == "/pc/meta":
                from . import metas
                carpeta = _cuenta_carpeta()
                if d.get("borrar"):
                    metas.borrar(carpeta, d["borrar"])
                else:
                    metas.nueva(carpeta, d["modo"], d["tipo"], d.get("valor"), d.get("nombre_modo"))
                return self._json({"ok": True})
        except Exception as ex:
            return self._json({"ok": False, "error": str(ex)})
        self._json({"ok": False, "error": "ruta desconocida"}, 404)


def abrir_carpeta(que):
    """Abre en el Explorador la carpeta importar / informes / tu cuenta, o el último Excel."""
    if que == "excel":
        xs = sorted(glob.glob(os.path.join(BASE, "informes", "Informe_RAID_*.xlsx")), key=os.path.getmtime)
        ruta = xs[-1] if xs else None
    elif que == "cuenta":
        ruta = _cuenta_carpeta()
    elif que in ("importar", "informes"):
        ruta = os.path.join(BASE, que)
        os.makedirs(ruta, exist_ok=True)
    else:
        ruta = None
    if not ruta or not os.path.exists(ruta):
        return False
    if os.name == "nt":
        os.startfile(ruta)
    else:
        subprocess.Popen(["xdg-open", ruta])
    return True


def _vigilar(srv):
    """Cierra la app cuando ya no hay ninguna ventana abierta (sin latidos) y no hay un análisis en marcha."""
    while True:
        time.sleep(10)
        a = ESTADO["analisis"]
        if a and not a.fin:
            continue
        ult = ESTADO["latido"]
        if (ult is None and time.time() - ESTADO["inicio"] > 180) or (ult and time.time() - ult > 45):
            try:
                os.remove(ARCHIVO_PUERTO)
            except OSError:
                pass
            srv.shutdown()
            return


def _ya_abierta():
    """Si la app ya está abierta, devuelve su dirección (para no abrir dos servidores)."""
    try:
        with open(ARCHIVO_PUERTO) as f:
            puerto = int(f.read().strip())
        import urllib.request
        urllib.request.urlopen("http://127.0.0.1:%d/pc/latido" % puerto, timeout=2).read()
        return "http://127.0.0.1:%d/index.html" % puerto
    except Exception:
        return None


def _actualizar_al_abrir():
    """Actualización automática (como los .bat). Devuelve True si ha cambiado algo."""
    try:
        from . import actualizaciones
        aj = {}
        try:
            sys.path.insert(0, BASE)
            import optimizador
            aj = optimizador._ajustes_guardados()
        except Exception:
            pass
        return bool(actualizaciones.actualizar(BASE, os.path.join(BASE, "datos"), aj, auto=True))
    except Exception:
        return False


def actualizar_ahora(srv):
    """Botón «Buscar actualizaciones ahora»: lo mismo que actualizar.bat (sin esperar a la comprobación diaria).
    Si hay versión nueva, la app se reinicia sola en la misma dirección y la ventana se recarga."""
    import contextlib
    from . import actualizaciones
    a = ESTADO["analisis"]
    if a and not a.fin:
        return {"ok": False, "error": "Espera a que termine el análisis"}
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        try:
            sys.path.insert(0, BASE)
            import optimizador
            aj = optimizador._ajustes_guardados()
        except Exception:
            aj = {}
        aj = dict(aj, actualizar_automaticamente="SI")
        cambiado = bool(actualizaciones.actualizar(BASE, os.path.join(BASE, "datos"), aj, auto=False,
                                                   preguntar=lambda _texto: "SI"))
    texto = salida.getvalue().strip()
    if cambiado:
        puerto = srv.server_address[1]

        ESTADO["reiniciar"] = puerto   # main() arranca la versión nueva en cuanto se pare este servidor

        def parar():
            time.sleep(1.0)
            srv.shutdown()
        threading.Thread(target=parar, daemon=True).start()
    return {"ok": True, "actualizado": cambiado, "salida": texto or ("Actualizada" if cambiado else "Ya está al día")}


def _puerto_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _abrir_ventana(url):
    """Ventana de aplicación (sin barra del navegador) con Edge o Chrome; si no, el navegador normal."""
    cands = []
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""),
                     os.environ.get("LOCALAPPDATA", "")):
            cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                      os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    else:
        cands += [shutil.which(x) or "" for x in ("google-chrome", "chromium", "microsoft-edge")]
    perfil = os.path.join(tempfile.gettempdir(), "optimizador_raid_ventana")
    for exe in cands:
        if exe and os.path.exists(exe):
            subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + perfil, "--window-size=1200,900",
                              "--no-first-run", "--no-default-browser-check"])
            return
    webbrowser.open(url)


def main(abrir=True, puerto=None, actualizar=True):
    url = _ya_abierta()
    if url:
        if abrir:
            _abrir_ventana(url)
        return
    if actualizar and _actualizar_al_abrir():
        # Versión nueva descargada: se vuelve a arrancar para usarla
        subprocess.Popen([sys.executable, "-m", "raidopt.escritorio", "--sin-actualizar"], cwd=BASE)
        return
    puerto = puerto or _puerto_libre()
    srv = None
    for _ in range(40):  # al reiniciar tras actualizar, el puerto tarda un momento en quedar libre
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
            break
        except OSError:
            time.sleep(0.5)
    if srv is None:
        srv = ThreadingHTTPServer(("127.0.0.1", _puerto_libre()), Manejador)
        puerto = srv.server_address[1]
    with open(ARCHIVO_PUERTO, "w") as f:
        f.write(str(puerto))
    url = "http://127.0.0.1:%d/index.html" % puerto
    print("Optimizador RAID abierto en %s" % url)
    if abrir:
        threading.Timer(0.5, _abrir_ventana, [url]).start()
    threading.Thread(target=_vigilar, args=(srv,), daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()
    if ESTADO.get("reiniciar"):  # tras «Buscar actualizaciones ahora»: la versión nueva en la misma dirección
        subprocess.Popen([sys.executable, "-m", "raidopt.escritorio", "--sin-actualizar", "--sin-ventana",
                          "--puerto", str(ESTADO["reiniciar"])], cwd=BASE,
                         creationflags=0x08000000 if os.name == "nt" else 0)


if __name__ == "__main__":
    os.chdir(BASE)
    _p = int(sys.argv[sys.argv.index("--puerto") + 1]) if "--puerto" in sys.argv else None
    main(abrir="--sin-ventana" not in sys.argv, puerto=_p, actualizar="--sin-actualizar" not in sys.argv)

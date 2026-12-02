"""Lectura de la cuenta a través de Raid Toolkit (RTK).

SOLO LECTURA. Este módulo no envía ninguna acción al juego: se limita a pedir
a RTK (que corre en tu PC junto a Plarium Play) el volcado de la cuenta y los
datos estáticos del juego, y los guarda en la carpeta ``datos``.

Requisitos: Raid Toolkit instalado y abierto, y RAID abierto en Plarium Play
(no BlueStacks). RTK escucha en ws://127.0.0.1:9090.
"""
import json
import os
import uuid
from datetime import datetime

RTK_URL = "ws://127.0.0.1:9090"


class ErrorRTK(Exception):
    pass


class ClienteRTK:
    def __init__(self, url=RTK_URL, timeout=120):
        try:
            import websocket  # paquete websocket-client
        except ImportError as e:
            raise ErrorRTK("Falta el paquete 'websocket-client'. Ejecuta instalar.bat") from e
        try:
            self.ws = websocket.create_connection(url, timeout=timeout)
        except Exception as e:
            raise ErrorRTK(
                "No se pudo conectar con Raid Toolkit en %s.\n"
                "Comprueba que RTK está abierto y que RAID está abierto en Plarium Play." % url
            ) from e

    def llamar(self, api, metodo, args=None):
        pid = str(uuid.uuid4())
        self.ws.send(json.dumps([api, "call", {"promiseId": pid, "methodName": metodo, "args": args or []}]))
        while True:
            msg = json.loads(self.ws.recv())
            if len(msg) >= 3 and msg[1] == "set-promise" and msg[2].get("promiseId") == pid:
                if msg[2].get("success"):
                    return msg[2].get("value")
                raise ErrorRTK("RTK devolvió un error en %s.%s: %s" % (api, metodo, msg[2].get("error")))

    def cerrar(self):
        try:
            self.ws.close()
        except Exception:
            pass


def extraer(carpeta_datos, nombre_cuenta=None):
    """Descarga volcado de cuenta + datos estáticos y los guarda en JSON."""
    os.makedirs(carpeta_datos, exist_ok=True)
    c = ClienteRTK()
    try:
        cuentas = c.llamar("account-api", "getAccounts")
        if not cuentas:
            raise ErrorRTK("RTK no tiene ninguna cuenta registrada. Abre RAID y espera a que RTK la lea.")
        cuenta = cuentas[0]
        if nombre_cuenta:
            for x in cuentas:
                if x.get("name", "").lower() == nombre_cuenta.lower():
                    cuenta = x
        print("Cuenta: %s (nivel %s)" % (cuenta.get("name"), cuenta.get("level")))
        volcado = c.llamar("account-api", "getAccountDump", [cuenta["id"]])
        print("  Campeones: %d  Artefactos: %d" % (len(volcado.get("heroes", [])), len(volcado.get("artifacts", []))))
        estatico = {}
        for metodo, clave in (("getHeroData", "heroTypes"), ("getSkillData", "skillTypes"),
                              ("getArtifactData", "artifactData"), ("getStageData", "stageData")):
            r = c.llamar("static-data", metodo)
            estatico[clave] = r.get(clave, r) if isinstance(r, dict) else r
        print("  Datos estáticos: %d tipos de campeón, %d habilidades" % (
            len(estatico.get("heroTypes") or {}), len(estatico.get("skillTypes") or {})))
        # Datos extra de solo lectura (si la versión de RTK los ofrece)
        for clave, api, metodo in (("_recursos", "account-api", "getAllResources"),
                                   ("_ultima_batalla", "realtime-api", "getLastBattleResponse"),
                                   ("_academia", "account-api", "getAcademy")):
            try:
                volcado[clave] = c.llamar(api, metodo, [cuenta["id"]])
            except Exception:
                volcado[clave] = None
    finally:
        c.cerrar()

    volcado["_extraido"] = datetime.now().isoformat(timespec="seconds")
    volcado["_cuenta"] = cuenta
    with open(os.path.join(carpeta_datos, "cuenta.json"), "w", encoding="utf-8") as f:
        json.dump(volcado, f, ensure_ascii=False)
    with open(os.path.join(carpeta_datos, "estatico.json"), "w", encoding="utf-8") as f:
        json.dump(estatico, f, ensure_ascii=False)
    return volcado, estatico

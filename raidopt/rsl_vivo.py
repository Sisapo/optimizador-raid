"""Conexión en vivo con RSL Helper por su canal WebSocket local (JSON-RPC 2.0).

Protocolo documentado por RSL Helper en SellfileCreator/dev/websocket-jsonrpc.md:
  - requestSfcSync: pide a RSL Helper todos sus datos (champions, artifacts, ArtifactByHeroID, lastUsed…).
  - ArtifactByHeroID: el equipo que lleva cada campeón AHORA (la fuente fiable; la base de datos puede ir retrasada).
  - selectArtifacts: enseña una pieza en el Gear Inspector de RSL Helper (para que la encuentres al equipar).
La app solo lee y marca: no equipa, no vende sin tu aprobación y no lanza batallas.

Cliente WebSocket mínimo con la biblioteca estándar (sin dependencias nuevas).
"""
import base64
import json
import os
import socket
import struct
import time

PUERTO = 8080


class ErrorVivo(Exception):
    pass


class Conexion:
    def __init__(self, puerto=PUERTO, host="127.0.0.1", espera=3.0):
        self.s = socket.create_connection((host, int(puerto)), timeout=espera)
        clave = base64.b64encode(os.urandom(16)).decode()
        pet = ("GET / HTTP/1.1\r\nHost: localhost:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nOrigin: http://localhost\r\n\r\n") % (puerto, clave)
        self.s.sendall(pet.encode())
        cab = b""
        while b"\r\n\r\n" not in cab:
            trozo = self.s.recv(4096)
            if not trozo:
                raise ErrorVivo("RSL Helper cerró la conexión")
            cab += trozo
        linea = cab.split(b"\r\n", 1)[0]
        if b" 101" not in linea:
            raise ErrorVivo("RSL Helper no aceptó la conexión (%s)" % linea.decode(errors="replace"))
        self.buf = cab.split(b"\r\n\r\n", 1)[1]
        self.sig = 0

    # ------------------------------------------------------------------ tramas
    def _leer(self, n):
        while len(self.buf) < n:
            trozo = self.s.recv(65536)
            if not trozo:
                raise ErrorVivo("conexión cerrada")
            self.buf += trozo
        d, self.buf = self.buf[:n], self.buf[n:]
        return d

    def _enviar(self, datos, op=1):
        m = os.urandom(4)
        n = len(datos)
        cab = bytes([0x80 | op])
        if n < 126:
            cab += bytes([0x80 | n])
        elif n < 65536:
            cab += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            cab += bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.s.sendall(cab + m + bytes(b ^ m[i % 4] for i, b in enumerate(datos)))

    def recibir(self):
        """Devuelve (opcode, bytes) de un mensaje completo (une fragmentos; responde a ping)."""
        partes, op0 = [], None
        while True:
            b1, b2 = self._leer(2)
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._leer(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._leer(8))[0]
            mask = self._leer(4) if b2 & 0x80 else None
            datos = self._leer(n)
            if mask:
                datos = bytes(b ^ mask[i % 4] for i, b in enumerate(datos))
            if op == 9:  # ping
                self._enviar(datos, op=10)
                continue
            if op == 10:
                continue
            if op == 8:
                raise ErrorVivo("RSL Helper cerró la conexión")
            if op != 0:
                op0 = op
            partes.append(datos)
            if fin:
                return op0, b"".join(partes)

    def pedir(self, metodo, params=None):
        self.sig += 1
        self._enviar(json.dumps({"jsonrpc": "2.0", "id": self.sig, "method": metodo,
                                 "params": params or {}}).encode())
        return self.sig

    def cerrar(self):
        try:
            self._enviar(b"", op=8)
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass


def _clave(params, nombre):
    """Los nombres de colección llegan con cualquier mayúscula/minúscula (protocolo)."""
    for k, v in (params or {}).items():
        if k.lower() == nombre.lower():
            return v
    return None


def sincronizar(puerto=PUERTO, tiempo=20.0, silencio=2.5):
    """Pide a RSL Helper todos sus datos y los devuelve:
    {"equipo": {id_campeon: {ranura: id_artefacto}}, "campeones": {...}, "artefactos": {...}, "player": ...}.
    Termina cuando ha llegado el equipo puesto y lleva `silencio` segundos sin mensajes nuevos."""
    c = Conexion(puerto)
    res = {"equipo": None, "campeones": {}, "artefactos": {}, "ultimo_uso": {}, "player": None}
    try:
        c.pedir("requestSfcSync")
        c.s.settimeout(silencio)
        fin = time.time() + tiempo
        while time.time() < fin:
            try:
                op, datos = c.recibir()
            except socket.timeout:
                if res["equipo"] is not None or res["campeones"]:
                    break
                continue
            if op != 1:
                continue  # trama binaria (copia de la base de datos): no hace falta
            try:
                j = json.loads(datos.decode("utf-8"))
            except ValueError:
                continue
            p = j.get("params") or {}
            res["player"] = res["player"] or p.get("playerId") or p.get("playerid")
            m = (j.get("method") or "").lower()
            if m == "artifactbyheroid":
                mapa = _clave(p, "ArtifactByHeroID") or {}
                res["equipo"] = {int(h): {int(s): int(a) for s, a in (r or {}).items()} for h, r in mapa.items()}
            elif m == "champions":
                for ch in _clave(p, "champions") or []:
                    res["campeones"].setdefault(int(ch["id"]), {}).update(ch)
            elif m == "artifacts":
                for a in _clave(p, "artifacts") or []:
                    res["artefactos"][int(a["id"])] = a
            elif m == "lastused":
                for u in _clave(p, "lastUsed") or []:
                    res["ultimo_uso"][int(u["id"])] = u.get("lastUse")
    finally:
        c.cerrar()
    if res["equipo"] is None and res["campeones"]:
        # Versiones que no mandan ArtifactByHeroID: el mismo mapa viene en champions[].artifacts
        res["equipo"] = {i: {int(s): int(a) for s, a in (ch.get("artifacts") or {}).items()}
                         for i, ch in res["campeones"].items() if ch.get("artifacts")}
    return res


def ver_pieza(id_artefacto, puerto=PUERTO):
    """Muestra UNA pieza en el Gear Inspector de RSL Helper (modo ver, multiSelect=false), para encontrarla al equipar.
    Nunca se manda una selección múltiple: con la venta automática de RSL Helper, la selección múltiple es la lista
    de venta. No mueve ni vende nada."""
    c = Conexion(puerto)
    try:
        c.pedir("selectArtifacts", {"artifactIds": [int(id_artefacto)], "multiSelect": False})
        c.s.settimeout(2)
        try:
            c.recibir()
        except (socket.timeout, ErrorVivo):
            pass
    finally:
        c.cerrar()
    return True


CANDIDATOS = (8080, 8765, 8081, 8090, 8888, 9090, 9099, 8000)


def _abierto(puerto):
    try:
        socket.create_connection(("127.0.0.1", int(puerto)), timeout=0.5).close()
        return True
    except OSError:
        return False


def buscar_puerto(preferido=None):
    """Puerto del canal de RSL Helper: el de Ajustes/entorno si lo hay; si no, el primero de los habituales que
    acepte una conexión WebSocket. None si RSL Helper no tiene el canal abierto."""
    cands = ([int(preferido)] if preferido else []) + [p for p in CANDIDATOS if p != preferido]
    for p in cands:
        if not _abierto(p):
            continue
        try:
            Conexion(p, espera=1.5).cerrar()
            return p
        except (OSError, ErrorVivo):
            continue
    return None


def disponible(puerto=None):
    return buscar_puerto(puerto or os.environ.get("RAIDOPT_RSL_PUERTO")) is not None

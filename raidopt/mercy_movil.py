"""Mercy con los fragmentos que abres sin RSL Helper (desde el móvil).

RSL Helper solo cuenta las tiradas que ve en el PC. En la app del móvil anotas lo que abres fuera («+1», «+10»,
«me ha salido»): se guarda en el teléfono y, si está conectado a Drive, en «mercy_movil.json» junto a
raid_movil.zip. En cada análisis el PC lo junta con los contadores de RSL Helper:

  · Sin «me ha salido» anotado: tiradas = contador de RSL Helper + las que abriste en el móvil.
  · Con «me ha salido» anotado: tiradas = las que abriste en el móvil después + las que RSL Helper contó en el PC
    después (contador ahora − contador cuando lo anotaste).
  · Si RSL Helper registra que te salió uno de esa rareza en el PC (cambia su «último campeón» o baja el contador),
    las anotaciones del móvil de antes de ese análisis se dan por gastadas (no se sabe si fueron antes o después).

Guarda en cuentas/<cuenta>/mercy_movil.json las anotaciones (sin repetir) y lo último que vio de RSL Helper.
"""
import json
import math
import os
from datetime import datetime

NOMBRE = "mercy_movil.json"
FRAG_RSL = {"Primal": "Prime"}   # nombre del fragmento en el .ini de RSL Helper
RAR_RSL = {"Epic": "Epic", "Legendary": "Leg", "Mythic": "Myth"}


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def juntar(carpeta_cuenta, carpetas_drive):
    """Junta las anotaciones del móvil que haya en Drive con las ya guardadas. Devuelve el libro."""
    ruta = os.path.join(carpeta_cuenta, NOMBRE)
    libro = _leer(ruta) or {"eventos": [], "estado": {}}
    vistos = {e.get("id") for e in libro["eventos"]}
    for c in carpetas_drive or []:
        d = _leer(os.path.join(c, NOMBRE))
        for e in (d or {}).get("eventos", []) if isinstance(d, dict) else []:
            if e.get("id") and e["id"] not in vistos and e.get("tipo") in ("abrir", "salio"):
                libro["eventos"].append(e)
                vistos.add(e["id"])
    libro["eventos"].sort(key=lambda e: str(e.get("fecha")))
    return libro, ruta


def aplicar(filas, contadores_rsl, libro, ruta, ahora=None):
    """Ajusta las filas de artefactos.mercy() con las anotaciones del móvil y guarda el libro."""
    ahora = ahora or datetime.now().isoformat(timespec="seconds")
    crudo = dict(contadores_rsl or [])
    for f in filas:
        clave = "%s|%s" % (f["fragmento"], f["rareza"])
        n = int(f["tiradas"])
        f["rsl"] = n
        ultimo = crudo.get("%sValue%sLastHero" % (FRAG_RSL.get(f["fragmento"], f["fragmento"]), RAR_RSL.get(f["rareza"], "")))
        prev = libro["estado"].get(clave)
        evs = [e for e in libro["eventos"] if e.get("clave") == clave and not e.get("gastado")]
        if prev and (n < int(prev.get("rsl", 0)) or (ultimo is not None and str(ultimo) != str(prev.get("ultimo")))):
            for e in evs:   # RSL Helper vio en el PC que te salió uno: lo anotado antes queda gastado
                e["gastado"] = ahora
            f["nota_movil"] = "RSL Helper registró en el PC que te salió uno: se descartan las anotaciones del móvil"
            evs = []
        salio = [e for e in evs if e["tipo"] == "salio"]
        if salio:
            s = salio[-1]
            despues = sum(int(e.get("n") or 0) for e in evs if e["tipo"] == "abrir" and str(e["fecha"]) > str(s["fecha"]))
            ef = despues + max(0, n - int(s.get("rsl_base") or 0))
        else:
            ef = n + sum(int(e.get("n") or 0) for e in evs if e["tipo"] == "abrir")
        if evs:
            f["ajuste_movil"] = ef - n
            f["nota_movil"] = "Incluye lo anotado en el móvil (%d anotaciones)" % len(evs)
        f["tiradas"] = ef
        recalcular(f)
        libro["estado"][clave] = {"rsl": n, "ultimo": ultimo, "fecha": ahora}
    try:
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(libro, fh, ensure_ascii=False)
    except OSError:
        pass
    return filas


def recalcular(f):
    """Probabilidad y garantizado con las tiradas de la fila (igual que artefactos.mercy)."""
    umbral, base, inc, tir = f.get("umbral"), f.get("base"), f.get("incremento"), int(f["tiradas"])
    if umbral is not None and base is not None and inc:
        f["prob_siguiente"] = min(100.0, base + inc * max(0, tir + 1 - umbral))
        f["garantizado_en"] = int(umbral + math.ceil((100.0 - base) / inc))
        f["faltan_mercy"] = max(0, int(umbral) - tir)
        f["faltan_garantizado"] = max(0, f["garantizado_en"] - tir)

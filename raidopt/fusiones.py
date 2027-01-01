"""Planificador de fusiones con la lista de fusiones que descarga RSL Helper (fusions.json).

Para la fusión en curso o la próxima: fechas, fuentes de fragmentos/puntos (torneos y eventos) con su estado
(pasada, en curso, próxima), si se pueden granjear en automático y cuánto dan, y si ya tienes al campeón.
RSL Helper actualiza su lista al abrirse: si no trae la fusión de este mes, aquí sale la última que conoce.
"""
import json
import os
from datetime import datetime, timezone

TIPOS = {"recipe": "receta (subir campeones)", "fragment": "fragmentos", "classic": "clásica (campeones épicos)"}


def _f(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def planificar(carpeta_rsl, nombres_cuenta=(), ahora=None):
    """Lista de fusiones (en curso/próximas primero; si no hay, la última conocida) con sus fuentes."""
    ruta = os.path.join(carpeta_rsl, "fusions.json")
    if not os.path.exists(ruta):
        return {"fusiones": [], "aviso": "RSL Helper no tiene lista de fusiones (fusions.json)"}
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            datos = json.load(f)
    except (ValueError, OSError) as ex:
        return {"fusiones": [], "aviso": "No se pudo leer fusions.json: %s" % ex}
    ahora = ahora or datetime.now(timezone.utc)
    tengo = {str(n).strip().lower() for n in nombres_cuenta}
    fus = []
    for fu in datos.get("fusions") or []:
        ini, fin = _f(fu.get("startsAt")), _f(fu.get("endsAt"))
        estado = "próxima" if ini and ahora < ini else "terminada" if fin and ahora > fin else "en curso"
        fuentes = []
        for s in fu.get("sources") or []:
            si, sf = _f(s.get("startsAt")), _f(s.get("endsAt"))
            est = "próxima" if si and ahora < si else "pasada" if sf and ahora > sf else "en curso"
            total = sum(r.get("amount") or 0 for r in s.get("rewards") or [])
            fuentes.append({"nombre": s.get("name"), "tipo": "torneo" if s.get("type") == "tournament" else "evento",
                            "inicio": str(s.get("startsAt") or "")[:16].replace("T", " "),
                            "fin": str(s.get("endsAt") or "")[:16].replace("T", " "), "estado": est,
                            "auto": bool(s.get("autoFarm")), "recompensa": total})
        fuentes.sort(key=lambda x: x["inicio"])
        fus.append({"campeon": fu.get("championName"), "tipo": TIPOS.get(fu.get("kind"), fu.get("kind")),
                    "inicio": str(fu.get("startsAt") or "")[:10], "fin": str(fu.get("endsAt") or "")[:10],
                    "estado": estado, "ya_lo_tienes": str(fu.get("championName") or "").strip().lower() in tengo,
                    "fuentes": fuentes,
                    "pendientes": sum(1 for x in fuentes if x["estado"] != "pasada"),
                    "recompensa_pendiente": sum(x["recompensa"] for x in fuentes if x["estado"] != "pasada")})
    vivas = [f for f in fus if f["estado"] != "terminada"]
    aviso = None
    if not vivas and fus:
        ult = max(fus, key=lambda x: x["fin"])
        vivas = [ult]
        aviso = ("RSL Helper no trae ninguna fusión en curso ni próxima: la última que conoce es %s (hasta %s). "
                 "Abre RSL Helper para que actualice su lista." % (ult["campeon"], ult["fin"]))
    return {"fusiones": vivas, "aviso": aviso,
            "fecha_datos": datetime.fromtimestamp(os.path.getmtime(ruta)).strftime("%d/%m/%Y")}

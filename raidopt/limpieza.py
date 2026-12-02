"""Limpieza de la cuenta con aprobación del usuario.

La app NUNCA vende nada. Detecta candidatos (artefactos obsoletos o de bajo rango, accesorios
de facciones que no usas, campeones de relleno, reliquias repetidas si Raid Toolkit las expone),
los escribe en cuentas/<cuenta>/limpieza.xlsx y conserva lo que el usuario apruebe o rechace.
En cada ejecución comprueba qué elementos aprobados ya no están (vendidos en el juego).
"""
import os
from datetime import date

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

from .informe import desc_artefacto, RANURA_ES

F = "Arial"
CAB = PatternFill("solid", fgColor="1F3864")
AMAR = PatternFill("solid", fgColor="FFF2CC")
VERDE = PatternFill("solid", fgColor="C6EFCE")
ROJO = PatternFill("solid", fgColor="FFC7CE")
GRIS = PatternFill("solid", fgColor="EDEDED")
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
COLS = ["Clave", "Tipo", "Elemento", "Dónde encontrarlo", "Motivo", "Plata al vender", "Aprobar (SI/NO)", "Estado",
        "Nota tuya", "Detectado el"]


def _ids_en_equipos(formaciones):
    return {c.id for f in formaciones for c in f["equipo"]}


def candidatos(cuenta, conf, inventario, formaciones, rsl=None):
    from datetime import date, timedelta
    r = conf.reglas_limpieza
    limite = (date.today() - timedelta(days=r.get("dias_obsoleto", 180))).isoformat()
    uso = rsl.ultimo_uso if rsl is not None and rsl.ok else {}
    reservados = rsl.reservados if rsl is not None and rsl.ok else set()
    out = []
    obsoletos = set(r["sets_obsoletos"])
    facciones_utiles = {c.faccion for c in cuenta.campeones if c.nivel >= 50}
    # ---- artefactos
    for x in inventario:
        a = x["artefacto"]
        if a.get("_portador"):
            continue
        nset, prin, subs, rango = desc_artefacto(a, cuenta)
        motivo = None
        if x["decision"] == "VENDER":
            motivo = x["motivo"]
        elif a.get("setKind") in obsoletos and x["puntuacion"] < conf.reglas_art["umbral_guardar"]:
            motivo = "Set marcado como obsoleto (%s)" % a.get("setKind")
        elif uso.get(a["id"]) and uso[a["id"]] < limite and x["puntuacion"] < conf.reglas_art["umbral_guardar"]:
            motivo = "Obsoleto: nadie lo lleva desde %s (RSL Helper)" % uso[a["id"]]
        elif x["accesorio"] and r["accesorios_sin_faccion"] and a.get("requiredFraction") \
                and a.get("requiredFraction") not in facciones_utiles:
            motivo = "Accesorio de %s: no tienes campeones de esa facción a nivel 50+" % a.get("requiredFraction")
        if motivo:
            out.append({"clave": "A:%s" % a["id"], "tipo": "Artefacto",
                        "elemento": "%s · %s · %s" % (nset, prin, rango),
                        "donde": "%s · secundarias: %s" % (RANURA_ES.get(x["ranura"], x["ranura"]), subs),
                        "motivo": motivo, "plata": a.get("sellPrice") or a.get("price") or 0})
    # ---- campeones de relleno
    en_equipos = _ids_en_equipos(formaciones)
    rarezas = {x.lower() for x in r["rarezas_campeon"]}
    for h in cuenta.raw.get("heroes", []):
        if str(h.get("rarity", "")).lower() not in rarezas or h.get("locked") or h.get("artifacts") \
                or h["id"] in en_equipos or int(h.get("level") or 0) > r["nivel_max_campeon"]:
            continue
        if str(h.get("marker") or "None") not in ("None", "", "0"):
            continue  # marcado en el juego: se respeta (reservas para fusión, etc.)
        if str(h.get("name") or "").strip().lower() in reservados:
            continue  # material de una fusión que sigue RSL Helper
        out.append({"clave": "C:%s" % h["id"], "tipo": "Campeón",
                    "elemento": "%s · %s · %s nv %s" % (h.get("name"), h.get("rarity"), h.get("grade"), h.get("level")),
                    "donde": "Taberna/Colección" + (" (almacén)" if h.get("inStorage") else ""),
                    "motivo": "Relleno sin bloquear ni marcar: úsalo como alimento o véndelo", "plata": 0})
    # ---- reliquias repetidas (si Raid Toolkit las expone)
    for k, v in cuenta.raw.items():
        if "relic" in str(k).lower() and isinstance(v, list):
            por_tipo = {}
            for rel in v:
                if isinstance(rel, dict):
                    t = rel.get("typeId") or rel.get("type") or rel.get("name")
                    por_tipo.setdefault(str(t), []).append(rel)
            for t, lst in por_tipo.items():
                libres = [x for x in lst if not (x.get("heroId") or x.get("ownerId"))]
                for rel in libres[1:] if len(lst) > 1 else []:
                    out.append({"clave": "R:%s" % rel.get("id", t), "tipo": "Reliquia",
                                "elemento": str(rel.get("name") or t), "donde": "Reliquias",
                                "motivo": "Repetida y sin asignar (%d copias)" % len(lst), "plata": 0})
    return out


def actualizar(ruta, cands, cuenta):
    """Fusiona candidatos con las decisiones previas del usuario y reescribe el libro."""
    previas = {}
    if os.path.exists(ruta):
        wb = load_workbook(ruta, data_only=True)
        ws = wb["Limpieza"]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row and row[0] and ":" in str(row[0]):
                previas[str(row[0])] = {"aprobar": (row[6] or "").strip().upper() if isinstance(row[6], str) else "",
                                        "nota": row[8] or "", "fecha": row[9] or "", "fila": row}
    presentes = {"A:%s" % i for i in cuenta.artefactos} | {"C:%s" % h["id"] for h in cuenta.raw.get("heroes", [])}
    filas, vistas = [], set()
    for c in cands:
        p = previas.get(c["clave"], {})
        filas.append([c["clave"], c["tipo"], c["elemento"], c["donde"], c["motivo"], c["plata"], p.get("aprobar", ""),
                      None, p.get("nota", ""), p.get("fecha") or date.today().isoformat()])
        vistas.add(c["clave"])
    # decisiones previas que ya no son candidatas
    for clave, p in previas.items():
        if clave in vistas:
            continue
        row = list(p["fila"]) + [None] * 10
        if clave.split(":")[0] in ("A", "C") and clave not in presentes:
            estado = "Hecho: ya no está en la cuenta" if p["aprobar"] == "SI" else "Ya no está en la cuenta"
        elif p["aprobar"] in ("SI", "NO"):
            estado = None  # sigue presente: se mantiene su decisión
        else:
            continue  # ya no es candidato y no tenía decisión: se retira de la lista
        filas.append([clave, row[1], row[2], row[3], row[4], row[5], p["aprobar"], estado, p["nota"], p["fecha"]])

    wb = Workbook()
    ws = wb.active
    ws.title = "Limpieza"
    for i, (t, w) in enumerate(zip(COLS, [10, 10, 44, 60, 50, 11, 12, 34, 30, 12]), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = CAB
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    orden_tipo = {"Artefacto": 0, "Reliquia": 1, "Campeón": 2}
    filas.sort(key=lambda f: (f[7] is not None, orden_tipo.get(f[1], 3), str(f[2])))
    for r, f in enumerate(filas, 2):
        for col, v in enumerate(f, 1):
            cell = ws.cell(row=r, column=col, value=v)
            cell.font = Font(name=F, color="0000FF" if col in (7, 9) else None)
            cell.border = BORDE
        ws.cell(row=r, column=7).fill = AMAR
        ws.cell(row=r, column=6).number_format = "#,##0"
        if f[7] is None:
            ws.cell(row=r, column=8, value='=IF(G%d="SI","Aprobado: véndelo tú en el juego",IF(G%d="NO",'
                                           '"Rechazado: se conserva","Pendiente de tu revisión"))' % (r, r))
        else:
            for col in range(1, 11):
                ws.cell(row=r, column=col).fill = GRIS
    n = len(filas) + 1
    dv = DataValidation(type="list", formula1='"SI,NO"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("G2:G%d" % max(2, n))
    ws.conditional_formatting.add("G2:G%d" % max(2, n), CellIsRule(operator="equal", formula=['"SI"'], fill=VERDE))
    ws.conditional_formatting.add("G2:G%d" % max(2, n), CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:J%d" % max(2, n)

    res = wb.create_sheet("Resumen", 0)
    res.column_dimensions["A"].width = 48
    res.column_dimensions["B"].width = 16
    res["A1"] = "LIMPIEZA DE LA CUENTA — siempre con tu aprobación"
    res["A1"].font = Font(name=F, bold=True, size=13)
    lineas = [
        ("Pendientes de tu revisión", '=COUNTIF(Limpieza!$H$2:$H$%d,"Pendiente*")' % max(2, n)),
        ("Aprobados: pendientes de vender en el juego", '=COUNTIF(Limpieza!$H$2:$H$%d,"Aprobado*")' % max(2, n)),
        ("Rechazados (se conservan y no se vuelven a proponer como nuevos)",
         '=COUNTIF(Limpieza!$H$2:$H$%d,"Rechazado*")' % max(2, n)),
        ("Hechos (ya no están en la cuenta)", '=COUNTIF(Limpieza!$H$2:$H$%d,"Hecho*")' % max(2, n)),
        ("Plata de lo aprobado y pendiente",
         '=SUMIFS(Limpieza!$F$2:$F$%d,Limpieza!$H$2:$H$%d,"Aprobado*")' % (max(2, n), max(2, n))),
    ]
    for i, (k, v) in enumerate(lineas, 3):
        res.cell(row=i, column=1, value=k).font = Font(name=F, bold=True)
        c = res.cell(row=i, column=2, value=v)
        c.font = Font(name=F)
        c.number_format = "#,##0"
    notas = [
        "Cómo se usa: en la hoja Limpieza escribe SI (vender) o NO (conservar) en la columna amarilla «Aprobar».",
        "La app no vende nada: la venta la haces tú en el juego. En la siguiente ejecución la app marca como «Hecho» "
        "lo aprobado que ya no está.",
        "Tus decisiones se conservan entre ejecuciones. Los campeones bloqueados, marcados con bandera o usados en "
        "equipos nunca se proponen.",
        "Reglas en la hoja Reglas_Limpieza y Reglas_Artefactos de tu configuración.",
    ]
    for i, t in enumerate(notas, 10):
        c = res.cell(row=i, column=1, value=t)
        c.font = Font(name=F, italic=True)
    wb.save(ruta)
    return filas

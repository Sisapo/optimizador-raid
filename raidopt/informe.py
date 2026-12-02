"""Generación del informe: Excel con referencias cruzadas + HTML para el móvil."""
import html
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter

from .modelo import STAT_RAID, RANURA_ES, DESCRIPCION_ETIQUETA, pct, texto

F = "Arial"
CAB = PatternFill("solid", fgColor="1F3864")
SUB = PatternFill("solid", fgColor="D9E1F2")
VERDE = PatternFill("solid", fgColor="C6EFCE")
ROJO = PatternFill("solid", fgColor="FFC7CE")
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
STAT_ES = {"HP": "HP", "ATQ": "ATQ", "DEF": "DEF", "VEL": "VEL", "RES": "RES", "PREC": "PREC",
           "PCRIT": "Prob. crít.", "DCRIT": "Daño crít."}
ABREV = {v: k for k, v in STAT_RAID.items()}


def _cab(ws, fila, titulos, anchos=None):
    for i, t in enumerate(titulos, 1):
        c = ws.cell(row=fila, column=i, value=t)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = CAB
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        if anchos:
            ws.column_dimensions[get_column_letter(i)].width = anchos[i - 1]


def _celda(ws, r, col, v, fmt=None, bold=False, color=None, fill=None):
    c = ws.cell(row=r, column=col, value=v)
    c.font = Font(name=F, bold=bold, color=color)
    c.border = BORDE
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def desc_bono(b):
    if not b:
        return ""
    s = STAT_RAID.get(b.get("kind"), b.get("kind"))
    v = float(b.get("value") or 0) + float(b.get("enhancement") or 0)
    if s in ("PCRIT", "DCRIT") or not b.get("isAbsolute", True):
        return "%s %d%%" % (s, round(pct(v)))
    return "%s %d" % (s, round(v))


def desc_artefacto(a, cuenta):
    info = cuenta.info_set(a.get("setKind"))
    nombre_set = texto(info.get("name")) if info else (a.get("setKind") or "")
    if a.get("kind") in ("Ring", "Cloak", "Banner"):
        nombre_set = "Accesorio" + (" (%s)" % a.get("requiredFraction") if a.get("requiredFraction") else "")
    subs = ", ".join(desc_bono(b) for b in (a.get("secondaryBonuses") or []))
    rango = str(a.get("rank") or "").replace("Stars", "").replace("Six", "6").replace("Five", "5") \
        .replace("Four", "4").replace("Three", "3").replace("Two", "2").replace("One", "1")
    return nombre_set, desc_bono(a.get("primaryBonus")), subs, "%s★ +%s" % (rango, a.get("level", 0))


# ----------------------------------------------------------------------------
# EXCEL
# ----------------------------------------------------------------------------
def _aplanar(x, pref=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _aplanar(v, "%s.%s" % (pref, k) if pref else str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _aplanar(v, "%s[%d]" % (pref, i))
    else:
        yield pref, x


def _hojas_extra(wb, cuenta, extras):
    if not extras:
        return
    # ---- Cambios desde la última foto
    ws = wb.create_sheet("Cambios", 1)
    _cab(ws, 1, ["Tipo", "Campeón", "Detalle", "Desde la foto del"], [22, 26, 60, 20])
    for r, c in enumerate(extras.get("cambios") or [], 2):
        for col, v in enumerate([c["tipo"], c["campeon"], c["detalle"], c["desde"]], 1):
            _celda(ws, r, col, v)
    ws.freeze_panes = "A2"
    # ---- Historial de daño
    hist = sorted(extras.get("danio") or [], key=lambda h: (h["modo"], h["fecha"]))
    ws = wb.create_sheet("Historial_Danio")
    _cab(ws, 1, ["Fecha", "Modo", "Daño", "Turnos", "Variación vs. anterior del mismo modo", "Equipos guardados de ese modo"],
         [20, 12, 18, 9, 14, 90])
    for r, h in enumerate(hist, 2):
        _celda(ws, r, 1, h["fecha"])
        _celda(ws, r, 2, h["modo"])
        _celda(ws, r, 3, h["danio"], "#,##0")
        _celda(ws, r, 4, h.get("turnos"))
        _celda(ws, r, 5, '=IF(AND(ROW()>2,B%d=B%d),C%d/C%d-1,"")' % (r, r - 1, r, r - 1) if r > 2 else "", "0.0%")
        _celda(ws, r, 6, h.get("equipos", ""))
    if not hist:
        _celda(ws, 2, 1, "Aún no hay batallas registradas: juega Hydra o Clan Boss y vuelve a ejecutar la app.")
    # ---- Revisión de artefactos
    inv = extras.get("inventario") or []
    ws = wb.create_sheet("Artefactos_Revision")
    _cab(ws, 1, ["ID", "Ranura", "Rango", "Nivel", "Set", "Principal", "Secundarias", "Puntuación secundarias",
                 "Propuesta", "Motivo"], [9, 11, 7, 7, 22, 14, 60, 12, 11, 50])
    orden = {"VENDER": 0, "MEJORAR": 1, "GUARDAR": 2}
    for r, x in enumerate(sorted(inv, key=lambda x: (orden[x["decision"]], x["puntuacion"])), 2):
        nset, prin, subs, _ = desc_artefacto(x["artefacto"], cuenta)
        vals = [x["artefacto"]["id"], RANURA_ES.get(x["ranura"], x["ranura"]), x["rango"], x["nivel"], nset, prin, subs,
                round(x["puntuacion"], 1), x["decision"], x["motivo"]]
        for col, v in enumerate(vals, 1):
            _celda(ws, r, col, v, "0.0" if col == 8 else None)
    n_inv = len(inv) + 1
    for txt, fill in (("VENDER", ROJO), ("GUARDAR", VERDE), ("MEJORAR", SUB)):
        ws.conditional_formatting.add("I2:I%d" % max(2, n_inv), CellIsRule(operator="equal", formula=['"%s"' % txt], fill=fill))
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = "A1:J%d" % max(2, n_inv)
    # ---- Mercy
    ws = wb.create_sheet("Mercy")
    _cab(ws, 1, ["Fragmento", "Fragmentos que tienes", "Rareza", "Tiradas sin esa rareza", "Activa a partir de",
                 "Prob. base %", "Incremento % por tirada", "Prob. actual %", "Tiradas hasta activar"],
         [12, 12, 11, 12, 12, 10, 12, 12, 12])
    for r, m in enumerate(extras.get("mercy") or [], 2):
        for col, v in enumerate([m["fragmento"], m["cantidad"], m["rareza"], m["tiradas"], m["umbral"], m["base"],
                                 m["incremento"]], 1):
            _celda(ws, r, col, v, color="0000FF" if col in (5, 6, 7) else None)
        _celda(ws, r, 8, '=IF(OR(E%d="",G%d=""),F%d,IF(D%d>E%d,MIN(100,F%d+(D%d-E%d)*G%d),F%d))'
               % (r, r, r, r, r, r, r, r, r, r), "0.0")
        _celda(ws, r, 9, '=IF(E%d="","",MAX(0,E%d-D%d))' % (r, r, r), "0")
    if not extras.get("mercy"):
        _celda(ws, 2, 1, "Raid Toolkit no ha devuelto datos de fragmentos en esta extracción.")
    ws.cell(row=len(extras.get("mercy") or []) + 3, column=1,
            value="Valores de la hoja Mercy de tu configuración (texto azul = editable aquí también).").font = \
        Font(name=F, italic=True)
    # ---- Mínimos calculados con los datos del juego
    dj, fc = extras.get("datos_juego"), extras.get("fases_calc") or {}
    if dj is not None and fc:
        ws = wb.create_sheet("Fases_Calculadas", 3)
        ws["A1"] = "Margen de PREC sobre la RES del enemigo"
        ws["B1"] = 25
        ws["A2"] = "Extra si está la Cabeza del Sufrimiento (Hydra)"
        ws["B2"] = 50
        for c in ("A1", "A2"):
            ws[c].font = Font(name=F, bold=True)
        for c in ("B1", "B2"):
            ws[c].font = Font(name=F, color="0000FF")
            ws[c].fill = PatternFill("solid", fgColor="FFF2CC")
        ws["C1"] = ("Contrastado con HellHades: Hydra 215/265/330/410 = RES 140/190/255/335 + 25 + 50. "
                    "Cambia estas celdas y se recalcula toda la columna H.")
        ws["C1"].font = Font(name=F, italic=True, color="595959")
        _cab(ws, 4, ["Código modo", "Referencia", "Fase (ID)", "RES máx. enemigo", "PREC máx. enemigo",
                     "VEL máx. enemigo", "Cabeza del Sufrimiento", "PREC necesaria", "Enemigos"],
             [18, 40, 11, 12, 12, 12, 12, 12, 90])
        r = 5
        for cod, c in fc.items():
            vals = [cod, c["etiqueta"], c["fase"], c["res_max"], c["prec_max"], c["vel_max"],
                    "SI" if c["sufrimiento"] else "NO"]
            for col, v in enumerate(vals, 1):
                _celda(ws, r, col, v)
            _celda(ws, r, 8, '=D%d+$B$1+IF(G%d="SI",$B$2,0)' % (r, r), "0", bold=True)
            _celda(ws, r, 9, ", ".join("%s (RES %d)" % (e["nombre"], e["RES"])
                                       for e in sorted(c["enemigos"], key=lambda e: -e["RES"])[:6]))
            r += 1
        r += 1
        _celda(ws, r, 1, "Guerras de Facción · fase 21 por facción", bold=True)
        r += 1
        for c in dj.faccion_wars_detalle():
            vals = ["FW", c["etiqueta"], c["fase"], c["res_max"], c["prec_max"], c["vel_max"], "NO"]
            for col, v in enumerate(vals, 1):
                _celda(ws, r, col, v)
            _celda(ws, r, 8, '=D%d+$B$1' % r, "0")
            r += 1
        ws.freeze_panes = "A5"
        # catálogos
        ws = wb.create_sheet("Catalogo_Reliquias")
        _cab(ws, 1, ["Reliquia", "Rareza", "Stat 1 (nv 0)", "Stat 2 (nv 9)", "Stat 3 (nv 15)", "Huecos de piedra",
                     "Stats a nivel 9", "Stats a nivel 15", "Habilidad"], [26, 8, 11, 11, 11, 10, 24, 30, 100])
        for r, x in enumerate(sorted(dj.catalogo_reliquias(), key=lambda x: x["nombre"]), 2):
            st = x["stats"] + [""] * 3
            n9 = dj.bonos_reliquia(x["nombre"], 9) or {}
            n15 = dj.bonos_reliquia(x["nombre"], 15) or {}
            fmt = lambda b: ", ".join("%s +%d%s" % (k, round(v), "%" if k in ("PCRIT", "DCRIT") else "") for k, v in b.items())
            for col, v in enumerate([x["nombre"], x["rareza"], st[0], st[1], st[2], x["huecos"], fmt(n9), fmt(n15),
                                     x["descripcion"]], 1):
                _celda(ws, r, col, v)
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = "A1:I%d" % (len(dj.catalogo_reliquias()) + 1)
        ws = wb.create_sheet("Catalogo_Piedras")
        _cab(ws, 1, ["Piedra", "Rareza", "Efecto"], [26, 8, 110])
        for r, x in enumerate(sorted(dj.catalogo_piedras(), key=lambda x: x["nombre"]), 2):
            for col, v in enumerate([x["nombre"], x["rareza"], x["descripcion"]], 1):
                _celda(ws, r, col, v)
        ws.freeze_panes = "B2"

    # ---- Calibración con stats del juego (RSL Helper)
    cal = extras.get("calibracion") or []
    if cal:
        ws = wb.create_sheet("Calibracion")
        cab = ["Campeón", "Aplicado"]
        for st in ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"):
            cab += ["%s juego" % st, "%s app" % st, "%s dif." % st]
        _cab(ws, 1, cab, [24, 9] + [9] * 24)
        for r, f in enumerate(sorted(cal, key=lambda f: f["campeon"].nombre), 2):
            _celda(ws, r, 1, f["campeon"].nombre)
            _celda(ws, r, 2, "SI" if f["mismo_equipo"] else "NO")
            col = 3
            for st in ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"):
                _celda(ws, r, col, round(f["juego"][st]), "#,##0")
                _celda(ws, r, col + 1, round(f["app"][st]), "#,##0")
                L = get_column_letter
                _celda(ws, r, col + 2, "=%s%d-%s%d" % (L(col), r, L(col + 1), r), "#,##0")
                col += 3
        ws.freeze_panes = "C2"
        ws.cell(row=len(cal) + 3, column=1, value="«juego» = stats SIN artefactos que guarda RSL Helper (incluyen Gran "
                "Salón, guardianes, maestrías, bendición y empoderamiento). «app» = las que calcula la app sin artefactos. "
                "La diferencia se suma a cada campeón para que sus totales coincidan con el juego.").font = Font(name=F, italic=True)
    # ---- Mercy según RSL Helper
    rsl = extras.get("rsl")
    if rsl is not None and rsl.mercy:
        ws = wb.create_sheet("Mercy_RSLHelper")
        _cab(ws, 1, ["Contador (RSL Helper)", "Valor"], [36, 14])
        for r, (k, v) in enumerate(rsl.mercy, 2):
            _celda(ws, r, 1, k)
            _celda(ws, r, 2, int(v) if str(v).lstrip("-").isdigit() else v)
        ws.cell(row=len(rsl.mercy) + 3, column=1, value="Valores tal como los guarda RSL Helper en su archivo de "
                "configuración (ValueLeg/ValueEpic = contadores; LastHero = último campeón).").font = Font(name=F, italic=True)
    # ---- Recursos
    rec = extras.get("recursos")
    if rec:
        ws = wb.create_sheet("Recursos")
        _cab(ws, 1, ["Recurso", "Valor"], [50, 18])
        for r, (k, v) in enumerate(_aplanar(rec), 2):
            _celda(ws, r, 1, k)
            _celda(ws, r, 2, v, "#,##0" if isinstance(v, (int, float)) else None)
    return n_inv


def generar_excel(ruta, cuenta, conf, formaciones, equipamiento, extras=None):
    wb = Workbook()
    res = wb.active
    res.title = "Resumen"

    # ---------------- Referencias (hoja única de parámetros del informe)
    ref = wb.create_sheet("Referencias")
    _cab(ref, 1, ["Código", "Modo", "PREC mín.", "VEL mín.", "RES mín.", "Tamaño", "Bono zona PREC",
                  "Bono zona VEL", "Bono zona RES", "Fuente / nota"], [17, 34, 10, 10, 10, 8, 10, 10, 10, 80])
    fila_ref = {}
    for r, m in enumerate(conf.modos, 2):
        _celda(ref, r, 1, m["codigo"])
        _celda(ref, r, 2, m["nombre"])
        for col, k in ((3, "prec"), (4, "vel"), (5, "res"), (6, "tamano")):
            _celda(ref, r, col, m[k], "0", color="0000FF")
        if extras and m["codigo"] in (extras.get("fases_calc") or {}) and str(m.get("fuente", "")).startswith("Datos del juego"):
            _celda(ref, r, 3, '=IFERROR(INDEX(Fases_Calculadas!$H$5:$H$60,MATCH($A%d,Fases_Calculadas!$A$5:$A$60,0)),%d)'
                   % (r, m["prec"]), "0", color="008000")
        z = conf.bono_zona(m["codigo"])
        for col, k in ((7, "PREC"), (8, "VEL"), (9, "RES")):
            _celda(ref, r, col, z.get(k, 0), "0", color="0000FF")
        _celda(ref, r, 10, m["fuente"], color="595959")
        fila_ref[m["codigo"]] = r
    n_ref = len(conf.modos) + 1
    ref.cell(row=n_ref + 2, column=1, value="Texto azul = editable. Cambia aquí un mínimo y las columnas "
             "«Cumple» de Formaciones y Stats_Objetivo se recalculan solas. Bono zona = Gran Salón > Area Bonuses "
             "(se suma a las stats del campeón solo en ese modo).").font = Font(name=F, italic=True)
    ref.freeze_panes = "A2"
    R = "Referencias!$A$2:$A$%d" % n_ref

    def ref_col(col):
        return "Referencias!$%s$2:$%s$%d" % (col, col, n_ref)

    # ---------------- Campeones (hoja de referencia de stats)
    ws = wb.create_sheet("Campeones")
    cols = ["ID", "Campeón", "Facción", "Afinidad", "Rareza", "★", "Nivel", "HP", "ATQ", "DEF", "VEL", "RES",
            "PREC", "Prob. crít.", "Daño crít.", "Necesita PREC", "Escala con", "Índice de daño (relativo)",
            "Efectos (* = a todo el equipo/todos los enemigos)"]
    _cab(ws, 1, cols, [9, 24, 15, 9, 11, 5, 7, 9, 8, 8, 7, 7, 7, 9, 9, 9, 9, 11, 90])
    orden = sorted(cuenta.campeones, key=lambda c: -c.indice_danio)
    for r, c in enumerate(orden, 2):
        vals = [c.id, c.nombre, c.faccion, c.afinidad, c.rareza, c.estrellas, c.nivel,
                round(c.stats["HP"]), round(c.stats["ATQ"]), round(c.stats["DEF"]), round(c.stats["VEL"]),
                round(c.stats["RES"]), round(c.stats["PREC"]), round(c.stats["PCRIT"]), round(c.stats["DCRIT"]),
                "SI" if c.necesita_prec else "NO", c.escala_principal, round(c.indice_danio),
                " " + c.resumen_etiquetas() + ","]
        for col, v in enumerate(vals, 1):
            _celda(ws, r, col, v, "#,##0" if isinstance(v, (int, float)) and col >= 8 else None)
    n_c = len(orden) + 1
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:S%d" % n_c
    CID = "Campeones!$A$2:$A$%d" % n_c

    def camp(col_letra, celda_id):
        return "INDEX(Campeones!$%s$2:$%s$%d,MATCH(%s,%s,0))" % (col_letra, col_letra, n_c, celda_id, CID)

    # ---------------- Formaciones
    ws = wb.create_sheet("Formaciones")
    _cab(ws, 1, ["Código modo", "Formación", "Orden", "ID", "Campeón", "VEL actual", "PREC actual", "Necesita PREC",
                 "PREC mín.", "Cumple PREC", "VEL mín.", "Cumple VEL", "Efectos que aporta"],
         [16, 40, 7, 9, 24, 8, 8, 10, 9, 10, 9, 10, 80])
    r = 2
    for f in formaciones:
        m = f["modo"]
        for i, c in enumerate(f["equipo"], 1):
            _celda(ws, r, 1, m["codigo"])
            _celda(ws, r, 2, f["nombre"])
            _celda(ws, r, 3, i)
            _celda(ws, r, 4, c.id)
            _celda(ws, r, 5, "=" + camp("B", "$D%d" % r))
            _celda(ws, r, 6, "=" + camp("K", "$D%d" % r), "0")
            _celda(ws, r, 7, "=" + camp("M", "$D%d" % r), "0")
            _celda(ws, r, 8, "=" + camp("P", "$D%d" % r))
            _celda(ws, r, 9, "=INDEX(%s,MATCH($A%d,%s,0))" % (ref_col("C"), r, R), "0")
            _celda(ws, r, 10, '=IF(H%d="NO","—",IF(G%d+INDEX(%s,MATCH($A%d,%s,0))>=I%d,"SÍ","NO"))'
                   % (r, r, ref_col("G"), r, R, r))
            _celda(ws, r, 11, "=INDEX(%s,MATCH($A%d,%s,0))" % (ref_col("D"), r, R), "0")
            _celda(ws, r, 12, '=IF(K%d=0,"—",IF(F%d+INDEX(%s,MATCH($A%d,%s,0))>=K%d,"SÍ","NO"))'
                   % (r, r, ref_col("H"), r, R, r))
            rel = conf.reliquia(c.nombre, m["codigo"])
            _celda(ws, r, 13, ("[Reliquia: %s] " % rel["nombre"] if rel else "") + c.resumen_etiquetas())
            r += 1
        d = f["detalle"]
        _celda(ws, r, 2, "Puntuación %.1f · Daño x%.2f · Faltan: %s" % (
            d["total"], d["multiplicador"], "; ".join(d["faltan"]) or "nada"), bold=True, fill=SUB)
        for col in range(1, 14):
            ws.cell(row=r, column=col).fill = SUB
        r += 2
    ws.freeze_panes = "C2"
    for col in ("J", "L"):
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, r),
                                      CellIsRule(operator="equal", formula=['"SÍ"'], fill=VERDE))
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, r),
                                      CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))

    # ---------------- Equipamiento
    ws = wb.create_sheet("Equipamiento")
    _cab(ws, 1, ["Código modo", "Campeón", "Papel", "Ranura", "Set", "Principal", "Secundarias", "Rango/nivel",
                 "Origen"], [16, 24, 10, 11, 24, 14, 60, 10, 34])
    r = 2
    for e in equipamiento:
        if not e["cambia"]:
            continue
        for mv in e["movimientos"]:
            nset, prin, subs, rango = desc_artefacto(mv["artefacto"], cuenta)
            vals = [e["modo"]["codigo"], e["campeon"].nombre, "Atacante" if e["atacante"] else "Soporte",
                    RANURA_ES.get(mv["ranura"], mv["ranura"]), nset, prin, subs, rango, mv["origen"]]
            for col, v in enumerate(vals, 1):
                cc = _celda(ws, r, col, v)
                if col == 9 and v.startswith("quitar"):
                    cc.font = Font(name=F, color="C00000")
            r += 1
        r += 1
    ws.freeze_panes = "C2"

    # ---------------- Stats objetivo (antes / después, contra Referencias)
    ws = wb.create_sheet("Stats_Objetivo")
    _cab(ws, 1, ["Código modo", "Campeón", "ID", "Papel", "VEL actual", "VEL propuesta", "PREC actual",
                 "PREC propuesta", "RES propuesta", "Prob. crít. prop.", "Daño crít. prop.", "Índice daño actual",
                 "Índice daño propuesto", "Mejora daño", "PREC mín.", "Cumple PREC", "VEL mín.", "Cumple VEL",
                 "RES mín.", "Cumple RES", "Necesita PREC"],
         [16, 24, 9, 10, 9, 10, 9, 10, 10, 10, 10, 11, 11, 9, 9, 9, 9, 9, 9, 9, 9])
    for r, e in enumerate(equipamiento, 2):
        a, d, c = e["antes"], e["despues"], e["campeon"]
        vals = [e["modo"]["codigo"], c.nombre, c.id, "Atacante" if e["atacante"] else "Soporte",
                round(a["VEL"]), round(d["VEL"]), round(a["PREC"]), round(d["PREC"]), round(d["RES"]),
                round(d["PCRIT"]), round(d["DCRIT"]), round(e["danio_antes"]), round(e["danio_despues"])]
        for col, v in enumerate(vals, 1):
            _celda(ws, r, col, v, "#,##0" if col >= 5 else None)
        _celda(ws, r, 14, "=IF(L%d=0,0,M%d/L%d-1)" % (r, r, r), "0.0%")
        _celda(ws, r, 15, "=INDEX(%s,MATCH($A%d,%s,0))" % (ref_col("C"), r, R), "0")
        _celda(ws, r, 21, "=" + camp("P", "$C%d" % r))
        _celda(ws, r, 16, '=IF(U%d="NO","—",IF(H%d+INDEX(%s,MATCH($A%d,%s,0))>=O%d,"SÍ","NO"))'
               % (r, r, ref_col("G"), r, R, r))
        _celda(ws, r, 17, "=INDEX(%s,MATCH($A%d,%s,0))" % (ref_col("D"), r, R), "0")
        _celda(ws, r, 18, '=IF(Q%d=0,"—",IF(F%d+INDEX(%s,MATCH($A%d,%s,0))>=Q%d,"SÍ","NO"))'
               % (r, r, ref_col("H"), r, R, r))
        _celda(ws, r, 19, "=INDEX(%s,MATCH($A%d,%s,0))" % (ref_col("E"), r, R), "0")
        _celda(ws, r, 20, '=IF(S%d=0,"—",IF(I%d+INDEX(%s,MATCH($A%d,%s,0))>=S%d,"SÍ","NO"))'
               % (r, r, ref_col("I"), r, R, r))
    n_e = len(equipamiento) + 1
    for col in ("P", "R", "T"):
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, n_e),
                                      CellIsRule(operator="equal", formula=['"SÍ"'], fill=VERDE))
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, n_e),
                                      CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))
    ws.freeze_panes = "C2"

    # ---------------- Mejoras de tus equipos (sustituciones)
    fijos = [f for f in formaciones if f.get("fijo")]
    if fijos:
        ws = wb.create_sheet("Mejoras_Tus_Equipos")
        _cab(ws, 1, ["Formación", "Sale", "Entra", "Ganancia de puntuación", "Qué aporta el que entra",
                     "ID que entra", "Daño relativo del que entra"], [44, 22, 22, 12, 60, 9, 12])
        r = 2
        for f in fijos:
            subs = f.get("sustituciones") or []
            if not subs:
                _celda(ws, r, 1, f["nombre"])
                _celda(ws, r, 2, "Sin cambios que mejoren el equipo con tu roster actual", fill=VERDE)
                r += 1
            for x in subs:
                for col, v in enumerate([f["nombre"], x["sale"].nombre, x["entra"].nombre, round(x["ganancia"], 1),
                                         ", ".join(x["aporta"]) or "mejores stats/daño", x["entra"].id], 1):
                    _celda(ws, r, col, v, "0.0" if col == 4 else None)
                _celda(ws, r, 7, "=" + camp("R", "$F%d" % r), "#,##0")
                r += 1
            r += 1
        ws.freeze_panes = "B2"

    listado = getattr(cuenta, "listado_equipos", [])
    if listado:
        ws = wb.create_sheet("Equipos_Guardados")
        _cab(ws, 1, ["Fase (ID)", "Jefe", "Dificultad", "Modo asignado", "Campeones guardados"], [10, 30, 12, 18, 100])
        for r, x in enumerate(sorted(listado, key=lambda x: (x["modo"] == "", x["jefe"])), 2):
            for col, v in enumerate([x["fase"], x["jefe"], str(x["dificultad"]), x["modo"], ", ".join(x["campeones"])], 1):
                _celda(ws, r, col, v)

    # ---------------- Grim Forest
    grim = [f for f in formaciones if f.get("jefes") is not None]
    if grim:
        ws = wb.create_sheet("GrimForest")
        _cab(ws, 1, ["Jefe", "Necesita", "¿Cubierto?", "Campeones del mazo que lo aportan", "Fuente / nota"],
             [32, 30, 11, 50, 80])
        for r, j in enumerate(grim[0]["jefes"], 2):
            for col, v in enumerate([j["jefe"], j["necesita"], "SÍ" if j["cubierto"] else "NO", j["quien"],
                                     j["nota"]], 1):
                _celda(ws, r, col, v, fill=(VERDE if j["cubierto"] else ROJO) if col == 3 else None)

    # ---------------- Huecos de la cuenta
    ws = wb.create_sheet("Huecos")
    _cab(ws, 1, ["Efecto", "Descripción", "Nº de campeones que lo tienen", "Mejores portadores"], [18, 34, 14, 70])
    for r, (et, desc) in enumerate(sorted(DESCRIPCION_ETIQUETA.items()), 2):
        port = [c for c in orden if et in c.etiquetas]
        _celda(ws, r, 1, et)
        _celda(ws, r, 2, desc)
        _celda(ws, r, 3, ('=COUNTIF(Campeones!$S$2:$S$%d,"* "&A%d&",*")+COUNTIF(Campeones!$S$2:$S$%d,"* "&A%d&"~*,*")'
               % (n_c, r, n_c, r)), "0")
        _celda(ws, r, 4, ", ".join(c.nombre for c in port[:6]))
    ws.cell(row=len(DESCRIPCION_ETIQUETA) + 3, column=1,
            value="El recuento se calcula con fórmulas sobre la columna de efectos de la hoja Campeones.").font = Font(name=F, italic=True)

    n_inv = _hojas_extra(wb, cuenta, extras)

    # ---------------- Resumen
    res.column_dimensions["A"].width = 44
    res.column_dimensions["B"].width = 16
    res.column_dimensions["C"].width = 70
    cta = cuenta.raw.get("_cuenta") or {}
    _celda(res, 1, 1, "Optimizador RAID — informe de la cuenta", bold=True)
    res.cell(row=1, column=1).font = Font(name=F, bold=True, size=14)
    filas = [("Cuenta", cta.get("name", "")), ("Datos extraídos", cuenta.raw.get("_extraido", "")),
             ("Informe generado", datetime.now().strftime("%Y-%m-%d %H:%M")),
             ("Campeones analizados", "=COUNTA(Campeones!$A$2:$A$%d)" % n_c),
             ("Artefactos en la cuenta", len(cuenta.artefactos)),
             ("Campeones con cambios de equipo", sum(1 for e in equipamiento if e["cambia"]))]
    if extras:
        filas += [("Cambios desde la última foto", "=MAX(0,COUNTA(Cambios!$A$2:$A$5000))"),
                  ("Artefactos: proponer VENDER", '=COUNTIF(Artefactos_Revision!$I$2:$I$%d,"VENDER")' % max(2, n_inv)),
                  ("Artefactos: proponer MEJORAR", '=COUNTIF(Artefactos_Revision!$I$2:$I$%d,"MEJORAR")' % max(2, n_inv)),
                  ("Último daño registrado en Hydra", '=IFERROR(LOOKUP(2,1/(Historial_Danio!$B$2:$B$5000="Hydra"),'
                                                     'Historial_Danio!$C$2:$C$5000),"—")')]
    for i, (k, v) in enumerate(filas, 3):
        _celda(res, i, 1, k, bold=True)
        _celda(res, i, 2, v)
    r = len(filas) + 5
    _cab(res, r, ["Formación", "Puntuación", "Qué falta"])
    for f in formaciones:
        r += 1
        _celda(res, r, 1, f["nombre"])
        _celda(res, r, 2, round(f["detalle"]["total"], 1), "0.0")
        _celda(res, r, 3, "; ".join(f["detalle"]["faltan"]) or "—",
               fill=ROJO if f["detalle"]["faltan"] else VERDE)
    r += 2
    notas = [
        "Cómo leerlo: «Formaciones» = equipos propuestos; «Equipamiento» = artefactos a mover; «Stats_Objetivo» = "
        "stats antes y después contra los mínimos de «Referencias».",
        "Stats = base + artefactos + sets + Gran Salón + guardianes + reliquias; con RSL Helper se ajustan además a "
        "las del juego (maestrías, bendiciones, empoderamiento). El aura del líder no se aplica.",
        "El índice de daño es relativo (para comparar campeones y propuestas), no una cifra de daño real.",
    ]
    for n in notas:
        c = res.cell(row=r, column=1, value=n)
        c.font = Font(name=F, italic=True)
        res.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
        c.alignment = Alignment(wrap_text=True)
        res.row_dimensions[r].height = 30
        r += 1
    wb.save(ruta)


# ----------------------------------------------------------------------------
# HTML para el móvil
# ----------------------------------------------------------------------------
CSS = """
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#12151c;
color:#e8e8ea;font-size:15px}header{padding:16px;background:#1b2130;position:sticky;top:0;z-index:2}
h1{font-size:18px;margin:0}small{color:#9aa3b5}main{padding:10px}input{width:100%;padding:10px;border-radius:8px;
border:1px solid #333b4d;background:#0d1016;color:#fff;margin-top:8px;font-size:15px}
details{background:#1b2130;border-radius:10px;margin:8px 0;overflow:hidden}summary{padding:12px 14px;cursor:pointer;
font-weight:600;list-style:none}summary::after{content:'▾';float:right;color:#7d879c}details[open] summary::after{content:'▴'}
.c{padding:0 12px 12px}.h{display:flex;justify-content:space-between;align-items:center;padding:8px;
border-radius:8px;background:#242b3c;margin:6px 0}.n{font-weight:600}.s{font-size:12px;color:#aab3c5}
.tag{display:inline-block;font-size:11px;padding:2px 6px;border-radius:6px;background:#2f3a52;margin:2px}
.ok{color:#7ee2a0}.no{color:#ff8f8f}.falta{background:#3a1f25;color:#ffb3b3;padding:8px;border-radius:8px;
margin:6px 0;font-size:13px}.mv{font-size:13px;padding:6px 8px;border-left:3px solid #5b7cfa;margin:4px 0;
background:#20273a}.q{color:#ff9f6b}table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:4px;
border-bottom:1px solid #2a3245;text-align:left}
"""


def generar_html(ruta, cuenta, conf, formaciones, equipamiento, extras=None):
    e = html.escape
    cta = cuenta.raw.get("_cuenta") or {}
    equip_por = {}
    for x in equipamiento:
        equip_por.setdefault(x["campeon"].id, x)
    partes = ["<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>",
              "<meta name='viewport' content='width=device-width,initial-scale=1'>",
              "<title>Optimizador RAID</title><style>%s</style></head><body>" % CSS,
              "<header><h1>Optimizador RAID · %s</h1><small>Datos del %s · informe %s · stats con bonos de zona</small>"
              "<input id='q' placeholder='Buscar campeón o modo…' oninput='f()'></header><main>" % (
                  e(str(cta.get("name", ""))), e(str(cuenta.raw.get("_extraido", ""))),
                  datetime.now().strftime("%d/%m/%Y %H:%M"))]
    for fo in formaciones:
        d = fo["detalle"]
        m = fo["modo"]
        partes.append("<details class='blk'><summary>%s <small>(%.0f pts)</small></summary><div class='c'>" % (
            e(fo["nombre"]), d["total"]))
        if d["faltan"]:
            partes.append("<div class='falta'>Falta: %s</div>" % e("; ".join(d["faltan"])))
        for i, c in enumerate(fo["equipo"], 1):
            x = equip_por.get(c.id)
            st = conf.stats_en_zona(c, m["codigo"], x["despues"] if x and x["cambia"] else c.stats)
            chk = []
            if c.necesita_prec and m["prec"]:
                ok = st["PREC"] >= m["prec"]
                chk.append("<span class='%s'>PREC %d/%d</span>" % ("ok" if ok else "no", st["PREC"], m["prec"]))
            if m["vel"]:
                ok = st["VEL"] >= m["vel"]
                chk.append("<span class='%s'>VEL %d/%d</span>" % ("ok" if ok else "no", st["VEL"], m["vel"]))
            partes.append("<div class='h'><div><div class='n'>%d. %s</div><div class='s'>VEL %d · PREC %d · RES %d"
                          " · CR %d%% · CD %d%%</div><div>%s</div></div><div class='s'>%s</div></div>" % (
                              i, e(c.nombre) + (" <span class='tag'>%s</span>" % e(conf.reliquia(c.nombre, m["codigo"])["nombre"])
                                                if conf.reliquia(c.nombre, m["codigo"]) else ""), st["VEL"], st["PREC"], st["RES"], st["PCRIT"], st["DCRIT"],
                              "".join("<span class='tag'>%s</span>" % e(t) for t in sorted(c.etiquetas)),
                              " ".join(chk)))
            if x and x["cambia"] and x["modo"]["codigo"] == m["codigo"]:
                for mv in x["movimientos"]:
                    if mv["origen"] == "ya lo lleva":
                        continue
                    nset, prin, subs, rango = desc_artefacto(mv["artefacto"], cuenta)
                    partes.append("<div class='mv'><b>%s</b>: %s · %s · %s <br><small>%s</small> <span class='%s'>"
                                  "%s</span></div>" % (e(RANURA_ES.get(mv["ranura"], mv["ranura"])), e(nset), e(prin),
                                                       e(rango), e(subs), "q" if mv["origen"].startswith("quitar") else "s",
                                                       e(mv["origen"])))
        if fo.get("sustituciones"):
            partes.append("<div class='s' style='margin-top:8px'><b>Cambios que suben la puntuación:</b></div>")
            for x in fo["sustituciones"]:
                partes.append("<div class='mv'>Sale <b>%s</b> → entra <b>%s</b> (+%.1f)<br><small>%s</small></div>" % (
                    e(x["sale"].nombre), e(x["entra"].nombre), x["ganancia"], e(", ".join(x["aporta"]))))
        if fo.get("jefes"):
            partes.append("<table><tr><th>Jefe</th><th>Necesita</th><th></th></tr>")
            for j in fo["jefes"]:
                partes.append("<tr><td>%s</td><td>%s</td><td class='%s'>%s</td></tr>" % (
                    e(j["jefe"]), e(j["necesita"]), "ok" if j["cubierto"] else "no",
                    "✔ " + e(j["quien"]) if j["cubierto"] else "✘"))
            partes.append("</table>")
        partes.append("</div></details>")
    if extras:
        cam = extras.get("cambios") or []
        partes.append("<details class='blk'><summary>Cambios desde la última vez (%d)</summary><div class='c'>" % len(cam))
        for c in cam[:60]:
            partes.append("<div class='mv'><b>%s</b> %s<br><small>%s</small></div>" % (
                e(c["tipo"]), e(c["campeon"]), e(c["detalle"])))
        partes.append("</div></details>")
        hist = [h for h in (extras.get("danio") or [])]
        partes.append("<details class='blk'><summary>Historial de daño</summary><div class='c'><table>"
                      "<tr><th>Fecha</th><th>Modo</th><th>Daño</th></tr>")
        for h in hist[-30:][::-1]:
            partes.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                e(str(h["fecha"])[:16]), e(h["modo"]), "{:,}".format(int(h["danio"])).replace(",", ".")))
        partes.append("</table></div></details>")
        partes.append("<details class='blk'><summary>Mercy de fragmentos</summary><div class='c'><table>"
                      "<tr><th>Fragmento</th><th>Rareza</th><th>Tiradas</th><th>Activa en</th></tr>")
        for m in extras.get("mercy") or []:
            partes.append("<tr><td>%s (%s)</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                e(str(m["fragmento"])), m["cantidad"], e(str(m["rareza"])), m["tiradas"],
                "" if m["umbral"] is None else int(m["umbral"])))
        partes.append("</table></div></details>")
        lim = extras.get("limpieza") or []
        aprob = [f for f in lim if f[6] == "SI" and f[7] is None]
        pend = [f for f in lim if not f[6] and f[7] is None]
        partes.append("<details class='blk'><summary>Limpieza: %d aprobados por vender · %d por revisar</summary>"
                      "<div class='c'><p class='s'>Lo aprobado en limpieza.xlsx, para venderlo tú en el juego:</p>"
                      % (len(aprob), len(pend)))
        for f in aprob[:80]:
            partes.append("<div class='mv'><b>%s</b> %s<br><small>%s</small></div>" % (e(f[1]), e(str(f[2])), e(str(f[3]))))
        partes.append("</div></details>")
        inv = extras.get("inventario") or []
        cuenta_dec = {k: sum(1 for x in inv if x["decision"] == k) for k in ("VENDER", "MEJORAR", "GUARDAR")}
        partes.append("<details class='blk'><summary>Inventario: %d vender · %d mejorar</summary><div class='c'>" % (
            cuenta_dec["VENDER"], cuenta_dec["MEJORAR"]))
        for x in [x for x in inv if x["decision"] == "MEJORAR"][:40]:
            nset, prin, subs, rango = desc_artefacto(x["artefacto"], cuenta)
            partes.append("<div class='mv'><b>%s</b> %s · %s · %s<br><small>%s</small></div>" % (
                e(RANURA_ES.get(x["ranura"], x["ranura"])), e(nset), e(prin), e(rango), e(subs)))
        partes.append("<p class='s'>La lista completa está en el Excel (hoja Artefactos_Revision).</p></div></details>")
    partes.append("<details class='blk'><summary>Mínimos de cada modo</summary><div class='c'><table>"
                  "<tr><th>Modo</th><th>PREC</th><th>VEL</th><th>RES</th></tr>")
    for m in conf.modos:
        if m["activo"]:
            partes.append("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td></tr>" % (
                e(m["nombre"]), m["prec"], m["vel"], m["res"]))
    partes.append("</table><p class='s'>Valores de tu configuracion.xlsx. Las stats incluyen Gran Salón, zona, guardianes y reliquias; con RSL Helper, también maestrías y bendiciones.</p></div></details>")
    partes.append("</main><script>function f(){var q=document.getElementById('q').value.toLowerCase();"
                  "document.querySelectorAll('.blk').forEach(function(b){var t=b.textContent.toLowerCase();"
                  "b.style.display=t.indexOf(q)>-1?'':'none';if(q)b.open=true;});}</script></body></html>")
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("".join(partes))

"""Generación del informe: Excel con referencias cruzadas + HTML para el móvil."""
from copy import copy
import html
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule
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


_ESTILOS = {}   # (libro, formato, negrita, color, relleno) -> estilo ya registrado en ese libro


def _celda(ws, r, col, v, fmt=None, bold=False, color=None, fill=None):
    # openpyxl busca y registra el estilo en cada asignación (lo más lento del informe); el mismo estilo se
    # registra una vez por libro y luego se copia, con un resultado idéntico
    c = ws.cell(row=r, column=col, value=v)
    clave = (id(ws.parent), fmt, bold, color, id(fill))
    guardado = _ESTILOS.get(clave)
    if guardado is not None and guardado[1] is ws.parent and guardado[2] is fill:
        c._style = copy(guardado[0])
        return c
    c.font = Font(name=F, bold=bold, color=color)
    c.border = BORDE
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    _ESTILOS[clave] = (copy(c._style), ws.parent, fill)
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
        nombre_set = ((nombre_set + " · ") if info else "") + "Accesorio" + (
            " (%s)" % a.get("requiredFraction") if a.get("requiredFraction") else "")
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
    _cab(ws, 1, ["Fecha", "Fase", "Modo de la app", "Resultado", "Daño", "Turnos del equipo",
                 "Variación vs. la anterior en esa fase", "Equipo usado"], [19, 58, 16, 10, 16, 9, 14, 90])
    for r, h in enumerate(hist, 2):
        _celda(ws, r, 1, h["fecha"])
        _celda(ws, r, 2, h["modo"])
        _celda(ws, r, 3, h.get("codigo") or "")
        _celda(ws, r, 4, h.get("resultado") or "")
        _celda(ws, r, 5, h["danio"], "#,##0")
        _celda(ws, r, 6, h.get("turnos"))
        if r > 2:
            _celda(ws, r, 7, '=IFERROR(E%d/LOOKUP(2,1/(B$2:B%d=B%d),E$2:E%d)-1,"")' % (r, r - 1, r, r - 1), "0.0%")
        _celda(ws, r, 8, h.get("equipos", ""))
    if not hist:
        _celda(ws, 2, 1, "Aún no hay batallas grabadas: activa la grabación de batallas en RSL Helper, juega y vuelve "
                         "a ejecutar la app.")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = "A1:H%d" % max(2, len(hist) + 1)
    # ---- Stats reales en combate y libros (de las batallas grabadas)
    bats = [b for b in (cuenta.raw.get("_batallas_rsl") or []) if b.get("equipo")]
    if bats:
        dj = extras.get("datos_juego")
        nombres = {h["id"]: h.get("name") for h in cuenta.raw.get("heroes", [])}
        ws = wb.create_sheet("Batallas_Stats")
        _cab(ws, 1, ["Fecha", "Fase", "Campeón", "HP", "ATQ", "DEF", "VEL", "RES", "PREC", "Prob. crít.", "Daño crít.",
                     "PREC necesaria en la fase", "PREC suficiente", "Habilidades sin libros de enfriamiento"],
             [19, 50, 24, 10, 8, 8, 7, 7, 7, 8, 8, 12, 10, 50])
        r = 2
        vistos = set()
        for b in sorted(bats, key=lambda x: str(x.get("StartedAt") or ""), reverse=True):
            fase = b.get("StageId")
            nec = None
            if dj is not None:
                rf = dj.resumen_fase(int(fase), "") if fase else None
                nec = rf["prec_necesaria"] if rf else None
            for h in b["equipo"]:
                clave = (fase, h["id"])
                if clave in vistos or not h.get("stats"):
                    continue
                vistos.add(clave)
                st = h["stats"]
                sin_libros = []
                for x in h.get("habilidades") or []:
                    tipo = cuenta.tipos_hab.get(int(x.get("tipo") or 0)) or {}
                    red = sum(1 for u in tipo.get("upgrades") or [] if str(u.get("type")) == "3")
                    if x.get("cd_base") and x.get("cd_real") is not None and red and \
                            x["cd_real"] > x["cd_base"] - red:
                        sin_libros.append("%s (enfría %d, con libros %d)" % (
                            texto(tipo.get("name")) or x["tipo"], x["cd_real"], x["cd_base"] - red))
                vals = [str(b.get("StartedAt") or "").replace("T", " ")[:19], b.get("fase_nombre") or fase,
                        nombres.get(h["id"], h["tipo"]), st.get("HP"), st.get("ATQ"), st.get("DEF"), st.get("VEL"),
                        st.get("RES"), st.get("PREC"), st.get("PCRIT"), st.get("DCRIT"), nec]
                for col, v in enumerate(vals, 1):
                    _celda(ws, r, col, v, "#,##0" if 4 <= col <= 12 else None, color="0000FF" if col == 12 else None)
                _celda(ws, r, 13, '=IF(L%d="","—",IF(I%d>=L%d,"SÍ","NO"))' % (r, r, r))
                _celda(ws, r, 14, "; ".join(sin_libros) or "—")
                r += 1
        ws.conditional_formatting.add("M2:M%d" % max(2, r), CellIsRule(operator="equal", formula=['"SÍ"'], fill=VERDE))
        ws.conditional_formatting.add("M2:M%d" % max(2, r), CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))
        ws.cell(row=r + 1, column=1, value="Stats reales al empezar el combate (incluyen zona, reliquia, aura y pasivas), "
                "grabadas por RSL Helper. La PREC necesaria (texto azul, editable) es la RES máxima de la fase + 25. "
                "«Sin libros»: la habilidad enfría más de lo que enfriaría con todos los libros.").font = \
            Font(name=F, italic=True, color="666666")
        ws.freeze_panes = "D2"
        ws.auto_filter.ref = "A1:N%d" % max(2, r - 1)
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
    # ---- Afinado (de la última batalla grabada de cada modo)
    afin = extras.get("afinado") or {}
    if afin:
        ws = wb.create_sheet("Afinado")
        _cab(ws, 1, ["Modo", "Batalla", "Campeón", "Turnos por turno del jefe", "Mín.", "Máx.",
                     "Ataques del jefe con protección", "Golpeado sin protección"], [22, 17, 26, 12, 7, 7, 12, 12])
        r = 2
        for cod in sorted(afin):
            a = afin[cod]
            for c in a["campeones"]:
                for col, v in enumerate([cod, a["fecha"], c["campeon"], c["turnos_por_turno_jefe"], c["min"], c["max"],
                                         c["ataques_protegido"], c["ataques_sin_proteccion"]], 1):
                    _celda(ws, r, col, v)
                r += 1
            for t in a["texto"][-3:]:
                _celda(ws, r, 1, cod)
                _celda(ws, r, 3, t)
                r += 1
            r += 1
        _celda(ws, r, 1, "Datos reales del registro de RSL Helper de tu última batalla de cada modo (las batallas rápidas "
                         "no se graban). En un equipo inmortal de Clan Boss nadie debería ser golpeado sin protección.")

    # ---- Mercy
    ws = wb.create_sheet("Mercy")
    _cab(ws, 1, ["Fragmento", "Contador RSL Helper", "Rareza", "Tiradas sin esa rareza", "Activa a partir de",
                 "Prob. base %", "Incremento % por tirada", "Prob. actual %", "Tiradas hasta activar",
                 "Garantizado en la tirada", "Faltan para el garantizado", "Contadas por RSL Helper",
                 "Anotadas en el móvil", "Nota"],
         [12, 26, 11, 12, 12, 10, 12, 12, 12, 13, 13, 12, 12, 60])
    for r, m in enumerate(extras.get("mercy") or [], 2):
        for col, v in enumerate([m["fragmento"], m["clave"], m["rareza"], m["tiradas"], m["umbral"], m["base"],
                                 m["incremento"]], 1):
            _celda(ws, r, col, v, color="0000FF" if col in (5, 6, 7) else None)
        _celda(ws, r, 8, '=IF(OR(E%d="",G%d=""),F%d,IF(D%d>E%d,MIN(100,F%d+(D%d-E%d)*G%d),F%d))'
               % (r, r, r, r, r, r, r, r, r, r), "0.0")
        _celda(ws, r, 9, '=IF(E%d="","",MAX(0,E%d-D%d))' % (r, r, r), "0")
        _celda(ws, r, 10, '=IF(OR(E%d="",F%d="",G%d=""),"",E%d+ROUNDUP((100-F%d)/G%d,0))' % (r, r, r, r, r, r), "0")
        _celda(ws, r, 11, '=IF(J%d="","",MAX(0,J%d-D%d))' % (r, r, r), "0")
        _celda(ws, r, 12, m.get("rsl", m["tiradas"]))
        _celda(ws, r, 13, m.get("ajuste_movil") or 0)
        _celda(ws, r, 14, m.get("nota_movil") or "")
    if not extras.get("mercy"):
        _celda(ws, 2, 1, "RSL Helper no tiene contadores de mercy para esta cuenta (sección MercySystem de su .ini).")
    ws.cell(row=len(extras.get("mercy") or []) + 3, column=1,
            value="Tiradas: contadores de mercy de RSL Helper más lo que anotaste en el móvil (RSL Helper no cuenta lo que abres sin él). Umbral, prob. base e incremento: hoja Mercy de tu "
                  "configuración (texto azul = editable aquí también). Vacío = sin regla de mercy conocida.").font = \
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
        _cab(ws, 1, ["Reliquia", "Rareza", "Stat 1 (nv 0)", "Stat 2 (nv 9)", "Stat 3 (nv 15)", "Huecos de piedra (forma)",
                     "Stats a nivel 9", "Stats a nivel 15", "Habilidad"], [26, 8, 11, 11, 11, 10, 24, 30, 100])
        for r, x in enumerate(sorted(dj.catalogo_reliquias(), key=lambda x: x["nombre"]), 2):
            st = x["stats"] + [""] * 3
            n9 = dj.bonos_reliquia(x["nombre"], 9) or {}
            n15 = dj.bonos_reliquia(x["nombre"], 15) or {}
            fmt = lambda b: ", ".join("%s +%d%s" % (k, round(v), "%" if k in ("PCRIT", "DCRIT") else "") for k, v in b.items())
            for col, v in enumerate([x["nombre"], x["rareza"], st[0], st[1], st[2], x.get("formas_huecos") or x["huecos"], fmt(n9), fmt(n15),
                                     x["descripcion"]], 1):
                _celda(ws, r, col, v)
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = "A1:I%d" % (len(dj.catalogo_reliquias()) + 1)
        ws = wb.create_sheet("Catalogo_Piedras")
        _cab(ws, 1, ["Piedra", "Rareza", "Efecto", "Forma"], [26, 8, 110, 12])
        vistas = set()
        r = 2
        for x in sorted(dj.catalogo_piedras(), key=lambda x: (x["nombre"], -int(x["rareza"] or 0))):
            if x["nombre"] in vistas:  # mismo nombre en varias rarezas: basta una fila para buscar el efecto
                continue
            vistas.add(x["nombre"])
            for col, v in enumerate([x["nombre"], x["rareza"], x["descripcion"], x["forma"]], 1):
                _celda(ws, r, col, v)
            r += 1
        ws.freeze_panes = "B2"

    # ---- Calibración con stats del juego (RSL Helper)
    cal = extras.get("calibracion") or []
    if cal:
        ws = wb.create_sheet("Calibracion")
        cab = ["Campeón", "Dato de RSL Helper"]
        for st in ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"):
            cab += ["%s juego" % st, "%s app" % st, "%s dif." % st]
        _cab(ws, 1, cab, [24, 22] + [9] * 24)
        for r, f in enumerate(sorted(cal, key=lambda f: f["campeon"].nombre), 2):
            _celda(ws, r, 1, f["campeon"].nombre)
            _celda(ws, r, 2, f.get("modo") or ("SI" if f["mismo_equipo"] else "NO"),
                   fill=None if f["mismo_equipo"] else ROJO)
            col = 3
            for st in ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT"):
                _celda(ws, r, col, round(f["juego"][st]), "#,##0")
                _celda(ws, r, col + 1, round(f["app"][st]), "#,##0")
                L = get_column_letter
                _celda(ws, r, col + 2, "=%s%d-%s%d" % (L(col), r, L(col + 1), r), "#,##0")
                col += 3
        ws.freeze_panes = "C2"
        ws.cell(row=len(cal) + 3, column=1, value="«juego» = stats que guarda RSL Helper: unas veces el total de la ficha "
                "(con equipo y reliquia) y otras sin equipo; la app detecta cuál por la velocidad y compara con su cálculo "
                "equivalente («app»). La diferencia se suma al campeón. En rojo: dato de RSL Helper desactualizado (el "
                "equipo ha cambiado desde que lo leyó): abre ese campeón con RSL Helper activo para que lo actualice.").font = Font(name=F, italic=True)
    _hojas_progreso(wb, cuenta, extras)
    _hoja_reliquias_vistas(wb, extras)
    _hoja_piedras_libres(wb, extras)
    _hoja_cofres(wb, cuenta, extras)
    _hoja_duplicados(wb, cuenta)
    _hoja_datos_juego(wb, cuenta)
    _hoja_quimera(wb, extras)
    _hoja_campo_pruebas(wb, extras)
    _hoja_objetivos(wb, extras)
    _hoja_construir(wb, cuenta, extras)
    _hoja_subir_danio(wb, cuenta, extras)
    _hoja_arena(wb, extras)
    _hoja_equipos_rsl(wb, cuenta)
    return n_inv


def _hoja_datos_juego(wb, cuenta):
    """Campeones de la cuenta que no están en los datos del juego de RSL Helper (rslSim.dat)."""
    from .campeones_extra import CAMPEONES
    filas = [h for h in cuenta.raw.get("heroes") or [] if h.get("_datos_juego")]
    rebal = [c for c in cuenta.campeones if getattr(c, "rebalanceo", None)]
    sets_c = getattr(cuenta, "sets_corregidos", [])
    if not filas and not rebal and not sets_c:
        return
    ws = wb.create_sheet("Datos_Juego")
    fecha = cuenta.raw.get("_datos_juego_fecha") or "?"
    ws.cell(row=1, column=1, value="Datos del juego de RSL Helper (rslSim.dat) del %s: estos campeones son posteriores "
            "y RSL Helper no trae sus habilidades. La app añade las de los más importantes (raidopt/campeones_extra.py, "
            "fuentes gestal.gg, ayumilove.net y hellhades.com); los demás no se evalúan en ningún modo." % fecha
            ).font = Font(name=F, bold=True)
    _cab(ws, 3, ["Campeón", "Rareza", "★", "Nivel", "Datos", "Qué significa"], [30, 11, 5, 7, 26, 90])
    filas.sort(key=lambda h: (h.get("_datos_juego") != "faltan", -(h.get("level") or 0), h.get("name") or ""))
    vistos, r = set(), 4
    for h in filas:
        clave = (h.get("name"), h.get("level"), h.get("grade"))
        if clave in vistos:
            continue
        vistos.add(clave)
        extra = h.get("_datos_juego") == "extra"
        nota = CAMPEONES.get(h.get("name"), {}).get("nota", "")
        _celda(ws, r, 1, h.get("name"))
        _celda(ws, r, 2, h.get("rarity"))
        _celda(ws, r, 3, int(str(h.get("grade") or "0").replace("Stars", "") or 0))
        _celda(ws, r, 4, h.get("level"))
        _celda(ws, r, 5, "Añadidos por la app" if extra else "Sin habilidades", fill=VERDE if extra else ROJO)
        _celda(ws, r, 6, ("Se evalúa con habilidades escritas a mano y stats base calculadas con el total de RSL "
                          "Helper (aproximadas; la calibración las ajusta). " + nota) if extra else
               "No se propone en ningún equipo hasta que RSL Helper actualice sus datos o se añada a campeones_extra.py")
        r += 1
    if rebal:
        r += 1
        ws.cell(row=r, column=1, value="Campeones con habilidades cambiadas por el juego DESPUÉS de esos datos (notas de "
                "parche oficiales): la app tiene sus habilidades antiguas, así que no los propone y avisa si están en "
                "tus equipos").font = Font(name=F, bold=True)
        r += 1
        _cab(ws, r, ["Campeón", "Rareza", "★", "Nivel", "Cambio", "Qué significa"], [30, 11, 5, 7, 26, 90])
        r += 1
        vistos = set()
        for c in sorted(rebal, key=lambda c: (c.rebalanceo[1], c.nombre)):
            if c.nombre in vistos:
                continue
            vistos.add(c.nombre)
            _celda(ws, r, 1, c.nombre)
            _celda(ws, r, 2, c.rareza)
            _celda(ws, r, 3, c.raw.get("grade") and int(str(c.raw.get("grade")).replace("Stars", "") or 0))
            _celda(ws, r, 4, c.nivel)
            _celda(ws, r, 5, "Rebalanceo %s (%s)" % c.rebalanceo, fill=ROJO)
            _celda(ws, r, 6, "Sus habilidades en la app son las anteriores al cambio. No se propone en equipos nuevos; "
                             "en tus equipos se analiza con aviso. Se corrige solo cuando RSL Helper actualice sus datos")
            r += 1
    if sets_c:
        r += 1
        ws.cell(row=r, column=1, value="Sets corregidos por la app (cambiaron en el juego después de esos datos): "
                + ", ".join(sets_c) + " — ahora variables de 1 a 9 piezas (parche 11.30)").font = Font(name=F, bold=True)
    ws.freeze_panes = "A4"


def _hoja_equipos_rsl(wb, cuenta):
    """Equipos guardados en RSL Helper y para qué los usa la app."""
    lst = getattr(cuenta, "equipos_rsl", [])
    if not lst:
        return
    ws = wb.create_sheet("Equipos_RSLHelper")
    _cab(ws, 1, ["Equipo guardado", "Modo de la app", "¿Tu equipo de ese modo?", "Campeones", "Piezas que ya no llevan"],
         [28, 20, 20, 80, 14])
    for r, e in enumerate(lst, 2):
        _celda(ws, r, 1, e["nombre"])
        _celda(ws, r, 2, e["modo"] or "(ninguno: ponle de nombre el código del modo, p. ej. HYDRA_PESADILLA)")
        _celda(ws, r, 3, "SÍ" if e["usado"] else ("NO: ya tienes equipo fijo" if e["modo"] else "NO"))
        _celda(ws, r, 4, ", ".join(e["campeones"]))
        _celda(ws, r, 5, e["piezas_cambiadas"], fill=ROJO if e["piezas_cambiadas"] else None)


def _hoja_arena(wb, extras):
    """Historial de Arena (batallas grabadas por RSL Helper; la app las acumula porque RSL Helper solo guarda 20)."""
    def zona(h):
        return (h.get("zona") or str(h.get("modo") or "").split(" · ")[0])
    hist = [h for h in extras.get("danio") or [] if zona(h) in ("Arena", "LiveArena", "TagArena")]
    if not hist:
        return

    def res(h):   # RSL Helper: win = victoria, teamDead = derrota; otro valor (p. ej. «finished») = sin resultado
        r = str(h.get("resultado") or "").lower()
        return "V" if r == "win" else ("D" if r == "teamdead" else "?")
    ws = wb.create_sheet("Arena")
    con = [h for h in hist if res(h) != "?"]
    gan = sum(1 for h in con if res(h) == "V")
    ws.cell(row=1, column=1, value="Arena: %d batallas grabadas, %d con resultado · %d ganadas (%.0f %%). Solo las que "
            "registró RSL Helper (registro de batallas activado); la app las guarda porque RSL Helper solo conserva 20" % (
                len(hist), len(con), gan, 100.0 * gan / len(con) if con else 0)).font = Font(name=F, bold=True)
    _cab(ws, 3, ["Arena", "Tu equipo", "Victorias", "Derrotas", "% victorias", "Rivales con los que más pierdes"],
         [12, 60, 10, 10, 11, 70])
    por_eq = {}
    for h in con:
        por_eq.setdefault((zona(h), h.get("equipos") or "(equipo no registrado)"), []).append(h)
    r = 4
    for (z, eq), lst in sorted(por_eq.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
        cont = {}
        for h in lst:
            if res(h) == "D":
                for n in str(h.get("rivales") or "").split(", "):
                    if n:
                        cont[n] = cont.get(n, 0) + 1
        _celda(ws, r, 1, {"Arena": "Clásica", "LiveArena": "En vivo", "TagArena": "Por equipos"}.get(z, z))
        _celda(ws, r, 2, eq)
        _celda(ws, r, 3, sum(1 for h in lst if res(h) == "V"))
        _celda(ws, r, 4, sum(1 for h in lst if res(h) == "D"))
        _celda(ws, r, 5, "=IF(C%d+D%d=0,0,C%d/(C%d+D%d))" % (r, r, r, r, r), "0%")
        _celda(ws, r, 6, ", ".join("%s (%d)" % kv for kv in sorted(cont.items(), key=lambda kv: -kv[1])[:6])
               or ("—" if any(res(h) == "D" for h in lst) else "sin derrotas"))
        r += 1
    r += 1
    _cab(ws, r, ["Fecha", "Arena", "Resultado", "Turnos", "Tu equipo", "Rivales"], [19, 12, 12, 8, 60, 70])
    r += 1
    for h in sorted(hist, key=lambda h: h.get("fecha") or "", reverse=True):
        x = res(h)
        _celda(ws, r, 1, h.get("fecha"))
        _celda(ws, r, 2, {"Arena": "Clásica", "LiveArena": "En vivo", "TagArena": "Por equipos"}.get(zona(h), zona(h)))
        _celda(ws, r, 3, {"V": "Victoria", "D": "Derrota"}.get(x, "Sin resultado"),
               fill=VERDE if x == "V" else (ROJO if x == "D" else None))
        _celda(ws, r, 4, h.get("turnos"))
        _celda(ws, r, 5, h.get("equipos") or "(no registrado)")
        _celda(ws, r, 6, h.get("rivales") or "(no registrado)")
        r += 1
    ws.freeze_panes = "A4"


def _hoja_quimera(wb, extras):
    """Logros (Trials) de Quimera: qué cubre tu equipo, cambios que suman logros y sustitutos."""
    from .quimera import AFIN_ES, NOMBRE_DIF, ES, afinidad_contra, FORMAS
    bloques = extras.get("quimera") or []
    if not bloques:
        return
    ws = wb.create_sheet("Quimera_Logros")
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 5
    ws.column_dimensions["C"].width = 70
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 80
    ws.column_dimensions["F"].width = 46
    r = 1
    for b in bloques:
        ctx = b["ctx"]
        af = AFIN_ES.get(ctx.get("afinidad"), "sin datos")
        _celda(ws, r, 1, "%s · %s · afinidad de Carnero, León y Víbora: %s · forma Definitiva: %s" % (
            b["nombre"], NOMBRE_DIF.get(ctx["dif"]), af, AFIN_ES.get(ctx.get("afinidad_definitiva"), "sin datos")),
            bold=True)
        ws.cell(row=r, column=1).fill = SUB
        r += 1
        _celda(ws, r, 1, "Afinidad leída de tu última Quimera grabada (fase %s). Fuente de los logros: %s." % (
            ctx.get("fase") or "—", ctx.get("fuente")))
        r += 1
        for forma in FORMAS:
            fi = ctx["formas"][forma]
            _celda(ws, r, 1, forma, bold=True)
            _celda(ws, r, 3, "RES %s · PREC %s · VEL %s · Inmune a: %s" % (
                fi.get("RES") or "?", fi.get("PREC") or "?", fi.get("VEL") or "?", ", ".join(sorted(fi["inmune"]))))
            _celda(ws, r, 5, fi.get("mecanica"))
            r += 1
        r += 1
        real = b.get("real") or {}
        detalle = str(b["origen"] or "").split(" — ", 1)[-1]
        _celda(ws, r, 1, "%s · %s" % ("TU EQUIPO" if b["fijo"] else "EQUIPO QUE PROPONE LA APP", detalle), bold=True)
        if real:
            _celda(ws, r, 5, "Mejor partida grabada con este equipo: %s de daño (%s, %s turnos del jefe)" % (
                "{:,.0f}".format(real["total"]).replace(",", "."), real["fecha"], real.get("turnos_jefe")))
        r += 1
        for c in b["equipo"]:
            a = afinidad_contra(c.afinidad, ctx.get("afinidad"))
            _celda(ws, r, 1, c.nombre)
            _celda(ws, r, 3, "%s%s" % (AFIN_ES.get(c.afinidad, c.afinidad),
                                       {"debil": " — DÉBIL contra la Quimera de esta semana (golpes débiles, más "
                                                 "perjuicios fallados)", "fuerte": " — fuerte contra la Quimera"}.get(a, "")),
                   fill=ROJO if a == "debil" else (VERDE if a == "fuerte" else None))
            if real:
                _celda(ws, r, 4, real["reparto"].get(c.id, 0), "0.0%")
                if c.id in b.get("protegidos", ()):
                    _celda(ws, r, 5, "Hace al menos el 15 % del daño: no se propone cambiarlo"
                           if real["reparto"].get(c.id, 0) >= 0.15 else
                           "Imprescindible (Ajustes → quimera_imprescindibles): no se propone cambiarlo")
            r += 1
        if real:
            _celda(ws, r, 1, "(Veneno, Quemadura y golpes en el turno del jefe)")
            _celda(ws, r, 4, real.get("otros", 0), "0.0%")
            r += 1
        r += 1
        hecho = (b.get("ctx") or {}).get("conseguidos")
        _cab(ws, r, ["Forma", "Nº (juego)", "Logro", "¿Lo cubre?", "Quién lo cubre", "Qué hace falta",
                     "Conseguido" + (" (%s)" % hecho.get("fecha") if hecho else "")])
        r += 1
        for x in b["logros"]:
            est = {"SI": "SÍ", "NO": "NO", "?": "no comprobable"}[x["estado"]]
            if x.get("aprox") and x["estado"] == "SI":
                est = "SÍ (aprox.)"
            cons = "" if x.get("conseguido") is None else ("SÍ" if x["conseguido"] else "no")
            for col, v in enumerate([x["forma"], "%d · %s" % (x["n"], x.get("juego", "")), x["texto"], est, x["quien"],
                                     x["necesita"], cons], 1):
                cc = _celda(ws, r, col, v)
                if col == 4:
                    cc.fill = VERDE if x["estado"] == "SI" else (ROJO if x["estado"] == "NO" else SUB)
                if col == 7 and cons == "SÍ":
                    cc.fill = VERDE
            r += 1
        _celda(ws, r, 1, "Cubiertos: %d de 25 comprobables (vaciar el Duelo y sobrevivir 3 turnos dependen de cómo se "
               "juegue). «Cubierto» = alguien del equipo tiene lo que pide; si el perjuicio no entra (PREC) o no se "
               "usa a tiempo, no se completa. «aprox.»: cuenta perjuicios o mejoras en pocos turnos y se estima con el "
               "kit completo de cada campeón (sin enfriamientos ni la forma en la que esté)." % b["puntos"])
        ws.cell(row=r, column=1).font = Font(name=F, italic=True)
        r += 2
        if b["mejoras"]:
            _cab(ws, r, ["Cambio", "", "Sale → entra", "Logros", "Afinidad / equipo del que entra",
                         "Puntuación app (daño+superv.)"])
            r += 1
            for m in b["mejoras"]:
                _celda(ws, r, 1, "+%d logros" % m["ganados"], bold=True)
                _celda(ws, r, 3, "%s → %s" % (", ".join(c.nombre for c in m["fuera"]),
                                             ", ".join(c.nombre for c in m["dentro"])))
                _celda(ws, r, 4, m["puntos"])
                notas = []
                for c in m["dentro"]:
                    a = afinidad_contra(c.afinidad, ctx.get("afinidad"))
                    piezas = sum(1 for i in c.ids_artefactos if c.cuenta.artefactos.get(i, {}).get("kind") in (
                        "Weapon", "Helmet", "Shield", "Gloves", "Chest", "Boots"))
                    notas.append("%s: %s%s%s" % (c.nombre, AFIN_ES.get(c.afinidad, c.afinidad),
                                                 " (débil)" if a == "debil" else "",
                                                 "" if piezas >= 6 else " · SIN EQUIPAR (%d piezas)" % piezas))
                _celda(ws, r, 5, " · ".join(notas))
                _celda(ws, r, 6, m["ratio"], "0%")
                r += 1
            _celda(ws, r, 1, "Cambios teóricos: mantienen quién resucita, cura, reduce daño o da escudo/inmortal y no "
                   "bajan del 90 % de la puntuación de la app. Pruébalos antes de cambiar tu equipo.")
            ws.cell(row=r, column=1).font = Font(name=F, italic=True)
            r += 2
        _cab(ws, r, ["Sustituto de", "", "Sin perder logros ni supervivencia", "", "", ""])
        r += 1
        for c in b["equipo"]:
            lst = b["sustitutos"].get(c.id) or []
            _celda(ws, r, 1, c.nombre)
            _celda(ws, r, 3, " · ".join("%s (%d logros%s)" % (x.nombre, p, ", débil" if afinidad_contra(
                x.afinidad, ctx.get("afinidad")) == "debil" else "") for p, q, x in lst) or "nadie de tu cuenta")
            r += 1
        r += 2
    ws.freeze_panes = "A2"


def _hoja_campo_pruebas(wb, extras):
    """Campo de Pruebas: equipo por pareja de jefes con el máximo de campeones de los grupos de la rotación."""
    cp = extras.get("campo_pruebas")
    if not cp:
        return
    ws = wb.create_sheet("Campo_Pruebas")
    for col, w in zip("ABCDE", (34, 62, 12, 14, 80)):
        ws.column_dimensions[col].width = w
    r = 1
    _celda(ws, r, 1, "Campo de Pruebas: los campeones del grupo PRINCIPAL multiplican la puntuación x9 y los del "
           "SECUNDARIO x1,5 (guía de HellHades, servidor de pruebas). Grupos y jefes: hoja Campo_Pruebas de tu "
           "configuración.", bold=True)
    r += 2
    _cab(ws, r, ["Jefes", "Equipo propuesto (multiplicador)", "Aguante/daño", "Sin grupos", "Avisos"])
    r += 1
    for x in cp["resultados"]:
        _celda(ws, r, 1, " + ".join(x["jefes"]))
        if x.get("error"):
            _celda(ws, r, 2, x["error"], fill=ROJO)
            r += 1
            continue
        _celda(ws, r, 2, ", ".join("%s (x%s)" % (c.nombre, ("%g" % x["mult"][c.id]).replace(".", ","))
                                   for c in x["equipo"]))
        _celda(ws, r, 3, x["ratio"], "0%")
        _celda(ws, r, 4, ", ".join(c.nombre for c in x["referencia"]))
        _celda(ws, r, 5, "; ".join(x["faltan"]) or "—", fill=ROJO if x["faltan"] else None)
        r += 1
    r += 1
    _celda(ws, r, 1, "Aguante/daño: puntuación de la app para esos jefes comparada con el mejor equipo de tu cuenta sin "
           "multiplicadores (columna «Sin grupos»); se exige al menos el 60 %. Modos usados para cada jefe: los de la "
           "app (p. ej. Rey Escarabajo = Doom Tower · Borgoth).")
    ws.cell(row=r, column=1).font = Font(name=F, italic=True)
    if cp["no_tiene"]:
        r += 2
        _celda(ws, r, 1, "De los grupos no tienes (o están por debajo del nivel mínimo):", bold=True)
        r += 1
        for g, n in cp["no_tiene"]:
            _celda(ws, r, 1, g)
            _celda(ws, r, 2, n)
            r += 1
    ws.freeze_panes = "A4"


def _hoja_objetivos(wb, extras):
    """Estadísticas que necesita cada miembro de cada formación, con su valor actual en esa zona."""
    filas = extras.get("objetivos") or []
    if not filas:
        return
    ws = wb.create_sheet("Objetivos_Equipo")
    _cab(ws, 1, ["Código modo", "Formación", "Campeón", "Stat", "Objetivo", "Actual (en la zona)", "¿Cumple?",
                 "Por qué"], [16, 50, 24, 8, 26, 12, 10, 90])
    for r, o in enumerate(filas, 2):
        vals = [o["codigo"], o["formacion"], o["campeon"].nombre, STAT_ES.get(o["stat"], o["stat"]), o["objetivo"],
                round(o["actual"]) if o["actual"] is not None else "", {True: "SÍ", False: "NO", None: "—"}[o["cumple"]],
                o["motivo"]]
        for col, v in enumerate(vals, 1):
            cc = _celda(ws, r, col, v, "#,##0" if col == 6 else None)
            if col == 7 and o["cumple"] is not None:
                cc.fill = VERDE if o["cumple"] else ROJO
    ws.auto_filter.ref = "A1:H%d" % (len(filas) + 1)
    ws.freeze_panes = "D2"


def _hoja_subir_danio(wb, cuenta, extras):
    """Piezas que más suben el daño de los que pegan en cada modo (subir_danio.py)."""
    res = extras.get("subir_danio") or []
    if not res:
        return
    from .modelo import RANURAS
    ws = wb.create_sheet("Subir_Danio")
    cab = ["Modo", "Campeón", "Parte real del daño", "Escala con", "Crítico cuenta", "Ahora: stat", "Ahora: PCRIT",
           "Ahora: DCRIT", "Plan: stat", "Plan: PCRIT", "Plan: DCRIT", "Daño estimado", "Piezas que cambian",
           "Cumple mínimos", "Notas"]
    _cab(ws, 1, cab, [18, 24, 12, 10, 9, 11, 9, 9, 11, 9, 9, 12, 10, 10, 70])
    r = 2
    for x in res:
        p = x["plan"]
        zona = p.get("zona") or {}
        a = {k: v + zona.get(k, 0) for k, v in p["antes"].items()}
        d = {k: v + zona.get(k, 0) for k, v in p["stats"].items()}
        esc = x["escala"]
        cambian = sum(1 for pz in p["piezas"] if p["actuales"].get(pz["kind"], {}).get("id") != pz.get("id"))
        notas = []
        if x.get("formula"):
            notas.append("Daño calculado con las fórmulas de sus habilidades" + (
                " y los escudos de su equipo (%s): menos VIDA y más DEF pegan más" % f"{round(x['escudos']):,}".replace(",", ".")
                if any("SHIELDS_SUM_VALUE" in e for _p, e, _n, _s in x["formula"]) else ""))
        if p.get("set_conservado"):
            info_s = cuenta.info_set(p["set_conservado"][0]) or {}
            notas.append("Conserva su set %s (%d piezas): solo cambia piezas por otras del mismo set" % (
                texto(info_s.get("name")) or p["set_conservado"][0], p["set_conservado"][1]))
        if x["senuelo"]:
            notas.append("Hydra: su DAÑO CRIT se queda por debajo del señuelo (%s)" % "; ".join(
                "%s<=%d" % kv for kv in (p.get("maximos") or {}).items()))
        if x["otros_modos"]:
            notas.append("También pega en: " + ", ".join(x["otros_modos"]))
        if not x["cumple"]:
            notas.append("Con tus piezas no llega a todos los mínimos (%s)%s" % ("; ".join(
                "%s>=%d" % kv for kv in p["minimos"].items()), ": queda más lejos en " + ", ".join(x["peor"])
                if x.get("peor") else ", pero no queda más lejos que ahora"))
        if x["ganancia"] < 0.03 and x["cumple"]:
            notas.append("Su equipo actual ya es el mejor con tus piezas libres")
        vals = [x["modo"], x["campeon"].nombre, x["parte_real"], esc, "SÍ" if x["crit"] else "NO",
                round(a.get(esc, 0)), round(a.get("PCRIT", 0)), round(a.get("DCRIT", 0)),
                round(d.get(esc, 0)), round(d.get("PCRIT", 0)), round(d.get("DCRIT", 0)), None, cambian,
                "SÍ" if x["cumple"] else "NO", " · ".join(notas)]
        for col, v in enumerate(vals, 1):
            cc = _celda(ws, r, col, v)
            if col == 3:
                cc.number_format = "0%"
        # daño esperado por golpe = stat x (1 + min(PCRIT,100) % x DCRIT %) si el crítico cuenta; ganancia = plan/ahora - 1
        f_a = '(F{r}*IF(E{r}="SÍ",1+MIN(G{r},100)/100*H{r}/100,1))'.format(r=r)
        f_d = '(I{r}*IF(E{r}="SÍ",1+MIN(J{r},100)/100*K{r}/100,1))'.format(r=r)
        if x.get("formula"):   # calculado con las fórmulas de sus habilidades (no cabe en la fórmula de la hoja)
            cc = ws.cell(row=r, column=12, value=round(x["ganancia"], 4))
        else:
            cc = ws.cell(row=r, column=12, value="=IF(%s=0,0,%s/%s-1)" % (f_a, f_d, f_a))
        cc.number_format = "+0%;-0%;0%"
        cc.font = Font(name=F, bold=True)
        if x["util"]:
            cc.fill = VERDE
        r += 1
    fin = r - 1
    ws.auto_filter.ref = "A1:O%d" % fin
    ws.freeze_panes = "C2"
    r += 1
    for t in ("Daño estimado = cambio del daño por turno. Si sus habilidades lo permiten, se calcula con sus fórmulas "
              "(p. ej. Titus: A2 = 5,5×DEF×(1 + escudos/VIDA), siempre crítica con escudo); si no, stat de escala (en la "
              "zona del modo) × (1 + crítico × daño crítico) si sus críticos cuentan. No incluye sets de efecto (Cruel, Savage…), mejoras ni perjuicios: "
              "compruébalo jugando con Start (la Batalla Rápida no queda grabada) y la app lo compara con tu récord.",
              "Los planes nunca bajan la VEL que tiene en ese modo, respetan la PREC del modo y no tocan las piezas de "
              "sus compañeros. «compartir con X (modo)»: la pieza la lleva X en otro de tus equipos; guárdala en los sets "
              "predefinidos del juego de los dos y póntela según el modo (Ajustes → compartir_piezas_presets = NO para "
              "no compartir). La app no equipa nada."):
        ws.cell(row=r, column=1, value=t).font = Font(name=F, italic=True)
        r += 1
    r += 1
    nombre_de = {c.id: c.nombre for c in cuenta.campeones}
    for x in res:
        p = x["plan"]
        _celda(ws, r, 1, "%s — %s" % (x["campeon"].nombre, x["nombre_modo"]), bold=True)
        _celda(ws, r, 3, "mínimos: " + "; ".join(["%s>=%d" % kv for kv in p["minimos"].items()]
                                                 + ["%s<=%d" % kv for kv in (p.get("maximos") or {}).items()]))
        r += 1
        por_ranura = {a["kind"]: a for a in p["piezas"]}
        for ran in RANURAS:
            a = por_ranura.get(ran)
            if a is None:
                continue
            nset, prin, subs, rango = desc_artefacto(a, cuenta)
            act = p["actuales"].get(ran)
            if act is not None and act.get("id") == a.get("id"):
                origen = "ya la lleva"
            elif a.get("_compartir"):
                origen = "compartir con %s (%s): set predefinido" % (
                    nombre_de.get(a["_portador"], "otro campeón"), ", ".join(a["_compartir"]))
            elif a.get("_portador"):
                origen = "quitar a " + nombre_de.get(a["_portador"], "otro campeón")
            else:
                origen = "inventario"
            _celda(ws, r, 1, RANURA_ES.get(ran, ran))
            _celda(ws, r, 2, nset)
            _celda(ws, r, 3, prin)
            _celda(ws, r, 4, rango)
            cc = _celda(ws, r, 6, origen)
            if origen.startswith("quitar"):
                cc.font = Font(name=F, color="C00000")
            _celda(ws, r, 15, subs)
            r += 1
        r += 1


def _hoja_construir(wb, cuenta, extras):
    """Plan pieza a pieza (hoja Construir de la configuración)."""
    planes = extras.get("construir") or []
    if not planes:
        return
    from .modelo import RANURAS
    ws = wb.create_sheet("Construir")
    _cab(ws, 1, ["Campeón / ranura", "Set", "Principal", "Secundarias", "Rango/nivel", "De dónde sale"],
         [26, 22, 14, 60, 10, 30])
    nombre_de = {c.id: c.nombre for c in cuenta.campeones}
    r = 2
    for p in planes:
        f = p["fila"]
        if p.get("error"):
            _celda(ws, r, 1, f["campeon"], bold=True)
            _celda(ws, r, 2, p["error"], fill=ROJO)
            r += 2
            continue
        c = p["campeon"]
        _celda(ws, r, 1, "%s — maximizar %s%s" % (c.nombre, ", ".join(f["objetivo"]) or "HP",
                                                   (" · " + "; ".join("%s>=%d" % x for x in p["minimos"].items()))
                                                   if p["minimos"] else ""), bold=True)
        ok = p["cumple"] and not p.get("aviso_set")
        _celda(ws, r, 2, ("Cumple los mínimos" if p["cumple"] else "NO llega a los mínimos con tus piezas")
               + (" · set incompleto" if p.get("aviso_set") else ""), fill=VERDE if ok else ROJO)
        txt = []
        if p.get("modo"):
            txt.append("Mínimos medidos en %s (con bonos de zona)" % p["modo"])
        if p.get("referencias"):
            txt.append("; ".join(p["referencias"]))
        if f.get("no_tocar"):
            txt.append("Sin tocar las piezas de: " + ", ".join(f["no_tocar"]))
        if f.get("set"):
            txt.append("Set %s: %d piezas%s" % (f["set"], p.get("piezas_set", 0),
                                                ("; " + p["aviso_set"]) if p.get("aviso_set") else ""))
        _celda(ws, r, 4, " · ".join(txt))
        r += 1
        _celda(ws, r, 1, "Stats")
        _celda(ws, r, 2, "ahora → con el plan" + (" (sin zona)" if p.get("zona") else ""))
        if p.get("zona"):
            _celda(ws, r, 6, "En %s se suman: %s (los mínimos se miden con ellos)" % (
                p["modo"], ", ".join("%s %+d" % (k, round(v)) for k, v in p["zona"].items())))
        _celda(ws, r, 4, " · ".join("%s %s → %s" % (s, "{:,.0f}".format(p["antes"].get(s, 0)).replace(",", "."),
                                                    "{:,.0f}".format(p["stats"].get(s, 0)).replace(",", "."))
                                    for s in ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT")))
        r += 1
        por_ranura = {a["kind"]: a for a in p["piezas"]}
        for ran in RANURAS:
            a = por_ranura.get(ran)
            if a is None:
                continue
            nset, prin, subs, rango = desc_artefacto(a, cuenta)
            act = p["actuales"].get(ran)
            if act is not None and act.get("id") == a.get("id"):
                origen = "ya la lleva"
            elif a.get("_compartir"):
                origen = "compartir con %s (%s): set predefinido" % (
                    nombre_de.get(a["_portador"], "otro campeón"), ", ".join(a["_compartir"]))
            elif a.get("_portador"):
                origen = "quitar a " + nombre_de.get(a["_portador"], "otro campeón")
            else:
                origen = "inventario"
            _celda(ws, r, 1, RANURA_ES.get(ran, ran))
            for col, v in enumerate([nset, prin, subs, rango, origen], 2):
                cc = _celda(ws, r, col, v)
                if col == 6 and origen.startswith("quitar"):
                    cc.font = Font(name=F, color="C00000")
            r += 1
        if f.get("nota"):
            _celda(ws, r, 1, f["nota"])
            ws.cell(row=r, column=1).font = Font(name=F, italic=True)
            r += 1
        r += 1
    ws.cell(row=r, column=1, value="Stats con la calibración del juego aplicada (como la ficha). La app no equipa nada: "
            "cambia las piezas tú en el juego. Si quitas piezas a otro campeón, revisa después su equipo.").font = \
        Font(name=F, italic=True)
    ws.freeze_panes = "A2"


def _hoja_duplicados(wb, cuenta):
    """Legendarios repetidos (actualización 12.00): se pueden desatar (Untether) a cambio de Scorched Visages para el
    Talent Tree. Se recomienda quedarse la copia más trabajada y desempoderar antes las demás."""
    import re
    copias = {}
    for h in cuenta.raw.get("heroes") or []:
        t = cuenta.tipos_heroe.get(int(h.get("typeId", 0) or 0), {})
        rareza = str(h.get("rarity") or t.get("rarity") or "")
        if rareza.lower() != "legendary":
            continue
        nombre = h.get("name") or texto(t.get("name")) or ""
        if not nombre:
            continue
        estrellas = int(re.sub(r"\D", "", str(h.get("grade") or "")) or 0)
        copias.setdefault(nombre, []).append({
            "id": h.get("id"), "nivel": int(h.get("level") or 0), "estrellas": estrellas,
            "emp": int(h.get("empowerLevel") or 0), "piezas": len(h.get("artifacts") or []),
            "almacen": bool(h.get("inStorage"))})
    filas = []
    for nombre, cs in sorted(copias.items()):
        if len(cs) < 2:
            continue
        cs.sort(key=lambda x: (x["emp"], x["estrellas"], x["nivel"], x["piezas"], not x["almacen"]), reverse=True)
        for i, x in enumerate(cs):
            if i == 0:
                consejo = "Quedártela (la más trabajada)"
            elif x["emp"]:
                consejo = "Candidata a desatar: desempodérala antes (moneda mensual) o solo cuentan las Visages de una copia"
            elif x["piezas"]:
                consejo = "Candidata a desatar: quítale antes el equipo"
            else:
                consejo = "Candidata a desatar"
            filas.append((nombre, x, consejo))
    if not filas:
        return
    ws = wb.create_sheet("Duplicados_Desatar")
    _cab(ws, 1, ["Campeón", "Copias", "Nivel", "Estrellas", "Empoderamiento", "Piezas equipadas", "Almacén",
                 "Consejo"], [28, 8, 7, 9, 13, 10, 9, 80])
    n = len(filas) + 1
    for r, (nombre, x, consejo) in enumerate(filas, 2):
        _celda(ws, r, 1, nombre)
        _celda(ws, r, 2, "=COUNTIF($A$2:$A$%d,A%d)" % (n, r))
        _celda(ws, r, 3, x["nivel"])
        _celda(ws, r, 4, x["estrellas"])
        _celda(ws, r, 5, x["emp"])
        _celda(ws, r, 6, x["piezas"])
        _celda(ws, r, 7, "SÍ" if x["almacen"] else "")
        _celda(ws, r, 8, consejo, fill=VERDE if consejo.startswith("Quedártela") else None)
    ws.freeze_panes = "A2"
    ws.cell(row=n + 2, column=1, value="Actualización 12.00: Gran Salón → Talent Tree → Untether Champion. Solo "
            "legendarios con 2 o más copias (almacén incluido); nunca se puede desatar la última. Desatar da Scorched "
            "Visages para los Faction Pins. Desempoderar (Guardian Ring → Empower Champions) gasta la moneda mensual. "
            "La app no desata nada: decides tú en el juego.").font = Font(name=F, italic=True, color="666666")


def _hoja_cofres(wb, cuenta, extras):
    """Mejor daño real de cada equipo frente al daño del último cofre (hoja Cofres de la configuración)."""
    cofres = extras.get("cofres") or {}
    if not cofres:
        return
    nombres = {c.id: c.nombre for c in cuenta.campeones}
    mejores = {}
    for b in cuenta.raw.get("_batallas_rsl") or []:
        cod = str(b.get("codigo") or "")
        if cod not in cofres or not b.get("equipo"):
            continue
        eq = tuple(sorted(nombres.get(h.get("id"), str(h.get("id"))) for h in b["equipo"]))
        d = float(b.get("TotalDamage") or 0)
        k = (cod, eq)
        if d > mejores.get(k, (0, ""))[0]:
            mejores[k] = (d, str(b.get("StartedAt") or "")[:10])
    ws = wb.create_sheet("Cofres")
    _cab(ws, 1, ["Código modo", "Daño último cofre", "Equipo", "Mejor daño real", "Fecha", "¿Llega?", "Falta"],
         [22, 16, 80, 16, 12, 9, 16])
    r = 2
    for cod in sorted(cofres):
        filas = sorted(((k[1], v) for k, v in mejores.items() if k[0] == cod), key=lambda x: -x[1][0]) or \
            [(("(sin batallas grabadas todavía)",), (None, ""))]
        for eq, (d, fecha) in filas:
            _celda(ws, r, 1, cod)
            _celda(ws, r, 2, cofres[cod], "#,##0")
            _celda(ws, r, 3, ", ".join(eq))
            _celda(ws, r, 4, d, "#,##0")
            _celda(ws, r, 5, fecha)
            _celda(ws, r, 6, '=IF(D%d="","—",IF(D%d>=B%d,"SÍ","NO"))' % (r, r, r))
            _celda(ws, r, 7, '=IF(D%d="","",MAX(0,B%d-D%d))' % (r, r, r), "#,##0")
            r += 1
    ws.conditional_formatting.add("F2:F%d" % max(2, r - 1), CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))
    ws.conditional_formatting.add("F2:F%d" % max(2, r - 1), CellIsRule(operator="equal", formula=['"SÍ"'], fill=VERDE))
    ws.freeze_panes = "A2"
    ws.cell(row=r + 1, column=1, value="Umbrales de la hoja Cofres de tu configuración. Las batallas de Quimera "
            "grabadas por RSL Helper (o anotadas en Batallas_Manuales) se agrupan por equipo: así ves si el equipo de "
            "logros también llega al último cofre.").font = Font(name=F, italic=True, color="666666")


def _hoja_piedras_libres(wb, extras):
    """Inventario de piedras (hoja Piedras de la configuración) con el efecto del catálogo y el total libre por forma."""
    piedras = [p for p in extras.get("piedras") or [] if p["libres"] or p["engastadas"]]
    if not piedras:
        return
    ws = wb.create_sheet("Piedras_Libres")
    orden = {"Mythic": 0, "Mítica": 0, "Legendary": 1, "Legendaria": 1, "Epic": 2, "Épica": 2, "Rare": 3, "Rara": 3}
    piedras.sort(key=lambda p: (p["forma"], orden.get(p["rareza"], 9), -p["libres"], p["nombre"]))
    _cab(ws, 1, ["Piedra", "Rareza", "Forma", "Libres", "Engastadas", "Efecto (Catalogo_Piedras)"],
         [28, 11, 12, 8, 11, 110])
    hay_cat = "Catalogo_Piedras" in wb.sheetnames
    for r, p in enumerate(piedras, 2):
        for col, v in enumerate([p["nombre"], p["rareza"], p["forma"], p["libres"], p["engastadas"]], 1):
            _celda(ws, r, col, v)
        _celda(ws, r, 6, '=IFERROR(INDEX(Catalogo_Piedras!$C:$C,MATCH($A%d,Catalogo_Piedras!$A:$A,0)),"")' % r
               if hay_cat else p["nota"])
    n = len(piedras) + 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = "A1:F%d" % n
    r0 = n + 2
    _cab(ws, r0, ["Forma", "Libres", "Engastadas"], [28, 11, 12])
    for i, forma in enumerate(["Circular", "Triangular", "Cuadrada", "Diamante", "Pentagonal"], r0 + 1):
        _celda(ws, i, 1, forma)
        _celda(ws, i, 2, '=SUMIF($C$2:$C$%d,$A%d,$D$2:$D$%d)' % (n, i, n))
        _celda(ws, i, 3, '=SUMIF($C$2:$C$%d,$A%d,$E$2:$E$%d)' % (n, i, n))
    ws.cell(row=r0 + 7, column=1, value="Una piedra solo encaja en un hueco de su misma forma (los huecos de cada "
            "reliquia están en Catalogo_Reliquias). Inventario copiado del Relic Index de RSL Helper en la hoja Piedras "
            "de tu configuración.").font = Font(name=F, italic=True, color="666666")


def _hoja_reliquias_vistas(wb, extras):
    """Reliquia y piedras de cada campeón según sus batallas grabadas, y si falta su nivel en la hoja Reliquias."""
    filas = extras.get("reliquias_vistas") or []
    if not filas:
        return
    ws = wb.create_sheet("Reliquias_Vistas")
    _cab(ws, 1, ["Campeón", "ID", "Reliquia (última batalla)", "Rareza", "Piedras", "Última batalla",
                 "Nivel (hoja Reliquias)", "Estado"], [26, 9, 28, 11, 50, 16, 12, 70])
    filas = sorted(filas, key=lambda r: (r["estado"] == "OK", not r["reliquia"], r["nombre"]))
    for i, r in enumerate(filas, 2):
        f = r["fecha"]
        fecha = "%s/%s/%s %s:%s" % (f[6:8], f[4:6], f[0:4], f[9:11], f[11:13]) if len(f) >= 13 else f
        vals = [r["nombre"], r["campeon_id"], r["reliquia"] or "(ninguna)", r["rareza"], ", ".join(r["piedras"]),
                fecha, r["nivel"] if r["nivel"] not in (None, "") else "", r["estado"]]
        for col, v in enumerate(vals, 1):
            _celda(ws, i, col, v, fill=VERDE if (col == 8 and r["estado"] == "OK") else
                   (ROJO if col == 8 and r["estado"].startswith(("Falta", "Distinta")) else None))
    n = len(filas) + 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = "A1:H%d" % n
    ws.cell(row=n + 2, column=1, value="Origen: registros de batalla de RSL Helper (la reliquia y sus piedras se graban "
            "como habilidades del campeón). El rango y el nivel no se graban en ningún archivo: cópialos del Relic Index "
            "de RSL Helper (o de la ficha del campeón) en la hoja Reliquias de tu configuración, columna «Nivel». "
            "Con el nivel, la app calcula sola las stats de la reliquia con los datos del juego.").font = \
        Font(name=F, italic=True, color="666666")


ESTADO_ES = {"completada": "Completada (repetir la última)", "siguiente": "Siguiente fase", "empezar": "Sin empezar"}


def _hojas_progreso(wb, cuenta, extras):
    """Todo el juego: Progreso (familias de fases), Progreso_Equipos (detalle) y Plan_Cuenta (por campeón)."""
    prog = extras.get("progreso") or {}
    tabla = prog.get("tabla") or []
    if not tabla:
        return
    forms = {}
    for f in prog.get("formaciones") or []:
        forms.setdefault(f["modo"]["codigo"], f)          # la primera es la mejor puntuada
    # ---- Detalle: un registro por campeón y modo automático (fuente de los recuentos de Plan_Cuenta)
    wd = wb.create_sheet("Progreso_Equipos")
    _cab(wd, 1, ["Código modo", "Tipo", "Orden", "ID", "Campeón", "Nivel", "Estrellas"], [40, 10, 7, 9, 26, 7, 9])
    rd = 2
    for cod, f in forms.items():
        for i, c in enumerate(f["equipo"], 1):
            for col, v in enumerate([cod, f["modo"]["tipo"], i, c.id, c.nombre, c.nivel, c.estrellas], 1):
                _celda(wd, rd, col, v)
            rd += 1
    wd.freeze_panes = "A2"
    wd.auto_filter.ref = "A1:G%d" % max(2, rd - 1)

    def equipo_txt(cod):
        f = forms.get(cod)
        if not f or not f["equipo"]:
            return "", None, ""
        d = f["detalle"]
        return (", ".join(c.nombre for c in f["equipo"]), d.get("total"),
                "; ".join((d.get("faltan") or []) + (d.get("notas") or [])) or "nada")

    # ---- Progreso por familia de fases
    ws = wb.create_sheet("Progreso", 2)
    _cab(ws, 1, ["Familia de fases", "Zona", "Fases hechas", "Total", "% completado", "Fase objetivo", "Estado",
                 "PREC necesaria", "VEL jefe", "Equipo propuesto", "Puntuación", "Le falta",
                 "Granja (1 campeón + huecos para subir de nivel)", "Código modo"],
         [44, 12, 9, 7, 11, 9, 24, 10, 9, 70, 10, 50, 30, 40])
    modos = {m["codigo"]: m for f in forms.values() for m in [f["modo"]]}
    orden = {"siguiente": 0, "empezar": 1, "completada": 2}
    for r, t in enumerate(sorted(tabla, key=lambda t: (t["zona"], orden.get(t["estado"], 3), t["familia"])), 2):
        eq, punt, falta = equipo_txt(t["codigo"])
        if not eq and t.get("cubierto"):
            eq, falta = "Lo cubre tu modo %s: equipo en la hoja Formaciones" % t["cubierto"], ""
        m = modos.get(t["codigo"]) or {}
        g = equipo_txt(t["granja"])[0] if t.get("granja") else ""
        vals = [t["familia"], t["zona"], t["hecha"], t["total"], "=IF(D%d=0,0,C%d/D%d)" % (r, r, r), t["objetivo"],
                ESTADO_ES.get(t["estado"], t["estado"]), m.get("prec") or "", m.get("vel") or "",
                eq or "(sin campeones que cumplan: mira «Le falta» o sube de nivel candidatos)", punt, falta, g,
                t["codigo"]]
        for col, v in enumerate(vals, 1):
            _celda(ws, r, col, v, "0%" if col == 5 else ("0.0" if col == 11 else None),
                   fill=VERDE if (col == 7 and t["estado"] == "completada") else None)
    n = len(tabla) + 1
    ws.conditional_formatting.add("E2:E%d" % n, CellIsRule(operator="lessThan", formula=["0.5"], fill=ROJO))
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = "A1:N%d" % n
    ws.cell(row=n + 2, column=1, value="Fases hechas = la más alta con récord en RSL Helper. La fase objetivo es la "
            "siguiente que te falta (o la última si ya la has completado). PREC y VEL salen de los datos del juego "
            "(rslSim.dat). En Guerras de Facción solo se proponen campeones de esa facción. Para no generar estos "
            "modos: Ajustes → modos_automaticos = NO.").font = Font(name=F, italic=True, color="666666")

    # ---- Plan de cuenta: qué campeones sostienen más contenido y qué hacer con ellos
    wp = wb.create_sheet("Plan_Cuenta", 3)
    _cab(wp, 1, ["ID", "Campeón", "Rareza", "Facción", "Nivel", "Estrellas", "Formaciones de tus modos",
                 "Equipos de progreso", "Granjas", "Total apariciones", "Acción sugerida"],
         [9, 26, 11, 18, 7, 9, 12, 12, 9, 11, 60])
    ids = []
    vistos = set()
    for f in list(extras.get("formaciones_modos") or []) + list(forms.values()):
        for c in f["equipo"]:
            if c.id not in vistos:
                vistos.add(c.id)
                ids.append(c)
    apar = {}
    for f in list(forms.values()) + list(extras.get("formaciones_modos") or []):
        for c in f["equipo"]:
            apar[c.id] = apar.get(c.id, 0) + 1
    ids.sort(key=lambda c: (-apar.get(c.id, 0), c.nombre))
    for r, c in enumerate(ids, 2):
        for col, v in enumerate([c.id, c.nombre, c.rareza, c.faccion, c.nivel, c.estrellas], 1):
            _celda(wp, r, col, v)
        _celda(wp, r, 7, "=COUNTIF(Formaciones!$D:$D,$A%d)" % r)
        _celda(wp, r, 8, '=COUNTIFS(Progreso_Equipos!$D:$D,$A%d,Progreso_Equipos!$B:$B,"EQUIPO")' % r)
        _celda(wp, r, 9, '=COUNTIFS(Progreso_Equipos!$D:$D,$A%d,Progreso_Equipos!$B:$B,"GRANJA")' % r)
        _celda(wp, r, 10, "=G%d+H%d+I%d" % (r, r, r))
        _celda(wp, r, 11, '=IF(E%d<60,"Subir a nivel 60 (aparece en "&J%d&" equipos)",IF(F%d<6,'
                          '"Ascender a 6★ cuando puedas",IF(J%d>=5,"Pieza clave: prioridad de equipo, '
                          'maestrías y libros","Mantener")))' % (r, r, r, r))
    m = len(ids) + 1
    wp.conditional_formatting.add("E2:E%d" % m, CellIsRule(operator="lessThan", formula=["60"], fill=ROJO))
    wp.freeze_panes = "C2"
    wp.auto_filter.ref = "A1:K%d" % max(2, m)
    wp.cell(row=m + 2, column=1, value="Campeones que la app propone en algún equipo (tus modos y todo el juego). Los "
            "recuentos son fórmulas sobre las hojas Formaciones y Progreso_Equipos: ordena por «Total apariciones» "
            "para ver en quién invertir primero.").font = Font(name=F, italic=True, color="666666")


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
                 "PREC mín.", "Cumple PREC", "VEL mín.", "Cumple VEL", "Efectos que aporta", "Automático (hoja Automatico)"],
         [16, 40, 7, 9, 24, 8, 8, 10, 9, 10, 9, 10, 80, 44])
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
            _celda(ws, r, 14, conf.texto_auto(conf.auto_de(c.nombre, m["codigo"])))
            r += 1
        d = f["detalle"]
        _celda(ws, r, 2, "Puntuación %.1f · Daño x%.2f · Faltan: %s%s" % (
            d["total"], d["multiplicador"], "; ".join(d["faltan"]) or "nada",
            (" · Notas: " + "; ".join(d["notas"])) if d.get("notas") else ""), bold=True, fill=SUB)
        for col in range(1, 15):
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

    # ---------------- Rendimiento real de tus equipos (batallas grabadas o anotadas)
    bats = [b for b in (cuenta.raw.get("_batallas_rsl") or []) if b.get("StageId") or b.get("equipo")]
    if bats:
        nombres = {h["id"]: h.get("name") for h in cuenta.raw.get("heroes", [])}
        grupos = {}
        for b in bats:
            clave = (b.get("fase_nombre") or str(b.get("StageId")), tuple(sorted(h["id"] for h in b.get("equipo") or [])))
            grupos.setdefault(clave, []).append(b)
        ws = wb.create_sheet("Rendimiento_Real")
        _cab(ws, 1, ["Fase", "Equipo", "Batallas", "Victorias", "% victorias", "Turnos medios", "Mejor daño",
                     "Daño medio", "Última"], [52, 80, 9, 9, 10, 10, 16, 16, 19])
        r = 2
        for (fase, ids), lista in sorted(grupos.items(), key=lambda x: (x[0][0], -len(x[1]))):
            gan = sum(1 for b in lista if str(b.get("Result") or "").lower() in ("win", "victory", "1"))
            turnos = [b.get("TeamTurns") for b in lista if b.get("TeamTurns")]
            danios = [b.get("TotalDamage") or 0 for b in lista]
            vals = [fase, ", ".join(nombres.get(i, str(i)) for i in ids) or "(equipo no grabado: el registro de RSL "
                    "Helper falló; anótalo en Batallas_Manuales)", len(lista), gan, None,
                    round(sum(turnos) / len(turnos), 1) if turnos else None, max(danios), sum(danios) / len(danios),
                    max(str(b.get("StartedAt") or "") for b in lista).replace("T", " ")[:19]]
            for col, v in enumerate(vals, 1):
                _celda(ws, r, col, v, "#,##0" if col in (7, 8) else None)
            _celda(ws, r, 5, "=IF(C%d=0,\"\",D%d/C%d)" % (r, r, r), "0%")
            r += 1
        ws.cell(row=r + 1, column=1, value="Resultados REALES de tus batallas (grabadas por RSL Helper o anotadas en "
                "Batallas_Manuales). Mandan sobre la puntuación teórica: si un equipo gana aquí, es tu equipo para esa "
                "fase. En Clan Boss, Hydra o Quimera «finished» cuenta como batalla terminada, no como victoria.").font = \
            Font(name=F, italic=True, color="666666")
        ws.freeze_panes = "C2"
        ws.auto_filter.ref = "A1:I%d" % max(2, r - 1)

    # ---------------- Requisitos clave: quién de tu cuenta aporta cada efecto imprescindible y si llega a VEL/PREC
    ws = wb.create_sheet("Requisitos_Clave")
    _cab(ws, 1, ["Modo", "Efecto imprescindible", "Campeón", "Nivel", "VEL (con zona)", "VEL necesaria", "Llega VEL",
                 "PREC (con zona)", "PREC necesaria", "Llega PREC", "Habilidad"], [34, 34, 24, 7, 10, 10, 9, 10, 10, 9, 30])
    r = 2
    for m in conf.modos:
        if not m["activo"] or m["tipo"] in ("FACCION", "MAZO") or m.get("auto"):
            continue
        for tags, _ in conf.requisitos_de(m["codigo"], m.get("perfil")):
            cands = []
            for c in cuenta.campeones:
                t = next((x for x in tags if x in c.etiquetas), None)
                if not t:
                    continue
                st = conf.stats_en_zona(c, m["codigo"])
                ok_v = not m["vel"] or st["VEL"] >= m["vel"]
                ok_p = not (m["prec"] and c.necesita_prec and c.etiquetas[t].get("resistible")) or st["PREC"] >= m["prec"]
                cands.append((ok_v and ok_p, ok_v + ok_p, st["VEL"], c, st, t))
            cands.sort(key=lambda x: (-x[1], -x[2]))
            for _, _, _, c, st, t in cands[:6]:
                resist = c.etiquetas[t].get("resistible")
                vals = [m["nombre"], " o ".join(tags), c.nombre, c.nivel, round(st["VEL"]), m["vel"] or "—", None,
                        round(st["PREC"]), m["prec"] if resist else "—", None, c.etiquetas[t].get("hab")]
                for col, v in enumerate(vals, 1):
                    _celda(ws, r, col, v)
                _celda(ws, r, 7, '=IF(F%d="—","—",IF(E%d>=F%d,"SÍ","NO"))' % (r, r, r))
                _celda(ws, r, 10, '=IF(I%d="—","—",IF(H%d>=I%d,"SÍ","NO"))' % (r, r, r))
                r += 1
            if not cands:
                for col, v in enumerate([m["nombre"], " o ".join(tags), "NADIE EN TU CUENTA"], 1):
                    _celda(ws, r, col, v, fill=ROJO if col == 3 else None)
                r += 1
    for col in ("G", "J"):
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, max(2, r)), CellIsRule(operator="equal", formula=['"SÍ"'], fill=VERDE))
        ws.conditional_formatting.add("%s2:%s%d" % (col, col, max(2, r)), CellIsRule(operator="equal", formula=['"NO"'], fill=ROJO))
    ws.cell(row=r + 1, column=1, value="Para cada efecto imprescindible de cada modo, los campeones de tu cuenta que lo "
            "tienen, primero los que ya llegan a la velocidad (la del jefe en Difícil, para actuar antes que él) y a la "
            "precisión de la fase. Stats con su equipo ACTUAL más el bono de zona.").font = Font(name=F, italic=True, color="666666")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:K%d" % max(2, r - 1)

    # ---------------- Cambios de equipo entre modos (cada modo tiene su reparto ideal)
    por_camp = {}
    for e in equipamiento:
        por_camp.setdefault(e["campeon"].id, []).append(e)
    multi = {k: v for k, v in por_camp.items() if len({x["modo"]["codigo"] for x in v}) > 1}
    if multi:
        ws = wb.create_sheet("Cambios_Entre_Modos")
        _cab(ws, 1, ["Campeón", "Modo de referencia", "Otro modo", "Ranuras que cambian", "Piezas distintas",
                     "VEL ref.", "VEL otro", "PREC ref.", "PREC otro"], [24, 34, 34, 50, 10, 9, 9, 9, 9])
        r = 2
        for lista in sorted(multi.values(), key=lambda l: l[0]["campeon"].nombre):
            base = lista[0]
            ids_b = {mv["artefacto"]["id"]: mv["ranura"] for mv in base["movimientos"]}
            for otro in lista[1:]:
                ids_o = {mv["artefacto"]["id"]: mv["ranura"] for mv in otro["movimientos"]}
                ranuras = sorted({RANURA_ES.get(ids_o[i], ids_o[i]) for i in ids_o if i not in ids_b})
                vals = [base["campeon"].nombre, base["modo"]["nombre"], otro["modo"]["nombre"],
                        ", ".join(ranuras) or "Mismo equipo", len(ranuras), round(base["despues"]["VEL"]),
                        round(otro["despues"]["VEL"]), round(base["despues"]["PREC"]), round(otro["despues"]["PREC"])]
                for col, v in enumerate(vals, 1):
                    _celda(ws, r, col, v, fill=VERDE if col == 4 and not ranuras else None)
                r += 1
        ws.cell(row=r + 1, column=1, value="Cada modo tiene su reparto ideal de artefactos. Si un campeón juega en "
                "varios modos, aquí ves qué ranuras cambiar al pasar de uno a otro (los artefactos concretos están en "
                "la hoja Equipamiento, filtrando por modo). Si el juego te deja guardar equipos predefinidos por "
                "campeón, guárdalos así.").font = Font(name=F, italic=True, color="666666")
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = "A1:I%d" % max(2, r - 1)

    # ---------------- Sets obligatorios (Ajustes_Campeon): comparación completa antes / después
    forzados = [e for e in equipamiento if e.get("set_obligatorio") or e.get("aviso_set")]
    if forzados:
        ws = wb.create_sheet("Sets_Obligatorios")
        st_l = ("HP", "ATQ", "DEF", "VEL", "RES", "PREC", "PCRIT", "DCRIT")
        _cab(ws, 1, ["Código modo", "Campeón", "Set", "Stat", "Actual", "Con el set", "Diferencia", "Nota"],
             [16, 24, 14, 8, 11, 11, 11, 70])
        r = 2
        for e in forzados:
            n_set = sum(1 for mv in e["movimientos"] if desc_artefacto(mv["artefacto"], cuenta)[0].startswith(e["set_obligatorio"]))
            nota = ("%d piezas de %s; %d hay que quitárselas a otros campeones (ver Equipamiento)" % (
                n_set, e["set_obligatorio"], sum(1 for mv in e["movimientos"] if mv["origen"].startswith("quitar")))
                if e["cambia"] else "Ya lleva el set o no hay mejora posible") + (
                ". " + e["aviso_set"] if e.get("aviso_set") else "")
            for i, st in enumerate(st_l):
                vals = [e["modo"]["codigo"], e["campeon"].nombre, e["set_obligatorio"] or "—", st,
                        round(e["antes"][st]), round(e["despues"][st])]
                for col, v in enumerate(vals, 1):
                    _celda(ws, r, col, v, "#,##0" if col >= 5 else None)
                _celda(ws, r, 7, "=F%d-E%d" % (r, r), "#,##0;[Red]-#,##0")
                if i == 0:
                    _celda(ws, r, 8, nota)
                r += 1
            r += 1
        ws.cell(row=r, column=1, value="Las bonificaciones especiales del set (p. ej. Protection: buff Protegido y +5 % "
                "de daño por buff a los aliados) no entran en estas stats: valóralas aparte.").font = \
            Font(name=F, italic=True, color="666666")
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
                  ("Último daño registrado en Hydra", '=IFERROR(LOOKUP(2,1/(LEFT(Historial_Danio!$C$2:$C$5000,5)="HYDRA"),'
                                                     'Historial_Danio!$E$2:$E$5000),"—")')]
    for i, (k, v) in enumerate(filas, 3):
        _celda(res, i, 1, k, bold=True)
        _celda(res, i, 2, v)
    r = len(filas) + 5
    _cab(res, r, ["Formación", "Puntuación", "Qué falta"])
    for f in formaciones:
        r += 1
        _celda(res, r, 1, f["nombre"])
        _celda(res, r, 2, round(f["detalle"]["total"], 1), "0.0")
        _celda(res, r, 3, "; ".join(f["detalle"]["faltan"] + (f["detalle"].get("notas") or [])) or "—",
               fill=ROJO if f["detalle"]["faltan"] else VERDE)
    r += 2
    notas = [
        "Cómo leerlo: «Formaciones» = equipos propuestos; «Equipamiento» = artefactos a mover; «Stats_Objetivo» = "
        "stats antes y después contra los mínimos de «Referencias».",
        "Stats = base + artefactos (con ascensión) + sets + lo que RSL Helper ya incluye (Gran Salón, guardianes, "
        "maestrías, bendición, empoderamiento) + zona y reliquia de cada modo. Habilidades al nivel máximo. "
        "El aura del líder no se aplica.",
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
    from .quimera import AFIN_ES, NOMBRE_DIF, afinidad_contra
    for b in (extras or {}).get("quimera") or []:
        ctx = b["ctx"]
        partes.append("<details class='blk'><summary>🐍 Logros %s · %s <small>(%d/25 cubiertos)</small></summary>"
                      "<div class='c'>" % (e(b["nombre"]), e(AFIN_ES.get(ctx.get("afinidad"), "afinidad sin datos")),
                                           b["puntos"]))
        partes.append("<div class='s'>%s: %s</div>" % ("Tu equipo" if b["fijo"] else "Equipo de la app", e(", ".join(
            c.nombre + (" (débil)" if afinidad_contra(c.afinidad, ctx.get("afinidad")) == "debil" else "")
            for c in b["equipo"]))))
        faltan = [x for x in b["logros"] if x["estado"] == "NO"]
        if faltan:
            partes.append("<div class='falta'>Sin cubrir: %s</div>" % e("; ".join(
                "%s %d: %s" % (x["forma"], x["n"], x["necesita"]) for x in faltan)))
        for m in b["mejoras"][:4]:
            partes.append("<div class='mv'>+%d: sale <b>%s</b> → entra <b>%s</b></div>" % (
                m["ganados"], e(", ".join(c.nombre for c in m["fuera"])), e(", ".join(c.nombre for c in m["dentro"]))))
        partes.append("</div></details>")
    for fo in formaciones:
        d = fo["detalle"]
        m = fo["modo"]
        partes.append("<details class='blk'><summary>%s <small>(%.0f pts)</small></summary><div class='c'>" % (
            e(fo["nombre"]), d["total"]))
        if d["faltan"]:
            partes.append("<div class='falta'>Falta: %s</div>" % e("; ".join(d["faltan"])))
        if d.get("notas"):
            partes.append("<div>%s</div>" % e("; ".join(d["notas"])))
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
            auto = conf.texto_auto(conf.auto_de(c.nombre, m["codigo"]))
            if auto:
                partes.append("<div class='s'>🎮 %s</div>" % e(auto))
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
                e(str(h["fecha"])[:16]), e(h["modo"]), "{:,}".format(int(h["danio"] or 0)).replace(",", ".")))
        partes.append("</table></div></details>")
        partes.append("<details class='blk'><summary>Mercy de fragmentos</summary><div class='c'><table>"
                      "<tr><th>Fragmento</th><th>Rareza</th><th>Tiradas</th><th>Activa en</th></tr>")
        for m in extras.get("mercy") or []:
            partes.append("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                e(str(m["fragmento"])), e(str(m["rareza"])), m["tiradas"],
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
        if m["activo"] and not m.get("auto"):
            partes.append("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td></tr>" % (
                e(m["nombre"]), m["prec"], m["vel"], m["res"]))
    partes.append("</table><p class='s'>Valores de tu configuracion.xlsx. Las stats incluyen Gran Salón, guardianes, maestrías y bendición (RSL Helper), más la zona y la reliquia de cada modo.</p></div></details>")
    partes.append("</main><script>function f(){var q=document.getElementById('q').value.toLowerCase();"
                  "document.querySelectorAll('.blk').forEach(function(b){var t=b.textContent.toLowerCase();"
                  "b.style.display=t.indexOf(q)>-1?'':'none';if(q)b.open=true;});}</script></body></html>")
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("".join(partes))

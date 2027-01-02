"""Configuración editable (configuracion.xlsx).

Todo lo que el optimizador "sabe" de cada modo de juego (stats mínimas, pesos
de cada buff/debuff, requisitos, multiplicadores de daño, Gran Salón, jefes del
Grim Forest) está en ese libro. Para cambiar el comportamiento solo hay que
modificar una celda allí: el programa la vuelve a leer en cada ejecución y el
informe Excel enlaza sus comprobaciones a la hoja «Referencias».
"""
import functools
import os
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from .modelo import DESCRIPCION_ETIQUETA

F = "Arial"
AZUL = Font(name=F, color="0000FF")
NEGRITA = Font(name=F, bold=True, color="FFFFFF")
CAB = PatternFill("solid", fgColor="1F3864")
AMARILLO = PatternFill("solid", fgColor="FFF2CC")
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)

FUENTE_HH_HYDRA = "HellHades, 'Best Hex Champions' (jul-2026): Normal 215 / Hard 265 / Brutal 330 / Nightmare 410 ACC"
FUENTE_HH_FW = "HellHades, 'Why swapping your best gear...' : ~250 ACC para FW fase 21 (modo Normal)"
ORIENTATIVO = "Orientativo: verificar con el Stages Tool de HellHades y ajustar"

# Código, nombre, tipo, tamaño, activo, PREC, VEL, RES, peso daño, peso superv., peso utilidad, perfil, fuente
FUENTE_ABISMO = ("Jefe por dificultad (archivos del juego 12.00, raidcodex.com y gamefoliox.com, 10/12/2026): "
                 "Fácil nv 110 VIDA 1,29 M VEL 120 RES 130 PREC 100 · Normal nv 180 3,65 M VEL 200 RES 230 PREC 200 · "
                 "Difícil nv 250 9,12 M VEL 280 RES 330 PREC 300 CRIT 16,5 %/75 % · Brutal nv 280 18,07 M VEL 340 "
                 "RES 430 PREC 400 CRIT 18,8 %/100 %")
MODOS_OBSOLETOS = {"ABISMO"}   # sustituido por ABISMO_<dificultad> el 10/12/2026
MODOS = [
    ("CB_UNM", "Clan Boss Ultra Pesadilla", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 1.0, 1.0, "CB", ORIENTATIVO),
    ("HYDRA_NORMAL", "Hydra Normal", "EQUIPO", 6, "NO", 215, 0, 0, 1.0, 0.8, 1.0, "HYDRA", FUENTE_HH_HYDRA),
    ("HYDRA_DIFICIL", "Hydra Difícil", "EQUIPO", 6, "SI", 265, 0, 0, 1.0, 0.9, 1.0, "HYDRA", FUENTE_HH_HYDRA),
    ("HYDRA_BRUTAL", "Hydra Brutal", "EQUIPO", 6, "SI", 330, 0, 0, 1.0, 1.0, 1.0, "HYDRA", FUENTE_HH_HYDRA),
    ("HYDRA_PESADILLA", "Hydra Pesadilla", "EQUIPO", 6, "SI", 410, 0, 0, 1.0, 1.2, 1.0, "HYDRA", FUENTE_HH_HYDRA),
    ("QUIMERA", "Quimera", "EQUIPO", 5, "SI", 300, 0, 0, 1.0, 1.1, 1.0, "QUIMERA",
     "PREC y tamaño de equipo (5) calculados con los datos del juego; fase de dificultad máxima"),
    ("QUIMERA_PESADILLA", "Quimera Pesadilla", "EQUIPO", 5, "SI", 375, 0, 0, 1.0, 1.1, 1.0, "QUIMERA",
     "Datos del juego: RES 350 + 25 = PREC 375; VEL del jefe 285 (peor rotación)"),
    ("QUIMERA_ULTRA", "Quimera Ultra Pesadilla", "EQUIPO", 5, "SI", 425, 0, 0, 1.0, 1.2, 1.0, "QUIMERA",
     "Datos del juego: RES 400 + 25 = PREC 425; VEL del jefe 305 (peor rotación)"),
    ("QUIMERA_PESADILLA_LOGROS", "Quimera Pesadilla (logros)", "EQUIPO", 5, "SI", 375, 0, 0, 0.6, 1.2, 1.5, "QUIMERA",
     "Equipo para pruebas (logros) con daño suficiente para los cofres; mismos datos que Quimera Pesadilla"),
    ("QUIMERA_ULTRA_LOGROS", "Quimera Ultra Pesadilla (logros)", "EQUIPO", 5, "SI", 425, 0, 0, 0.6, 1.3, 1.5, "QUIMERA",
     "Equipo para pruebas (logros) con daño suficiente para los cofres; mismos datos que Quimera Ultra"),
    ("FW_NORMAL", "Guerras de Facción (Normal)", "FACCION", 5, "SI", 250, 0, 0, 0.8, 1.2, 1.0, "FASES", FUENTE_HH_FW),
    ("FW_DIFICIL", "Guerras de Facción (Difícil)", "FACCION", 5, "SI", 300, 0, 0, 0.8, 1.4, 1.0, "FASES", ORIENTATIVO),
    ("DRAGON", "Guarida del Dragón 25", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 1.0, 1.0, "DRAGON", ORIENTATIVO),
    ("ARANA", "Guarida de la Araña 25", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 0.8, 1.0, "ARANA", ORIENTATIVO),
    ("CABALLERO_FUEGO", "Castillo del Caballero de Fuego 25", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 0.9, 1.0, "FASES", ORIENTATIVO),
    ("GOLEM_HIELO", "Pico del Gólem de Hielo 25", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 1.1, 1.0, "FASES", ORIENTATIVO),
    ("GEMELOS_HIERRO", "Fortaleza de los Gemelos de Hierro", "EQUIPO", 5, "SI", 250, 0, 0, 1.0, 1.0, 1.0, "FASES", ORIENTATIVO),
    ("AMIUS_NORMAL", "Cursed City · Amius (Normal)", "EQUIPO", 5, "NO", 375, 0, 0, 1.0, 1.0, 1.0, "CB",
     "PREC calculada con los datos del juego (RES 350 + 25). Perfil de jefe (como Clan Boss) mientras no haya guía"),
    ("AMIUS_DIFICIL", "Cursed City · Amius (Difícil)", "EQUIPO", 5, "SI", 475, 0, 0, 1.0, 1.1, 1.0, "CB",
     "PREC calculada con los datos del juego (RES 450 + 25). Perfil de jefe (como Clan Boss) mientras no haya guía"),
    ("DOOM_TOWER", "Doom Tower (último piso jugado)", "EQUIPO", 5, "SI", 235, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "PREC del último piso que hayas grabado en RSL Helper; si no hay, el piso más exigente de Difícil"),
    # Dungeons difíciles y Ascensión: la fase sale del código (…_DIFICIL_10 = Difícil 10). PREC y VEL (la del jefe,
    # para actuar antes que él) se calculan con los datos del juego
    ("FK_DIFICIL_10", "Caballero de Fuego Difícil 10", "EQUIPO", 5, "SI", 345, 250, 0, 1.0, 1.0, 1.0, "FK_DIFICIL",
     "HellHades: en Difícil no se le puede bajar el medidor de turno; hace falta Congelar y muchos golpes (escudo de 21 golpes en la fase 10)"),
    ("ARANA_DIFICIL_10", "Araña Difícil 10", "EQUIPO", 5, "SI", 345, 245, 0, 1.0, 1.0, 1.0, "ARANA_DIFICIL",
     "HellHades: en Difícil la araña es inmune a control de medidor y velocidad; se usa Quemadura de HP y activarla, y daño a todos"),
    ("DRAGON_DIFICIL_10", "Dragón Difícil 10", "EQUIPO", 5, "NO", 345, 250, 0, 1.0, 1.0, 1.0, "DRAGON", "Datos del juego"),
    ("GOLEM_DIFICIL_10", "Gólem de Hielo Difícil 10", "EQUIPO", 5, "NO", 345, 250, 0, 1.0, 1.1, 1.0, "FASES", "Datos del juego"),
    ("SAND_DEVIL_25", "Necrópolis del Diablo de Arena 25", "EQUIPO", 5, "NO", 495, 0, 0, 1.0, 1.0, 1.0, "FASES",
     "Datos del juego. Cambia el número final del código para otra fase"),
    ("SHOGUN_25", "Arboleda del Shogun 25", "EQUIPO", 5, "NO", 425, 0, 0, 1.0, 1.0, 1.0, "FASES",
     "Datos del juego. Cambia el número final del código para otra fase"),
    # Granjas: Tamaño = campeones que hacen el trabajo; el resto de huecos quedan para subir de nivel a otros
    ("GRANJA_DRAGON_20", "Granja · Dragón 20 con 1 campeón", "GRANJA", 1, "SI", 225, 101, 0, 1.0, 1.2, 0.6, "GRANJA",
     "Tu forma de farmear: 1 campeón + 4 huecos para subir de nivel"),
    ("GRANJA_ARANA_DIFICIL_8", "Granja · Araña Difícil 8 con 1 campeón", "GRANJA", 1, "SI", 300, 230, 0, 1.0, 1.2, 0.6, "GRANJA",
     "Tu forma de farmear: Arix (Slayer 6 piezas) + 4 para subir de nivel"),
    ("GRANJA_SAND_DEVIL_10", "Granja · Diablo de Arena con 2 campeones", "GRANJA", 2, "SI", 300, 0, 0, 1.0, 1.2, 0.6, "GRANJA",
     "Tu forma de farmear: Gnut + Godseeker Aniri + 3 para subir de nivel. Pon en el código la fase que haces"),
    # Abyss Devourer (actualización 12.00): cooperativo en tiempo real, 3 jugadores x 2 campeones, 30 turnos del jefe.
    # PREC mínima = RES del jefe en cada dificultad (gamefoliox.com, datos del juego, 10/12/2026). Por defecto, activas
    # Difícil y Brutal. El escudo de afinidad cambia al azar: la app propone parejas de afinidades distintas
    # De más difícil a más fácil: los mejores campeones van a la dificultad alta y no se repiten en las demás
    ("ABISMO_BRUTAL", "Abyss Devourer Brutal", "PAREJAS", 2, "SI", 430, 0, 0, 1.4, 0.9, 1.0, "ABISMO", FUENTE_ABISMO),
    ("ABISMO_DIFICIL", "Abyss Devourer Difícil", "PAREJAS", 2, "SI", 330, 0, 0, 1.4, 0.8, 1.0, "ABISMO", FUENTE_ABISMO),
    ("ABISMO_NORMAL", "Abyss Devourer Normal", "PAREJAS", 2, "NO", 230, 0, 0, 1.4, 0.7, 1.0, "ABISMO", FUENTE_ABISMO),
    ("ABISMO_FACIL", "Abyss Devourer Fácil", "PAREJAS", 2, "NO", 130, 0, 0, 1.4, 0.7, 1.0, "ABISMO", FUENTE_ABISMO),
    ("GRIM_FOREST", "Grim Forest (mazo modo Normal)", "MAZO", 10, "SI", 250, 0, 0, 0.8, 1.2, 1.2, "GRIM",
     "Ayumilove / Lootbar: modo Normal con 10 campeones por mazo. HellHades: Block Debuffs es el buff más importante"),
    # Laberinto del Minotauro: PREC con los datos del juego (fase 15); requisitos genéricos de fases
    ("MINOTAURO_15", "Laberinto del Minotauro 15", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.0, 1.0, "FASES",
     "Datos del juego (fase 15). Requisitos genéricos de supervivencia y área: no hay guía fiable con contramedidas"),
    # Jefes de la Torre del Destino (Difícil). Contramedidas de HellHades «Doom Tower Bosses»; PREC: la de tu último piso (modo DOOM_TOWER)
    ("DT_KULDATH", "Doom Tower · Kuldath, Dragón de Magma", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: pone Maleficio para ignorar tus defensas → lleva Provocar"),
    ("DT_SORATH", "Doom Tower · Sorath, Araña de Escarcha", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: RES altísima salvo con Quemadura de HP; revive → Quemadura de HP y Bloquear revivir (p. ej. Lydia)"),
    ("DT_AGRETH", "Doom Tower · Agreth, Araña Abisal", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: su Veneno no se puede resistir ni bloquear, pero sí limpiar → Limpiar perjuicios"),
    ("DT_BORGOTH", "Doom Tower · Borgoth, Rey Escarabajo", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: -90 % de daño hasta destruir su VIDA máx. (al 60 % recibe todo); contraataca si atacas sin Escudo"),
    ("DT_IRAGOTH", "Doom Tower · Iragoth, Dragón Eterno", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: bloquea habilidades salvo con RES suficiente; su daño sube con tus habilidades en enfriamiento"),
    ("DT_GRYTHION", "Doom Tower · Grythion, Grifo Celestial", "EQUIPO", 5, "SI", 0, 0, 0, 1.2, 1.0, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: se hace más fuerte con el tiempo (acaba ignorando Escudo, Bloquear daño e Inmortal) → control y matarlo rápido"),
    ("DT_BOMMAL", "Doom Tower · Bommal, Cuernoatroz", "EQUIPO", 5, "SI", 330, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: Bombas difíciles de resistir → Bajar PREC. Ayumilove: PREC 330 en Difícil (100 en Normal)"),
    ("DT_ASTRANYX", "Doom Tower · Astranyx, Hada Oscura", "EQUIPO", 5, "SI", 0, 0, 0, 1.0, 1.1, 1.0, "FASES",
     "HellHades «Doom Tower Bosses»: crea copias de tus campeones; depende de su afinidad. Sin contramedida concreta: requisitos genéricos"),
]

PERFILES = {
    "CB": {"BAJA_DEF": 10, "DEBILITAR": 9, "BAJA_ATQ": 9, "INMORTAL": 10, "BLOQ_DANIO": 6, "VENENO": 9,
           "QUEMADURA_HP": 5, "SUBE_ATQ": 6, "SUBE_CRIT": 4, "SUBE_DEF": 5, "ATAQUE_ALIADO": 6, "CURACION": 6,
           "LIMPIAR": 4, "EXTIENDE_BUFFS": 7, "EXTIENDE_DEBUFFS": 6, "SANGUIJUELA": 3, "BAJA_VEL": 3,
           "SUBE_TM": 3, "REDUCE_CD": 4, "ESCUDO": 3, "PROTEGER_ALIADO": 4, "ACTIVAR_DOT": 5, "DANIO_FIJO": 3},
    "HYDRA": {"BAJA_DEF": 10, "DEBILITAR": 9, "VENENO": 6, "QUEMADURA_HP": 8, "PROVOCAR": 7, "BLOQ_BUFFS": 7,
              "BAJA_PREC": 6, "CONTROL": 4, "VELO": 5, "REVIVIR": 7, "CURACION": 6, "LIMPIAR": 6,
              "BLOQ_DEBUFFS": 6, "SUBE_ATQ": 6, "SUBE_DEF": 5, "SUBE_RES": 4, "ATAQUE_ALIADO": 7,
              "EXTIENDE_DEBUFFS": 5, "EXTIENDE_BUFFS": 4, "ESCUDO": 4, "PROTEGER_ALIADO": 5, "SUBE_TM": 4,
              "INMORTAL": 4, "REDUCE_CD": 3, "ACTIVAR_DOT": 5, "AOE": 4, "DESTRUYE_HP": 3},
    "QUIMERA": {"BAJA_DEF": 10, "DEBILITAR": 9, "BLOQ_BUFFS": 8, "BAJA_PREC": 6, "QUITA_BUFFS": 5,
                "QUEMADURA_HP": 6, "VENENO": 5, "REVIVIR": 6, "CURACION": 6, "LIMPIAR": 6, "BLOQ_DEBUFFS": 6,
                "SUBE_ATQ": 6, "SUBE_DEF": 5, "ATAQUE_ALIADO": 6, "EXTIENDE_BUFFS": 5, "EXTIENDE_DEBUFFS": 5,
                "ESCUDO": 4, "PROTEGER_ALIADO": 4, "SUBE_TM": 4, "INMORTAL": 4, "SUBE_VEL": 4},
    "FASES": {"AOE": 8, "CONTROL": 6, "BAJA_DEF": 8, "DEBILITAR": 6, "BAJA_TM": 6, "CURACION": 7, "LIMPIAR": 6,
              "REVIVIR": 7, "BLOQ_DEBUFFS": 7, "SUBE_TM": 6, "PROVOCAR": 5, "QUITA_BUFFS": 5, "ESCUDO": 5,
              "SUBE_DEF": 5, "SUBE_ATQ": 5, "PROTEGER_ALIADO": 5, "INMORTAL": 6, "BLOQ_BUFFS": 4,
              "AUMENTA_CD": 4, "SUBE_VEL": 5, "QUEMADURA_HP": 4, "VENENO": 3, "REDUC_CURA": 3},
    "DRAGON": {"BAJA_DEF": 10, "DEBILITAR": 8, "VENENO": 7, "QUEMADURA_HP": 6, "CURACION": 7, "LIMPIAR": 5,
               "BLOQ_DEBUFFS": 5, "SUBE_ATQ": 6, "SUBE_DEF": 5, "ATAQUE_ALIADO": 5, "REVIVIR": 5, "AOE": 3,
               "ESCUDO": 4, "SUBE_TM": 4, "BAJA_VEL": 4},
    "FK_DIFICIL": {"CONGELAR": 10, "MULTIGOLPE": 9, "BAJA_DEF": 8, "DEBILITAR": 7, "CURACION": 7, "REVIVIR": 6,
                   "BLOQ_DEBUFFS": 6, "LIMPIAR": 5, "ESCUDO": 5, "SUBE_ATQ": 6, "SUBE_VEL": 6, "SUBE_TM": 5,
                   "AOE": 5, "ATAQUE_ALIADO": 6, "INMORTAL": 5, "PROTEGER_ALIADO": 4},
    "ARANA_DIFICIL": {"AOE": 10, "ACTIVAR_DOT": 9, "QUEMADURA_HP": 9, "VENENO": 5, "REDUC_CURA": 6, "CURACION": 7,
                      "REVIVIR": 6, "ESCUDO": 5, "BLOQ_DEBUFFS": 6, "LIMPIAR": 5, "SUBE_ATQ": 4, "BAJA_DEF": 5,
                      "DEBILITAR": 4, "CONTROL": 4, "INMORTAL": 5},
    "GRANJA": {"AOE": 10, "ROBO_VIDA": 9, "CURACION": 8, "SANGUIJUELA": 5, "INMORTAL": 6, "REVIVIR": 5, "ESCUDO": 5,
               "BLOQ_DEBUFFS": 5, "BAJA_DEF": 4, "DEBILITAR": 3, "CONTROL": 4, "SUBE_TM": 3, "TURNO_EXTRA": 4,
               "QUEMADURA_HP": 4, "ACTIVAR_DOT": 4, "MULTIGOLPE": 3},
    "ARANA": {"AOE": 10, "CONTROL": 6, "REDUC_CURA": 8, "BAJA_TM": 5, "BAJA_DEF": 7, "DEBILITAR": 5,
              "CURACION": 5, "SUBE_ATQ": 5, "SUBE_TM": 5, "QUEMADURA_HP": 5, "VENENO": 4, "LIMPIAR": 4},
    # Abyss Devourer (archivos del juego 12.00 y HellHades, «Early Mistakes To Avoid», 10/12/2026). Bajo su escudo
    # ignora Inmortal, Bloquear daño, Escudo y Piel de piedra y no recibe daño por VIDA enemiga (sin escudo, tope 5 %);
    # Quemadura tope 1 %; Veneno -90 %; inmune a bajar VEL y TM. Cada 3 turnos: Obscure (ni daño ni perjuicios),
    # DEF -60 % y Master Seal → Limpiar y Bloquear perjuicios. Roba TM → subir TM, reducir enfriamientos, VEL y RES.
    # Gana CRIT cada turno con escudo → Bajar CRIT, Reducción de daño, Revivir. Curar con el escudo de otra afinidad
    # hace daño (Curación baja). El AoE solo carga el ojo del objetivo inicial → MULTIGOLPE
    "ABISMO": {"BAJA_DEF": 10, "DEBILITAR": 9, "ATAQUE_ALIADO": 9, "MULTIGOLPE": 8, "REDUCE_CD": 8, "SUBE_ATQ": 7,
               "SUBE_TM": 7, "LIMPIAR": 7, "BLOQ_DEBUFFS": 7, "REVIVIR": 6, "SUBE_CRIT": 6, "REDUC_DANIO": 6,
               "BAJA_CRIT": 5, "SUBE_RES": 5, "SUBE_VEL": 5, "SUBE_DEF": 4, "EXTIENDE_BUFFS": 4,
               "EXTIENDE_DEBUFFS": 3, "DANIO_FIJO": 3, "ESCUDO": 3, "CURACION": 3, "ACTIVAR_DOT": 2,
               "QUEMADURA_HP": 1, "VENENO": 0, "INMORTAL": 0, "BLOQ_DANIO": 0, "AOE": 0, "DANIO_VIDA_ENEMIGA": -6},
    "GRIM": {"BLOQ_DEBUFFS": 10, "LIMPIAR": 7, "QUEMADURA_HP": 8, "REDUC_CURA": 6, "CURACION": 7, "REVIVIR": 7,
             "BAJA_DEF": 8, "DEBILITAR": 7, "ESCUDO": 5, "PROTEGER_ALIADO": 5, "INMORTAL": 5, "SUBE_DEF": 5,
             "SUBE_ATQ": 5, "BLOQ_BUFFS": 5, "QUITA_BUFFS": 5, "SUBE_TM": 5, "BAJA_TM": 4, "AOE": 4,
             "CONTROL": 4, "VENENO": 4, "EXTIENDE_BUFFS": 4, "PROVOCAR": 3},
}

REQUISITOS = [
    ("CB_UNM", "BAJA_DEF", 30), ("CB_UNM", "BAJA_ATQ|INMORTAL|BLOQ_DANIO", 40), ("CB_UNM", "DEBILITAR", 10),
    ("HYDRA_*", "BAJA_DEF", 30), ("HYDRA_*", "DEBILITAR", 15), ("HYDRA_*", "PROVOCAR|CONTROL", 15),
    ("HYDRA_*", "CURACION|REVIVIR", 20),
    ("QUIMERA", "BAJA_DEF", 30), ("QUIMERA", "BLOQ_BUFFS|QUITA_BUFFS", 15), ("QUIMERA", "CURACION|REVIVIR", 20),
    ("FW_*", "CURACION|REVIVIR|ESCUDO|PROTEGER_ALIADO|INMORTAL", 25), ("FW_*", "BAJA_DEF|DEBILITAR", 10),
    ("DRAGON", "BAJA_DEF", 25), ("DRAGON", "CURACION|REVIVIR|ESCUDO", 20),
    ("ARANA", "AOE", 30), ("ARANA", "REDUC_CURA|CONTROL", 10),
    ("CABALLERO_FUEGO", "BAJA_TM|AUMENTA_CD", 15), ("CABALLERO_FUEGO", "CURACION|ESCUDO|REVIVIR", 15),
    ("GOLEM_HIELO", "CURACION|REVIVIR", 25), ("GEMELOS_HIERRO", "CURACION|REVIVIR|ESCUDO", 20),
    ("GRIM_FOREST", "BLOQ_DEBUFFS", 30), ("GRIM_FOREST", "CURACION|REVIVIR", 20),
    ("FK_DIFICIL_*", "CONGELAR", 40), ("FK_DIFICIL_*", "MULTIGOLPE", 20),
    ("FK_DIFICIL_*", "CURACION|REVIVIR|ESCUDO|INMORTAL", 20),
    ("ARANA_DIFICIL_*", "AOE", 30), ("ARANA_DIFICIL_*", "ACTIVAR_DOT|QUEMADURA_HP", 20),
    ("ARANA_DIFICIL_*", "CURACION|REVIVIR|ESCUDO|INMORTAL", 15),
    ("DRAGON_DIFICIL_*", "BAJA_DEF", 25), ("DRAGON_DIFICIL_*", "CURACION|REVIVIR|ESCUDO", 20),
    ("GOLEM_DIFICIL_*", "CURACION|REVIVIR", 25), ("SAND_DEVIL_*", "CURACION|REVIVIR|ESCUDO", 20),
    ("SHOGUN_*", "CURACION|REVIVIR|ESCUDO", 20),
    ("GRANJA_*", "CURACION|ROBO_VIDA|SANGUIJUELA|INMORTAL|ESCUDO", 40), ("GRANJA_*", "AOE", 25),
    ("AMIUS_*", "BAJA_DEF", 30), ("AMIUS_*", "DEBILITAR", 10), ("AMIUS_*", "CURACION|REVIVIR|ESCUDO|INMORTAL", 20),
    ("DOOM_TOWER", "CURACION|REVIVIR|ESCUDO", 20), ("DOOM_TOWER", "BAJA_DEF|DEBILITAR", 10),
    ("ABISMO", "BAJA_DEF|DEBILITAR", 20), ("ABISMO", "LIMPIAR|BLOQ_DEBUFFS", 10),
    ("MINOTAURO_*", "CURACION|REVIVIR|ESCUDO|INMORTAL", 15), ("MINOTAURO_*", "AOE", 10),
    ("DT_*", "CURACION|REVIVIR|ESCUDO|INMORTAL", 20),
    ("DT_KULDATH", "PROVOCAR", 30), ("DT_SORATH", "QUEMADURA_HP", 30), ("DT_SORATH", "BLOQ_REVIVIR", 10),
    ("DT_AGRETH", "LIMPIAR", 30), ("DT_BORGOTH", "DESTRUYE_HP", 30), ("DT_BORGOTH", "ESCUDO", 20),
    ("DT_IRAGOTH", "SUBE_RES|BLOQ_DEBUFFS|LIMPIAR", 15), ("DT_GRYTHION", "CONTROL", 15),
    ("DT_BOMMAL", "BAJA_PREC", 30),
]

# Requisitos añadidos después: se aplican aunque tu hoja Requisitos sea anterior (si no tienes ya esa fila)
REQUISITOS_SIEMPRE = [
    # Quimera, forma Víbora: cada muerte da Necrosis al resto y solo se quita resucitando (ayumilove, Chimera Guide);
    # el Duelo del Carnero mata a menudo al de menos daño crítico
    ("QUIMERA", "REVIVIR", 15),
]

MULTIPLICADORES = [
    ("BAJA_DEF", 1.50, "Reducción de defensa del objetivo; el efecto real depende de la defensa del jefe"),
    ("DEBILITAR", 1.25, "Weaken 25 %: +25 % de daño recibido"),
    ("SUBE_ATQ", 1.20, "Aumento de ataque 50 % (solo beneficia a quien escala con ATQ)"),
    ("SUBE_CRIT", 1.08, "Aumento de prob./daño crítico"),
    ("ATAQUE_ALIADO", 1.15, "Turnos de ataque adicionales para el equipo"),
    ("VENENO", 1.15, "Daño de veneno contra jefes con mucha vida"),
    ("QUEMADURA_HP", 1.10, "Quemadura de HP"),
    ("SUBE_TM", 1.08, "Más turnos de equipo"),
    ("BAJA_VEL", 1.05, "El jefe actúa menos"),
]

GRAN_SALON = [  # stat, valores nivel 1..10
    ("HP", [2, 3, 4, 6, 8, 10, 12, 14, 17, 20], "% sobre base. Tabla exacta del juego (captura del usuario 02/12/2026)"),
    ("ATQ", [2, 3, 4, 6, 8, 10, 12, 14, 17, 20], "% sobre base. Tabla exacta del juego"),
    ("DEF", [2, 3, 4, 6, 8, 10, 12, 14, 17, 20], "% sobre base. Tabla exacta del juego"),
    ("DCRIT", [3, 5, 8, 10, 13, 15, 18, 20, 23, 25], "Nivel 10 = 25 exacto; niveles intermedios aproximados"),
    ("PREC", [8, 16, 24, 32, 40, 48, 56, 64, 72, 80], "Nivel 10 = 80 exacto; niveles intermedios aproximados"),
    ("RES", [8, 16, 24, 32, 40, 48, 56, 64, 72, 80], "Nivel 10 = 80 exacto; niveles intermedios aproximados"),
]
GRAN_SALON_NIVELES = [  # afinidad, HP, ATQ, DEF, DCRIT, RES, PREC (niveles del usuario)
    ("magic", 7, 6, 7, 10, 10, 10),
    ("spirit", 10, 9, 8, 10, 10, 10),
    ("force", 10, 10, 10, 10, 10, 10),
    ("void", 10, 10, 10, 10, 10, 10),
]

GRIM_JEFES = [
    ("Mimic", "REDUC_CURA", "Ayumilove: usar reducción de curación contra Mimic"),
    ("Tauraze the Bestial Flame", "BLOQ_DEBUFFS|LIMPIAR", "Ayumilove: alterna Quemadura de HP y Bloqueo de habilidades (contramedida inferida)"),
    ("Maximoz the Weeping Blade", "BLOQ_DEBUFFS", "Ayumilove: Block Debuffs constante"),
    ("Maximoz the Weeping Blade", "QUEMADURA_HP", "Ayumilove: HP Burn para superar su Poison Cloud"),
    ("Leshun the Entangled One", "QUEMADURA_HP", "Ayumilove: HP Burn para superar sus pasivas defensivas"),
    ("Draugnell the Eternal Gatherer", "BLOQ_DEBUFFS", "Genérico: completar con la guía del jefe"),
    ("Isheth the Crimson Siren", "BLOQ_DEBUFFS", "Genérico: completar con la guía del jefe"),
    ("Phrygius the Trovemaster", "BLOQ_DEBUFFS", "Genérico: completar con la guía del jefe"),
]

AJUSTES = [
    ("nivel_minimo", 50, "Solo se consideran campeones de este nivel o superior"),
    ("ignorar_almacen", "SI", "SI = no usar campeones guardados en el Almacén"),
    ("excluir_campeones", "", "Nombres separados por ';' que nunca se propondrán"),
    ("proteger_equipo_de", "", "Nombres separados por ';' cuyos artefactos no se tocarán"),
    ("candidatos_por_modo", 16, "Campeones preseleccionados por modo antes de combinar (más = más lento)"),
    ("quimera_imprescindibles", "", "Campeones de tu equipo de Quimera que la app NO debe proponer cambiar en los logros "
     "(separados por «;»). Ya se protege sola a quien hace al menos el 15 % del daño en tus partidas grabadas"),
    ("construir_quimera", "SI", "SI: plan pieza a pieza (hoja Construir) para los de tu equipo fijo de Quimera que no "
     "llegan a su PREC/VEL o van sin equipar. Nunca les baja la VEL que ya tienen"),
    ("construir_quimera_de_todos", "NO", "SI: esos planes pueden quitar piezas a cualquier campeón menos a sus "
     "compañeros de equipo (guardas el equipo de los demás en el juego y lo cambias antes de jugar). NO: no tocan "
     "las piezas de tus otros equipos fijos"),
    ("subir_danio", "SI", "SI: hoja Subir_Danio con las piezas que más suben el daño de los que pegan en cada modo "
     "(tu equipo fijo o el de la app). Nunca les baja la VEL, respeta la PREC del modo y no toca tus otros equipos fijos"),
    ("compartir_piezas_presets", "SI", "SI: los planes para subir el daño pueden usar piezas que lleva otro de tus "
     "equipos en OTRO modo (se comparten con los sets predefinidos del juego: una pieza con Maud en CB y con Mad Hatter "
     "en Hydra). Nunca las de sus compañeros del mismo equipo. NO: no toca ningún otro equipo fijo"),
    ("exportar_movil", "SI", "SI: al terminar crea informes/raid_movil.zip para la web del móvil y lo copia a tu "
     "Google Drive (Google Drive para ordenador)"),
    ("carpeta_movil", "AUTO", "Carpeta donde copiar raid_movil.zip. AUTO: busca «Mi unidad»/«My Drive» de Google Drive "
     "para ordenador"),
    ("piezas_minimas_propuesta", 6, "Artefactos principales equipados (arma, casco, escudo, guantes, pechera, botas; máx. 6) para que la app proponga a un campeón en un equipo o como sustituto. Los de tus equipos se analizan siempre"),
    ("optimizar_equipamiento", "SI", "SI = proponer cambios de artefactos para alcanzar las stats"),
    ("usar_artefactos_de_otros", "SI", "SI = se pueden mover artefactos que lleva otro campeón no prioritario"),
    ("equipos_guardados_juego", "SI", "SI = usas los equipos guardados (presets) del juego: una misma pieza puede estar "
     "en varios campeones de modos distintos; nunca se comparte dentro del mismo equipo"),
    ("candidatos_por_ranura", 10, "Artefactos por ranura que se prueban en la búsqueda"),
    ("ancho_busqueda", 250, "Combinaciones parciales que se conservan en cada paso (más = mejor y más lento)"),
    ("mejora_minima_pct", 5, "Solo se propone cambiar el equipo si mejora al menos este % (evita cambios inútiles)"),
    ("equipos_hydra", 3, "Nº de equipos distintos para Hydra (uno por llave)"),
    ("fuente_datos", "AUTO", "De dónde se lee la cuenta: AUTO = RSL Helper y, si no está, el archivo de la carpeta "
     "«importar»; RSLHELPER = solo RSL Helper; ARCHIVO = solo archivo de exportación (Gestal, Xtender, RaidExtractor…)"),
    ("archivo_importacion", "", "Archivo o carpeta con la exportación de la cuenta (vacío = carpeta «importar» de la app)"),
    ("rslhelper_carpeta", "", "Carpeta Config de RSL Helper (vacío = %APPDATA%\\RslHelper\\Config)"),
    ("rslhelper_instalacion", "", "Carpeta donde está instalado RSL Helper (vacío = buscarla sola). De ahí se lee rslSim.dat"),
    ("minimos_automaticos", "SI", "SI = calcular PREC mínima de cada modo con los datos del juego (la fase más exigente o la más reciente)"),
    ("rslhelper_puerto", 8080, "Puerto WebSocket de RSL Helper (Sellfile Creator)"),
    ("modos_automaticos", "SI", "SI = además de la hoja Modos, la app crea un modo por cada familia de fases del juego "
     "(campaña, dungeons normal/difícil, cada facción, Doom Tower, Cursed City) según tu progreso, con su granja"),
    ("optimizar_equipo_auto", "NO", "SI = también optimiza el equipamiento de los modos automáticos (mucho más lento)"),
    ("optimizar_equipo_fw", "NO", "SI = también optimiza el equipo de cada facción de Guerras de Facción (más lento)"),
    ("comprobar_actualizaciones", "SI", "SI = avisa (una vez al día) si hay una versión nueva de la app en GitHub"),
    ("actualizar_automaticamente", "SI", "SI = al arrancar, la app se actualiza sola desde GitHub (una vez al día; "
     "nunca toca cuentas/, datos/ ni informes/). NO = solo con actualizar.bat"),
    ("rslhelper_calibrar", "SI", "SI = usar las stats del juego que guarda RSL Helper para calibrar (maestrías, bendiciones…)"),
    ("minimo_vel_soporte", 0, "Velocidad mínima deseada para soportes (0 = sin mínimo)"),
    ("equipos_abismo", 3, "Abyss Devourer: parejas por dificultad activa (3 llaves por semana, reinicio el martes; "
     "12 batallas y 24 campeones por rotación de 28 días). Las dificultades no comparten campeones"),
    ("abismo_usados", "", "Abyss Devourer: campeones ya usados en esta rotación, separados por ';'. No se proponen hasta "
     "el reinicio. Vacía la celda al empezar la rotación nueva"),
]


BONOS_ZONA = [  # zona (código o prefijo*), stat, valor total actual
    ("HYDRA_*", "HP", 6, "% · nivel 3/10 (captura del usuario, 02/12/2026)"),
    ("HYDRA_*", "ATQ", 4, "% · nivel 2/10"),
    ("HYDRA_*", "DEF", 4, "% · nivel 2/10"),
    ("HYDRA_*", "IGNORA_DEF", 20, "% · nivel 10/10"),
    ("HYDRA_*", "VEL", 14, "puntos · nivel 7/10"),
    ("HYDRA_*", "DCRIT", 18, "% · nivel 6/10"),
    ("HYDRA_*", "RES", 72, "puntos · nivel 9/10"),
    ("HYDRA_*", "PREC", 40, "puntos · nivel 5/10"),
    ("CABALLERO_FUEGO", "VEL", 0, "Rellenar con tus niveles (Gran Salón > Area Bonuses)"),
]

RELIQUIAS = [  # campeón, modos, reliquia, nivel, daño a jefes %, HP, ATQ, DEF, VEL, PREC, RES, PCRIT, DCRIT, nota
    ("Titus", "HYDRA_PESADILLA", "Scroll of the Unseen", None, 10, None, None, None, None, None, None, None, None,
     "2 piedras = +10 % daño a jefes (dato del usuario). Una se toma prestada de la reliquia de Othorion"),
    ("Galleus Bloodcrest", "*", "Gilded Dragonstone", 9, None, None, None, None, None, None, None, None, None,
     "Captura de RSL Helper: nivel 9. Stats calculadas del catálogo del juego"),
]

# facción (código interno del juego), rareza, HP%, ATQ%, DEF%, VEL, PREC, RES, excepciones, nota
_L = ("Legendary",)
GUARDIANES = [
    ("BannerLords", "Legendary", 10, 10, 10, 0, 30, 30, "HYDRA_*:HP", "Hidalgos: VEL vacío. El usuario quita el de HP antes de Hydra (Titus)"),
    ("BannerLords", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("HighElves", "Legendary", 10, 10, 10, 10, 30, 30, "", "Altos Elfos: completo"),
    ("HighElves", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("SacredOrder", "Legendary", 10, 10, 0, 0, 0, 0, "", "Orden Sagrada: PREC/RES vacío; DEF y VEL bloqueados"),
    ("SacredOrder", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Barbarians", "Legendary", 10, 10, 0, 0, 0, 0, "", "Bárbaros: PREC/RES vacío; DEF y VEL bloqueados"),
    ("Barbarians", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("OgrynTribes", "Legendary", 10, 10, 10, 0, 30, 30, "", "Tribus Ogryn: VEL vacío"),
    ("OgrynTribes", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("LizardMen", "Legendary", 0, 0, 0, 0, 0, 0, "", "Hombres Lagarto: legendarios sin guardianes"),
    ("LizardMen", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Skinwalkers", "Legendary", 10, 10, 10, 10, 30, 30, "", "Cambiapieles: completo"),
    ("Skinwalkers", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Orcs", "Legendary", 10, 10, 10, 0, 30, 30, "", "Orcos: VEL vacío"),
    ("Orcs", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Demonspawn", "Legendary", 10, 10, 0, 0, 0, 0, "", "Engendros Demoníacos: solo HP y ATQ"),
    ("Demonspawn", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("UndeadHordes", "Legendary", 10, 10, 10, 10, 30, 30, "", "Hordas No Muertas: completo"),
    ("UndeadHordes", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("DarkElves", "Legendary", 10, 10, 0, 0, 30, 30, "", "Elfos Oscuros: DEF vacío, VEL bloqueado"),
    ("DarkElves", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("KnightsRevenant", "Legendary", 10, 10, 10, 10, 30, 30, "", "Caballeros Revenantes: completo"),
    ("KnightsRevenant", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Dwarves", "Legendary", 10, 10, 0, 0, 30, 30, "", "Enanos: DEF vacío, VEL bloqueado"),
    ("Dwarves", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Samurai", "Legendary", 10, 10, 0, 0, 0, 0, "", "Shadowkin (código interno Samurai): solo HP y ATQ"),
    ("Samurai", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("NyresanElves", "Legendary", 0, 0, 0, 0, 0, 0, "", "Sylvan Watchers (código interno NyresanElves): legendarios sin guardianes"),
    ("NyresanElves", "Epic", 10, 10, 10, 6, 15, 15, "", ""),
    ("Argonites", "Legendary", 0, 0, 0, 0, 0, 0, "", "Argonitas: legendarios sin guardianes"),
    ("Argonites", "Epic", 10, 10, 0, 0, 15, 15, "", "Argonitas épicos: DEF vacío, VEL bloqueado"),
]

CAMPEONES_ESPECIALES = [
    ("Titus", "ATACANTE", "HP", "", "*",
     "Indicado por el usuario: pega más con poca vida (escudo). Quitar Guardianes de facción antes de Hydra", ""),
    ("Vault Keeper Wixwell", "SOPORTE", "", "VEL;PREC", "*",
     "Propuesta de compañeros: Protection de 9 piezas (+5 % de daño por buff a los aliados) en vez de Reflex",
     "Protection"),
]
EQUIPOS_FIJOS = []

# Batallas que RSL Helper no grabó: fecha, código de modo, daño total, campeones (hasta 6) y nota
BATALLAS_MANUALES = [
    ("2026-12-06", "HYDRA_PESADILLA", 4430000000, "Androc", "Wixwell", "Titus", "Pheidi", "Mad Hatter", "Lamasu",
     "Equipo predefinido de Hydra Pesadilla (captura «Team Performance»; Titus 3.669 M, Hatter 729 M)"),
]


# modo, dificultad/fase, RES enemigo naranja (= PREC necesaria), PREC enemigo naranja (= RES necesaria),
# VEL enemigo máx., fecha de consulta, fuente
FASES_HH = [
    ("HYDRA_NORMAL", "Normal", 215, None, None, "07/2026",
     "HellHades, 'Best Hex Champions in RAID' (Stages Tool): mínimo 215 ACC"),
    ("HYDRA_DIFICIL", "Hard", 265, None, None, "07/2026", "HellHades, 'Best Hex Champions in RAID': 265 ACC"),
    ("HYDRA_BRUTAL", "Brutal", 330, None, None, "07/2026", "HellHades, 'Best Hex Champions in RAID': 330 ACC"),
    ("HYDRA_PESADILLA", "Nightmare", 410, None, None, "07/2026", "HellHades, 'Best Hex Champions in RAID': 410 ACC"),
    ("FW_NORMAL", "Fase 21", 250, None, None, "", "HellHades, 'Why swapping your best gear...': ~250 ACC en fase 21"),
    ("CB_UNM", "Ultra Pesadilla", None, None, None, "", "Copiar del Stages Tool: hellhades.com/raid/stages-tool/"),
    ("QUIMERA", "(tu dificultad)", None, None, None, "", "Copiar del Stages Tool"),
    ("DRAGON", "Fase 25", None, None, None, "", "Copiar del Stages Tool"),
    ("ARANA", "Fase 25", None, None, None, "", "Copiar del Stages Tool"),
    ("CABALLERO_FUEGO", "Fase 25", None, None, None, "", "Copiar del Stages Tool"),
    ("GOLEM_HIELO", "Fase 25", None, None, None, "", "Copiar del Stages Tool"),
    ("FW_DIFICIL", "Fase 21", None, None, None, "", "Copiar del Stages Tool (sección Faction Wars)"),
]
MERCY = [  # fragmento, rareza, tiradas sin rareza para activar, prob. base %, incremento % por tirada, fuente
    ("Ancient", "Epic", 20, 8, 2, "HellHades / raidshadowlegends.com"),
    ("Ancient", "Legendary", 200, 0.5, 5, "HellHades / BlueStacks (algunas guías dicen +0,5 %: verificar)"),
    ("Void", "Epic", 20, 8, 2, "HellHades / raidshadowlegends.com"),
    ("Void", "Legendary", 200, 0.5, 5, "HellHades / BlueStacks (algunas guías dicen +0,5 %: verificar)"),
    ("Sacred", "Legendary", 12, 6, 2, "BlueStacks / raidshadowlegends.com"),
    ("Primal", "Legendary", 75, 1, 1, "Ayumilove / GBAtemp (ago-2026): +1 % por tirada tras 75 (Plarium no publica cifras)"),
    ("Primal", "Mythic", 200, 0.5, 10, "Ayumilove / GBAtemp (ago-2026): +10 % por tirada tras 200 (Plarium no publica cifras)"),
]
REGLAS_ART = [
    ("rango_minimo", 5, "Artefactos libres por debajo de este rango se proponen para vender"),
    ("umbral_guardar", 60, "Puntuación de secundarias a partir de la cual se guarda"),
    ("umbral_mejorar", 25, "Puntuación mínima para proponer subir de nivel (si nivel < 16)"),
    ("guardar_con_vel", "SI", "SI = guardar siempre piezas nivel 12+ con VEL secundaria"),
    ("peso_VEL", 4, "Peso por punto"), ("peso_PCRIT", 1.5, "Peso por %"), ("peso_DCRIT", 1.2, "Peso por %"),
    ("peso_PREC", 1, "Peso por punto"), ("peso_RES", 0.8, "Peso por punto"), ("peso_ATQ%", 1.5, "Peso por %"),
    ("peso_DEF%", 1.5, "Peso por %"), ("peso_HP%", 1.5, "Peso por %"), ("peso_ATQ", 0.02, "Plana: poco valor"),
    ("peso_DEF", 0.02, "Plana: poco valor"), ("peso_HP", 0.002, "Plana: poco valor"),
]
REGLAS_LIMPIEZA = [
    ("sets_obsoletos", "", "Sets que consideras obsoletos, separados por ';' (código del juego, ej. AttackPower;Hp)"),
    ("accesorios_sin_faccion", "SI", "SI = proponer accesorios de facciones sin campeones tuyos a nivel 50+"),
    ("rarezas_campeon", "Common;Uncommon", "Rarezas de campeón que pueden proponerse como relleno"),
    ("nivel_max_campeon", 10, "Solo se proponen campeones de relleno hasta este nivel"),
    ("dias_obsoleto", 180, "Artefacto libre que nadie ha equipado en estos días (dato de RSL Helper) = obsoleto"),
]
CUENTA_HOJAS = ("GranSalon_Niveles", "Bonos_Zona", "Guardianes", "Reliquias", "Ajustes_Campeon", "Equipos_Fijos",
                "Batallas_Manuales", "Piedras", "Stats_Juego", "Talentos", "Construir", "Automatico",
                "Campo_Pruebas")


def _cabecera(ws, titulos, anchos):
    for i, (t, w) in enumerate(zip(titulos, anchos), 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = NEGRITA
        c.fill = CAB
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"


def _fila(ws, r, valores, editable_desde=1):
    for i, v in enumerate(valores, 1):
        c = ws.cell(row=r, column=i, value=v)
        c.font = AZUL if i >= editable_desde else Font(name=F)
        c.border = BORDE


def _hoja_batallas(wb, filas=None):
    ws = wb.create_sheet("Batallas_Manuales", wb.sheetnames.index("Equipos_Fijos") + 1
                         if "Equipos_Fijos" in wb.sheetnames else None)
    _cabecera(ws, ["Fecha (AAAA-MM-DD)", "Código modo", "Daño total", "Campeón 1", "Campeón 2", "Campeón 3",
                   "Campeón 4", "Campeón 5", "Campeón 6", "Nota"], [14, 18, 16, 16, 16, 16, 16, 16, 16, 60])
    lista = BATALLAS_MANUALES if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=3).number_format = "#,##0"
    ws.cell(row=len(lista) + 3, column=1,
            value="Para batallas que RSL Helper no grabó (copia los datos de la pantalla «Team Performance»). Cuentan en "
                  "el historial de daño y como tu equipo de ese modo si son las más recientes.").font = Font(name=F, italic=True)
    return ws


PIEDRAS = [  # piedra, rareza, forma, libres, engastadas, nota
    ("EJEMPLO Boss Slayer", "Mythic", "Circular", 0, 2, "Relic Index de RSL Helper → Stones: cuenta las libres (free) y engastadas"),
]
COFRES = [  # código modo, daño mínimo del último cofre, nota
    ("ABISMO_BRUTAL", 16500000, "Daño del equipo de 3 jugadores. Divine 2,7-6,2 M · Celestial 6,2-11,3 M · "
                                "Transcendent 11,3-16,5 M · Prestige más de 16,5 M (gamefoliox.com, 10/12/2026)"),
    ("ABISMO_DIFICIL", 8300000, "Daño del equipo de 3 jugadores. Grandmaster 1,3-3,2 M · Ultimate 3,2-5,5 M · "
                                "Mythical 5,5-8,3 M · Divine más de 8,3 M"),
    ("ABISMO_NORMAL", 3300000, "Knight 0,55-1,3 M · Guardian 1,3-2,4 M · Master 2,4-3,3 M · Grandmaster más de 3,3 M"),
    ("ABISMO_FACIL", 1200000, "Novice 0,2-0,5 M · Adept 0,5-0,9 M · Warrior 0,9-1,2 M · Knight más de 1,2 M"),
    ("QUIMERA_ULTRA", 112500000, "Captura del juego (08/12/2026), Ultra Pesadilla: Guardian 24,15-40 M · Master 40-80,4 M · "
                                 "Grandmaster 80,4-112,5 M · Ultimate más de 112,5 M"),
    ("QUIMERA_PESADILLA", 84000000, "Captura del juego (08/12/2026), Pesadilla: Knight 18-30 M · Guardian 30-60 M · "
                                    "Master 60-84 M · Grandmaster más de 84 M"),
]


def _hoja_cofres(wb, filas=None):
    ws = wb.create_sheet("Cofres")
    _cabecera(ws, ["Código modo", "Daño mínimo del último cofre", "Nota"], [24, 18, 80])
    lista = COFRES if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=2).number_format = "#,##0"
    ws.cell(row=len(lista) + 3, column=1,
            value="Daño que pide el último cofre de cada modo (lo muestra el juego). El informe (hoja Cofres) compara tu "
                  "mejor daño real de cada equipo con este valor. Los modos _LOGROS usan el umbral de su dificultad.").font = \
        Font(name=F, italic=True)
    return ws


CONSTRUIR = [  # campeón, stats a maximizar (por orden), mínimos, modos o campeones cuyas piezas no se tocan, nota, set
    ("EJEMPLO Pelops the Victor", "HP; RES", "VEL>Androc; PREC>=410", "HYDRA_PESADILLA",
     "Ejemplo: quita «EJEMPLO » y pon tu campeón. Mínimos en la zona del modo; VEL>Nombre = más rápido que ese campeón",
     "Protection"),
]


AUTOMATICO = [  # modo (código, «HYDRA*» o «*»), campeón, abrir con, prioridad 1, 2, 3, no usar, nota
    ("EJEMPLO HYDRA_PESADILLA", "Titus Blackplume", "A2", "A2", "", "", "A3",
     "Ejemplo: quita «EJEMPLO ». A3 desactivada: su Protección de aliado le hace recibir daño de más en sus escudos"),
]


def _hoja_automatico(wb, filas=None):
    ws = wb.create_sheet("Automatico")
    _cabecera(ws, ["Modo (código, HYDRA* o *)", "Campeón", "Abrir con", "Prioridad 1", "Prioridad 2", "Prioridad 3",
              "No usar", "Nota"], [26, 26, 10, 11, 11, 11, 14, 80])
    lista = AUTOMATICO if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    ws.cell(row=len(lista) + 3, column=1,
            value="Lo que tienes puesto en el automático del juego (Abrir con, prioridades y habilidades desactivadas). "
                  "La app no lo cambia en el juego: lo muestra junto a cada equipo en Formaciones y en el informe para el "
                  "móvil. Habilidades: A1, A2, A3, A4… (A4 = Metamorph u otra cuarta habilidad).").font = Font(name=F, italic=True)
    return ws


CAMPO_PRUEBAS = [
    ("EJEMPLO PRINCIPAL", "Vallaryn", "", "Campeones del grupo PRINCIPAL de la rotación (x9): uno por fila"),
    ("EJEMPLO SECUNDARIO", "Pelops the Victor", "", "Grupo SECUNDARIO (x1,5): el principal de la rotación anterior"),
    ("EJEMPLO JEFES", "Sand Devil", "Scarab King", "Cada pareja de jefes de la rotación (9 por rotación)"),
]


def _hoja_campo_pruebas(wb, filas=None):
    ws = wb.create_sheet("Campo_Pruebas")
    _cabecera(ws, ["Tipo (PRINCIPAL, SECUNDARIO o JEFES)", "Campeón o jefe 1", "Jefe 2", "Nota"], [30, 28, 24, 80])
    lista = CAMPO_PRUEBAS if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    ws.cell(row=len(lista) + 3, column=1,
            value="Campo de Pruebas (Champion Proving Grounds): apunta los campeones de los grupos de la rotación "
                  "actual y las parejas de jefes, tal como los ves en el juego. Quita «EJEMPLO » para que cuenten. "
                  "La app propone, para cada pareja, el equipo con más campeones de los grupos que aguante.").font = \
        Font(name=F, italic=True)
    return ws


def _hoja_construir(wb, filas=None):
    ws = wb.create_sheet("Construir")
    _cabecera(ws, ["Campeón", "Maximizar (stats por orden)", "Mínimos en la zona del modo (VEL>=250; PREC>=410; VEL>Androc)",
                   "No tocar piezas de (modos o campeones)", "Nota",
                   "Set obligatorio (nombre en inglés, ej. Protection = las 9 piezas de ese set)"], [24, 22, 26, 34, 70, 24])
    lista = CONSTRUIR if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    ws.cell(row=len(lista) + 3, column=1,
            value="Plan pieza a pieza para el campeón que quieras montar con TODO tu inventario y las piezas de otros "
                  "campeones (dice de quién sale cada una). El informe lo da en la hoja «Construir». No equipa nada: "
                  "es una propuesta que haces tú en el juego.").font = Font(name=F, italic=True)
    return ws


# Talent Tree (actualización 12.00): 4 alianzas con 4 facciones cada una. Códigos internos de facción del juego
ALIANZAS = {
    "Telerian League": ["BannerLords", "HighElves", "SacredOrder", "Barbarians"],
    "Gaellen Pact": ["OgrynTribes", "LizardMen", "Skinwalkers", "Orcs"],
    "The Corrupted": ["Demonspawn", "UndeadHordes", "DarkElves", "KnightsRevenant"],
    "Nyresan Union": ["Dwarves", "Samurai", "NyresanElves", "Argonites"],
}
NOMBRE_FACCION = {"Samurai": "Shadowkin", "NyresanElves": "Sylvan Watchers"}
STATS_TALENTO = ("HP", "ATQ", "DEF", "VEL", "PCRIT", "DCRIT", "RES", "PREC", "DANIO")
TALENTOS = [  # facción o alianza, modos (código, prefijo* o *), stat, valor, nota
    ("EJEMPLO BannerLords", "*", "HP", 15, "Faction Pin «Tough Old Souls»: +15 % HP en todos los modos (HellHades, 03/12/2026)"),
    ("EJEMPLO BannerLords", "CB_*", "DANIO", 10, "Core Pin «Demon Hunters»: +10 % de daño al Demon Lord"),
]


def _hoja_talentos(wb, filas=None):
    ws = wb.create_sheet("Talentos", wb.sheetnames.index("Guardianes") + 1 if "Guardianes" in wb.sheetnames else None)
    _cabecera(ws, ["Facción (código) o alianza", "Modos (código, prefijo* o * = todos)", "Stat", "Valor", "Nota"],
              [26, 26, 9, 8, 80])
    lista = TALENTOS if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    r = len(lista) + 3
    ws.cell(row=r, column=1, value="Talent Tree del Gran Salón (actualización 12.00). Una fila por Pin activado que dé "
            "un bono que quieras que cuente: Faction Pin = modos «*»; Core/Power Pin = el modo concreto (CB_*, HYDRA_*, "
            "QUIMERA_*, DRAGON, FW_*, DOOM_TOWER…). Stat: HP, ATQ, DEF (en %), VEL, RES, PREC (puntos), PCRIT, DCRIT (%) o "
            "DANIO (% de daño). Las filas que empiezan por EJEMPLO no cuentan.").font = Font(name=F, italic=True)
    ws.cell(row=r + 1, column=1, value="Si el campeón tiene fila en Stats_Juego, los bonos de modos «*» ya van en la "
            "ficha del juego y no se suman otra vez.").font = Font(name=F, italic=True)
    ws.cell(row=r + 3, column=1, value="Alianza").font = Font(name=F, bold=True)
    ws.cell(row=r + 3, column=2, value="Facciones (código interno → nombre)").font = Font(name=F, bold=True)
    for i, (al, facs) in enumerate(ALIANZAS.items(), r + 4):
        ws.cell(row=i, column=1, value=al).font = Font(name=F)
        ws.cell(row=i, column=2, value=", ".join(f + (" (%s)" % NOMBRE_FACCION[f] if f in NOMBRE_FACCION else "")
                                                  for f in facs)).font = Font(name=F)
    return ws


FORMAS_PIEDRA = {1: "Circular", 2: "Triangular", 3: "Cuadrada", 4: "Diamante", 5: "Pentagonal"}


def _hoja_piedras(wb, filas=None):
    ws = wb.create_sheet("Piedras", wb.sheetnames.index("Reliquias") + 1 if "Reliquias" in wb.sheetnames else None)
    _cabecera(ws, ["Piedra (nombre en inglés del juego)", "Rareza", "Forma", "Libres", "Engastadas", "Nota"],
              [30, 11, 12, 8, 11, 70])
    lista = PIEDRAS if filas is None else filas
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    ws.cell(row=len(lista) + 3, column=1,
            value="Inventario de piedras de reliquia (RSL Helper no lo guarda en archivo: cópialo de su Relic Index → "
                  "Stones). Una piedra solo encaja en un hueco de su misma forma. El informe (hoja Piedras_Libres) añade "
                  "el efecto de cada una y el total libre por forma.").font = Font(name=F, italic=True)
    return ws


def _hoja_stats_juego(wb, filas=None):
    ws = wb.create_sheet("Stats_Juego", wb.sheetnames.index("Ajustes_Campeon") + 1
                         if "Ajustes_Campeon" in wb.sheetnames else None)
    _cabecera(ws, ["Campeón", "HP", "ATQ", "DEF", "VEL", "Prob. crít. %", "Daño crít. %", "RES", "PREC",
                   "Fecha (AAAA-MM-DD)", "Nota"], [24, 9, 8, 8, 7, 9, 9, 7, 7, 13, 60])
    lista = filas if filas is not None else [("EJEMPLO Mad Hatter", 82389, 1963, 3028, 324, 33, 119, 338, 380,
                                              "2026-12-08", "Total Stats de la ficha: base + verde, sin zona")]
    for r, x in enumerate(lista, 2):
        _fila(ws, r, x)
    ws.cell(row=len(lista) + 3, column=1,
            value="Stats de la ficha del campeón en el juego (Total Stats = número blanco + número verde, SIN bonos de "
                  "zona). Mandan sobre lo que guarda RSL Helper: úsalo cuando la hoja Calibracion del informe diga "
                  "«dato de RSL Helper desactualizado». Si le cambias el equipo, actualiza o borra su fila.").font = \
        Font(name=F, italic=True)
    return ws


def _hoja_perfil_sets(wb):
    from .perfiles_sets import tabla_sets, PERFILES as PERFILES_SET, STATS
    ws = wb.create_sheet("Perfil_Sets", wb.sheetnames.index("Reglas_Artefactos") + 1
                         if "Reglas_Artefactos" in wb.sheetnames else None)
    _cabecera(ws, ["Set (nombre en inglés del juego)", "Papel (DANIO, PERJUICIOS, APOYO, CONTROL, AGUANTE, ESCUDO, "
                   "STALWART, VENENO, VELOCIDAD, GENERAL)", "Fuente"], [26, 30, 90])
    filas_ = tabla_sets()
    for r, x in enumerate(filas_, 2):
        _fila(ws, r, x)
    ws.cell(row=len(filas_) + 3, column=1,
            value="Reglas de venta: cada secundaria cuenta según el papel del set de la pieza (hoja Perfil_Roles: 1 = se "
                  "busca, 0,5 = bienvenida, 0 = no sirve). Cambia el papel de un set si lo usas para otra cosa. Un set "
                  "que no está en la lista cuenta como GENERAL (todas igual).").font = Font(name=F, italic=True)
    ws2 = wb.create_sheet("Perfil_Roles", wb.sheetnames.index("Perfil_Sets") + 1)
    _cabecera(ws2, ["Papel"] + list(STATS) + ["Nota"], [14] + [9] * len(STATS) + [60])
    for r, (rol, f) in enumerate(PERFILES_SET.items(), 2):
        _fila(ws2, r, [rol] + [f[s] for s in STATS] + [""], editable_desde=2)
    ws2.cell(row=len(PERFILES_SET) + 3, column=1,
             value="Factor por el que se multiplica el peso de cada secundaria (hoja Reglas_Artefactos) según el papel "
                   "del set. Las planas (ATQ, DEF, VIDA) siguen a su porcentaje.").font = Font(name=F, italic=True)
    return ws


def asegurar_hojas(ruta):
    """Añade a una configuración antigua las hojas nuevas (vacías). No toca nada más. Devuelve las añadidas."""
    wb = load_workbook(ruta)
    nuevas = []
    if "Batallas_Manuales" not in wb.sheetnames:
        _hoja_batallas(wb, [])
        nuevas.append("Batallas_Manuales")
    if "Piedras" not in wb.sheetnames:
        _hoja_piedras(wb, [])
        nuevas.append("Piedras")
    if "Cofres" not in wb.sheetnames:
        _hoja_cofres(wb)
        nuevas.append("Cofres")
    else:   # umbrales de modos nuevos: se añaden arriba (los que ya tienes no se tocan)
        ws = wb["Cofres"]
        ya = {str(r[0]).strip() for r in ws.iter_rows(min_row=2, values_only=True) if r and r[0]}
        faltan = [c for c in COFRES if c[0] not in ya]
        if faltan:
            ws.insert_rows(2, len(faltan))
            for i, c in enumerate(faltan, 2):
                _fila(ws, i, c)
            nuevas.append("Cofres (%s)" % ", ".join(c[0] for c in faltan))
    if "Stats_Juego" not in wb.sheetnames:
        _hoja_stats_juego(wb, [])
        nuevas.append("Stats_Juego")
    if "Talentos" not in wb.sheetnames:
        _hoja_talentos(wb)
        nuevas.append("Talentos")
    if "Construir" not in wb.sheetnames:
        _hoja_construir(wb)
        nuevas.append("Construir")
    if "Automatico" not in wb.sheetnames:
        _hoja_automatico(wb)
        nuevas.append("Automatico")
    if "Campo_Pruebas" not in wb.sheetnames:
        _hoja_campo_pruebas(wb)
        nuevas.append("Campo_Pruebas")
    if "Perfil_Sets" not in wb.sheetnames:
        _hoja_perfil_sets(wb)
        nuevas.append("Perfil_Sets y Perfil_Roles")
    elif not wb["Construir"].cell(row=1, column=6).value:
        c6 = wb["Construir"].cell(row=1, column=6, value="Set obligatorio (nombre en inglés, ej. Protection = las 9 piezas de ese set)")
        c6.font, c6.fill = NEGRITA, CAB
        wb["Construir"].column_dimensions["F"].width = 24
        nuevas.append("Construir (columna Set obligatorio)")
    if "Ajustes" in wb.sheetnames:   # ajustes nuevos: se añaden al final con su valor por defecto
        ws = wb["Ajustes"]
        ya = {str(r[0]).strip() for r in ws.iter_rows(min_row=2, values_only=True) if r and r[0]}
        faltan = [a for a in AJUSTES if a[0] not in ya]
        if faltan:
            ultima = max([c.row for c in ws["A"] if c.value not in (None, "")] + [1])
            for i, a in enumerate(faltan, ultima + 1):
                _fila(ws, i, a, editable_desde=2)
            nuevas.append("Ajustes (%s)" % ", ".join(a[0] for a in faltan))
    if nuevas:
        wb.save(ruta)
    return nuevas


def crear_configuracion(ruta, ejemplo=False):
    """ejemplo=False crea la plantilla limpia (sin datos de ninguna cuenta). ejemplo=True rellena las hojas de
    cuenta con los datos de ejemplo."""
    global GRAN_SALON_NIVELES, BONOS_ZONA, GUARDIANES, RELIQUIAS, CAMPEONES_ESPECIALES, EQUIPOS_FIJOS, \
        BATALLAS_MANUALES
    originales = (GRAN_SALON_NIVELES, BONOS_ZONA, GUARDIANES, RELIQUIAS, CAMPEONES_ESPECIALES, EQUIPOS_FIJOS,
                  BATALLAS_MANUALES)
    if not ejemplo:
        GRAN_SALON_NIVELES = [("EJEMPLO magic", 7, 6, 7, 10, 10, 10)]
        BONOS_ZONA = [("EJEMPLO HYDRA_*", "PREC", 40, "Gran Salón > Area Bonuses: pon el valor que muestra el juego")]
        GUARDIANES = [("EJEMPLO BannerLords", "Legendary", 10, 10, 10, 0, 30, 30, "HYDRA_*:HP", "Solo ranuras activas")]
        RELIQUIAS = [("EJEMPLO Galleus Bloodcrest", "*", "Gilded Dragonstone", 9, None, None, None, None, None, None,
                      None, None, None, "Con nombre y nivel basta: las stats salen del catálogo del juego")]
        CAMPEONES_ESPECIALES = [("EJEMPLO Titus", "ATACANTE", "HP", "", "*", "Pega más con poca vida", "")]
        EQUIPOS_FIJOS = [("EJEMPLO HYDRA_PESADILLA", "Campeón 1", "Campeón 2", "Campeón 3", "Campeón 4",
                          "Campeón 5", "Campeón 6", "Tu equipo actual en ese modo")]
        BATALLAS_MANUALES = [("EJEMPLO 2026-12-06", "HYDRA_PESADILLA", 4430000000, "Androc", "Wixwell", "Titus",
                              "Pheidi", "Mad Hatter", "Lamasu", "Copia los datos de «Team Performance»")]
    try:
        _crear(ruta)
    finally:
        GRAN_SALON_NIVELES, BONOS_ZONA, GUARDIANES, RELIQUIAS, CAMPEONES_ESPECIALES, EQUIPOS_FIJOS, \
            BATALLAS_MANUALES = originales
    asegurar_hojas(ruta)   # hojas que se añadieron después (Talentos, Construir, Automatico…)
    if not ejemplo:  # filas de ejemplo en gris
        wb = load_workbook(ruta)
        for n in CUENTA_HOJAS:
            if n not in wb.sheetnames:
                continue
            for row in wb[n].iter_rows(min_row=2):
                if str(row[0].value or "").startswith("EJEMPLO"):
                    for c in row:
                        c.font = Font(name=F, italic=True, color="808080")
        wb.save(ruta)


def _crear(ruta):
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    lineas = [
        "CONFIGURACIÓN DEL OPTIMIZADOR RAID — una por cuenta",
        "",
        "• Texto AZUL = editable. Cambia el valor, guarda y vuelve a ejecutar: el informe se recalcula.",
        "• Modos: modos activos y tamaño de equipo. La PREC mínima se calcula sola con los datos del juego de RSL Helper; "
        "si no los encuentra, sale de Fases_HellHades (fórmulas).",
        "• Fases_HellHades: solo de respaldo. Números naranjas del Stages Tool de HellHades (hellhades.com/raid/stages-tool/).",
        "• Pesos / Requisitos / Multiplicadores: importancia de cada efecto, efectos imprescindibles ('A|B' = A o B; "
        "'HYDRA_*' = todos los Hydra) y su efecto en el daño.",
        "• Bonos_Zona: Area Bonuses del Gran Salón por zona (RSL Helper no los guarda: rellénalos).",
        "• GranSalon / GranSalon_Niveles: bonos por afinidad. RSL Helper ya los incluye en las stats; solo se usan si "
        "pones rslhelper_calibrar = NO.",
        "• Guardianes: RSL Helper ya los incluye; aquí solo hace falta «Quitar en modos» si retiras alguno antes de un modo.",
        "• Reliquias / Ajustes_Campeon / Equipos_Fijos: reliquia y nivel de cada campeón, reglas especiales y tus equipos.",
        "• Reglas_Artefactos / Reglas_Limpieza / Mercy: revisión de inventario, limpieza y mercy.",
        "• GrimForest / Ajustes: efectos por jefe del Grim Forest y parámetros generales (incluido RSL Helper).",
        "",
        "Las filas grises que empiezan por EJEMPLO no se usan: sustitúyelas por tus datos.",
    ]
    for i, l in enumerate(lineas, 1):
        ws.cell(row=i, column=1, value=l).font = Font(name=F, bold=(i == 1), size=12 if i == 1 else 10)
    ws.column_dimensions["A"].width = 110

    ws = wb.create_sheet("Modos")
    _cabecera(ws, ["Código", "Nombre", "Tipo (EQUIPO/FACCION/MAZO)", "Tamaño", "Activo (SI/NO)",
                   "PREC mín. (calculada)", "VEL mín. (calculada)", "RES mín. (calculada)", "Peso daño",
                   "Peso supervivencia", "Peso utilidad", "Perfil de pesos", "Fuente / nota",
                   "PREC orientativa", "VEL orientativa", "RES orientativa"],
              [17, 34, 14, 8, 8, 11, 11, 11, 9, 12, 10, 12, 60, 11, 11, 11])
    FH = "Fases_HellHades!$A$2:$A$200"
    for r, m in enumerate(MODOS, 2):
        vals = list(m[:5]) + [None, None, None] + list(m[8:13]) + [m[5], m[6], m[7]]
        _fila(ws, r, vals, editable_desde=2)
        for col, colfase, colori in ((6, "C", "N"), (7, "E", "O"), (8, "D", "P")):
            rng = "Fases_HellHades!$%s$2:$%s$200" % (colfase, colfase)
            c = ws.cell(row=r, column=col, value='=IF(COUNTIFS(%s,$A%d,%s,">0")>0,_xlfn.MAXIFS(%s,%s,$A%d),%s%d)'
                        % (FH, r, rng, rng, FH, r, colori, r))
            c.font = Font(name=F)
            c.number_format = "0"
        ws.cell(row=r, column=13).font = Font(name=F, italic=True, color="595959")
    ws.cell(row=len(MODOS) + 3, column=1,
            value="PREC/VEL/RES mín. se calculan con fórmula: si la hoja Fases_HellHades tiene dato para el modo se usa "
                  "el máximo de esa hoja; si no, la columna «orientativa». No escribas en las columnas calculadas.").font \
        = Font(name=F, italic=True)

    ws = wb.create_sheet("Fases_HellHades")
    _cabecera(ws, ["Modo (código)", "Dificultad / fase", "RES enemigo en naranja (= PREC necesaria)",
                   "PREC enemigo en naranja (= RES necesaria)", "VEL máx. enemigo (para superarla)", "Fecha consulta",
                   "Fuente"], [18, 18, 20, 20, 18, 12, 70])
    for r, x in enumerate(FASES_HH, 2):
        _fila(ws, r, x, editable_desde=2)
    ws.cell(row=len(FASES_HH) + 3, column=1,
            value="Hoja de referencia de los mínimos. Copia los números NARANJAS del Stages Tool de HellHades "
                  "(hellhades.com/raid/stages-tool/): están calculados para 95 % de probabilidad de aplicar perjuicios y 90 % "
                  "de resistir. Puedes poner varias filas por modo (una por enemigo u ola): se usa el máximo.").font \
        = Font(name=F, italic=True)

    ws = wb.create_sheet("Pesos")
    perfiles = list(PERFILES)
    _cabecera(ws, ["Etiqueta", "Descripción"] + perfiles, [18, 34] + [10] * len(perfiles))
    etiquetas = sorted(DESCRIPCION_ETIQUETA)
    for r, et in enumerate(etiquetas, 2):
        _fila(ws, r, [et, DESCRIPCION_ETIQUETA[et]] + [PERFILES[p].get(et, 0) for p in perfiles], editable_desde=3)

    ws = wb.create_sheet("Requisitos")
    _cabecera(ws, ["Modo (admite *)", "Etiquetas (A|B = A o B)", "Penalización si falta"], [18, 50, 18])
    for r, x in enumerate(REQUISITOS, 2):
        _fila(ws, r, x)

    ws = wb.create_sheet("Multiplicadores")
    _cabecera(ws, ["Etiqueta", "Multiplicador de daño del equipo", "Nota"], [18, 16, 70])
    for r, x in enumerate(MULTIPLICADORES, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=2).number_format = "0.00"

    ws = wb.create_sheet("GranSalon")
    _cabecera(ws, ["Stat"] + ["Nv %d" % i for i in range(1, 11)] + ["Nota"], [8] + [7] * 10 + [50])
    for r, (s, vals, nota) in enumerate(GRAN_SALON, 2):
        _fila(ws, r, [s] + vals + [nota], editable_desde=2)
        for col in range(2, 12):
            ws.cell(row=r, column=col).fill = AMARILLO

    ws = wb.create_sheet("GranSalon_Niveles")
    _cabecera(ws, ["Afinidad", "HP", "ATQ", "DEF", "DCRIT", "RES", "PREC", "Nota"], [12, 7, 7, 7, 8, 7, 7, 70])
    for r, x in enumerate(GRAN_SALON_NIVELES, 2):
        _fila(ws, r, list(x) + ["Niveles 0-10 de Affinity Bonuses (captura 02/12/2026)" if r == 2 else ""], 2)
    ws.cell(row=len(GRAN_SALON_NIVELES) + 3, column=1,
            value="Solo se usa si desactivas la calibración (Ajustes > rslhelper_calibrar = NO): las stats que guarda "
                  "RSL Helper ya incluyen el Gran Salón. Afinidades: magic, spirit, force, void.").font = Font(name=F, italic=True)

    ws = wb.create_sheet("GrimForest")
    _cabecera(ws, ["Jefe", "Etiquetas útiles (A|B)", "Fuente / nota"], [32, 30, 80])
    for r, x in enumerate(GRIM_JEFES, 2):
        _fila(ws, r, x)

    ws = wb.create_sheet("Bonos_Zona")
    _cabecera(ws, ["Zona (código modo, admite *)", "Stat", "Valor TOTAL actual", "Nota"], [26, 12, 16, 60])
    for r, x in enumerate(BONOS_ZONA, 2):
        _fila(ws, r, x)
    ws.cell(row=len(BONOS_ZONA) + 3, column=1,
            value="Gran Salón > Area Bonuses: solo se aplican en esa zona. HP/ATQ/DEF/DCRIT en %, VEL/RES/PREC en puntos. "
                  "Pon el valor que muestra el juego, no el nivel.").font = Font(name=F, italic=True)

    ws = wb.create_sheet("Reliquias")
    _cabecera(ws, ["Campeón", "Modos (código; separados por ';' o *)", "Reliquia (nombre en inglés del juego)",
                   "Nivel", "Daño a jefes % (piedras)", "HP", "ATQ", "DEF", "VEL", "PREC", "RES", "Prob. crít.",
                   "Daño crít.", "Nota (piedras, préstamos…)"], [20, 22, 26, 7, 12, 8, 7, 7, 7, 7, 7, 9, 9, 60])
    for r, x in enumerate(RELIQUIAS, 2):
        _fila(ws, r, x)
    ws.cell(row=len(RELIQUIAS) + 3, column=1,
            value="Las reliquias de los campeones que usas en batalla se detectan solas (informe → Reliquias_Vistas); "
                  "aquí solo hace falta el nivel: escribe el campeón y el nivel (o «R4» = rango 4 a nivel máximo) tal "
                  "como lo ves en el Relic Index de RSL Helper. Basta con nombre + nivel: las stats salen del catálogo del juego (hoja "
                  "Catalogo_Reliquias del informe). Deja las stats vacías para usar el catálogo o escríbelas para forzarlas. "
                  "El daño a jefes de las piedras se escribe a mano. Una fila por modo si mueves piedras.").font = Font(name=F, italic=True)

    ws = wb.create_sheet("Guardianes")
    _cabecera(ws, ["Facción (código)", "Rareza", "HP %", "ATQ %", "DEF %", "VEL", "PREC", "RES",
                   "Quitar en modos (MODO:STAT; ...)", "Nota"], [16, 11, 7, 7, 7, 7, 7, 7, 26, 70])
    for r, x in enumerate(GUARDIANES, 2):
        _fila(ws, r, x)
    ws.cell(row=len(GUARDIANES) + 3, column=1,
            value="Solo cuentan las ranuras ACTIVAS (texto verde en el juego). Datos de las capturas del usuario "
                  "(02/12/2026). Al llenar una ranura, cambia aquí su valor. 'HYDRA_*:HP' = no aplicar el HP en Hydra.").font = Font(name=F, italic=True)

    ws = wb.create_sheet("Ajustes_Campeon")
    _cabecera(ws, ["Campeón (nombre del juego)", "Papel (AUTO/ATACANTE/SOPORTE)", "No subir (stats sep. ';')",
                   "Priorizar (stats sep. ';')", "Modos (código o *)", "Nota",
                   "Set obligatorio (nombre en inglés, ej. Protection)"], [26, 16, 18, 18, 18, 80, 22])
    for r, x in enumerate(CAMPEONES_ESPECIALES, 2):
        _fila(ws, r, x)
    ws.cell(row=len(CAMPEONES_ESPECIALES) + 3, column=1,
            value="Stats válidas: HP, ATQ, DEF, VEL, RES, PREC, PCRIT, DCRIT. Set obligatorio: la app monta el mejor equipo SOLO con ese set (en sets variables, también accesorios) y lo compara con el actual").font = Font(name=F, italic=True)

    ws = wb.create_sheet("Equipos_Fijos")
    _cabecera(ws, ["Código modo", "Campeón 1", "Campeón 2", "Campeón 3", "Campeón 4", "Campeón 5", "Campeón 6",
                   "Nota"], [18, 16, 16, 16, 16, 16, 16, 70])
    for r, x in enumerate(EQUIPOS_FIJOS, 2):
        _fila(ws, r, x)
    ws.cell(row=len(EQUIPOS_FIJOS) + 3, column=1,
            value="Opcional: la app toma tus equipos de las batallas que graba RSL Helper. Rellena un modo aquí solo para "
                  "fijar otro equipo (esta hoja manda). Se optimiza ESE equipo y la propuesta de la app sale aparte.").font = Font(name=F, italic=True)

    _hoja_batallas(wb)
    _hoja_piedras(wb)
    _hoja_stats_juego(wb)
    _hoja_cofres(wb)
    _hoja_construir(wb)
    _hoja_automatico(wb)

    ws = wb.create_sheet("Mercy")
    _cabecera(ws, ["Fragmento", "Rareza", "Tiradas para activar", "Prob. base %", "Incremento % por tirada",
                   "Fuente / nota"], [12, 11, 12, 11, 12, 70])
    for r, x in enumerate(MERCY, 2):
        _fila(ws, r, x)

    ws = wb.create_sheet("Reglas_Artefactos")
    _cabecera(ws, ["Clave", "Valor", "Descripción"], [18, 10, 70])
    for r, x in enumerate(REGLAS_ART, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=1).font = Font(name=F)
    ws.cell(row=len(REGLAS_ART) + 3, column=1, value="La app solo PROPONE vender o mejorar: tú decides y lo haces en el "
            "juego (o con la herramienta que prefieras).").font = Font(name=F, italic=True)

    ws = wb.create_sheet("Reglas_Limpieza")
    _cabecera(ws, ["Clave", "Valor", "Descripción"], [24, 22, 80])
    for r, x in enumerate(REGLAS_LIMPIEZA, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=1).font = Font(name=F)
    ws.cell(row=len(REGLAS_LIMPIEZA) + 3, column=1, value="Nunca se propone nada equipado, bloqueado, marcado con "
            "bandera en el juego o usado en tus equipos. La venta la apruebas tú y la haces tú.").font = \
        Font(name=F, italic=True)

    ws = wb.create_sheet("Ajustes")
    _cabecera(ws, ["Clave", "Valor", "Descripción"], [26, 14, 80])
    for r, x in enumerate(AJUSTES, 2):
        _fila(ws, r, x)
        ws.cell(row=r, column=1).font = Font(name=F)
        ws.cell(row=r, column=3).font = Font(name=F, color="595959")
    wb.save(ruta)


def normalizar(t):
    return _normalizar(str(t or ""))


@functools.lru_cache(maxsize=65536)
def _normalizar(t):
    import unicodedata
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()
    return " ".join(t.lower().replace("-", " ").split())


@functools.lru_cache(maxsize=262144)
def nombre_coincide(clave, nombre):
    """¿El nombre escrito en la configuración («Titus») corresponde al campeón («Titus Blackplume»)?
    Vale el nombre completo o una o varias palabras completas del nombre."""
    k, n = normalizar(clave), normalizar(nombre)
    if not k or not n:
        return False
    if k == n:
        return True
    pal_n = n.split()
    return all(p in pal_n for p in k.split())


def nombre_en(nombre, claves):
    return any(nombre_coincide(k, nombre) for k in claves)


# Requisitos de los modos automáticos, según el perfil de la fase
REQUISITOS_PERFIL = {
    "FK_DIFICIL": [("CONGELAR", 40), ("MULTIGOLPE", 20), ("CURACION|REVIVIR|ESCUDO|INMORTAL", 20)],
    "ARANA_DIFICIL": [("AOE", 30), ("ACTIVAR_DOT|QUEMADURA_HP", 20), ("CURACION|REVIVIR|ESCUDO|INMORTAL", 15)],
    "ARANA": [("AOE", 30), ("CURACION|REVIVIR|ESCUDO", 10)],
    "DRAGON": [("BAJA_DEF", 20), ("CURACION|REVIVIR|ESCUDO", 15)],
    "CB": [("BAJA_DEF", 25), ("CURACION|REVIVIR|ESCUDO|INMORTAL", 20)],
    "FASES": [("CURACION|REVIVIR|ESCUDO|INMORTAL", 15), ("AOE", 10)],
    "GRANJA": [("CURACION|ROBO_VIDA|SANGUIJUELA|INMORTAL|ESCUDO", 40), ("AOE", 25)],
}


class Config:
    def __init__(self, ruta):
        if not os.path.exists(ruta):
            crear_configuracion(ruta)
        wb = load_workbook(ruta, data_only=True)
        filas = lambda n: [r for r in wb[n].iter_rows(min_row=2, values_only=True)
                           if r and r[0] not in (None, "") and len(r) > 1 and r[1] not in (None, "")
                           and not str(r[0]).startswith("EJEMPLO")]
        fases = {}
        if "Fases_HellHades" in wb.sheetnames:
            for r in filas("Fases_HellHades"):
                if str(r[0]).startswith("Hoja de referencia"):
                    continue
                d = fases.setdefault(str(r[0]).strip(), {"prec": 0, "res": 0, "vel": 0})
                for k, i in (("prec", 2), ("res", 3), ("vel", 4)):
                    try:
                        d[k] = max(d[k], float(r[i] or 0))
                    except (TypeError, ValueError):
                        pass
        self.fases_hh = fases
        self.modos = []
        for r in filas("Modos"):
            r = list(r) + [None] * 16
            cod = str(r[0]).strip()
            if cod in MODOS_OBSOLETOS:
                continue
            hh = fases.get(cod, {})
            def minimo(k, i_ori):
                return hh[k] if hh.get(k, 0) > 0 else float(r[i_ori] or 0)
            self.modos.append({
                "codigo": cod, "nombre": r[1] or r[0], "tipo": str(r[2] or "EQUIPO").upper(),
                "tamano": int(r[3] or 5), "activo": str(r[4] or "SI").upper() == "SI",
                "prec": minimo("prec", 13), "vel": minimo("vel", 14), "res": minimo("res", 15),
                "p_danio": float(r[8] if r[8] is not None else 1), "p_superv": float(r[9] if r[9] is not None else 1),
                "p_util": float(r[10] if r[10] is not None else 1), "perfil": str(r[11] or "FASES"),
                "fuente": ("Stages Tool HellHades" if hh and any(v > 0 for v in hh.values()) else "") or (r[12] or ""),
            })
        # Modos añadidos en versiones nuevas de la app: se usan con sus valores por defecto aunque tu
        # configuración sea anterior (puedes añadir la fila a la hoja Modos para cambiarlos)
        ya = {m["codigo"] for m in self.modos}
        self.modos_nuevos = []
        for m in MODOS:
            if m[0] not in ya:
                self.modos_nuevos.append(m[0])
                self.modos.append({"codigo": m[0], "nombre": m[1], "tipo": m[2], "tamano": m[3], "activo": m[4] == "SI",
                                   "prec": m[5], "vel": m[6], "res": m[7], "p_danio": m[8], "p_superv": m[9],
                                   "p_util": m[10], "perfil": m[11], "fuente": m[12]})
        # Jefes de la Torre del Destino sin PREC propia: la del piso de referencia de la Torre (modo DOOM_TOWER)
        dt = next((m for m in self.modos if m["codigo"] == "DOOM_TOWER"), None)
        for m in self.modos:
            if m["codigo"].startswith("DT_") and not m["prec"] and dt:
                m["prec"] = dt["prec"]
                m["fuente"] = (m["fuente"] or "") + " · PREC de la Torre (%d)" % dt["prec"]
        ws = wb["Pesos"]
        cab = [c.value for c in ws[1]]
        self.pesos = {p: {} for p in cab[2:] if p}
        for r in filas("Pesos"):
            for i, p in enumerate(cab[2:], 2):
                if p:
                    self.pesos[p][r[0]] = float(r[i] or 0)
        # perfiles y etiquetas añadidos en versiones nuevas: valores por defecto si tu hoja no los tiene
        for p, defecto in PERFILES.items():
            actual = self.pesos.setdefault(p, {})
            for et, v in defecto.items():
                actual.setdefault(et, v)
        self.requisitos = [(str(r[0]), [x.strip() for x in str(r[1]).split("|") if x.strip()], float(r[2] or 0))
                           for r in filas("Requisitos")]
        for p_, t, v in REQUISITOS:
            if any(p_ == cod or (p_.endswith("*") and cod.startswith(p_[:-1])) for cod in self.modos_nuevos) \
                    and not any(r[0] == p_ and r[1] == t.split("|") for r in self.requisitos):
                self.requisitos.append((p_, t.split("|"), float(v)))
        for p_, t, v in REQUISITOS_SIEMPRE:
            if not any(r[0] == p_ and r[1] == t.split("|") for r in self.requisitos):
                self.requisitos.append((p_, t.split("|"), float(v)))
        self.multiplicadores = {r[0]: float(r[1] or 1) for r in filas("Multiplicadores")}
        self.gran_salon = {r[0]: [float(x or 0) for x in r[1:11]] for r in filas("GranSalon")}
        self.gs_niveles = {}
        if "GranSalon_Niveles" in wb.sheetnames:
            for r in filas("GranSalon_Niveles"):
                self.gs_niveles[str(r[0]).strip().lower()] = {
                    k: int(v or 0) for k, v in zip(["HP", "ATQ", "DEF", "DCRIT", "RES", "PREC"], r[1:7])}
        self.grim = [(r[0], [x.strip() for x in str(r[1]).split("|") if x.strip()], r[2] or "") for r in filas("GrimForest")]
        self.ajustes = {str(r[0]): ("" if r[1] is None else str(r[1])) for r in filas("Ajustes")}
        self.zonas = []
        if "Bonos_Zona" in wb.sheetnames:
            for r in filas("Bonos_Zona"):
                self.zonas.append((str(r[0]).strip(), str(r[1] or "").strip().upper(), float(r[2] or 0)))
        self.guardianes = {}
        if "Guardianes" in wb.sheetnames:
            for r in filas("Guardianes"):
                r = list(r) + [None] * 10
                exc = []
                for t in str(r[8] or "").split(";"):
                    if ":" in t:
                        mo, st = t.split(":", 1)
                        exc.append((mo.strip().upper(), st.strip().upper()))
                self.guardianes[(normalizar(r[0]).replace(" ", ""), str(r[1] or "").strip().lower())] = {
                    "bonos": dict(zip(["HP", "ATQ", "DEF", "VEL", "PREC", "RES"], [float(x or 0) for x in r[2:8]])),
                    "excepciones": exc}
        self.reliquias = []
        if "Reliquias" in wb.sheetnames:
            cab = [c.value for c in wb["Reliquias"][1]]
            nuevo = len(cab) > 3 and str(cab[3] or "").startswith("Nivel")
            for r in filas("Reliquias"):
                r = list(r) + [None] * 14
                modos = [t.strip().upper() for t in str(r[1] or "*").replace(",", ";").split(";") if t.strip()]
                if nuevo:
                    claves, valores, nivel = ["JEFES", "HP", "ATQ", "DEF", "VEL", "PREC", "RES", "PCRIT", "DCRIT"], r[4:13], r[3]
                else:  # formato anterior (sin nivel)
                    claves, valores, nivel = ["JEFES", "ATQ", "DEF", "HP", "VEL", "PREC", "RES", "PCRIT", "DCRIT"], r[3:12], None
                vals = {k: float(x or 0) for k, x in zip(claves, valores)}
                manual = any(float(x or 0) != 0 for k, x in zip(claves, valores) if k != "JEFES")
                self.reliquias.append({"campeon": normalizar(r[0]), "modos": modos, "nombre": r[2] or "",
                                       "nivel": nivel, "bonos": vals, "manual": manual, "plano": nuevo})
        self.mercy = {}
        if "Mercy" in wb.sheetnames:
            for r in filas("Mercy"):
                num = lambda x: float(x) if x not in (None, "") else None
                self.mercy[(str(r[0]).lower(), str(r[1]).lower())] = (num(r[2]), num(r[3]), num(r[4]))
        reg = {str(r[0]): r[1] for r in filas("Reglas_Artefactos")} if "Reglas_Artefactos" in wb.sheetnames else {}
        defecto = {k: v for k, v, _ in REGLAS_ART}
        val = lambda k: reg.get(k, defecto.get(k))
        self.reglas_art = {"rango_minimo": int(val("rango_minimo")), "umbral_guardar": float(val("umbral_guardar")),
                           "umbral_mejorar": float(val("umbral_mejorar")),
                           "guardar_con_vel": str(val("guardar_con_vel")).upper() == "SI",
                           "pesos": {k[5:]: float(v) for k, v in {**defecto, **reg}.items() if k.startswith("peso_")}}
        from .perfiles_sets import PERFILES as PERFILES_SET, STATS as STATS_PERFIL
        self.reglas_art["perfil_sets"] = {}
        self.reglas_art["perfiles"] = {k: dict(v) for k, v in PERFILES_SET.items()}
        if "Perfil_Sets" in wb.sheetnames:
            for r in filas("Perfil_Sets"):
                if r[1]:
                    self.reglas_art["perfil_sets"][normalizar(r[0])] = str(r[1]).strip().upper()
        if "Perfil_Roles" in wb.sheetnames:
            for r in filas("Perfil_Roles"):
                rol = str(r[0]).strip().upper()
                vals = {s: float(v) for s, v in zip(STATS_PERFIL, r[1:1 + len(STATS_PERFIL)]) if v not in (None, "")}
                self.reglas_art["perfiles"].setdefault(rol, {s: 1.0 for s in STATS_PERFIL}).update(vals)
        rl = {str(r[0]): r[1] for r in wb["Reglas_Limpieza"].iter_rows(min_row=2, values_only=True)
              if r and r[0]} if "Reglas_Limpieza" in wb.sheetnames else {}
        dl = {k: v for k, v, _ in REGLAS_LIMPIEZA}
        g = lambda k: rl.get(k) if rl.get(k) not in (None,) else dl[k]
        lista = lambda x: [t.strip() for t in str(x or "").split(";") if t.strip()]
        self.reglas_limpieza = {"sets_obsoletos": lista(g("sets_obsoletos")),
                                "accesorios_sin_faccion": str(g("accesorios_sin_faccion")).upper() == "SI",
                                "rarezas_campeon": lista(g("rarezas_campeon")),
                                "nivel_max_campeon": int(float(g("nivel_max_campeon") or 10)),
                                "dias_obsoleto": int(float(g("dias_obsoleto") or 180))}
        self.especiales = {}
        if "Ajustes_Campeon" in wb.sheetnames:
            for r in filas("Ajustes_Campeon"):
                lista = lambda x: [t.strip().upper() for t in str(x or "").replace(",", ";").split(";") if t.strip()]
                r = list(r) + [None] * 7
                self.especiales.setdefault(normalizar(r[0]), []).append({
                    "papel": str(r[1] or "AUTO").upper(), "no_subir": lista(r[2]), "priorizar": lista(r[3]),
                    "modos": lista(r[4]) or ["*"], "set": str(r[6] or "").strip()})
        self.fijos = {}
        if "Equipos_Fijos" in wb.sheetnames:
            for r in filas("Equipos_Fijos"):
                self.fijos[str(r[0]).strip()] = [str(x).strip() for x in r[1:7] if x not in (None, "")]
        self.piedras = []
        if "Piedras" in wb.sheetnames:
            for r in filas("Piedras"):
                r = list(r) + [None] * 6
                if not r[0] or str(r[0]).upper().startswith("EJEMPLO"):
                    continue
                n = lambda x: int(float(x)) if x not in (None, "") else 0
                self.piedras.append({"nombre": str(r[0]).strip(), "rareza": r[1] or "", "forma": r[2] or "",
                                     "libres": n(r[3]), "engastadas": n(r[4]), "nota": r[5] or ""})
        self.talentos = []   # (facciones normalizadas, patrón de modo, stat, valor)
        if "Talentos" in wb.sheetnames:
            alianzas = {normalizar(a): [normalizar(f) for f in fs] for a, fs in ALIANZAS.items()}
            nombres = {normalizar(v).replace(" ", ""): normalizar(k) for k, v in NOMBRE_FACCION.items()}
            for r in filas("Talentos"):
                r = list(r) + [None] * 5
                stat = str(r[2] or "").strip().upper()
                try:
                    valor = float(r[3])
                except (TypeError, ValueError):
                    continue
                if stat not in STATS_TALENTO or not valor:
                    continue
                clave = normalizar(r[0])
                facs = alianzas.get(clave) or [nombres.get(clave.replace(" ", ""), clave.replace(" ", ""))]
                for patron in [x.strip().upper() for x in str(r[1]).replace(",", ";").split(";") if x.strip()]:
                    self.talentos.append(([f.replace(" ", "") for f in facs], patron, stat, valor))
        self.cofres = {}
        if "Cofres" in wb.sheetnames:
            for r in filas("Cofres"):
                try:
                    self.cofres[str(r[0]).strip().upper()] = float(r[1])
                except (TypeError, ValueError):
                    pass
        self.stats_juego = {}
        if "Stats_Juego" in wb.sheetnames:
            for r in filas("Stats_Juego"):
                r = list(r) + [None] * 11
                try:
                    vals = dict(zip(["HP", "ATQ", "DEF", "VEL", "PCRIT", "DCRIT", "RES", "PREC"],
                                    [float(x) for x in r[1:9]]))
                except (TypeError, ValueError):
                    continue
                self.stats_juego[normalizar(r[0])] = dict(vals, _fecha=str(r[9] or ""), _nombre=str(r[0]))
        self.automatico = []
        if "Automatico" in wb.sheetnames:
            for r in filas("Automatico"):
                r = list(r) + [None] * 8
                if not r[0] or not r[1] or str(r[0]).upper().startswith(("EJEMPLO", "LO QUE TIENES")):
                    continue
                self.automatico.append({"modo": str(r[0]).strip().upper(), "campeon": str(r[1]).strip(),
                                        "abrir": str(r[2] or "").strip(), "p": [str(x).strip() for x in r[3:6] if x],
                                        "no_usar": str(r[6] or "").strip(), "nota": str(r[7] or "").strip()})
        self.campo_pruebas = {"principal": [], "secundario": [], "jefes": []}
        if "Campo_Pruebas" in wb.sheetnames:
            for r in filas("Campo_Pruebas"):
                r = list(r) + [None] * 4
                tipo = str(r[0] or "").strip().upper()
                if not r[1] or tipo.startswith(("EJEMPLO", "CAMPO DE PRUEBAS")):
                    continue
                if tipo.startswith("PRIN"):
                    self.campo_pruebas["principal"].append(str(r[1]).strip())
                elif tipo.startswith("SEC"):
                    self.campo_pruebas["secundario"].append(str(r[1]).strip())
                elif tipo.startswith("JEF") and r[2]:
                    self.campo_pruebas["jefes"].append((str(r[1]).strip(), str(r[2]).strip()))
        self.construir = []
        if "Construir" in wb.sheetnames:
            lista = lambda x: [t.strip() for t in str(x or "").replace(",", ";").split(";") if t.strip()]
            for r in filas("Construir"):
                r = list(r) + [None] * 6
                if not r[0] or str(r[0]).upper().startswith(("EJEMPLO", "PLAN PIEZA")):
                    continue
                self.construir.append({"campeon": str(r[0]).strip(), "objetivo": [x.upper() for x in lista(r[1])],
                                       "minimos": r[2] or "", "no_tocar": lista(r[3]), "nota": r[4] or "",
                                       "set": str(r[5] or "").strip()})
        self.batallas_manuales = []
        if "Batallas_Manuales" in wb.sheetnames:
            for r in filas("Batallas_Manuales"):
                r = list(r) + [None] * 10
                if not r[1]:
                    continue
                fecha = r[0].strftime("%Y-%m-%d") if hasattr(r[0], "strftime") else str(r[0] or "")
                try:
                    danio = float(str(r[2]).replace(".", "").replace(",", ".")) if isinstance(r[2], str) else float(r[2] or 0)
                except ValueError:
                    danio = 0
                self.batallas_manuales.append({"fecha": fecha, "codigo": str(r[1]).strip().upper(), "danio": danio,
                                               "campeones": [str(x).strip() for x in r[3:9] if x not in (None, "")],
                                               "nota": r[9] or ""})

    def bono_zona(self, codigo):
        out = {}
        for patron, stat, v in self.zonas:
            if patron == codigo or (patron.endswith("*") and codigo.startswith(patron[:-1])):
                out[stat] = out.get(stat, 0) + v
        return out

    def talento(self, faccion, codigo, solo_modo=False):
        """Bonos del Talent Tree (hoja Talentos) de una facción en un modo. solo_modo=True deja fuera los de «*»."""
        out = {}
        f = normalizar(faccion).replace(" ", "")
        cod = str(codigo or "").upper()
        for facs, patron, stat, v in getattr(self, "talentos", []):
            if f not in facs:
                continue
            if patron == "*":
                if solo_modo:
                    continue
            elif not (patron == cod or (patron.endswith("*") and cod.startswith(patron[:-1]))):
                continue
            out[stat] = out.get(stat, 0) + v
        return out

    def guardian(self, faccion, rareza):
        return self.guardianes.get((normalizar(faccion).replace(" ", ""), str(rareza or "").lower()))

    def aplicar_reliquias_detectadas(self, cuenta, nivel_estimado=None):
        """Reliquias vistas en las batallas grabadas: completan la hoja Reliquias. Si el campeón no tiene fila se
        añade (todos los modos, sin nivel); si su fila no tiene nombre se rellena. Devuelve la tabla para el informe."""
        tabla = []
        for d in cuenta.raw.get("_reliquias_rsl") or []:
            c = next((x for x in cuenta.campeones if x.id == d["campeon_id"]), None)
            if c is None:
                continue
            filas = [x for x in self.reliquias if x["campeon"] == normalizar(c.nombre)]
            for x in filas:
                if not x["nombre"] and d["reliquia"]:
                    x["nombre"], x["auto"] = d["reliquia"], True
            if not filas and d["reliquia"]:
                filas = [{"campeon": normalizar(c.nombre), "modos": ["*"], "nombre": d["reliquia"], "nivel": None,
                          "bonos": {"JEFES": 0.0}, "manual": False, "plano": True, "auto": True}]
                self.reliquias.append(filas[0])
            f = filas[0] if filas else None
            if f is not None and f.get("auto") and f.get("nivel") in (None, "") and nivel_estimado and d.get("reliquia_id"):
                f["nivel"] = nivel_estimado(d["reliquia_id"])
                f["estimado"] = f["nivel"] is not None
            if not d["reliquia"]:
                estado = "Sin reliquia en su última batalla"
            elif f is None or f.get("auto") and f.get("nivel") in (None, ""):
                estado = "Falta el nivel: escríbelo en la hoja Reliquias (Relic Index de RSL Helper)"
            elif f.get("estimado"):
                estado = ("Falta el nivel: se usa %s (máximo de su rango inicial). Si la subiste de rango, escribe el "
                          "nivel real en la hoja Reliquias (Relic Index de RSL Helper)" % f["nivel"])
            elif normalizar(f["nombre"]) != normalizar(d["reliquia"]):
                estado = "Distinta a la de tu hoja Reliquias (%s): revisa cuál lleva ahora" % f["nombre"]
            elif f.get("nivel") in (None, ""):
                estado = "Falta el nivel: escríbelo en la hoja Reliquias (Relic Index de RSL Helper)"
            else:
                estado = "OK"
            tabla.append(dict(d, nombre=c.nombre, nivel=(f or {}).get("nivel"), estado=estado))
        return tabla

    def reliquia(self, nombre, codigo):
        """Reliquia del campeón en un modo (con caché: se consulta millones de veces al optimizar)."""
        cache = self.__dict__.setdefault("_cache_rel", {})
        clave = (nombre, codigo, len(self.reliquias))
        if clave not in cache:
            cache[clave] = self._reliquia(nombre, codigo)
        return cache[clave]

    def _reliquia(self, nombre, codigo):
        exactas = [x for x in self.reliquias if x["campeon"] == normalizar(nombre)]
        for x in exactas or [x for x in self.reliquias if nombre_coincide(x["campeon"], nombre)]:
            if "*" in x["modos"] or codigo.upper() in x["modos"]:
                return x
        return None

    def stats_en_zona(self, c, codigo, stats=None):
        """Stats del campeón en un modo: añade bonos de zona del Gran Salón y su reliquia de ese modo."""
        st = dict(stats or c.stats)
        rel = self.reliquia(c.nombre, codigo)
        bonos = dict(self.bono_zona(codigo))
        planos = {}
        if rel and not getattr(c, "reliquia_en_stats", False):  # si RSL Helper ya la incluye, no se suma dos veces
            for k, v in rel["bonos"].items():
                if k == "JEFES" or not v:
                    continue
                if k in ("HP", "ATQ", "DEF") and rel.get("plano", True):
                    planos[k] = planos.get(k, 0) + v  # las reliquias dan HP/ATQ/DEF planos
                else:
                    bonos[k] = bonos.get(k, 0) + v
        # Talent Tree: los de todos los modos ya vienen en la ficha del juego (Stats_Juego); los de un modo, nunca
        for k, v in self.talento(c.faccion, codigo, solo_modo=getattr(c, "reliquia_en_stats", False)).items():
            if k != "DANIO":
                bonos[k] = bonos.get(k, 0) + v
        g = self.guardian(c.faccion, c.rareza)
        if g:  # guardianes que el usuario retira en este modo
            for patron, stat in g["excepciones"]:
                if patron == codigo.upper() or (patron.endswith("*") and codigo.upper().startswith(patron[:-1])):
                    bonos[stat] = bonos.get(stat, 0) - g["bonos"].get(stat, 0)
        for k, v in planos.items():
            st[k] += v
        for k, v in bonos.items():
            if k in ("HP", "ATQ", "DEF"):
                st[k] += c.base[k] * v / 100.0
            elif k in st:
                st[k] += v
        return st

    def especial(self, nombre, codigo):
        lista = self.especiales.get(normalizar(nombre)) or [
            e for k, v in self.especiales.items() if nombre_coincide(k, nombre) for e in v]
        for e in lista:
            if "*" in e["modos"] or codigo.upper() in e["modos"]:
                return e
        return None

    def ajuste_int(self, k, defecto):
        try:
            return int(float(self.ajustes.get(k, defecto)))
        except ValueError:
            return defecto

    def auto_de(self, campeon, codigo):
        """Ajustes de automático de un campeón en un modo (la fila más concreta: código exacto > prefijo* > *)."""
        mejor, peso = None, -1
        for a in self.automatico:
            if not nombre_coincide(a["campeon"], campeon):
                continue
            m = a["modo"]
            p = 3 if m == codigo.upper() else (2 if m.endswith("*") and m != "*" and codigo.upper().startswith(m[:-1])
                                              else (1 if m == "*" else -1))
            if p > peso:
                mejor, peso = a, p
        return mejor

    @staticmethod
    def texto_auto(a):
        if not a:
            return ""
        partes = []
        if a["abrir"]:
            partes.append("Abrir: " + a["abrir"])
        partes += ["P%d: %s" % (i, x) for i, x in enumerate(a["p"], 1)]
        if a["no_usar"]:
            partes.append("No usar: " + a["no_usar"])
        return " · ".join(partes)

    def requisitos_de(self, codigo, perfil=None):
        out = []
        for patron, tags, pen in self.requisitos:
            if patron == codigo or (patron.endswith("*") and codigo.startswith(patron[:-1])):
                out.append((tags, pen))
        if not out and "_" in codigo and not codigo.startswith("AUTO"):   # p. ej. QUIMERA_ULTRA → requisitos de QUIMERA
            base = codigo.split("_")[0]
            out = [(t, p) for patron, t, p in self.requisitos if patron == base]
        if not out and codigo.startswith("AUTO") and perfil:   # modos automáticos: requisitos según el perfil
            out = [(t.split("|"), float(p)) for t, p in REQUISITOS_PERFIL.get(perfil, [])]
        return out

    def bono_gran_salon(self, afinidad):
        """Bonos del Gran Salón (hoja GranSalon_Niveles) para una afinidad."""
        out = {}
        for s, n in self.gs_niveles.get((afinidad or "").lower(), {}).items():
            tabla = self.gran_salon.get(s)
            if tabla and 1 <= n <= 10:
                out[s] = tabla[n - 1]
        return out

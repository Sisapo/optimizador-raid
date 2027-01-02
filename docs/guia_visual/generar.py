"""Genera la guía visual en PDF (español e inglés) para compartir en Discord.

    python docs/guia_visual/generar.py

Necesita playwright con Chrome (o Chromium) y qrcode. REGLA DEL PROYECTO: cada vez que se añade o cambia una
función de la app, se actualizan el texto de esta guía (TEXTOS) y, si cambia la pantalla, las capturas de img/.
"""
import base64
import io
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(AQUI)))
from raidopt import __version__ as VERSION  # noqa: E402

URL_SETUP = "https://github.com/Sisapo/optimizador-raid/releases/latest/download/OptimizadorRAID-Setup.exe"
URL_MOVIL = "https://sisapo.github.io/optimizador-raid/movil/"
URL_REPO = "https://github.com/Sisapo/optimizador-raid"
URL_GUIA = "https://sisapo.github.io/optimizador-raid/guia/"


def img(nombre):
    with open(os.path.join(AQUI, "img", nombre), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def qr(texto):
    import qrcode
    q = qrcode.QRCode(border=1, box_size=8)
    q.add_data(texto)
    q.make(fit=True)
    b = io.BytesIO()
    q.make_image(fill_color="#111", back_color="white").save(b, format="PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


TEXTOS = {
    "es": {
        "titulo": "Optimizador RAID",
        "sub": "Los mejores equipos, piezas y logros para cada modo de RAID: Shadow Legends, a partir de TU cuenta",
        "plataformas": ["PC con Windows", "Android", "iPhone"],
        "nobot": "No es un bot: no juega, no equipa y no vende nada sin tu permiso.",
        "qr_setup": "Instalador para PC", "qr_movil": "Versión móvil",
        "version": "Versión de la app",
        "s1": "Qué hace y qué no",
        "hace": [
            "<b>Equipos para cada modo</b>: Hydra, Clan Boss, Quimera (con sus logros), Doom Tower, dungeons, Sand Devil, Shogun, Cursed City, Grim Forest, Guerras de Facción, Campo de Pruebas…",
            "<b>Piezas pieza a pieza</b>: qué poner a cada campeón para llegar a las estadísticas que pide cada modo, y de quién quitarla.",
            "<b>Metas hasta conseguirlas</b>: «máximo daño en Hydra» y la app sigue cada intento, te dice qué falló y qué cambiar.",
            "<b>Limpieza</b>: qué artefactos sobran. Solo se vende lo que tú apruebas, y la venta la confirmas tú en RSL Helper.",
            "<b>Móvil</b>: tus resultados en el teléfono, sin conexión, cargados desde tu Google Drive, con tu <b>mercy de fragmentos</b> (cuánto falta para el garantizado).",
        ],
        "nohace": "No lanza batallas ni toca el juego. Para repetir combates usa la <b>Multi-Battle del propio juego</b>.",
        "req_t": "Lo que necesitas",
        "req": [
            "PC con Windows 10 u 11.",
            "<b>RSL Helper</b> con tu cuenta (recomendado) <i>o</i> un JSON exportado con <b>Gestal</b>, <b>Xtender</b> o <b>RaidExtractor</b>.",
            "Para el móvil: <b>Google Drive para ordenador</b> con tu cuenta de Google (gratis).",
        ],
        "s2": "Instalar en 3 pasos",
        "pasos": [
            ("Descarga", "Descarga <b>OptimizadorRAID-Setup.exe</b> (código QR de la portada o enlace de abajo)."),
            ("Instala", "Ábrelo y pulsa <b>Siguiente</b> hasta el final. Trae todo lo necesario: no hace falta instalar Python ni ser administrador."),
            ("Abre", "Abre <b>Optimizador RAID</b> desde el icono del escritorio. Se actualiza sola una vez al día; para hacerlo al momento, botón <b>Buscar actualizaciones ahora</b> en Analizar."),
        ],
        "smartscreen": "Si Windows dice «Windows protegió su PC»: pulsa <b>Más información → Ejecutar de todas formas</b>. Sale porque el instalador no está firmado con un certificado de pago.",
        "s3": "Analizar tu cuenta",
        "analizar": [
            "Abre RSL Helper con tu cuenta cargada (si lo usas) y pulsa <b>Analizar mi cuenta</b>. Tarda 1-3 minutos.",
            "<b>¿Usas Gestal o Xtender?</b> Exporta tu cuenta a JSON y elígelo en «Archivo de Gestal / Xtender / RaidExtractor». La app lo comprueba en el momento: verás cuántos campeones, artefactos y piezas equipadas entiende, o por qué no.",
            "«Leer la cuenta de» elige la fuente: Automático, solo RSL Helper o solo el archivo.",
            "Con RSL Helper abierto y su Sellfile Creator conectado (botón del robot), la app lee <b>en vivo</b> lo que lleva puesto cada campeón.",
        ],
        "s4": "Metas: hasta conseguirlo",
        "metas": [
            "Elige el modo y la meta: <b>Máximo daño</b> (tu récord es el listón y sube cada vez que lo superas), daño mínimo, ganar la fase o ganar en N turnos.",
            "Juega (a mano o con la Multi-Battle del juego). Tras cada batalla la app dice si lo has conseguido y, si no, quién murió, cuánto hizo cada uno y qué estadísticas o logros faltan.",
            "<b>Ritmo por turno</b>: tabla con el daño de tu mejor batalla en los turnos 50, 100, 200… para saber a mitad de combate si sigues o abandonas.",
            "<b>Afinado de velocidad</b> (pestaña Objetivos): de tu última batalla grabada, cuántos turnos tiene cada campeón por turno del jefe, en cuántos ataques tenía Inmortal, Bloquear daño o escudo, el primer golpe sin protección y quién murió. Así ves si tu equipo inmortal de Clan Boss está bien afinado.",
        ],
        "s5": "Construir: subir el daño y el plan pieza a pieza",
        "construir": [
            "<b>Subir el daño de tus equipos</b>: para quien hace el daño en cada modo (Clan Boss, Hydra, Quimera, Doom Tower, mazmorras, Guerras de Facción Difícil…) la app busca las piezas que más suben su daño esperado, con las fórmulas de sus habilidades, sin bajarle la VEL ni la PREC del modo. Puede usar piezas de tus equipos de otros modos, marcadas «compartir con X: set predefinido» (se desactiva en Ajustes). En Hydra deja su daño crítico por debajo del señuelo. Si lleva 4 o más piezas de un set (p. ej. Merciless), lo conserva y solo cambia piezas por otras del mismo set. Enseña el % estimado y la pieza y de quién sale. Compruébalo jugando con Start.",
            "Elige campeón, modo y mínimos (ej.: <code>PCRIT&gt;=100; DCRIT&lt;380</code> o <code>VEL&gt;Androc</code>). La app busca la mejor combinación con TUS piezas.",
            "Dice de dónde sale cada pieza (inventario o qué campeón la lleva). <b>Ver en RSL Helper</b> te enseña esa pieza para encontrarla rápido.",
            "Antes de quitar piezas a otro campeón, <b>guarda su equipo en el juego</b> para devolvérselo luego.",
        ],
        "s6": "Quimera y limpieza",
        "quimera": "Comprueba los <b>logros (trials)</b> de cualquier equipo de 5 en cada forma (Carnero, León, Víbora) con la afinidad de la semana, y quién puede sustituir a cada uno sin perder logros. Cada logro lleva su nombre del juego (#1 Fácil = Ram Form Trials #1 Easy…). En el PC puedes marcar los que conseguiste y la app los compara con su predicción.",
        "limpieza": "Marca <b>SI</b> o <b>NO</b> en cada propuesta, guarda y pulsa «Enviar lo aprobado a RSL Helper». Nunca propone piezas equipadas, bloqueadas ni ascendidas. Las secundarias cuentan según el set (en Feral se buscan PREC y VEL; hojas Perfil_Sets y Perfil_Roles).",
        "s7": "El Excel completo",
        "excel": "En cada análisis se crea un Excel con todo el detalle: <b>Resumen</b> (cada modo, su equipo y lo que falta), Progreso, Formaciones, Equipamiento, Quimera_Logros, Objetivos_Equipo, Cofres… Botón <b>Abrir el Excel</b> en Analizar.",
        "s8": "En el móvil (Android y iPhone)",
        "movil": [
            "En el PC, instala <b>Google Drive para ordenador</b> con tu cuenta. Tras cada análisis, la app deja <b>raid_movil.zip</b> en tu «Mi unidad».",
            "En el móvil abre la versión web (QR de la portada) → <b>Conectar con Google Drive</b> → tu cuenta → elige <b>raid_movil.zip</b>.",
            "Después de cada análisis en el PC: <b>Actualizar desde Drive</b>. Funciona sin conexión.",
            "<b>Fusión</b> en Inicio: la fusión en curso o la próxima (lista de RSL Helper), qué torneos y eventos dan fragmentos o puntos, cuáles siguen abiertos y si se pueden granjear en automático.",
            "<b>Mercy de fragmentos</b> en Inicio: tiradas desde el último épico/legendario/mítico de cada fragmento, probabilidad de la próxima tirada y en qué tirada llega el garantizado. Míralo antes de abrir fragmentos en el móvil. RSL Helper no cuenta lo que abres sin él: anótalo con «+1», «+10» y «Me ha salido» y el PC lo suma en el próximo análisis.",
            "Instálala como app: Android, menú de Chrome → «Instalar aplicación»; iPhone, Safari → Compartir → «Añadir a pantalla de inicio».",
            "Privacidad: solo puede leer el archivo que eliges (permiso <code>drive.file</code>). No hay servidores: todo va de tu PC a tu Drive y a tu teléfono.",
        ],
        "cap_inicio": "Inicio: conectar Drive", "cap_informe": "Informe por modos", "cap_obj": "Mercy de fragmentos",
        "s9": "Problemas frecuentes",
        "faq": [
            ("«No se pudo leer la cuenta»", "Abre RSL Helper con tu cuenta cargada, o elige tu JSON de Gestal/Xtender en Analizar."),
            ("Las stats no cuadran con el juego", "Pulsa Analizar con RSL Helper abierto y su Sellfile Creator conectado (lectura en vivo)."),
            ("No salen mis equipos reales", "Activa en RSL Helper la grabación de batallas (modo live) y juega una vez."),
            ("«No encuentro Google Drive para ordenador»", "Instálalo con tu cuenta de Google y vuelve a analizar. En la instalación de Drive puedes pulsar «Saltar» en «Sincronizar carpetas»."),
            ("El móvil pide el archivo otra vez", "La app instalada tiene su propio almacenamiento: conecta Drive una vez dentro de la app."),
            ("Un JSON de Gestal/Xtender no funciona", "Copia el mensaje de la comprobación y abre una incidencia en GitHub."),
        ],
        "enlaces": "Enlaces",
        "l_setup": "Instalador", "l_movil": "Versión móvil", "l_repo": "Código, manual e incidencias", "l_guia": "Esta guía, siempre actualizada",
        "pie": "Optimizador RAID es gratuito y de código abierto. No está afiliado a Plarium.",
    },
    "en": {
        "titulo": "Optimizador RAID",
        "sub": "The best teams, gear and trials for every RAID: Shadow Legends mode, built from YOUR account",
        "plataformas": ["Windows PC", "Android", "iPhone"],
        "nobot": "Not a bot: it doesn't play, equip or sell anything without your approval.",
        "qr_setup": "PC installer", "qr_movil": "Mobile version",
        "version": "App version",
        "s1": "What it does (and doesn't)",
        "hace": [
            "<b>Teams for every mode</b>: Hydra, Clan Boss, Chimera (with its trials), Doom Tower, dungeons, Sand Devil, Shogun, Cursed City, Grim Forest, Faction Wars, Proving Grounds…",
            "<b>Piece-by-piece gear</b>: what each champion should wear to reach the stats each mode needs, and who to take it from.",
            "<b>Goals until you get them</b>: «max damage in Hydra» and the app tracks every attempt, tells you what failed and what to change.",
            "<b>Clean-up</b>: which artifacts are surplus. Only what you approve is sold, and you confirm the sale in RSL Helper.",
            "<b>Mobile</b>: your results on your phone, offline, loaded from your Google Drive, with your <b>shard mercy</b> (how far you are from the guarantee).",
        ],
        "nohace": "It never launches battles or touches the game. To repeat fights use the game's own <b>Multi-Battle</b>.",
        "req_t": "What you need",
        "req": [
            "Windows 10 or 11 PC.",
            "<b>RSL Helper</b> with your account (recommended) <i>or</i> a JSON exported with <b>Gestal</b>, <b>Xtender</b> or <b>RaidExtractor</b>.",
            "For mobile: <b>Google Drive for desktop</b> with your Google account (free).",
        ],
        "s2": "Install in 3 steps",
        "pasos": [
            ("Download", "Download <b>OptimizadorRAID-Setup.exe</b> (QR code on the cover or link below)."),
            ("Install", "Open it and click <b>Next</b> until it finishes. Everything is included: no Python, no admin rights needed."),
            ("Open", "Open <b>Optimizador RAID</b> from the desktop icon. It updates itself once a day; to do it right away, press <b>Buscar actualizaciones ahora</b> (check for updates now) in Analizar."),
        ],
        "smartscreen": "If Windows says «Windows protected your PC»: click <b>More info → Run anyway</b>. It appears because the installer isn't signed with a paid certificate.",
        "s3": "Analyse your account",
        "analizar": [
            "Open RSL Helper with your account loaded (if you use it) and press <b>Analizar mi cuenta</b> (Analyse my account). It takes 1-3 minutes.",
            "<b>Using Gestal or Xtender?</b> Export your account to JSON and pick it under «Archivo de Gestal / Xtender / RaidExtractor». The app checks it instantly: how many champions, artifacts and equipped pieces it understands, or why not.",
            "«Leer la cuenta de» (Read account from) picks the source: Automatic, RSL Helper only or the file only.",
            "With RSL Helper open and its Sellfile Creator connected (robot button), the app reads <b>live</b> what every champion is wearing.",
        ],
        "s4": "Goals (Metas): until you get it",
        "metas": [
            "Pick the mode and the goal: <b>Max damage</b> (your record is the bar and it rises every time you beat it), minimum damage, win the stage or win in N turns.",
            "Play (by hand or with the game's Multi-Battle). After each battle the app tells you whether you made it and, if not, who died, how much each one did and which stats or trials are missing.",
            "<b>Pace per turn</b>: a table with your best battle's damage at turns 50, 100, 200… so you know mid-fight whether to keep going or quit.",
            "<b>Speed tune check</b> (Objetivos tab): from your last recorded battle, how many turns each champion gets per boss turn, how many boss attacks they faced with Unkillable, Block Damage or a shield, the first unprotected hit and who died. Tells you whether your unkillable Clan Boss team is tuned right.",
        ],
        "s5": "Build (Construir): more damage and the gear plan",
        "construir": [
            "<b>Subir el daño de tus equipos</b> (raise your teams' damage): for whoever deals the damage in each mode (Clan Boss, Hydra, Chimera, Doom Tower, dungeons, Faction Wars Hard…) the app finds the pieces that most raise their expected damage, using their skill formulas, without lowering their SPD or the mode's ACC. Pieces from your other modes' teams are marked «compartir con X» (use in-game presets). In Hydra it keeps their crit damage below the decoy's. If they wear 4+ pieces of a set (e.g. Merciless), it keeps the set and only swaps in pieces of that same set. It shows the estimated % and where each piece comes from. Test it with Start.",
            "Pick champion, mode and minimums (e.g. <code>PCRIT&gt;=100; DCRIT&lt;380</code> or <code>VEL&gt;Androc</code>). The app finds the best combination from YOUR pieces.",
            "It says where each piece comes from (inventory or which champion wears it). <b>Ver en RSL Helper</b> shows you that piece so you find it fast.",
            "Before taking pieces from another champion, <b>save their gear preset in the game</b> to give it back later.",
        ],
        "s6": "Chimera and clean-up",
        "quimera": "Checks the <b>trials</b> of any 5-champion team in each form (Ram, Lion, Viper) with this week's affinity, and who can replace each member without losing trials. Each trial shows its in-game name (#1 Fácil = Ram Form Trials #1 Easy…). On the PC you can tick the ones you completed and the app compares them with its prediction.",
        "limpieza": "Mark <b>SI</b> (yes) or <b>NO</b> on each proposal, save and press «Enviar lo aprobado a RSL Helper». It never proposes equipped, locked or ascended pieces. Substats count by set (Feral wants ACC and SPD; sheets Perfil_Sets and Perfil_Roles).",
        "s7": "The full Excel report",
        "excel": "Every analysis creates an Excel workbook with all the detail: <b>Resumen</b> (each mode, its team and what's missing), Progress, Formations, Gear, Chimera trials, Team targets, Chests… Button <b>Abrir el Excel</b> in Analizar.",
        "s8": "On your phone (Android and iPhone)",
        "movil": [
            "On the PC, install <b>Google Drive for desktop</b> with your account. After each analysis the app drops <b>raid_movil.zip</b> into your «My Drive».",
            "On the phone open the web version (QR on the cover) → <b>Conectar con Google Drive</b> → your account → pick <b>raid_movil.zip</b>.",
            "After each analysis on the PC: <b>Actualizar desde Drive</b> (update from Drive). Works offline.",
            "<b>Fusion</b> on the Home tab: the current or next fusion (RSL Helper's list), which tournaments and events give fragments or points, which are still open and whether they can be auto-farmed.",
            "<b>Shard mercy</b> on the Home tab: pulls since your last epic/legendary/mythical of each shard, chance of the next pull and the pull where it becomes guaranteed. Check it before opening shards on your phone. RSL Helper doesn't count what you open without it: log it with «+1», «+10» and «Me ha salido» (I got one) and the PC adds it on the next analysis.",
            "Install it as an app: Android, Chrome menu → «Install app»; iPhone, Safari → Share → «Add to Home Screen».",
            "Privacy: it can only read the file you pick (<code>drive.file</code> permission). No servers: everything goes from your PC to your Drive to your phone.",
        ],
        "cap_inicio": "Home: connect Drive", "cap_informe": "Report by mode", "cap_obj": "Shard mercy",
        "s9": "Troubleshooting",
        "faq": [
            ("«No se pudo leer la cuenta» (couldn't read account)", "Open RSL Helper with your account loaded, or pick your Gestal/Xtender JSON in Analizar."),
            ("Stats don't match the game", "Analyse with RSL Helper open and its Sellfile Creator connected (live reading)."),
            ("My real teams don't show up", "Turn on battle recording in RSL Helper (live mode) and play once."),
            ("«No encuentro Google Drive para ordenador»", "Install Google Drive for desktop with your Google account and analyse again. During Drive setup you can «Skip» folder sync."),
            ("The phone asks for the file again", "The installed app has its own storage: connect Drive once inside the app."),
            ("A Gestal/Xtender JSON doesn't work", "Copy the check message and open an issue on GitHub."),
        ],
        "enlaces": "Links",
        "l_setup": "Installer", "l_movil": "Mobile version", "l_repo": "Code, manual and issues", "l_guia": "This guide, always up to date",
        "pie": "Optimizador RAID is free and open source. It is not affiliated with Plarium. The app's screens are in Spanish.",
    },
}

CSS = """
@page { size: A4; margin: 14mm 13mm; }
* { box-sizing: border-box; }
body { font: 10.5pt/1.45 "Segoe UI", system-ui, Arial, sans-serif; color: #1d1f24; margin: 0; }
h2 { font-size: 16pt; margin: 0 0 8px; color: #14161b; border-left: 6px solid #d9a33f; padding-left: 10px; }
.pag { page-break-after: always; }
.pag:last-child { page-break-after: auto; }
.portada { height: 267mm; background: linear-gradient(160deg,#15171c 0%,#23262e 60%,#3a2f17 100%); color: #eee;
  border-radius: 14px; padding: 26mm 18mm; position: relative; }
.portada h1 { font-size: 40pt; margin: 18px 0 6px; letter-spacing: .5px; }
.portada h1 span { color: #e3ad45; }
.portada .sub { font-size: 15pt; color: #d7d7d7; max-width: 150mm; }
.chips { margin: 18px 0; }
.chip { display: inline-block; border: 1px solid #e3ad45; color: #e3ad45; border-radius: 20px; padding: 4px 12px; margin: 0 6px 6px 0; font-size: 11pt; }
.nobot { background: rgba(227,173,69,.15); border: 1px solid rgba(227,173,69,.5); border-radius: 10px; padding: 10px 14px; font-size: 12pt; max-width: 160mm; }
.qrs { position: absolute; bottom: 24mm; left: 18mm; right: 18mm; display: flex; gap: 14mm; }
.qrs div { text-align: center; font-size: 11pt; color: #ddd; }
.qrs img { width: 38mm; height: 38mm; background: #fff; padding: 2mm; border-radius: 6px; display: block; margin-bottom: 4px; }
.ver { position: absolute; bottom: 10mm; right: 18mm; color: #999; font-size: 9pt; }
ul { margin: 4px 0 10px; padding-left: 18px; } li { margin: 3px 0; }
.caja { background: #f6f2e8; border: 1px solid #e6d7b3; border-radius: 10px; padding: 9px 12px; margin: 8px 0; }
.aviso { background: #fff3f0; border: 1px solid #f0c2b5; border-radius: 10px; padding: 9px 12px; margin: 8px 0; }
.pasos { display: flex; gap: 8px; margin: 10px 0; }
.paso { flex: 1; background: #1d2027; color: #eee; border-radius: 10px; padding: 10px 12px; }
.paso b.n { display: inline-block; width: 26px; height: 26px; border-radius: 50%; background: #e3ad45; color: #1d1f24; text-align: center; line-height: 26px; margin-right: 6px; }
.paso .t { font-size: 12.5pt; font-weight: 700; color: #e3ad45; }
.cap { width: 100%; border-radius: 8px; border: 1px solid #ccc; display: block; margin: 6px 0 10px; }
.fila { display: flex; gap: 8px; align-items: flex-start; }
.fila figure { flex: 1; margin: 0; text-align: center; font-size: 9pt; color: #555; }
.fila figure img { width: 100%; height: 92mm; object-fit: cover; object-position: top; border-radius: 10px; border: 1px solid #bbb; }
table { width: 100%; border-collapse: collapse; font-size: 10pt; }
td { border-bottom: 1px solid #e3e3e3; padding: 6px 4px; vertical-align: top; }
td:first-child { font-weight: 600; width: 42%; }
code { background: #eee; border-radius: 4px; padding: 0 4px; font-size: 9.5pt; }
.pie { color: #777; font-size: 9pt; margin-top: 10px; }
a { color: #8a5d0f; }
"""


def construir_html(lang):
    t = TEXTOS[lang]
    li = lambda xs: "<ul>" + "".join("<li>%s</li>" % x for x in xs) + "</ul>"  # noqa: E731
    h = ["<!DOCTYPE html><html lang='%s'><head><meta charset='utf-8'><style>%s</style></head><body>" % (lang, CSS)]
    # Portada
    h.append("""<div class="pag"><div class="portada"><img src="%s" style="width:22mm;border-radius:10px">
      <h1>Optimizador <span>RAID</span></h1><div class="sub">%s</div>
      <div class="chips">%s</div><div class="nobot">%s</div>
      <div class="qrs"><div><img src="%s">%s</div><div><img src="%s">%s</div></div>
      <div class="ver">%s %s</div></div></div>""" % (
        img("icono.png"), t["sub"], "".join("<span class='chip'>%s</span>" % p for p in t["plataformas"]), t["nobot"],
        qr(URL_SETUP), t["qr_setup"], qr(URL_MOVIL), t["qr_movil"], t["version"], VERSION))
    # Qué hace + requisitos + instalar
    pasos = "".join("<div class='paso'><b class='n'>%d</b><span class='t'>%s</span><div>%s</div></div>" % (i + 1, a, b)
                    for i, (a, b) in enumerate(t["pasos"]))
    h.append("""<div class="pag"><h2>%s</h2>%s<div class="caja">%s</div>
      <h2 style="margin-top:14px">%s</h2>%s
      <h2 style="margin-top:14px">%s</h2><div class="pasos">%s</div><div class="aviso">%s</div>
      <div class="pie"><a href="%s">%s</a></div></div>""" % (
        t["s1"], li(t["hace"]), t["nohace"], t["req_t"], li(t["req"]), t["s2"], pasos, t["smartscreen"], URL_SETUP, URL_SETUP))
    # Analizar
    h.append("""<div class="pag"><h2>%s</h2>%s<img class="cap" src="%s"></div>""" % (
        t["s3"], li(t["analizar"]), img("pc_analizar.png")))
    # Metas + Construir
    h.append("""<div class="pag"><h2>%s</h2>%s<img class="cap" src="%s" style="max-height:68mm;object-fit:cover;object-position:top">
      <h2>%s</h2>%s<img class="cap" src="%s" style="max-height:52mm;object-fit:cover;object-position:top"></div>""" % (
        t["s4"], li(t["metas"]), img("pc_metas.png"), t["s5"], li(t["construir"]), img("pc_construir.png")))
    # Quimera + Limpieza
    h.append("""<div class="pag"><h2>%s</h2><p>%s</p><img class="cap" src="%s" style="max-height:100mm;object-fit:cover;object-position:top">
      <p>%s</p><img class="cap" src="%s" style="max-height:95mm;object-fit:cover;object-position:top"></div>""" % (
        t["s6"], t["quimera"], img("pc_quimera.png"), t["limpieza"], img("pc_limpieza.png")))
    # Excel + Móvil
    h.append("""<div class="pag"><h2>%s</h2><p>%s</p><img class="cap" src="%s"><img class="cap" src="%s">
      <h2 style="margin-top:12px">%s</h2>%s</div>""" % (
        t["s7"], t["excel"], img("02_resumen.png"), img("04_equipamiento.png"), t["s8"], li(t["movil"])))
    h.append("""<div class="pag"><h2>%s</h2><div class="fila">
      <figure><img src="%s">%s</figure><figure><img src="%s">%s</figure><figure><img src="%s">%s</figure></div>
      <h2 style="margin-top:14px">%s</h2><table>%s</table>
      <h2 style="margin-top:14px">%s</h2><ul><li>%s: <a href="%s">%s</a></li><li>%s: <a href="%s">%s</a></li>
      <li>%s: <a href="%s">%s</a></li><li>%s: <a href="%s">%s</a></li></ul><div class="pie">%s · %s %s</div></div>""" % (
        t["s8"], img("m_inicio.png"), t["cap_inicio"], img("m_informe.png"), t["cap_informe"], img("m_mercy.png"),
        t["cap_obj"], t["s9"], "".join("<tr><td>%s</td><td>%s</td></tr>" % f for f in t["faq"]), t["enlaces"],
        t["l_setup"], URL_SETUP, URL_SETUP, t["l_movil"], URL_MOVIL, URL_MOVIL, t["l_repo"], URL_REPO, URL_REPO,
        t["l_guia"], URL_GUIA, URL_GUIA,
        t["pie"], t["version"], VERSION))
    h.append("</body></html>")
    return "".join(h)


def main():
    from playwright.sync_api import sync_playwright
    salidas = []
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch(channel="chrome")
        except Exception:
            nav = p.chromium.launch()
        for lang, nombre in (("es", "Guia_Optimizador_RAID_ES.pdf"), ("en", "Guide_Optimizador_RAID_EN.pdf")):
            html = construir_html(lang)
            with open(os.path.join(AQUI, "guia_%s.html" % lang), "w", encoding="utf-8") as f:
                f.write(html)
            pg = nav.new_page()
            pg.set_content(html, wait_until="load")
            ruta = os.path.join(AQUI, nombre)
            pg.pdf(path=ruta, format="A4", print_background=True, prefer_css_page_size=True)
            salidas.append(ruta)
        nav.close()
    for s in salidas:
        print(s)


if __name__ == "__main__":
    main()

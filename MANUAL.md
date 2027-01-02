# Optimizador RAID — Manual completo

> Guía rápida en [LEEME.md](LEEME.md).

Herramienta de **solo lectura** para RAID: Shadow Legends. Lee tu cuenta desde los archivos de **RSL Helper** (o desde un archivo de exportación de Gestal, Xtender o RaidExtractor) y propone formaciones, equipamiento y limpieza de inventario para cada modo de juego. **No juega por ti ni toca el juego**: las batallas, los cambios de equipo y las ventas los haces tú.

## Qué necesitas

| Programa | ¿Obligatorio? | Para qué |
|---|---|---|
| **Python 3.10 o superior** ([python.org](https://www.python.org/downloads/), marca *Add Python to PATH*) | Sí | Ejecuta la app |
| **RSL Helper** | Recomendado | Fuente de los datos: campeones, artefactos (con ascensión), stats del juego, último uso de cada pieza, fusiones, mercy, registro de batallas y datos del juego (habilidades, sets, fases, reliquias y piedras). También vende lo que apruebes |

| **Gestal Raid Extractor, Xtender o RaidExtractor** | Solo si no usas RSL Helper | Exportación de la cuenta en JSON (campeones y artefactos) en la carpeta `importar` |

Instalación: haz doble clic en **`instalar.bat`** (una sola vez; instala `openpyxl` y `websocket-client`).

> **Raid Toolkit no se usa.** Dejó de actualizarse y ya no funciona con las versiones actuales de RAID. Tampoco sirven para esta app el HellHades Artifact Extractor (sube la cuenta a la web de HellHades, no la deja en tu PC) ni la extracción remota de HellHades (pide el usuario y la contraseña de tu cuenta de RAID; no recomendado).

### Sin RSL Helper: archivo de exportación

Si un compañero no usa RSL Helper, puede exportar su cuenta con otra herramienta y dejar el archivo (`.json`, o un `.zip` que lo contenga) en la carpeta **`importar`** de la app. Se usa el más reciente; también puedes indicar la ruta en `Ajustes → archivo_importacion`.

- Formato admitido: el JSON «de cuenta» de RaidExtractor (`heroes` + `artifacts`), que es el que manejan las herramientas de extracción, con sus variantes habituales de nombres (`champions`, `gear`, `faction`, `stars`, artefactos dentro de cada campeón, porcentajes como `15` o `0.15`…).
- `Ajustes → fuente_datos`: `AUTO` (RSL Helper y, si no está, el archivo), `RSLHELPER` o `ARCHIVO`.
- Los datos del juego (habilidades, sets, fases) salen de `rslSim.dat` si RSL Helper está instalado; si no, de la copia reducida que trae la app (`recursos/datos_juego_base.json.gz`).
- Con un archivo no hay calibración con las stats del juego, récords de fases ni batallas grabadas: el progreso y los equipos reales salen mejor con RSL Helper. Puedes completar tus equipos en `Equipos_Fijos` o `Batallas_Manuales`.
- La app **solo lee el archivo**. Xtender incluye batalla automática: la app no la usa ni la usará (es una herramienta de análisis, no de juego automático).

### De dónde sale cada dato

| Dato | Origen |
|---|---|
| Campeones, artefactos, ascensiones, sets (también los variables con accesorios) | RSL Helper (base de datos de la cuenta y `rslSim.dat`) o archivo de exportación |
| Progreso en cada parte del juego (fase más alta superada) | Récords de fases que guarda RSL Helper |
| Gran Salón por afinidad, guardianes, maestrías, bendición, empoderamiento, arena clásica, reliquia | Ya van incluidos en las stats que guarda RSL Helper; la app los aplica con la **calibración** (detecta si RSL Helper guardó el total de la ficha o las stats sin equipo) |
| Area Bonuses del Gran Salón por zona | Hoja `Bonos_Zona` (la rellenas tú una vez) |
| Reliquia y piedras de cada campeón | Automático: batallas grabadas por RSL Helper (la reliquia y sus piedras aparecen como habilidades del campeón). La app guarda la última vista de cada campeón en `cuentas/<cuenta>/reliquias_vistas.json`, porque RSL Helper solo conserva 20 batallas. Informe → hoja `Reliquias_Vistas` |
| Stats exactas de un campeón cuando RSL Helper tiene un dato antiguo, o de su equipo guardado para un modo | Hoja `Stats_Juego`: copia el *Total Stats* de su ficha (blanco + verde, sin zona). Manda sobre RSL Helper, salvo que una batalla grabada después muestre otra VEL (la ficha es de antes de un cambio de equipo: no se aplica y el análisis te avisa para que la actualices o la borres). Sin ella, la app estima Gran Salón, guardianes, arena y maestrías con la mediana de campeones parecidos bien calibrados (hoja Calibracion lo indica) |
| Piedras de reliquia (inventario) | Hoja `Piedras` (nombre, rareza, forma, libres y engastadas, copiado del Relic Index → Stones). El informe la muestra en `Piedras_Libres` con el efecto de cada piedra y el total libre por forma |
| Daño a jefes de las piedras (Boss Slayer…) | Hoja `Reliquias`, columna «Daño a jefes %». Una fila por modo si una piedra cambia de reliquia (p. ej. Titus con +20 % solo en Hydra) |
| Nivel de la reliquia | Hoja `Reliquias`, columna «Nivel» (número o `R4` = rango 4 a nivel máximo), copiado del **Relic Index** de RSL Helper. RSL Helper muestra rango, nivel, portador y piedras pero no los guarda en ningún archivo ni los exporta. Sin nivel se estima el máximo del rango inicial según la rareza (épica 6, legendaria 9, mítica 12) y se avisa. Las stats salen solas del catálogo del juego |
| Tus equipos actuales | Batallas grabadas por RSL Helper (el último día que jugaste cada modo; en Hydra hasta 3 equipos). Si rellenas `Equipos_Fijos`, manda la hoja |
| Guardianes que retiras antes de un modo | Hoja `Guardianes`, columna «Quitar en modos» |
| Nivel de las habilidades | Se toma el máximo (RSL Helper no lo guarda) |
| Historial de daño, stats reales en combate y libros | Batallas grabadas por RSL Helper (activa la grabación de batallas) |
| Batallas que RSL Helper no grabó | Hoja `Batallas_Manuales` (fecha, modo, daño total y campeones de la pantalla «Team Performance») |
| Campeones posteriores a los datos del juego de RSL Helper | `rslSim.dat` de RSL Helper es del 03/02/2026 y no trae los campeones salidos después. La app añade a mano las habilidades de los más importantes (`raidopt/campeones_extra.py`: Pelops, Tartarus, Valeria, Varkos, Dorothy, Khamir, Mavara, Solanar, Cowardly Lion, Scarecrow, Theimios, Vallaryn, Galatea, Thisbe, Horned Viper; fuentes gestal.gg, ayumilove.net y hellhades.com) y calcula sus stats base desde el total de RSL Helper. Los demás no se proponen. Informe → hoja `Datos_Juego` |

Si RSL Helper no está en su carpeta habitual, indícalo en la hoja `Ajustes` (`rslhelper_carpeta` = carpeta `Config` con la base de datos; `rslhelper_instalacion` = carpeta con `rslSim.dat`).

## Primer uso

1. Abre RSL Helper con tu cuenta cargada y ejecuta **`ejecutar.bat`**. La primera vez crea tu configuración en `cuentas/<tu_cuenta>/configuracion.xlsx` (cada cuenta tiene la suya).
2. En RSL Helper activa la **grabación de batallas**: así la app ve tus equipos, el daño y las stats reales en combate.
3. Ejecuta **`configurar_cuenta.bat`**: te guía paso a paso (Area Bonuses, guardianes que retiras, reliquias y tus equipos), te abre el Excel y espera a que copies los valores. Puedes mirar las pantallas en el móvil. En `ejemplos/configuracion_ejemplo.xlsx` tienes una configuración rellena como referencia.
4. Vuelve a ejecutar `ejecutar.bat`.

La app vuelve a proponer la revisión si tienes legendarios o épicos nuevos (posibles guardianes) o si pasan 30 días.

## Uso normal

1. Abre RSL Helper con la cuenta cargada.
2. Ejecuta **`ejecutar.bat`**. Al terminar se abre la carpeta `informes`:

| Archivo | Contenido |
|---|---|
| `Informe_RAID_<cuenta>_<fecha>.xlsx` | Informe completo (hojas descritas abajo) |
| `Informe_RAID_<cuenta>_movil.html` | Versión móvil con buscador; funciona sin conexión |

| Archivo .bat | Qué hace |
|---|---|
| `instalar.bat` | Instala las dependencias (una vez, o tras actualizar si cambia `requirements.txt`) |
| `ejecutar.bat` | Lee la cuenta de RSL Helper y genera el informe |
| `solo_analizar.bat` | Repite el análisis con los últimos datos leídos, sin volver a leer la cuenta |
| `configurar_cuenta.bat` | Revisión guiada de tu configuración |
| `vender_aprobados_rslhelper.bat` | Envía a RSL Helper solo lo que hayas aprobado con SI en `limpieza.xlsx` |
| `actualizar.bat` | Comprueba ahora mismo si hay una versión nueva y la instala si escribes SI |
| `reportar.bat` | Abre el formulario de GitHub para reportar un fallo o proponer una mejora, con los datos técnicos ya rellenados (nada de tu cuenta) |

**Actualizaciones automáticas**: cada vez que abres un `.bat`, la app mira en GitHub (una vez al día) si hay una versión nueva y se actualiza sola: sustituye solo sus propios archivos, guarda una copia de los anteriores en `datos/copia_actualizacion/` y **nunca toca** `cuentas/`, `datos/` ni `informes/`. Si cambian las dependencias, las instala. Para desactivarlo: `Ajustes > actualizar_automaticamente = NO` (entonces solo con `actualizar.bat`). Sin conexión, sigue con la versión que tengas.

**En el móvil**: ninguna herramienta lee el juego desde el móvil. Ejecuta la app en el PC antes de viajar y pásate el HTML al móvil (Drive, correo…).

## Qué hace

**Analiza cada campeón**
- **Stats**: base + artefactos (con ascensión) + sets + lo que RSL Helper ya incluye (Gran Salón, guardianes, maestrías, bendición, empoderamiento) + Area Bonus y reliquia de cada modo.
- **Reliquias**: con nombre y nivel, las stats salen del catálogo del juego (hojas **Catalogo_Reliquias** y **Catalogo_Piedras**).
- **Etiquetas automáticas** sacadas de los efectos reales de sus habilidades: Reducción de DEF, Debilitar, Bloquear perjuicios, Veneno, Quemadura de HP…
- **Índice de daño** relativo según multiplicadores, críticos, velocidad y enfriamientos.

**Monta formaciones** para Clan Boss, Hydra (por dificultad), Quimera, Guerras de Facción (un equipo por facción), dungeons, Cursed City (jefe Amius, Normal y Difícil), Doom Tower (el último piso que hayas grabado) y el mazo del Grim Forest (con los jefes cubiertos). Si tu configuración es de una versión anterior, los modos nuevos se añaden solos con sus valores por defecto. Con tus equipos (sacados de tus batallas grabadas o de `Equipos_Fijos`), optimiza su equipamiento, propone qué campeón sustituir y muestra aparte su propia propuesta para comparar. Los nombres pueden ser cortos («Titus») o con pequeñas erratas: la app indica cómo los ha interpretado.

**Calcula la precisión necesaria de cada fase** con los datos del juego: RES máxima de los enemigos + 25, y +50 si está la Cabeza del Sufrimiento. En Hydra toma la rotación de cabezas más exigente de cada dificultad; coincide con los valores publicados por HellHades (215 / 265 / 330 / 410). La hoja **Fases_Calculadas** muestra cada enemigo y los márgenes son editables.

**Optimiza el equipamiento**: elige la combinación de artefactos que cumple los mínimos del modo y maximiza el daño (atacantes) o la velocidad y el aguante (soportes). Solo propone cambios que compensan: a un atacante nunca le propone perder daño, salvo para alcanzar un mínimo que hoy no cumple y como mucho un 10 %. Nunca quita piezas a un compañero del mismo equipo, y a los soportes de tus equipos no les baja la velocidad (para no romper la sincronización).

**Tamaño de equipo y PREC de cada modo** salen de los datos del juego: Hydra 6, Clan Boss 5, Quimera 5, Cursed City 5.

**Dungeons difíciles, Ascensión y granjas**: el número del código del modo es la fase (`FK_DIFICIL_10` = Caballero de Fuego Difícil 10, `SAND_DEVIL_25`, `SHOGUN_25`…); cámbialo en la hoja `Modos` para otra fase. En Difícil la VEL necesaria es la del jefe (para actuar antes que él). Los modos `GRANJA_…` buscan los 1 o 2 campeones que hacen el trabajo solos (Tamaño = nº de campeones) y dejan el resto de huecos para subir de nivel a otros.

**Un reparto de equipo por modo**: cada modo tiene su equipamiento ideal; la hoja `Cambios_Entre_Modos` dice qué ranuras cambiar a cada campeón al pasar de un modo a otro.

**Mínimos por campeón (hoja Ajustes_Campeon, columna «Priorizar»).** Además de stats a priorizar admite `RES>=505` (mínimo propio de ese campeón en esos modos) y `SIN_PREC` (su papel no depende de acertar debuffs: no se le exige la PREC del modo). Si hoy no cumple un mínimo, la app hace los cambios justos sobre su equipo actual perdiendo el menor daño posible y sin romper sets completos (p. ej. Titus en Quimera: RES 505 sin perder el Merciless).

**Quimera por dificultad.** Modos `QUIMERA_PESADILLA` (PREC 375, VEL del jefe 285) y `QUIMERA_ULTRA` (PREC 425, VEL 305), calculados con los datos del juego (peor rotación), y sus variantes `_LOGROS` para un equipo de pruebas (más peso a utilidad y supervivencia que a daño).

**Abyss Devourer (actualización 12.00).** Jefe cooperativo en tiempo real: 3 jugadores con 2 campeones cada uno y 30 turnos del jefe. Cuesta 1 llave por batalla; hay 3 por semana y la semana se reinicia el martes entre las 10:30 y las 13:00 UTC. Cada dificultad se desbloquea consiguiendo el mejor cofre de la anterior. Hay un modo por dificultad, con la PREC mínima igual a la RES del jefe (activos por defecto Brutal y Difícil):

| Modo | Nivel | VIDA | VEL | RES (= PREC mínima) | PREC | CRIT / DCRIT | Último cofre (daño de los 3) |
|---|---|---|---|---|---|---|---|
| `ABISMO_BRUTAL` | 280 | 18,07 M | 340 | 430 | 400 | 18,8 % / 100 % | Prestige, más de 16,5 M |
| `ABISMO_DIFICIL` | 250 | 9,12 M | 280 | 330 | 300 | 16,5 % / 75 % | Divine, más de 8,3 M |
| `ABISMO_NORMAL` | 180 | 3,65 M | 200 | 230 | 200 | 15 % / 50 % | Grandmaster, más de 3,3 M |
| `ABISMO_FACIL` | 110 | 1,29 M | 120 | 130 | 100 | 15 % / 50 % | Knight, más de 1,2 M |

Lo que tiene en cuenta la app:

- **Escudo de afinidad.** Vale el 20 % de la VIDA del jefe, sale de una afinidad al azar (Fuerza, Magia, Espíritu o Vacío) y lo vuelve a poner cada 5 turnos. Quien no coincide hace la mitad de daño, recibe daño al curarse, no activa reliquias ni gemas y sus perjuicios se vuelven mejoras del jefe (Bloquear mejoras le da Bloquear perjuicios; Bajar CRIT, Subir CRIT). Mientras el escudo sigue puesto, el jefe gana +5 % de CRIT, DCRIT e Ignorar DEF cada turno. Por eso la app propone **parejas de dos afinidades distintas**: uno de los dos coincide la mitad de las veces (HellHades: lleva un atacante de cada afinidad entre los 3 jugadores).
- **Lo que no sirve.** Con escudo, el jefe ignora Inmortal, Bloquear daño, Escudo y Piel de piedra y no recibe daño por VIDA del enemigo; sin escudo, ese daño tiene tope del 5 %. Quemadura tope 1 %, Veneno -90 %, e inmune a bajar VEL y TM. La app no puntúa esos efectos y resta a quien depende del daño por VIDA del enemigo.
- **Lo que sirve.** Baja DEF, Debilitar y Ataque aliado; reducir enfriamientos y subir TM (el jefe roba TM); Limpiar y Bloquear perjuicios contra su Obscure (cada 3 turnos: no puedes hacer daño ni perjuicios) con DEF -60 % y Master Seal; Revivir, Reducción de daño, Bajar CRIT y Subir RES. La curación puntúa poco: con el escudo de otra afinidad hace daño (cuidado con las curas automáticas, como la pasiva de Elva). Golpear varias veces a un objetivo carga las habilidades de batalla (el AoE solo carga el ojo del objetivo inicial).
- **Bloqueo por rotación.** Cada campeón vale una vez por rotación de 28 días: 12 batallas y 24 campeones. La app propone `Ajustes → equipos_abismo` parejas por dificultad (3 por defecto), **empezando por Brutal y sin repetir campeones entre dificultades**, para que los mejores vayan a donde hacen falta (HellHades: no los gastes en Fácil). Escribe los usados en `Ajustes → abismo_usados` y vacía la celda al empezar la rotación nueva.
- **Reliquias nuevas.** Las 8 del grupo Devourer (Dagger of Greed, Abyssal Aberration…) se fabrican con Fanged Tentacles y la app las lee de RSL Helper como las demás.

Fuentes: Plarium, «New Update: Version 12.00.0» y «Guide: Abyss Devourer»; raidcodex.com y gamefoliox.com (datos de los archivos del juego); HellHades, «Abyss Devourer Boss Skills & Mechanics Revealed» y «Abyss Devourer: Early Mistakes To Avoid»; planificador de Nub Raids (10/12/2026).

**Talent Tree (actualización 12.00).** Hoja `Talentos` de tu configuración: una fila por Pin activado (facción o alianza, modos, stat y valor). Los Faction Pins (modos `*`) suben las stats en todos los modos; los Core y Power Pins solo en su modo (`CB_*`, `HYDRA_*`, `DRAGON`…). La stat `DANIO` es % de daño. Si el campeón tiene fila en Stats_Juego, los de todos los modos ya van en la ficha y no se suman otra vez.

**Sinergia de escudos.** Los campeones cuyo daño escala con los escudos que llevan (Titus: 5,5·DEF·(1+escudos/VIDA)) suman en la puntuación el Escudo que les pone el equipo (Wixwell, Vergumkaar…; los dos son el mismo tipo de Escudo del juego y no se suman entre sí). El Escudo de magma de Pelops es otro tipo de escudo que se acumula con el normal, y la app lo suma: está comprobado en juego (récord de Hydra Pesadilla de 4.430 M a 4.880 M con Pelops en el equipo de Titus, 23/12/2026). Los perjuicios que solo son irresistibles con Escudo (A2 de Titus) no piden PRECISIÓN si el equipo le pone escudo; si nadie se lo pone, se avisa.

**Equipos guardados del juego.** Si cargas otro equipo guardado (las piezas pasan a otro campeón, p. ej. Mad Hatter con piezas de Maud y Fabian), RSL Helper ve el que lleva puesto ahora. Si su ficha de la hoja `Stats_Juego` no cuadra en VELOCIDAD con ese equipo, la app usa la ficha (es la de tu equipo para ese modo) y no le propone cambios de equipo. Con `equipos_guardados_juego = NO` en Ajustes, esa ficha se descarta.

**Cambios del juego posteriores a los datos de RSL Helper.** RSL Helper trae las habilidades y los sets del juego en su archivo `rslSim.dat`, que puede estar desfasado (el actual es de principios de 2026). La app lo compensa para cualquier cuenta:
- **Sets:** Swift Parry y Deflection pasaron a ser variables de 1 a 9 piezas en la 11.30; la app usa sus bonos nuevos.
- **Campeones rebalanceados después de esos datos** (lista de las notas de parche oficiales de 2026 en `raidopt/campeones_extra.py`): no se proponen en equipos nuevos y, si están en tus equipos, se avisa. Aparecen en la hoja `Datos_Juego`.
- **Fecha de los datos:** se calcula con la fecha del archivo y con los campeones que faltan en él (si falta uno lanzado en una fecha, los datos son anteriores).
- **Guerras de Facción Difícil:** los cambios de la 11.80 y 11.90 tocan VIDA, ATQ, DEF y los desafíos de 3 estrellas, no la RES ni la PREC de los enemigos, así que la PREC que calcula la app sigue siendo válida.

**Modos nuevos:** Laberinto del Minotauro 15 (PREC con los datos del juego) y los 8 jefes de la Torre del Destino (`DT_*`) con las contramedidas de la guía de HellHades: Kuldath → Provocar; Sorath → Quemadura de HP y Bloquear revivir; Agreth → Limpiar; Borgoth → Destruir VIDA máx. y Escudo; Iragoth → RES (o Bloquear perjuicios/Limpiar); Grythion → control; Bommal → Bajar PREC (PREC 330 en Difícil); Astranyx → sin contramedida concreta. Los jefes sin PREC propia usan la de tu Torre.

**Automático del juego (hoja `Automatico`).** Apunta lo que tienes puesto en el automático de cada campeón por modo: abrir con, prioridades 1-3 y habilidades que no se usan. El modo puede ser un código (`HYDRA_PESADILLA`), un prefijo (`HYDRA*`) o `*` para todos. La app no toca el juego: lo enseña junto a cada campeón en Formaciones y en el informe para el móvil.

**Historial de Arena (hoja `Arena` del informe).** Con el registro de batallas de RSL Helper activado, la app guarda cada combate de Arena clásica, en vivo y por equipos: resultado, turnos, tu equipo y los campeones rivales. Te da el % de victorias por equipo y con qué rivales pierdes más. RSL Helper solo conserva 20 batallas; la app las acumula. Las batallas anteriores a esta versión salen sin equipo ni rivales.

**Lo que la app lee de RSL Helper además de la cuenta** (si lo usas; si no, no pasa nada):
- **Campeones bloqueados** (Champion Index, clic derecho o Lock/Unlock): la app nunca propone quitarles piezas ni en Equipamiento ni en Construir.
- **Último uso de cada pieza:** una pieza sin equipar que se usó en los últimos 30 días no se propone para vender, porque puede estar en un equipo guardado del juego.
- **Equipos guardados** (Champion Index → Save Preset): si el equipo se llama como el código o el nombre de un modo (p. ej. `HYDRA_PESADILLA`) y no tienes equipo fijo para ese modo, la app lo usa como tu equipo. La hoja `Equipos_RSLHelper` los lista y dice cuántas de sus piezas ya no llevan.

**Quimera.** El informe dice en quién cae el Duelo del Carnero (el de menor daño crítico, que recibe +50 % de daño y no se puede evitar con Burla ni Velo) y avisa si nadie del equipo resucita: en la forma de Víbora, cada muerte da Necrosis al resto y solo se quita resucitando.

**Logros (Trials) de Quimera (hoja `Quimera_Logros`).** Para cada dificultad de Quimera activa en Modos, la app toma tu equipo fijo (o el que propone) y revisa los 27 logros de esa dificultad, leídos de los archivos del juego: 9 por forma (Carnero, León, Víbora), con las cifras de cada dificultad (perjuicios, turnos, perjuicios a resistir). Dice qué logros cubre el equipo y quién los cubre, y cuáles no se pueden comprobar (vaciar el Duelo, sobrevivir 3 turnos). Tiene en cuenta:
- la afinidad de la semana, leída de tu última Quimera grabada; avisa de quién es débil contra ella;
- la RES, PREC y VEL de cada forma y sus inmunidades (el León es inmune al Miedo, el Carnero devuelve los perjuicios que se le pueden quitar, la Víbora niega el primer intento de resucitar);
- la forma alternativa de los campeones con Metamorfosis (Androc);
- qué resurrecciones funcionan contra la Quimera. Las que necesitan matar a un enemigo (Vlad, Little Miss Annie) o que el enemigo intente resucitar (Death Hold de Lydia) no saltan, porque la Quimera ni muere hasta el final ni resucita. Solo cuenta quien resucita a otros (Pythion, Arbiter…) o pone Resurrección al morir a todo el equipo (Galleus);
- el set Escudo, Piel de piedra o de contraataque que llevan puesto.

Después propone cambios de 1 o 2 campeones que suman logros sin perder quién resucita, cura, reduce daño o da escudo/inmortal, y sin bajar del 90 % de la puntuación de la app. También da, para cada miembro, quién lo sustituye sin perder logros. Quien hace al menos el 15 % del daño en tus partidas grabadas con ese equipo no se propone cambiarlo; añade otros en `Ajustes → quimera_imprescindibles`. «Cubierto» quiere decir que alguien tiene lo que pide el logro. Si el perjuicio no entra por falta de PREC o no se usa a tiempo, no se completa. Los logros que cuentan perjuicios o mejoras en pocos turnos llevan «aprox.».

**Daño real de cada campeón.** De cada batalla grabada por RSL Helper, la app reparte el daño entre los campeones: cada golpe va a quien lanzó la habilidad. Los golpes en el turno del enemigo (Veneno, Quemadura, contraataques) van aparte. La suma cuadra con el daño que graba RSL Helper. Con eso sabe quién hace el daño de verdad en tus equipos. Ejemplo: Gnut, 69 % en la Quimera Ultra Pesadilla del 31/12/2026, aunque su puntuación teórica sea baja.

**Objetivos de estadísticas (hoja `Objetivos_Equipo`).** Para cada miembro de cada formación da su objetivo, su valor actual en esa zona, si cumple y por qué:
- **PREC:** si pone perjuicios que se resisten. Se mide contra la **RES real de los jefes en tu última batalla grabada de ese modo** + 25 de margen (RSL Helper guarda sus stats con los modificadores de la semana; p. ej. Hydra Pesadilla 01/01/2027: cabezas 305-385 → PREC 410). Sin batalla grabada, la de los datos del juego o la mínima del modo. En Quimera es la RES de León y Víbora + 25; la del Carnero se informa aparte.
- **VEL:** la mínima del modo. Para quien da mejoras que suben el daño del atacante, hay además una VEL orientativa: más rápido que ese atacante. Subir ATQ solo cuenta para quien escala con ATQ, y Subir DEF para quien escala con DEF.
- **PCRIT 100 % y DCRIT:** para quien hace el daño.
- **Estadística de daño:** ATQ, DEF o VIDA al máximo para quien hace el daño; VIDA y DEF para el resto.
- **RES orientativa:** la PREC real del jefe (de tu última batalla), o la de los datos del juego.
- **Señuelo de Hydra:** las cabezas se tragan al de más DAÑO CRIT, así que otro del equipo debe superar en DCRIT al que hace el daño.

**Logros de Quimera: nombre del juego y conseguidos.** Cada logro lleva cómo lo llama el juego (Ram/Lion/Viper Form Trials #1-#3, nivel Easy/Normal/Hard = «#1 Fácil»…). En la ventana, tras una partida, marca los que salen en «Completed Trials» y pulsa «Guardar los logros conseguidos»: la app los enseña junto a su predicción (hoja `Quimera_Logros`, columna Conseguido). Comprobado el 01/01/2027: los 8 conseguidos estaban todos marcados como cubiertos; 7 cubiertos no salieron.

**Afinado (pestaña Objetivos y hoja `Afinado`).** De tu última batalla grabada de cada modo (no las batallas rápidas): turnos de cada campeón por turno del jefe (media, mínimo y máximo), en cuántos ataques del jefe tenía Inmortal, Bloquear daño o escudo, el primer ataque que le hizo daño sin protección, a quién aturdió y quién murió. Es lo que pasó de verdad, no una simulación: sirve para comprobar un equipo inmortal de Clan Boss.

Los atacantes salen del daño real de tus partidas si las hay. Si no las hay, salen del daño que estima la app, sin contar a quien protege o resucita al equipo; el segundo atacante solo cuenta si pega al menos la mitad que el primero. Los planes automáticos se hacen solo para la dificultad de Quimera que juegas. Si tienes varias copias de un campeón, la app usa la más trabajada. Con `Ajustes → construir_quimera = SI`, los de tu equipo fijo de Quimera que no llegan a su PREC o van sin equipar reciben un plan pieza a pieza en la hoja `Construir`. Ese plan nunca les baja la VEL que ya tienen. Se hace para cada equipo fijo de Quimera, incluidos los de `_LOGROS`, y los cinco de un mismo equipo nunca se reparten la misma pieza. Con `Ajustes → construir_quimera_de_todos = SI`, el plan puede quitar piezas a cualquiera menos a sus compañeros de equipo: guardas en el juego el equipo de los demás y lo cambias antes de jugar.

**Campo de Pruebas (hoja `Campo_Pruebas`).** Es la mazmorra rotativa de la actualización 11.70.
- **Cómo es:** cada rotación dura unas 4 semanas y tiene 9 parejas de jefes que ya existen, repetidas 3 veces con más dificultad. Los campeones del grupo principal de la rotación multiplican la puntuación x9 y los del secundario x1,5 (guía de HellHades, servidor de pruebas).
- **Qué apuntas tú:** los grupos y las parejas de jefes, en la hoja `Campo_Pruebas` de tu configuración. No vienen en los datos del juego de RSL Helper.
- **Qué hace la app:** para cada pareja busca el equipo con más campeones de los grupos, siempre que aguante y pegue al menos el 60 % de lo que daría tu mejor equipo sin multiplicadores. Usa los requisitos que la app ya tiene para esos jefes: por ejemplo, Rey Escarabajo = Doom Tower · Borgoth.
- **Resultado:** te dice qué falta para cada pareja y qué campeones de los grupos no tienes.

**Secundarias según el set (hojas `Perfil_Sets` y `Perfil_Roles`).** Cada set sirve a un tipo de campeón y la puntuación de las secundarias lo tiene en cuenta: en un set de perjuicios (Feral, Perception, Accuracy…) se buscan PREC y VEL, luego VIDA o DEF, y el crítico solo es bienvenido; en uno de daño (Savage, Lethal, Merciless, Cruel…) se buscan crítico, daño crítico, VEL y la stat con la que pega; en Shield el ATQ no sirve; en Speed la VEL vale más. Cada set tiene su papel y su fuente: HellHades («Best Sets and Stat Combinations for Every Champion Role», 13/10/2026, y «Zero 2 Hero – The Big Cleanse») y, para el resto, lo que da el propio set según los datos del juego. En `Perfil_Roles` está el factor de cada secundaria por papel (1 = se busca, 0,5 = bienvenida, 0 = no sirve); cambia el papel de un set o los factores si quieres afinar la venta. El motivo de cada propuesta dice el set y su papel.

**Subir y vender equipo (`Artefactos_Revision` y `limpieza.xlsx`).**
- Las piezas que usa algún plan (hoja Construir o propuestas de Equipamiento) nunca se proponen vender. Si no están a +16, salen como MEJORAR, con el plan que las usa.
- Las piezas de 5★ o más que llevan los campeones de tus equipos fijos por debajo de +16 salen como MEJORAR.
- La venta sigue igual: tú apruebas con SI en `limpieza.xlsx` y `vender_aprobados_rslhelper.bat` solo se lo pasa a RSL Helper.

**Campeones sin equipar.** La app solo propone (en equipos y sustituciones) campeones con los 6 artefactos principales puestos; ajuste `piezas_minimas_propuesta`. Los de tus equipos se analizan siempre.

**Subir el daño (hoja `Subir_Danio` y pestaña Construir → «Ver planes para subir el daño»).** Para cada modo toma tu equipo fijo o, si no hay, el que propone la app (en Guerras de Facción Difícil, uno por facción) y a los que hacen el daño (por el reparto real de tus partidas si lo hay). Para cada uno busca las piezas que más suben su daño esperado por turno. Si sus habilidades lo permiten, lo calcula con sus fórmulas del juego: cada habilidad con enfriamiento cuenta 1 de cada «enfriamiento» turnos (con tus libros) y la A1 el resto; los golpes que siempre son críticos (Titus con escudo) no dependen del crítico. Para Titus usa la A1 (3,5×DEF) y la A2 (5,5×DEF×(1 + escudos/VIDA)) con los escudos que le pone su equipo (Wixwell: 3×su DEF), así que menos VIDA y más DEF pegan más. Si no, usa la stat con la que pega (ATQ, DEF o VIDA, en la zona del modo) × (1 + crítico hasta 100 % × daño crítico). Nunca le baja la VEL que tiene en ese modo, respeta la PREC del modo (o la que tenga, si ahora no llega), pide RES = PREC del jefe + 50 (en Hydra Pesadilla, la cabeza de más PREC, 350 → 400; si ahora no llega, no baja de la que tiene). Con sets predefinidos (compartir_piezas_presets = SI) cada equipo fijo tiene su propio plan: Titus tiene uno para CB y otro para Hydra; nunca toca las piezas de sus compañeros en los modos en que juega. Sí puede usar piezas que lleva otro de tus equipos en OTRO modo, porque con los sets predefinidos del juego una pieza va con Maud en CB y con Mad Hatter en Hydra: el plan lo marca «compartir con Maud (CB_UNM): set predefinido». Con `Ajustes → compartir_piezas_presets = NO` no toca ningún otro equipo fijo (los de la hoja `Equipos_Fijos` ni los que la app toma de tus batallas grabadas) ni las piezas de los otros que pegan, y una pieza no se repite entre planes (primero tus equipos fijos). En Hydra no se pone tope al DAÑO CRIT: tus registros del 02/01/2027 mostraron que la Hydra no se traga al de más DAÑO CRIT (la guía de Plarium solo dice que la Marca va al que tenga Burla). Si ya lleva 4 o más piezas de un set (p. ej. 6 de Merciless: ignora DEF y reduce enfriamientos), el plan lo conserva: en esas ranuras solo entran piezas del mismo set, porque los efectos de los sets no entran en la estimación. La columna «Daño estimado» es una fórmula con las stats de la hoja; no incluye sets de efecto, mejoras ni perjuicios, así que compruébalo jugando con Start (la Batalla Rápida no queda grabada). Si el plan no mejora al menos un 3 %, dice que su equipo actual ya es el mejor. Se desactiva con `Ajustes → subir_danio = NO`.

En la hoja `Construir` y en la pestaña Construir los mínimos admiten también topes: `DCRIT<380` (o `DCRIT<=379`). El plan parte siempre del equipo que ya lleva el campeón, así que nunca queda peor que eso.

**Construir un campeón.** Hoja `Construir` de tu configuración: campeón, stats a maximizar por orden, mínimos medidos en la zona del modo (`PREC>=410`, o `VEL>Androc` = más rápido que ese campeón en la misma zona) , modos o campeones cuyas piezas no se tocan y, si quieres, un set obligatorio (`Protection` = las 9 piezas de ese set). El informe (hoja `Construir`) da el mejor equipo con todo tu inventario y las piezas de los demás, pieza a pieza y de quién sale cada una. Viene con Pelops en Protection de 9 piezas: más rápido que Androc, PREC 410 y máxima VIDA y RES, sin tocar tu equipo de Hydra Pesadilla.

**Duplicados para desatar.** La hoja `Duplicados_Desatar` del informe lista los legendarios con 2 o más copias (almacén incluido), recomienda cuál quedarte (la más trabajada) y avisa si una copia está empoderada (desempodérala antes con la moneda mensual) o lleva equipo. La app no desata nada.

**Equipos guardados del juego (presets).** Cada modo tiene su propio reparto de equipo: una pieza puede ir en campeones distintos en modos distintos (por ejemplo, Pheidi en Hydra Pesadilla y otro campeón en Hydra Brutal), como permiten los equipos guardados del juego. Dentro de un mismo equipo nunca se reparte una pieza dos veces ni se quita equipo a un compañero de ese combate. Con `Ajustes → equipos_guardados_juego = SI` (por defecto) el informe indica «compartida con X»; con NO, «quitar a X».

**Hojas del informe Excel**

| Hoja | Qué muestra |
|---|---|
| Resumen | Puntuación de cada formación, qué le falta (efectos y precisión) y totales |
| Cambios | Qué ha cambiado desde la ejecución anterior (campeones nuevos o que ya no están, subidas, empoderamiento, bendición, equipo, almacén) |
| Progreso | Todo el juego por familias de fases (campaña por dificultad, cada dungeon normal y difícil, cada facción de Guerras de Facción, Doom Tower, Cursed City): fases hechas, % completado (fórmula), siguiente fase, PREC/VEL que pide, equipo propuesto, qué le falta y granja de 1 campeón con huecos para subir de nivel. Si una fase ya la cubre un modo tuyo, remite a él. `Ajustes → modos_automaticos = NO` lo desactiva |
| Plan_Cuenta | Campeones que aparecen en algún equipo propuesto, ordenados por nº de apariciones (fórmulas sobre Formaciones y Progreso_Equipos) y acción sugerida: subir a 60, ascender a 6★ o pieza clave (prioridad de equipo, maestrías y libros) |
| Progreso_Equipos | Detalle de cada equipo de la hoja Progreso (un registro por campeón), fuente de los recuentos de Plan_Cuenta |
| Referencias | Mínimos de cada modo (enlazados a Fases_Calculadas); si cambias uno, las columnas «Cumple» se recalculan |
| Fases_Calculadas | Enemigos de cada fase con su RES, PREC y VEL, y la precisión necesaria |
| Campeones | Stats y efectos de todos tus campeones |
| Formaciones / Equipamiento / Stats_Objetivo | Equipos propuestos, artefactos que mover y stats antes y después |
| Rendimiento_Real | Resultados reales de cada equipo por fase (batallas, victorias, turnos, daño): mandan sobre la puntuación teórica |
| Requisitos_Clave | Para cada efecto imprescindible de cada modo, quién de tu cuenta lo tiene y si llega a la VEL y PREC de la fase |
| Cambios_Entre_Modos | Ranuras que cambiar a cada campeón al pasar de un modo a otro |
| Sets_Obligatorios | Para cada campeón con set obligatorio: todas sus stats con su equipo actual y con el set, y de quién salen las piezas |
| Mejoras_Tus_Equipos | Sustituciones para tus equipos de `Equipos_Fijos` |
| Quimera_Logros | Logros de Quimera por forma: cuáles cubre tu equipo y quién, afinidad de la semana, RES/PREC/VEL e inmunidades de cada forma, reparto real del daño, cambios que suman logros y sustitutos |
| Objetivos_Equipo | Estadísticas que necesita cada miembro de cada formación (PREC, VEL, crítico, estadística de daño, RES), su valor en la zona y si cumple |
| Calibracion | Stats que guarda RSL Helper frente a las calculadas y el ajuste aplicado; en rojo, campeones con dato desactualizado en RSL Helper |
| Historial_Danio | Cada batalla grabada por RSL Helper: fase, resultado, daño, turnos, equipo usado y variación |
| Batallas_Stats | Stats reales de cada campeón al empezar el combate (con zona, reliquia y aura), si llega a la PREC de esa fase y qué habilidades no tienen todos los libros de enfriamiento |
| Artefactos_Revision | Propuesta de VENDER, MEJORAR o GUARDAR para cada artefacto |
| Mercy | Contadores de mercy de RSL Helper con la probabilidad actual por fragmento |
| Catalogo_Reliquias / Catalogo_Piedras | Todas las reliquias y piedras del juego con sus stats por nivel |
| GrimForest, Huecos | Cobertura de jefes y efectos que faltan en la cuenta |

## Limpieza de la cuenta (siempre con tu aprobación)

La app genera `cuentas/<tu_cuenta>/limpieza.xlsx` con lo que considera basura y el motivo:
- artefactos libres de rango bajo, con principal inútil o con secundarias flojas;
- artefactos **obsoletos**: libres y sin que nadie los haya llevado en 180 días (dato de RSL Helper; configurable);
- sets que marques como obsoletos y accesorios de facciones en las que no tienes ningún campeón a nivel 50+;
- campeones comunes o poco comunes de nivel bajo.

Nunca propone: nada equipado (en cualquier campeón, también los del almacén), artefactos ascendidos, piezas con VELOCIDAD secundaria que aún se pueden subir, lo bloqueado en RSL Helper, campeones de tus equipos ni material de las fusiones que sigue RSL Helper.

> La app no ve el candado ni las banderas que pones **dentro del juego**: revisa los campeones de la lista antes de aprobarlos.

1. Escribe **SI** (vender) o **NO** (conservar) en la columna amarilla. Tus decisiones se guardan entre ejecuciones.
2. Para vender lo aprobado:
   - **A mano** en el juego, o
   - **Con RSL Helper**: ejecuta **`vender_aprobados_rslhelper.bat`**. Envía a RSL Helper **solo** los artefactos con SI que siguen en tu cuenta (canal WebSocket de su Sellfile Creator, puerto 8080). Antes te pide que escribas SI; después **tú confirmas la venta en RSL Helper**.
3. En la siguiente ejecución, lo vendido aparece como «Hecho».

> La venta automática por reglas de RSL Helper es independiente de esta app: usa su propio archivo de reglas y puede vender piezas que no hayas revisado aquí.

## Configuración

Todo se ajusta en `cuentas/<tu_cuenta>/configuracion.xlsx` (texto azul = editable; las filas grises EJEMPLO no se usan). Cambia un valor, guarda y vuelve a ejecutar.

| Hoja | Para qué |
|---|---|
| Modos | Modos activos y tamaño de equipo. La PREC mínima se calcula sola con los datos del juego |
| Fases_HellHades | Respaldo: solo se usa si no se encuentra `rslSim.dat` o con `minimos_automaticos = NO` |
| Pesos / Requisitos / Multiplicadores | Importancia de cada efecto por tipo de modo, efectos imprescindibles y su efecto en el daño |
| Bonos_Zona | Area Bonuses del Gran Salón por zona |
| GranSalon / GranSalon_Niveles | Bonos por afinidad. Solo se usan si pones `rslhelper_calibrar = NO` |
| Guardianes | «Quitar en modos» para los guardianes que retiras antes de un modo (el resto ya lo incluye RSL Helper) |
| Talentos | Bonos del Talent Tree por facción o alianza y modo (Faction Pins = `*`) |
| Reliquias | Campeón, reliquia y nivel, y el daño a jefes de las piedras. Una fila por modo si mueves piedras |
| Ajustes_Campeon | Reglas por campeón: papel, stats que no subir o priorizar y **set obligatorio** (ej. Protection de 9 piezas): la app monta el mejor equipo solo con ese set y lo compara con el actual en la hoja Sets_Obligatorios |
| Equipos_Fijos / Batallas_Manuales | Equipos fijos por modo y batallas que RSL Helper no grabó |
| Construir | Campeón que quieres montar: stats a maximizar, mínimos y piezas que no se tocan |
| Reglas_Artefactos / Reglas_Limpieza / Mercy | Criterios de revisión de inventario, limpieza y mercy |
| Perfil_Sets / Perfil_Roles | Papel de cada set y qué secundarias se buscan en él (para las reglas de venta) |
| GrimForest / Ajustes | Efectos por jefe del Grim Forest y parámetros generales (carpetas y puerto de RSL Helper, `comprobar_actualizaciones`…) |

## Límites

- Las habilidades se toman a nivel máximo; la hoja Batallas_Stats muestra las que en combate aún enfrían más de lo que tocaría con todos los libros.
- Los equipos guardados dentro del juego no están en los archivos de RSL Helper: la app ve los equipos de las batallas que graba.
- Las stats coinciden con la ficha del juego cuando RSL Helper tiene al campeón al día (comprobado con el equipo de Hydra Pesadilla: Titus, Androc, Pheidi, Wixwell y Lamasu exactos). Si cambias el equipo de un campeón, RSL Helper puede tardar en actualizarlo: la hoja Calibracion lo marca en rojo cuando lo detecta. El aura del líder no se aplica.
- El índice de daño y la puntuación son relativos: sirven para comparar, no simulan el combate. Salvo la sinergia de escudos (normal y de magma), las mecánicas especiales (sets como Slayer o Protection) no entran en la puntuación: los resultados reales (Rendimiento_Real) mandan.
- «Estable» significa aguante y efectos clave repetidos; la IA del juego en automático no garantiza la victoria.
- En Hydra, RSL Helper solo sigue 16 cabezas: el daño de esas batallas sale como «al menos». Apunta el real en Batallas_Manuales.
- Campeones de la hoja Datos_Juego «Añadidos por la app»: habilidades escritas a mano y stats base aproximadas; los «Sin habilidades» no se proponen.
- Tras una actualización de RAID, espera a que RSL Helper se actualice y vuelva a leer la cuenta.

### Herramientas para leer datos (estado a 15/12/2026)

| Herramienta | Estado | Uso en la app |
|---|---|---|
| RSL Helper | Lee la cuenta y graba batallas al día, pero su `rslSim.dat` (habilidades del juego) es de febrero | Fuente principal |
| Gestal Desktop / Raid Extractor | Sincroniza el roster solo leyendo (Desktop v0.9.78) | Exportación JSON en `importar` |
| Gestal Mobile (Android, v1.0.1) | Muestra lo que sincroniza Gestal Desktop; no lee el juego ni exporta | No sirve como fuente. **No uses su Auto/Smart battle** |
| RSL-Xtender | Lee la memoria del juego; trae Auto Battle | Solo como fuente de datos. **No uses su Auto Battle**: la app no juega ni automatiza |
| Raid Toolkit | Sin versiones desde febrero de 2024 | No recomendado |
| HellHades Artifact Extractor | Sube los datos a la web de HellHades, no deja archivo local | No sirve como fuente |

## App de escritorio (ventana)

Abre la app con el icono **Optimizador RAID** del escritorio (lo crea `instalar.bat`) o con `abrir_app.bat`. Se abre una ventana con las mismas pestañas que el móvil (Informe, Quimera, Objetivos, Construir, Campeones) y tres más que solo existen en el PC. El Excel se sigue creando en cada análisis. Deja abierta la ventana negra mientras uses la app: es la que calcula.

- **Analizar:** lee tu cuenta de RSL Helper (ábrelo con tu cuenta cargada), calcula todos los modos y actualiza las pestañas, el Excel y el zip del móvil. **Buscar actualizaciones ahora** hace lo mismo que `actualizar.bat` sin esperar a la comprobación diaria: si hay versión nueva, la descarga, reinicia la app y recarga la ventana.
- **Metas:** pones un objetivo y la app sigue tus intentos hasta conseguirlo.
  - Tipos: **Máximo daño** (el listón es tu récord, incluidos los de Batallas_Manuales; cada vez que lo superas, el récord nuevo pasa a ser la meta), **Daño mínimo**, **Ganar la fase** y **Ganar en ≤ N turnos**.
  - Tras cada batalla que grabe RSL Helper, la app dice si la has conseguido y, si no, por qué (quién murió, cuánto hizo cada uno) y qué cambiar (estadísticas que faltan, logros sin cubrir). Se refresca sola cada 20 segundos.
  - La app **no lanza batallas**: juegas tú o usas la Multi-Battle del propio juego.
- **Limpieza:** marca SI o NO en cada propuesta, guarda y pulsa «Enviar lo aprobado a RSL Helper». La venta la confirmas tú dentro de RSL Helper.
- **Construir:** cada pieza que hay que mover tiene el botón «Ver en RSL Helper». Enseña esa pieza en su Gear Inspector para que la encuentres; no la mueve ni la vende.
- **Equipo puesto en vivo:** con RSL Helper abierto y su canal local activo (se abre con el Sellfile Creator de RSL Helper, puerto 8080), la app lee lo que lleva cada campeón **ahora mismo** (`ArtifactByHeroID`). Si no lo encuentra, usa la base de datos de RSL Helper y te lo dice al analizar.

## Versión de móvil (Android y iPhone)

Es una web instalable que está en la carpeta `movil/` del repositorio y se publica en **https://sisapo.github.io/optimizador-raid/movil/**. Lleva dentro la misma app de Python (Pyodide): calcula igual que el PC y, una vez cargada, funciona sin conexión.

**Sirve para cualquier jugador.** La página es la misma para todos y no guarda nada en ningún servidor: cada uno carga **su** `raid_movil.zip` desde **su** Drive, y el zip se queda en su teléfono.

### Puesta en marcha (para cualquiera)

1. **PC (Windows):** descarga el repositorio (Code → Download ZIP) y descomprímelo. Ejecuta `instalar.bat` una vez y después `ejecutar.bat`. Necesitas RSL Helper con tu cuenta, o un JSON de Gestal, Xtender o RaidExtractor en la carpeta `importar`.
2. **Google Drive para ordenador** (https://www.google.com/drive/download/) con la cuenta de Google que uses en el móvil. En el asistente de Drive puedes pulsar «Saltar» en «Sincronizar carpetas»: no hace falta. Al terminar cada análisis, la app copia `raid_movil.zip` a tu «Mi unidad».
   - La busca sola en cualquier idioma y letra de unidad (G:, H:…), y en Mac en `~/Library/CloudStorage`.
   - Con varias cuentas de Drive conectadas usa la primera y te dice las demás. Para elegir otra, pon su carpeta en `Ajustes → carpeta_movil`.
   - Sin Drive para ordenador: sube tú `informes/raid_movil.zip` a Drive (o a iCloud, o mándatelo), y el paso 3 es igual.
3. **En el móvil (Android o iPhone):** abre la dirección de arriba (Chrome en Android, **Safari** en iPhone) → **«Conectar con Google Drive»** → eliges tu cuenta de Google → eliges **raid_movil.zip** en el selector de Google. La app solo puede leer ese archivo (permiso `drive.file`), nada más de tu Drive.
4. **Cada vez que analices en el PC**, pulsa **«Actualizar desde Drive»** en el móvil: descarga la versión nueva del mismo archivo.
5. **Sin conectar Drive**, también vale «Cargar raid_movil.zip» y elegirlo a mano (en iPhone, para ver Drive en Archivos, instala la app Google Drive y actívala en Explorar → ⋯ → Editar).
6. **Mercy de fragmentos** (Inicio, en el móvil y en la ventana): tiradas desde el último épico/legendario/mítico de cada fragmento (contadores de RSL Helper), probabilidad de la próxima tirada y la tirada en la que llega el garantizado. Reglas de la comunidad: Antiguo/Vacío épico +2 % tras 20, legendario +5 % tras 200; Sagrado +2 % tras 12; Primigenio legendario +1 % tras 75 y mítico +10 % tras 200. Editables en la hoja Mercy de tu configuración.
   RSL Helper no cuenta lo que abres sin él (por ejemplo, desde el móvil). En la app del móvil, cada fila tiene «+1», «+10» (suman a todas las rarezas de ese fragmento) y «Me ha salido» (reinicia esa rareza), y «Deshacer la última anotación». Se guarda en el teléfono y, con Drive conectado, en `mercy_movil.json` junto a `raid_movil.zip`. En cada análisis el PC lo suma a los contadores de RSL Helper (hoja Mercy: columnas «Contadas por RSL Helper» y «Anotadas en el móvil»). Si después de anotar «Me ha salido», RSL Helper cuenta tiradas en el PC, se suman a partir de ese momento. Si RSL Helper registra en el PC que te salió uno de esa rareza, las anotaciones del móvil anteriores se descartan.
7. **Fusión** (Inicio): la fusión en curso o la próxima según la lista de RSL Helper (`fusions.json`): tipo, fechas, cada torneo o evento que da fragmentos o puntos, su estado (pasado, en curso, próximo), si se puede granjear en automático y si ya tienes al campeón. Si RSL Helper no trae ninguna en curso, avisa y enseña la última que conoce.
8. **Instalarla como app:** Android, botón «Instalar la app» o menú de Chrome → «Instalar aplicación»; iPhone, Compartir → «Añadir a pantalla de inicio». La app instalada tiene su propio almacenamiento: la primera vez vuelve a conectar Drive.

La primera carga descarga el motor de Python (unos 10 MB) y después queda guardado. En móviles con poca memoria tarda más.

- **En el móvil.** Pulsa «Cargar raid_movil.zip», elige Drive y el archivo. Se guarda en el teléfono para las siguientes veces. Pestañas:
  - **Informe:** el informe de la última ejecución.
  - **Quimera:** logros de cualquier equipo de 5 y quién sustituye a cada uno.
  - **Objetivos:** estadísticas que necesita cada miembro en el modo que elijas.
  - **Construir:** plan pieza a pieza para un campeón, con mínimos; por defecto sin bajarle la VEL.
  - **Campeones:** buscador con estadísticas.
- **Instalar.** En Android, menú de Chrome → «Instalar aplicación». En iPhone, Safari → Compartir → «Añadir a pantalla de inicio».
- **Lo que no hace.** No lee el juego en el móvil: Gestal Mobile tampoco lo hace, sincroniza desde su app de PC. Leerlo en el móvil exigiría root o interceptar el tráfico del juego, va contra las normas de Plarium y puede costar un baneo. Tampoco juega ni equipa nada.
- La app recuerda tu última Quimera en `cuentas/<cuenta>/quimera.json`. Así sabe la afinidad de la semana aunque la batalla ya haya salido de las 20 que guarda RSL Helper.

## Probar sin RSL Helper

`python pruebas\generar_datos_prueba.py` y después `solo_analizar.bat`. **Sobrescribe la carpeta `datos`**: hazlo solo antes de leer tu cuenta real.

## Colaborar

Reporta fallos y propone mejoras con `reportar.bat` o en [Issues](https://github.com/Sisapo/optimizador-raid/issues/new/choose). Mapa del código, mejoras pendientes y reglas del proyecto en [MEJORAS.md](MEJORAS.md).

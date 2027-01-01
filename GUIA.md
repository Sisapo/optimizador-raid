# Optimizador RAID — Guía para dummies

> Guía rápida para quien no ha usado nunca la app. El manual completo está en [MANUAL.md](MANUAL.md).

*Versión de diciembre de 2026 · Kass*

## Qué es y qué te aporta

El Optimizador RAID lee tu cuenta de RAID: Shadow Legends y te dice qué equipo llevar en cada modo, qué piezas ponerle a cada campeón y qué puedes vender. Lo hace en unos 2 minutos y te deja un Excel y una página para el móvil.

- **Equipos por modo:** Hydra, Clan Boss, Quimera, Abyss Devourer (parejas por dificultad, de afinidades distintas), dungeons, Guerras de Facción, Doom Tower, campaña y granjas para subir campeones.
- **Equipamiento:** qué pieza poner a quién y de dónde sale (inventario o qué campeón la lleva).
- **Progreso de la cuenta:** en qué fase vas de cada parte del juego y en qué campeones invertir primero.
- **Limpieza:** qué artefactos sobran, y solo se venden los que tú marques.

La app **solo lee** tu cuenta. No juega por ti, no automatiza batallas y no vende nada sin tu permiso.

## Lo que necesitas antes de empezar

Necesitas un PC con Windows, Python y una forma de que la app lea tu cuenta.

| Qué | Para qué | Dónde |
| --- | --- | --- |
| PC con Windows | La app funciona en Windows | — |
| Python 3 | Es el programa con el que corre la app | [python.org](https://www.python.org/downloads/) |
| RSL Helper (recomendado) | Lee tu cuenta, guarda tus batallas y tus récords | Su web o su Discord |
| O bien una exportación JSON | Si no usas RSL Helper: Gestal Raid Extractor, Xtender o RaidExtractor | Cada herramienta |

Con RSL Helper la app sabe más: tus batallas reales, tu progreso por fases y las reliquias que usas. Con una exportación funciona igual, pero sin esos extras.

## Instalación (una sola vez, 5 minutos)

Se instala en cuatro pasos y no hay que volver a hacerlo: la app se actualiza sola.

1. **Instala Python.** Descárgalo de [python.org](https://www.python.org/downloads/) y, en la primera pantalla del instalador, marca la casilla **«Add Python to PATH»**. Es el error más típico: sin esa casilla la app no arranca.
2. **Descarga la app.** Entra en [github.com/Sisapo/optimizador-raid](https://github.com/Sisapo/optimizador-raid), pulsa el botón verde **Code** y luego **Download ZIP** (o usa la [descarga directa](https://github.com/Sisapo/optimizador-raid/archive/refs/heads/main.zip)). Descomprime el ZIP en una carpeta tuya, por ejemplo en Documentos.
3. **Doble clic en `instalar.bat`.** Se abre una ventana negra que instala lo necesario. Cuando ponga «Presione una tecla para continuar», ciérrala.
4. **Prepara tus datos**, una de estas dos opciones:
   - **Con RSL Helper:** ábrelo con tu cuenta cargada y activa la grabación de batallas (modo *live*). Así la app ve tus equipos reales.
   - **Sin RSL Helper:** exporta tu cuenta a JSON con Gestal Raid Extractor, Xtender o RaidExtractor y deja el archivo en la carpeta **`importar`** de la app.

La primera vez que la ejecutes, la app crea tu configuración en la carpeta `cuentas` y te hace unas preguntas (bonus del Gran Salón, reliquias). Si no sabes alguna, déjala en blanco: se puede completar después.

## Uso diario: un doble clic

Cada vez que quieras saber qué equipo llevar, haz doble clic en **`ejecutar.bat`** y espera unos 2 minutos.

1. Si usas RSL Helper, tenlo abierto con tu cuenta cargada.
2. Doble clic en `ejecutar.bat`. Primero se actualiza sola si hay versión nueva; después lee tu cuenta y calcula.
3. Al terminar pone **«Listo»** y se abre la carpeta `informes` con dos archivos: el Excel y la página para el móvil.

Así se ve la ventana mientras trabaja (cuenta real, unos 1.000 campeones y 7.000 artefactos):

![Ventana de la app mientras analiza la cuenta](docs/guia/01_consola.png)

## Leer el informe Excel

Abre el Excel y empieza por la hoja **Resumen**: ahí está cada modo con su equipo, su puntuación y lo que le falta. El resto de hojas son el detalle.

| Hoja | Qué te dice | Qué haces con ella |
| --- | --- | --- |
| Resumen | Cada modo, el equipo propuesto y qué le falta (en rojo) | Mirar primero los modos que juegas |
| Progreso | En qué fase vas de cada parte del juego y la siguiente que te toca | Elegir qué subir esta semana |
| Formaciones | Los campeones de cada equipo con sus stats | Montar el equipo en el juego |
| Equipamiento | Pieza a pieza qué poner y de dónde sale | Cambiar las piezas en el juego |
| Plan\_Cuenta | En qué campeones invertir primero (subir a 60, ascender, libros) | Decidir en quién gastar recursos |
| Reliquias\_Vistas | Qué reliquia y piedras lleva cada campeón | Comprobar que el nivel está bien puesto |
| Piedras\_Libres | Las piedras que te sobran, por forma | Rellenar huecos vacíos de reliquias |
| Cofres | Si tu daño real llega al último cofre | Ver si un equipo se queda corto |
| Duplicados\_Desatar | Legendarios repetidos y cuál quedarte | Desatar copias para el Talent Tree |

**Cómo leer la columna «Origen» de Equipamiento:**

- **ya lo lleva:** no hay que tocar nada.
- **libre (inventario):** la pieza está en el inventario, sin dueño.
- **compartida con X:** la lleva el campeón X. Con los equipos guardados del juego vuelve a X cuando cargas su equipo.

**«TU EQUIPO» frente a «propuesta alternativa»:** si ya has jugado un modo, la app pone tu equipo con su récord real de daño. La propuesta alternativa es teórica y nunca se considera mejor que un resultado real.

Capturas del informe, en este orden: Resumen, Progreso, Equipamiento (Quimera Ultra) y Cofres.

![Hoja Resumen](docs/guia/02_resumen.png)

![Hoja Progreso](docs/guia/03_progreso.png)

![Hoja Equipamiento (Quimera Ultra)](docs/guia/04_equipamiento.png)

![Hoja Cofres](docs/guia/05_cofres.png)

## La versión para el móvil

**App para el móvil (Android y iPhone):** instala Google Drive para ordenador con tu cuenta de Google. Cada vez que ejecutes, la app deja `raid_movil.zip` en tu Drive. En el móvil abre https://sisapo.github.io/optimizador-raid/movil/ → «Cargar raid_movil.zip» → Drive, e instálala (Chrome: «Instalar aplicación»; Safari: Compartir → «Añadir a pantalla de inicio»). Pasos completos en MANUAL.md.

**Solo el informe:**
El archivo `Informe_RAID_..._movil.html` es lo mismo en formato móvil: pásalo al teléfono (WhatsApp a ti mismo, Drive o cable) y ábrelo con el navegador mientras juegas.

- Arriba hay un buscador: escribe un campeón o un modo ("Hydra", "Titus").
- Toca un modo para desplegarlo: verás el equipo, sus stats, lo que falta (en rojo) y pieza a pieza qué cambiar y de dónde sale.

A la izquierda, la lista de modos; a la derecha, Hydra Pesadilla desplegado:

![Informe móvil: lista de modos](docs/guia/06_movil.png)

![Informe móvil: Hydra Pesadilla desplegado](docs/guia/07_movil_equipo.png)

## Afinar con tu configuración (opcional)

La app funciona sin tocar nada, pero acierta más si le cuentas lo que no puede leer. Todo se hace en el Excel `cuentas\TU_CUENTA\configuracion.xlsx`, una fila por dato.

| Hoja | Para qué | Ejemplo |
| --- | --- | --- |
| Equipos\_Fijos | Fijar el equipo que ya usas en un modo | Tu equipo de Hydra Pesadilla |
| Batallas\_Manuales | Apuntar un daño que RSL Helper no grabó | 4.430 M en Hydra Pesadilla |
| Stats\_Juego | Copiar las stats de la ficha de un campeón si RSL Helper tiene un dato viejo | Total Stats de Mad Hatter |
| Reliquias | Reliquia y nivel de cada campeón (o «R4» = rango 4 a nivel máximo) | Titus · Scroll of the Unseen · 12 |
| Piedras | Tus piedras libres y engastadas | 8 Unflinching libres |
| Ajustes\_Campeon | Papel, stats a priorizar o mínimos por modo | Titus: RES>=505 en Quimera Ultra |
| Cofres | Daño del último cofre de cada modo | Quimera Ultra: 112,5 M |
| Talentos | Bonos del Talent Tree por facción y modo | Banner Lords · todos los modos · HP 15 |
| Bonos\_Zona | Bonos del Gran Salón por zona | Hydra: PREC +40 |
| Construir | Montar un campeón con tus piezas, pieza a pieza | Pelops: máxima VIDA con VEL 250 |

**Abyss Devourer:** hay un modo por dificultad (Fácil, Normal, Difícil y Brutal; por defecto salen Difícil y Brutal) y en cada uno propone parejas de afinidades distintas, porque el escudo del jefe cambia al azar. Empieza por Brutal y no repite campeones entre dificultades: cada campeón solo vale una vez por rotación (12 batallas, 24 campeones). Escribe los que ya hayas usado en la hoja Ajustes, fila `abismo_usados` (separados por «;»), y vacíala cuando empiece la rotación nueva.

Para rellenar los bonos la primera vez, usa **`configurar_cuenta.bat`**: te va diciendo qué pantalla del juego abrir y qué copiar.

## Vender y limpiar sin riesgo

La app propone qué artefactos sobran, pero **no vende nada por su cuenta**.

1. Abre `cuentas\TU_CUENTA\limpieza.xlsx`. Cada artefacto propuesto tiene una columna de aprobación.
2. Escribe **SI** solo en los que quieras vender.
3. Doble clic en `vender_aprobados_rslhelper.bat`: los manda seleccionados a RSL Helper.
4. La venta final la confirmas tú, en el juego o en RSL Helper.

Nunca propone vender piezas que lleve un campeón, piezas bloqueadas en RSL Helper ni piezas ascendidas o con velocidad en las secundarias.

**Lo que la app NO hace:** no juega, no lanza batallas, no automatiza nada dentro del juego y no se conecta a tu cuenta de Plarium. Solo lee datos y te da un informe.

## Problemas frecuentes

| Lo que ves | Solución |
| --- | --- |
| «No se encontró Python» o la ventana se cierra sola | Reinstala Python marcando «Add Python to PATH» y vuelve a ejecutar `instalar.bat` |
| «No se pudo leer la cuenta» | Abre RSL Helper con tu cuenta cargada, o deja tu exportación JSON en la carpeta `importar` |
| Las stats de un campeón no cuadran con el juego | Copia su Total Stats en la hoja Stats\_Juego de tu configuración |
| No salen tus equipos reales | Activa en RSL Helper la grabación de batallas (modo live) y juega una vez; o apunta el equipo en Equipos\_Fijos |
| El Excel no se guarda | Ciérralo antes de volver a ejecutar la app |
| Un campeón nuevo no sale en ningún equipo | Mira la hoja Datos\_Juego: RSL Helper aún no trae sus habilidades |

**Fallos e ideas:** doble clic en `reportar.bat`. Abre un formulario en GitHub con los datos técnicos ya puestos; no envía nada de tu cuenta. También puedes escribir en [la página de incidencias](https://github.com/Sisapo/optimizador-raid/issues).

Enlaces: [Optimizador RAID en GitHub](https://github.com/Sisapo/optimizador-raid) · [Python](https://www.python.org/downloads/)

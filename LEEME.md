# Optimizador RAID

Herramienta de **solo lectura** para RAID: Shadow Legends. Lee tu cuenta y propone formaciones, equipamiento y limpieza de inventario para cada modo de juego. **No juega por ti ni toca el juego**: las batallas, los cambios de equipo y las ventas los haces tú.

## Qué necesitas

| Programa | ¿Obligatorio? | Para qué |
|---|---|---|
| **Python 3.10 o superior** ([python.org](https://www.python.org/downloads/), marca *Add Python to PATH*) | Sí | Ejecuta la app |
| **RSL Helper** | **Sí** (o Raid Toolkit) | Lee tus campeones, artefactos (con ascensión), stats reales, último uso de cada pieza, fusiones y mercy; aporta los datos del juego (habilidades, fases y enemigos para los mínimos, reliquias y piedras) y vende lo que apruebes |
| **Raid Toolkit** (`RaidToolkitSetup.exe` en [Releases](https://github.com/raid-toolkit/raid-toolkit-sdk/releases)) | No (opcional) | Si funciona en tu PC, añade lectura automática del Gran Salón, nivel real de las habilidades, equipos guardados por fase, daño de la última batalla y la revisión guiada |

> **¿Basta con RSL Helper sin Raid Toolkit?** **Sí.** La app intenta primero Raid Toolkit y, si no está o falla, lee los archivos de RSL Helper (base de datos de la cuenta y `rslSim.dat`). Diferencias sin Raid Toolkit:
> - El Gran Salón se toma de la hoja `GranSalon_Niveles` de tu configuración (rellénala una vez).
> - Tus equipos actuales se indican en la hoja `Equipos_Fijos` (no se leen los equipos guardados por fase).
> - No hay revisión guiada por pantallas ni historial de daño de la última batalla.
> - Las habilidades se toman al nivel máximo (RSL Helper no guarda el nivel de cada habilidad).
> - Las stats se calibran con las que guarda RSL Helper (sin equipo, pero con Gran Salón, guardianes, maestrías, bendición y empoderamiento). Las reliquias se indican en la hoja `Reliquias`.
>
> Si RSL Helper está en una carpeta no estándar, indícala en `Ajustes` (`rslhelper_carpeta` y `rslhelper_instalacion`).

Con Raid Toolkit, RAID tiene que estar abierto en **Plarium Play** (no sirve BlueStacks). Con solo RSL Helper basta con que RSL Helper haya leído la cuenta recientemente.

**Actualizaciones**: cada vez que ejecutas la app comprueba (una vez al día, en GitHub) si hay una versión nueva de Raid Toolkit o de la propia app y te avisa con `[ACTUALIZACIÓN]`. **`actualizar.bat`** muestra la versión instalada y la publicada con sus notas y, si escribes SI, descarga el instalador oficial `RaidToolkitSetup.exe` y lo abre (la instalación la confirmas tú; cierra Raid Toolkit antes). Si la app está clonada con git, también la actualiza con `git pull`. Si no detecta la versión instalada de Raid Toolkit, indícala en `Ajustes > raidtoolkit_version`; para no comprobar nada, `comprobar_actualizaciones = NO`.

**Raid Toolkit se queda en «An error occurred / Processing»**: suele ser que la versión de Raid Toolkit aún no es compatible con la última actualización de RAID (tarda días o semanas en adaptarse), o que el antivirus bloquea la lectura de memoria del juego. Con Norton: añade como excepción la carpeta de instalación de Raid Toolkit y el ejecutable de RAID, y desactiva temporalmente *Protección de datos / Data Protector* para probar. Si sigue igual, usa solo RSL Helper y espera a que `actualizar.bat` avise de una versión nueva.

Instalación: haz doble clic en **`instalar.bat`** (una sola vez).

## Primer uso: configura tu cuenta

1. Abre RAID en Plarium Play y Raid Toolkit (si no usas Raid Toolkit, ejecuta directamente `ejecutar.bat` y rellena a mano las hojas `GranSalon_Niveles`, `Guardianes`, `Reliquias` y `Equipos_Fijos`).
2. Ejecuta **`configurar_cuenta.bat`**. El asistente te pide que entres **tú** en cada pantalla del juego: Gran Salón (Affinity y Area Bonuses), Academia > Guardianes y las fichas de los campeones con reliquia. Comprueba a través de Raid Toolkit que estás en esa pantalla, lee lo que el juego expone (los niveles del Gran Salón se leen solos) y te abre el Excel de tu cuenta para completar el resto.
3. Tu configuración queda en `cuentas/<tu_cuenta>/configuracion.xlsx`. Cada cuenta tiene la suya.

La app vuelve a pedir la revisión si cambia tu Gran Salón, si tienes legendarios o épicos nuevos (posibles guardianes) o si pasan 30 días.

En `ejemplos/configuracion_ejemplo.xlsx` tienes una configuración ya rellena como referencia.

## Uso normal

1. Abre RSL Helper con la cuenta cargada (y RAID + Raid Toolkit, si lo usas).
2. Ejecuta **`ejecutar.bat`**.
3. Al terminar se abre la carpeta `informes`:

| Archivo | Contenido |
|---|---|
| `Informe_RAID_<cuenta>_<fecha>.xlsx` | Informe completo (hojas descritas abajo) |
| `Informe_RAID_<cuenta>_movil.html` | Versión móvil con buscador; funciona sin conexión |

`solo_analizar.bat` repite el análisis con los últimos datos guardados, sin volver a leer la cuenta.

**En el móvil**: ninguna herramienta lee el juego desde el móvil. Ejecuta la app en el PC antes de viajar y pásate el HTML al móvil (Drive, correo…).

## Qué hace

**Analiza cada campeón**
- **Stats**: base + artefactos + sets + Gran Salón (afinidad y zona) + guardianes + reliquia. Con RSL Helper, además se ajustan a las stats reales del juego (maestrías, bendiciones, empoderamiento).
- **Reliquias**: basta con poner nombre y nivel; las stats salen del catálogo del juego (hojas **Catalogo_Reliquias** y **Catalogo_Piedras**). RSL Helper muestra la reliquia de cada campeón, pero no la guarda en archivo, así que el nombre y el nivel se escriben una vez en la configuración.
- **Etiquetas automáticas** sacadas de los efectos reales de sus habilidades: Reducción de DEF, Debilitar, Bloquear perjuicios, Veneno, Quemadura de HP…
- **Índice de daño** relativo según multiplicadores, críticos, velocidad y enfriamientos.

**Monta formaciones** para Clan Boss, Hydra (por dificultad), Quimera, Guerras de Facción (un equipo por facción), dungeons y el mazo del Grim Forest (con los jefes cubiertos).
- **Tus equipos se detectan solos** con Raid Toolkit (último equipo guardado en cada fase); sin él, se indican en la hoja `Equipos_Fijos`. La app optimiza su equipamiento, propone qué campeón sustituir y muestra aparte una alternativa para comparar.

**Calcula los mínimos de cada fase** (como el Stages Tool de HellHades, pero solo): con los datos del juego que trae RSL Helper (`rslSim.dat`) obtiene la RES, PREC y VEL de cada enemigo de la fase que juegas (tu fase guardada de Hydra o Quimera; si no, la más exigente). La precisión necesaria es la RES máxima + 25, y +50 si está la Cabeza del Sufrimiento. Está contrastado con los valores publicados por HellHades: Hydra 215 / 265 / 330 / 410 y Guerras de Facción 21 ≈ 250. La hoja **Fases_Calculadas** muestra cada enemigo, y los márgenes son editables.

**Optimiza el equipamiento**: elige la combinación de artefactos que cumple los mínimos del modo y maximiza el daño (atacantes) o la velocidad y el aguante (soportes). Solo propone cambios que compensan.

**Hojas del informe Excel**

| Hoja | Qué muestra |
|---|---|
| Resumen | Puntuación de cada formación, qué le falta y totales |
| Cambios | Qué ha cambiado desde la ejecución anterior (campeones nuevos o que ya no están, subidas, libros, maestrías, equipo) |
| Referencias | Mínimos de cada modo (enlazados a Fases_Calculadas); si cambias uno, las columnas «Cumple» se recalculan |
| Fases_Calculadas | Enemigos de cada fase con su RES, PREC y VEL, y la precisión necesaria (márgenes editables) |
| Catalogo_Reliquias / Catalogo_Piedras | Todas las reliquias y piedras del juego con sus stats por nivel y efectos |
| Campeones | Stats y efectos de todos tus campeones |
| Formaciones / Equipamiento / Stats_Objetivo | Equipos propuestos, artefactos que mover y stats antes y después |
| Mejoras_Tus_Equipos / Equipos_Guardados | Sustituciones para tus equipos y lo que se ha detectado |
| Calibracion | Stats del juego (RSL Helper) frente a las calculadas |
| Historial_Danio | Daño de cada batalla de Hydra o Clan Boss y su variación |
| Artefactos_Revision | Propuesta de VENDER, MEJORAR o GUARDAR para cada artefacto libre |
| Mercy / Mercy_RSLHelper | Tiradas acumuladas y probabilidad actual por fragmento |
| GrimForest, Huecos, Recursos | Cobertura de jefes, efectos que faltan en la cuenta y recursos |

## Limpieza de la cuenta (siempre con tu aprobación)

La app genera `cuentas/<tu_cuenta>/limpieza.xlsx` con lo que considera basura y el motivo:
- artefactos de rango bajo, con principal inútil o con secundarias flojas;
- artefactos **obsoletos**: libres y sin que nadie los haya llevado en 180 días (dato de RSL Helper; configurable);
- sets que marques como obsoletos y accesorios de facciones que no usas;
- campeones de relleno sin bloquear ni marcar.

Nunca propone nada equipado, bloqueado, marcado con bandera en el juego, usado en tus equipos o reservado para fusiones en curso.

1. Escribe **SI** (vender) o **NO** (conservar) en la columna amarilla. Tus decisiones se guardan entre ejecuciones.
2. Para vender lo aprobado:
   - **A mano** en el juego, o
   - **Con RSL Helper**: ejecuta **`vender_aprobados_rslhelper.bat`**. Envía a RSL Helper **solo** los artefactos con SI (canal WebSocket de su Sellfile Creator, puerto 8080). Antes te pide que escribas SI; después **tú confirmas la venta en RSL Helper**.
3. En la siguiente ejecución, lo vendido aparece como «Hecho».

> La venta automática por reglas de RSL Helper es independiente de esta app: usa su propio archivo de reglas y puede vender piezas que no hayas revisado aquí.

## Configuración

Todo se ajusta en `cuentas/<tu_cuenta>/configuracion.xlsx` (texto azul = editable). Cambia un valor, guarda y vuelve a ejecutar.

| Hoja | Para qué |
|---|---|
| Modos | Modos activos y tamaño de equipo. Los mínimos de PREC, VEL y RES se calculan con fórmulas desde Fases_HellHades |
| Fases_HellHades | Solo se usa si no está RSL Helper (o con `minimos_automaticos = NO`): números naranjas del [Stages Tool de HellHades](https://hellhades.com/raid/stages-tool/) copiados a mano |
| Pesos / Requisitos / Multiplicadores | Importancia de cada efecto por tipo de modo, efectos imprescindibles y su efecto en el daño |
| GranSalon / GranSalon_Niveles / Bonos_Zona | Tabla de bonos, tus niveles de afinidad y los Area Bonuses por zona |
| Guardianes | Ranuras activas por facción y rareza; «Quitar en modos» para los que retiras antes de un modo |
| Reliquias | Campeón, reliquia y nivel (las stats se calculan solas) y el daño a jefes de las piedras. Una fila por modo si mueves piedras |
| Ajustes_Campeon / Equipos_Fijos | Reglas por campeón (ej. no subir HP) y equipos manuales si alguno no se detecta |
| Reglas_Artefactos / Reglas_Limpieza / Mercy | Criterios de revisión de inventario, limpieza y mercy |
| GrimForest / Ajustes | Efectos por jefe del Grim Forest y parámetros generales: carpeta de instalación y puerto de RSL Helper, `minimos_automaticos`… |

## Límites

- Sin RSL Helper, las stats no incluyen maestrías, bendiciones ni empoderamiento. El aura del líder no se aplica todavía.
- Solo con RSL Helper, las habilidades se toman a nivel máximo y las stats calculadas pueden quedar algo por debajo de las del juego (comparado con Galleus: ATQ, VEL y PCRIT exactas; HP ~5 % menos).
- Con Raid Toolkit, falta comprobar que exporta los bonos de ascensión de los artefactos (con RSL Helper sí se leen).
- El índice de daño es relativo: sirve para comparar, no es una cifra real.
- «Estable» significa aguante y efectos clave repetidos; la IA del juego en automático no garantiza la victoria.
- Si una actualización de RAID cambia el formato de los datos, Raid Toolkit puede tardar unos días en adaptarse.

## Probar sin el juego

`python pruebas\generar_datos_prueba.py` y después `solo_analizar.bat`. **Sobrescribe la carpeta `datos`**: hazlo solo antes de tu primera extracción real.

## Colaborar

Mapa del código, mejoras pendientes y reglas del proyecto en [MEJORAS.md](MEJORAS.md).

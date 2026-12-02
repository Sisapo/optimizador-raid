# Optimizador RAID: formaciones y equipamiento para todos los modos

Esta herramienta solo lee datos y no juega por ti. Lee tu cuenta (campeones, habilidades, artefactos y stats), propone formaciones estables para cada modo y te dice qué artefactos mover para llegar a las stats necesarias. Las batallas las haces tú y los cambios de equipo los haces tú en el juego.

## Qué necesitas (una sola vez, en el portátil con Windows)

1. **Python 3.10 o superior**: https://www.python.org/downloads/. Durante la instalación marca la casilla *"Add Python to PATH"*.
2. **Raid Toolkit (RTK)**: https://github.com/raid-toolkit/raid-toolkit-sdk/releases (`RaidToolkitSetup.exe`). Es el mismo sistema de lectura que usan otras herramientas de la comunidad.
3. Haz doble clic en **`instalar.bat`**. Instala los dos paquetes necesarios (`websocket-client` y `openpyxl`).

## Primera vez con tu cuenta: revisión guiada

1. Abre RAID en Plarium Play y Raid Toolkit.
2. Ejecuta **`configurar_cuenta.bat`**. El asistente te pide que entres **tú** en cada pantalla del juego: Gran Salón (Affinity y Area Bonuses), Academia > Guardianes y la ficha de los campeones con reliquia. Comprueba a través de Raid Toolkit que estás en esa pantalla, lee lo que el juego expone (los niveles del Gran Salón se leen solos) y te abre el Excel de tu cuenta para completar el resto.
3. Tu configuración queda en `cuentas/<tu_cuenta>/configuracion.xlsx`. Cada cuenta tiene la suya y la app nunca trae los datos de otra persona.

La app **vuelve a avisarte** si detecta que ha cambiado tu Gran Salón, que tienes campeones legendarios o épicos nuevos (posibles guardianes) o que han pasado 30 días desde la última revisión.

> La app nunca navega por el juego ni pulsa nada. Eres tú quien abre cada pantalla; la app solo lee. Eso es lo que la diferencia de un bot.

En `ejemplos/configuracion_ejemplo.xlsx` tienes una configuración ya rellena de una cuenta real como referencia.

## Uso normal

1. Abre **RAID en Plarium Play** (no sirve BlueStacks) y entra en tu cuenta.
2. Abre **Raid Toolkit** y espera a que detecte la cuenta.
3. Haz doble clic en **`ejecutar.bat`**.

El resultado se guarda en la carpeta `informes`:

| Archivo | Para qué sirve |
|---|---|
| `Informe_RAID_AAAAMMDD_HHMM.xlsx` | Informe completo: formaciones, artefactos que mover, stats antes y después, Grim Forest y huecos de la cuenta |
| `Informe_RAID_movil.html` | Lo mismo en versión móvil, con buscador. Funciona sin conexión |

Si RTK no está abierto, el programa avisa y analiza los **últimos datos guardados**. Para ese caso también tienes `solo_analizar.bat`, que no necesita el juego.

## En el móvil (cuando viajas sin portátil)

Ninguna herramienta puede leer el juego desde el móvil; la lectura siempre se hace en el PC. La cuenta es la misma en los dos, así que:

1. Antes de viajar, ejecuta `ejecutar.bat` en el portátil.
2. Pásate `Informe_RAID_movil.html` al móvil (Google Drive, correo o WhatsApp contigo mismo) y ábrelo con el navegador. El Excel también se abre con la app de Excel o Google Sheets.
3. Juega desde el móvil siguiendo el informe. Cuando vuelvas, ejecuta de nuevo en el PC para actualizarlo.

## Integración con RSL Helper (opcional)

Si tienes RSL Helper, la app lee **sus archivos** de `%APPDATA%\RslHelper\Config` (no hace falta configurar nada):
- **Calibración automática**: RSL Helper guarda las stats reales del juego de cada campeón, con maestrías, bendiciones, empoderamiento, etc. Si el equipo coincide con el que lee Raid Toolkit, la app ajusta sus cálculos a esas cifras. La hoja **Calibracion** muestra juego, app y diferencia.
- **Equipo obsoleto**: RSL Helper anota cuándo se equipó cada artefacto por última vez. Los libres que nadie ha llevado en `dias_obsoleto` días (hoja Reglas_Limpieza, 180 por defecto) se proponen en la limpieza. RSL Helper solo lo registra desde que empezó a usarse.
- **Fusiones**: los campeones que son material de fusiones en curso que sigue RSL Helper nunca se proponen para vender.
- **Mercy**: la hoja **Mercy_RSLHelper** muestra los contadores que lleva RSL Helper.
- **Venta aprobada**: con **`vender_aprobados_rslhelper.bat`** se envían a RSL Helper **solo** los artefactos que aprobaste con SI en `limpieza.xlsx`. Usa su canal oficial (WebSocket del Sellfile Creator, puerto 8080 por defecto, configurable en Ajustes). Antes de enviar, la app te muestra cuántos son y te pide que escribas SI. Después, compruebas la selección y **confirmas la venta tú en RSL Helper**.

Las reliquias y piedras no están en los archivos de RSL Helper (las lee en directo), así que siguen en la hoja Reliquias.

## Lo que trae además el informe

- **Cambios**: en cada ejecución se guarda una foto de la cuenta en `cuentas/<tu_cuenta>/historial/` y el informe te dice qué ha cambiado desde la anterior: campeones nuevos o que ya no están (fusiones, alimento, guardianes), subidas, libros, maestrías, equipo cambiado y equipos de fase modificados.
- **Historial_Danio**: guarda el daño de tu última batalla de Hydra o Clan Boss (lo da Raid Toolkit) junto al equipo guardado de ese modo, y calcula la variación respecto a la anterior. Ejecuta la app después de cada llave para ver si los cambios mejoran el daño.
- **Artefactos_Revision**: propuesta de VENDER, MEJORAR o GUARDAR para cada artefacto libre, según las reglas editables de la hoja Reglas_Artefactos. Solo propone: tú decides y lo haces en el juego.
- **Limpieza (siempre con tu aprobación)**: la app genera `cuentas/<tu_cuenta>/limpieza.xlsx` con lo que considera basura: artefactos de bajo rango, principales inútiles o secundarias flojas; sets que marques como obsoletos; accesorios de facciones que no usas; campeones de relleno sin bloquear ni marcar; y reliquias repetidas si Raid Toolkit las expone. Tú escribes **SI** (vender) o **NO** (conservar) en la columna amarilla. **La app no vende nada**: la venta la haces tú en el juego. Tus decisiones se guardan entre ejecuciones y la app marca como «Hecho» lo aprobado que ya no está. Nunca propone nada equipado, bloqueado, marcado con bandera en el juego o usado en tus equipos. Las reglas están en la hoja Reglas_Limpieza.
- **Mercy**: tiradas acumuladas por tipo de fragmento, probabilidad actual y tiradas que faltan para que se active la mercy (valores editables en la hoja Mercy).
- **Recursos**: energía, plata y demás recursos que exponga Raid Toolkit.

## Configuración: una sola hoja de referencia

Todo lo que el programa sabe de cada modo está en **`cuentas/<tu_cuenta>/configuracion.xlsx`**. El texto en azul se puede editar. Cambia un valor, guarda y vuelve a ejecutar.

- **Modos**: qué modos analizar (SI/NO) y tamaño del equipo. Los mínimos de PREC, VEL y RES **se calculan con fórmulas** a partir de la hoja Fases_HellHades.
- **Fases_HellHades**: hoja de referencia de los mínimos. Copia aquí los números naranjas del Stages Tool de HellHades (hellhades.com/raid/stages-tool/). Están calculados para un 95 % de probabilidad de aplicar perjuicios y un 90 % de resistir. Ya trae los de Hydra (215/265/330/410) y Guerras de Facción 21 (250).
- **Pesos**: importancia de cada efecto (Reducción de defensa, Debilitar, Bloquear perjuicios…) en cada tipo de modo.
- **Requisitos**: efectos imprescindibles. Por ejemplo, Hydra sin Reducción de defensa se penaliza.
- **Multiplicadores**: cuánto aumenta el daño del equipo cada efecto.
- **GranSalon** y **GranSalon_Niveles**: tabla de bonos por nivel y tus niveles de Affinity Bonuses (ya rellenos con tu captura).
- **GrimForest**: qué efectos necesita el mazo para cada jefe.
- **Bonos_Zona**: los Area Bonuses del Gran Salón (Hydra ya trae tus valores: PREC +40, VEL +14, RES +72…). Solo cuentan en esa zona.
- **Guardianes**: bonos de Guardianes de facción por facción y rareza (solo ranuras activas). Columna «Quitar en modos» para los que retiras antes de un modo (p. ej. HP de Hidalgos en Hydra).
- **Reliquias**: reliquia de cada campeón por modo y su bono total con esferas (daño a jefes, stats). Raid Toolkit no lee las reliquias, así que se rellenan aquí. Si mueves esferas entre reliquias según el modo, pon una fila por modo.
- **Ajustes_Campeon**: reglas por campeón. Por ejemplo, Titus: «No subir HP», porque pega más con poca vida.
- **Equipos_Fijos**: tus equipos que ya funcionan. La app optimiza el equipamiento de ese equipo y muestra aparte su propuesta alternativa para comparar.
- **Ajustes**: campeones que excluir, campeones cuyo equipo no se toca, cuánto tiene que mejorar un cambio para proponerlo, etc.

En el informe Excel, la hoja **Referencias** funciona igual: si cambias allí un mínimo, las columnas «Cumple» de Formaciones y Stats_Objetivo se recalculan solas.

> Si un modo no tiene datos en Fases_HellHades se usa su valor «orientativo» de la hoja Modos.

## Tus equipos se detectan solos

La app lee el último equipo que guardaste en cada fase (Hydra por dificultad, Quimera, Clan Boss). Para cada uno:
- optimiza su equipamiento,
- en la hoja **Mejoras_Tus_Equipos** te dice qué campeón sacar y cuál meter para subir la puntuación, y qué aporta el nuevo,
- en la hoja **Equipos_Guardados** te enseña todo lo que ha detectado, para que compruebes que ha asignado bien cada equipo.

Si algún modo no se detecta, rellénalo a mano en la hoja Equipos_Fijos.

## Cómo decide

1. **Etiquetas automáticas**: cada habilidad se analiza a partir de sus efectos reales en los datos del juego (qué perjuicios y mejoras aplica, si afectan a uno o a todos, el enfriamiento…). No depende de listas de campeones que se quedan anticuadas.
2. **Índice de daño**: se calcula con el multiplicador real de cada habilidad (ATQ, DEF o HP), críticos, velocidad y enfriamientos. Sirve para comparar campeones y propuestas, no es una cifra de daño real.
3. **Formaciones**: prueba miles de combinaciones por modo y puntúa daño, supervivencia y efectos útiles. Resta puntos si falta algo imprescindible. En Guerras de Facción calcula un equipo por facción. En Grim Forest arma el mazo de 10 y comprueba qué jefes quedan cubiertos.
4. **Equipamiento**: busca la mejor combinación de artefactos (con sets) que cumple los mínimos. A los atacantes les maximiza el daño y a los soportes la velocidad y el aguante. Solo propone cambios que merecen la pena y nunca reparte el mismo artefacto a dos campeones.

## Límites que debes conocer

- Las stats se calculan con base + artefactos + sets + Gran Salón. **No incluyen** maestrías, bendiciones, Guardianes de facción ni potenciación, así que pueden salir algo por debajo de lo que ves en el juego.
- La IA del juego en automático es la misma para todos. «Estable» significa que el equipo tiene aguante y sus efectos clave repetidos, pero no garantiza victoria.
- Si una actualización de RAID cambia el formato de los datos, puede que RTK tarde unos días en adaptarse.

## Probar sin el juego

`python pruebas\generar_datos_prueba.py` y después `solo_analizar.bat` generan un informe con una cuenta ficticia. **Esto sobrescribe la carpeta `datos`**: hazlo antes de tu primera extracción real.

## Colaborar

Las ideas de mejora, el mapa del código y las reglas del proyecto están en [MEJORAS.md](MEJORAS.md).

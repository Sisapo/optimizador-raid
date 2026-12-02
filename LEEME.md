# Optimizador RAID

Herramienta de **solo lectura** para RAID: Shadow Legends. Lee tu cuenta y propone formaciones, equipamiento y limpieza de inventario para cada modo de juego. **No juega por ti ni toca el juego**: las batallas, los cambios de equipo y las ventas los haces tú.

## Qué necesitas

| Programa | ¿Obligatorio? | Para qué |
|---|---|---|
| **Python 3.10 o superior** ([python.org](https://www.python.org/downloads/), marca *Add Python to PATH*) | Sí | Ejecuta la app |
| **Raid Toolkit** (`RaidToolkitSetup.exe` en [Releases](https://github.com/raid-toolkit/raid-toolkit-sdk/releases)) | **Sí** | Lee la cuenta: campeones, **habilidades y sus efectos**, artefactos, Gran Salón, equipos guardados por fase y última batalla |
| **RSL Helper** | No (recomendado) | Aporta stats reales del juego (calibración), fecha de último uso de cada artefacto, fusiones, mercy y la venta de lo que apruebes |

> **¿Basta con RSL Helper sin Raid Toolkit?** Todavía no. RSL Helper guarda los datos del juego (habilidades, reliquias, fases) y tus campeones y artefactos, pero no los niveles del Gran Salón, los niveles de habilidad, las maestrías ni los equipos guardados por fase, y la app aún no lee sus artefactos. Por ahora Raid Toolkit es necesario; RSL Helper es un complemento.

RAID tiene que estar abierto en **Plarium Play** (no sirve BlueStacks).

Instalación: haz doble clic en **`instalar.bat`** (una sola vez).

## Primer uso: configura tu cuenta

1. Abre RAID en Plarium Play y Raid Toolkit.
2. Ejecuta **`configurar_cuenta.bat`**. El asistente te pide que entres **tú** en cada pantalla del juego: Gran Salón (Affinity y Area Bonuses), Academia > Guardianes y las fichas de los campeones con reliquia. Comprueba a través de Raid Toolkit que estás en esa pantalla, lee lo que el juego expone (los niveles del Gran Salón se leen solos) y te abre el Excel de tu cuenta para completar el resto.
3. Tu configuración queda en `cuentas/<tu_cuenta>/configuracion.xlsx`. Cada cuenta tiene la suya.

La app vuelve a pedir la revisión si cambia tu Gran Salón, si tienes legendarios o épicos nuevos (posibles guardianes) o si pasan 30 días.

En `ejemplos/configuracion_ejemplo.xlsx` tienes una configuración ya rellena como referencia.

## Uso normal

1. Abre RAID, Raid Toolkit y, si lo usas, RSL Helper.
2. Ejecuta **`ejecutar.bat`**.
3. Al terminar se abre la carpeta `informes`:

| Archivo | Contenido |
|---|---|
| `Informe_RAID_<cuenta>_<fecha>.xlsx` | Informe completo (hojas descritas abajo) |
| `Informe_RAID_<cuenta>_movil.html` | Versión móvil con buscador; funciona sin conexión |

Si el juego no está abierto, `solo_analizar.bat` analiza los últimos datos guardados.

**En el móvil**: ninguna herramienta lee el juego desde el móvil. Ejecuta la app en el PC antes de viajar y pásate el HTML al móvil (Drive, correo…).

## Qué hace

**Analiza cada campeón**
- **Stats**: base + artefactos + sets + Gran Salón (afinidad y zona) + guardianes + reliquia. Con RSL Helper, además se ajustan a las stats reales del juego (maestrías, bendiciones, empoderamiento).
- **Etiquetas automáticas** sacadas de los efectos reales de sus habilidades: Reducción de DEF, Debilitar, Bloquear perjuicios, Veneno, Quemadura de HP…
- **Índice de daño** relativo según multiplicadores, críticos, velocidad y enfriamientos.

**Monta formaciones** para Clan Boss, Hydra (por dificultad), Quimera, Guerras de Facción (un equipo por facción), dungeons y el mazo del Grim Forest (con los jefes cubiertos).
- **Tus equipos se detectan solos** (último equipo guardado en cada fase). La app optimiza su equipamiento, propone qué campeón sustituir y muestra aparte una alternativa para comparar.

**Optimiza el equipamiento**: elige la combinación de artefactos que cumple los mínimos del modo y maximiza el daño (atacantes) o la velocidad y el aguante (soportes). Solo propone cambios que compensan.

**Hojas del informe Excel**

| Hoja | Qué muestra |
|---|---|
| Resumen | Puntuación de cada formación, qué le falta y totales |
| Cambios | Qué ha cambiado desde la ejecución anterior (campeones nuevos o que ya no están, subidas, libros, maestrías, equipo) |
| Referencias | Mínimos de cada modo; si cambias uno, las columnas «Cumple» se recalculan |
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
| Fases_HellHades | Números naranjas del [Stages Tool de HellHades](https://hellhades.com/raid/stages-tool/) (95 % de aplicar perjuicios, 90 % de resistir). Trae Hydra 215/265/330/410 y Guerras de Facción 21 → 250 |
| Pesos / Requisitos / Multiplicadores | Importancia de cada efecto por tipo de modo, efectos imprescindibles y su efecto en el daño |
| GranSalon / GranSalon_Niveles / Bonos_Zona | Tabla de bonos, tus niveles de afinidad y los Area Bonuses por zona |
| Guardianes | Ranuras activas por facción y rareza; «Quitar en modos» para los que retiras antes de un modo |
| Reliquias | Reliquia de cada campeón por modo y su bono total con piedras. Ni Raid Toolkit ni RSL Helper las guardan en archivo: se rellenan aquí |
| Ajustes_Campeon / Equipos_Fijos | Reglas por campeón (ej. no subir HP) y equipos manuales si alguno no se detecta |
| Reglas_Artefactos / Reglas_Limpieza / Mercy | Criterios de revisión de inventario, limpieza y mercy |
| GrimForest / Ajustes | Efectos por jefe del Grim Forest y parámetros generales (incluida la carpeta y el puerto de RSL Helper) |

## Límites

- Sin RSL Helper, las stats no incluyen maestrías, bendiciones ni empoderamiento. El aura del líder no se aplica todavía.
- El índice de daño es relativo: sirve para comparar, no es una cifra real.
- «Estable» significa aguante y efectos clave repetidos; la IA del juego en automático no garantiza la victoria.
- Si una actualización de RAID cambia el formato de los datos, Raid Toolkit puede tardar unos días en adaptarse.

## Probar sin el juego

`python pruebas\generar_datos_prueba.py` y después `solo_analizar.bat`. **Sobrescribe la carpeta `datos`**: hazlo solo antes de tu primera extracción real.

## Colaborar

Mapa del código, mejoras pendientes y reglas del proyecto en [MEJORAS.md](MEJORAS.md).

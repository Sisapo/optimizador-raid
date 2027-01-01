# Optimizador RAID

Te dice **qué equipo llevar en cada modo de RAID: Shadow Legends, qué equipamiento ponerle y qué puedes vender**, a partir de tu propia cuenta. Cubre **todo el juego**: campaña, dungeons normales y difíciles, cada facción de Guerras de Facción, Doom Tower, Cursed City, Hydra, Clan Boss, Quimera… con tu siguiente fase, el equipo para pasarla y una granja para subir campeones de nivel.

Es de **solo lectura**: no juega, no toca el juego y no vende nada sin que tú lo apruebes.

## Instalación (un solo paso)

1. **Descarga el instalador:** [**OptimizadorRAID-Setup.exe**](https://github.com/Sisapo/optimizador-raid/releases/latest/download/OptimizadorRAID-Setup.exe)
2. Ábrelo y pulsa **Siguiente** hasta terminar. Trae todo lo necesario: **no hace falta instalar Python** ni permisos de administrador.
   - Si Windows avisa «Windows protegió su PC»: pulsa **Más información → Ejecutar de todas formas** (el instalador no está firmado con certificado de pago).
3. Abre **Optimizador RAID** desde el icono del escritorio y pulsa **Analizar mi cuenta**.

Para leer tu cuenta necesitas **RSL Helper** abierto con tu cuenta. **¿No usas RSL Helper?** Exporta tu cuenta a JSON con **Gestal Raid Extractor**, **Xtender** o **RaidExtractor** y déjala en la carpeta **importar** (botón «Carpeta importar» de la app).

La app **se actualiza sola** cada vez que la abres. Para desinstalarla: Configuración de Windows → Aplicaciones → Optimizador RAID. Tus datos (carpetas `cuentas` e `informes`) no se borran.

<details><summary>Instalación manual (sin instalador, para quien ya tiene Python)</summary>

1. Instala **Python** desde [python.org](https://www.python.org/downloads/) y marca **«Add Python to PATH»**.
2. Botón verde **Code → Download ZIP** en esta página, y descomprímela donde quieras.
3. Doble clic en **`instalar.bat`**: instala lo necesario y crea el icono «Optimizador RAID» en el escritorio.
</details>

## Guía visual (PDF)

Enlace fijo para compartir (siempre la última versión): **https://sisapo.github.io/optimizador-raid/guia/**

[Guía en español](https://sisapo.github.io/optimizador-raid/docs/guia_visual/Guia_Optimizador_RAID_ES.pdf) · [Guide in English](https://sisapo.github.io/optimizador-raid/docs/guia_visual/Guide_Optimizador_RAID_EN.pdf)

## Uso

| Quiero… | Haz doble clic en |
|---|---|
| Ver mis equipos y mejoras | **`ejecutar.bat`** (con RSL Helper abierto, o con tu exportación en `importar`) |
| Rellenar mis datos la primera vez | `configurar_cuenta.bat` |
| Vender lo que he aprobado | `vender_aprobados_rslhelper.bat` |
| Reportar un fallo o proponer una mejora | **`reportar.bat`** |

Al terminar se abre la carpeta **`informes`** con:
- un **Excel** con todo (empieza por **Resumen**, **Progreso** —dónde vas en cada parte del juego y con qué equipo pasar la siguiente fase— y **Plan_Cuenta** —en qué campeones invertir primero—);
- una **app de escritorio** con ventana (icono «Optimizador RAID»): analizar, metas que sigues intento a intento hasta conseguirlas, limpieza con aprobación y planes de equipo;
- una app para el **móvil** (Android y iPhone) con tus propios datos: https://sisapo.github.io/optimizador-raid/movil/ — la app del PC deja `raid_movil.zip` en tu Google Drive y la cargas desde el teléfono (pasos en MANUAL.md → «Versión de móvil»).

**Consejo:** en RSL Helper activa la **grabación de batallas** (modo *live*). Así la app ve tus equipos reales y sus resultados.

## La primera vez

`ejecutar.bat` crea tu archivo `cuentas/<tu_cuenta>/configuracion.xlsx`. Rellena solo lo que RSL Helper no sabe:
- **Bonos_Zona**: los *Area Bonuses* del Gran Salón.
- **Reliquias**: nombre y nivel de la reliquia de cada campeón.
- **Equipos_Fijos** o **Batallas_Manuales**: tus equipos, si no se han grabado.

En `ejemplos/configuracion_ejemplo.xlsx` tienes una rellena como guía.

## Reportar fallos y mejoras

- **Lo más fácil:** `reportar.bat`. Te pregunta qué pasa y abre el formulario ya rellenado con los datos técnicos (versión, Windows, si encuentra RSL Helper…). **No envía nada de tu cuenta.**
- **En la web:** pestaña **[Issues → New issue](https://github.com/Sisapo/optimizador-raid/issues/new/choose)** y elige *Reportar un fallo* o *Proponer una mejora*. Necesitas una cuenta de GitHub (gratis).
- **Sin GitHub:** `reportar.bat` guarda también un archivo `informes/reporte_….txt` que puedes mandar por Discord.

## Más información

- [GUIA.md](GUIA.md) ([PDF](docs/Guia_Optimizador_RAID.pdf)): guía para dummies con capturas, para empezar en 5 minutos.
- [MANUAL.md](MANUAL.md): todo lo que hace la app, hoja por hoja, y cómo ajustarla.
- [MEJORAS.md](MEJORAS.md): mapa del código y mejoras pendientes, para quien quiera colaborar.

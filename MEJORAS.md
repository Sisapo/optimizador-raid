# Colaborar: mapa del código y mejoras pendientes

Abre una **Issue** con `reportar.bat` o desde [Issues → New issue](https://github.com/Sisapo/optimizador-raid/issues/new/choose) (formularios de fallo y de mejora), o un **Pull Request** si ya la tienes programada. Al publicar una versión, sube `__version__` en `raidopt/__init__.py`.

## Probar sin tocar tu cuenta

```
python pruebas/generar_datos_prueba.py   # crea una cuenta ficticia en datos/
python optimizador.py analizar           # genera el informe en informes/
```

## Mapa del código

| Archivo | Qué hace |
|---|---|
| `optimizador.py` | Punto de entrada: `todo`, `extraer`, `analizar`, `configurar`, `vender`, `actualizar`, `base_juego` (mantenimiento: refresca `recursos/datos_juego_base.json.gz` desde `rslSim.dat`) |
| `raidopt/fuente_json.py` | Fuente alternativa: archivo de exportación JSON/ZIP (Gestal, Xtender, RaidExtractor) en `importar/` → `datos/cuenta.json` |
| `raidopt/progreso.py` | Todo el juego: un modo de progreso (siguiente fase) y otro de granja por cada familia de fases (campaña, dungeons, cada facción, Doom Tower, Cursed City) según los récords de RSL Helper |
| `raidopt/fuente_rsl.py` | Lee la cuenta de RSL Helper (copia de su SQLite + `rslSim.dat`) y genera `datos/cuenta.json` y `datos/estatico.json`: campeones, artefactos con ascensión, habilidades, sets (también variables) y batallas grabadas (`battlelogs/<cuenta>/*.jsonl.z`: equipo, stats en combate, enfriamientos) |
| `raidopt/rslhelper.py` | Datos extra de RSL Helper (stats sin equipo para calibrar, último uso, bloqueos, mercy del .ini, fusions.json) y envío de la selección aprobada (`selectArtifacts`, puerto 8080) |
| `raidopt/datosjuego.py` | Datos del juego (`rslSim.dat`): enemigos por fase, PREC necesaria y catálogo de reliquias y piedras |
| `raidopt/modelo.py` | Stats, etiquetas automáticas de habilidades e índice de daño |
| `raidopt/equipos.py` | Formaciones, equipos de `Equipos_Fijos` (búsqueda de nombres aproximada) y sustituciones |
| `raidopt/equipamiento.py` | Optimizador de artefactos (búsqueda por haz con sets y mínimos; no resta daño a atacantes) |
| `raidopt/asistente.py` | Revisión guiada de la configuración por cuenta |
| `raidopt/historial.py` | Fotos de la cuenta, cambios entre ejecuciones e historial de daño |
| `raidopt/artefactos.py` | Revisión de inventario y mercy |
| `raidopt/limpieza.py` | Libro de limpieza con aprobación del usuario |
| `raidopt/reportar.py` | Formulario de fallos y mejoras (GitHub Issue Forms en `.github/ISSUE_TEMPLATE/`), con diagnóstico sin datos de la cuenta |
| `raidopt/actualizaciones.py` | Actualización automática desde GitHub: zip de la rama `main` (archivo a archivo, con copia) o `git pull` |
| `raidopt/config.py` | Creación y lectura de `configuracion.xlsx` |
| `raidopt/informe.py` | Informe Excel con fórmulas cruzadas e informe HTML para el móvil |
| `raidopt/enums.py` | Enumeraciones del juego (tipos de efecto y de estado) |

## Mejoras pendientes

1. **Aura del líder**: se lee del tipo de campeón pero no se aplica. También debería elegir el mejor líder de cada equipo.
2. **Nivel de habilidades**: RSL Helper no lo guarda; se asume el máximo. Buscar si lo expone en algún archivo o por su WebSocket.
3. **Simulador de turnos**: un simulador por velocidad y medidor de turno daría cifras de daño más realistas y permitiría ajustar velocidades exactas.
4. **Mecánicas de Hydra por cabeza**: modelar cada cabeza y su contramedida en vez de pesos genéricos.
5. **Reliquias**: tipo y piedras se leen de las batallas grabadas; el rango y el nivel solo están en memoria en el Relic Index de RSL Helper (sin archivo, sin CSV y sin consulta por WebSocket: su API solo tiene `selectArtifacts` y `uploadSellfile`). Pedir al autor de RSL Helper una exportación CSV del Relic Index, como la de Account Overview. Falta calcular los efectos de las piedras.
6. **Margen de RES**: la PREC necesaria está contrastada (RES + 25), pero la RES necesaria para resistir a los enemigos aún no tiene fórmula contrastada.
7. **Diferencia residual de stats**: en Galleus, ATQ, VEL y PCRIT coinciden con el juego; HP, DEF y RES quedan a un 3-5 % (en parte la reliquia). Comparar más campeones con su ficha.
8. **Batallas**: usar los eventos de cada turno para el daño por campeón. Cursed City y Doom Tower usan perfiles de pesos genéricos (jefe / fases): afinarlos con guías contrastadas.
9. **Mercy de Primal, Prism y Remnant**: faltan reglas contrastadas en la hoja `Mercy`.
10. **Comprobar el envío a RSL Helper**: verificar con más versiones de RSL Helper cómo trata `selectArtifacts` en modo venta.
11. **Interfaz web local** para elegir modo y bloquear o forzar campeones sin editar el Excel.
12. **Formatos de Gestal y Xtender**: ajustar `fuente_json.py` con archivos reales de exportación de ambas herramientas (enviadlos por `reportar.bat` o Discord, sin datos de inicio de sesión).
13. **Arena**: añadir un perfil de arena clásica/en directo (orientativo).
14. **Pruebas automáticas** (pytest) del cálculo de stats, etiquetas y limpieza.

## Reglas del proyecto

- **Solo lectura**: la app nunca envía acciones al juego ni automatiza combates. Se rechazará cualquier cambio que lo haga.
- **Venta solo con aprobación**: nada se vende sin un SI explícito del usuario, y la confirmación final siempre la hace el usuario.
- **Datos personales**: no subáis `datos/`, `informes/` ni `cuentas/` (ya están en `.gitignore`).
- **Fuentes**: cada valor de la configuración debe indicar su origen (guía, captura del juego…) en la columna de notas.

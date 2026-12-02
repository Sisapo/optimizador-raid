# Colaborar: mapa del código y mejoras pendientes

Abre una **Issue** con tu idea o un **Pull Request** si ya la tienes programada.

## Probar sin tocar tu cuenta

```
python pruebas/generar_datos_prueba.py   # crea una cuenta ficticia en datos/
python optimizador.py analizar           # genera el informe en informes/
```

## Mapa del código

| Archivo | Qué hace |
|---|---|
| `optimizador.py` | Punto de entrada: `todo`, `extraer`, `analizar`, `configurar`, `vender` |
| `raidopt/extraer.py` | Lectura desde Raid Toolkit (WebSocket local 127.0.0.1:9090) |
| `raidopt/actualizaciones.py` | Aviso diario de versiones nuevas de Raid Toolkit (API de releases de GitHub) y de la app (git); descarga y abre el instalador oficial con confirmación |
| `raidopt/fuente_rsl.py` | Alternativa a Raid Toolkit: construye `cuenta.json`/`estatico.json` desde la base de datos de RSL Helper y `rslSim.dat` (campeones, artefactos con ascensión, habilidades, sets) |
| `raidopt/rslhelper.py` | Lectura de los archivos de RSL Helper (copia de su SQLite, .ini, fusions.json) y envío de la selección aprobada (`selectArtifacts`, puerto 8080) |
| `raidopt/datosjuego.py` | Datos del juego de RSL Helper (`rslSim.dat`): enemigos por fase, mínimos calculados y catálogo de reliquias y piedras |
| `raidopt/modelo.py` | Stats, etiquetas automáticas de habilidades e índice de daño |
| `raidopt/equipos.py` | Formaciones, detección de equipos guardados y sustituciones |
| `raidopt/equipamiento.py` | Optimizador de artefactos (búsqueda por haz con sets y mínimos) |
| `raidopt/asistente.py` | Revisión guiada de bonos por cuenta y detección de cambios |
| `raidopt/historial.py` | Fotos de la cuenta, cambios entre ejecuciones e historial de daño |
| `raidopt/artefactos.py` | Revisión de inventario y mercy |
| `raidopt/limpieza.py` | Libro de limpieza con aprobación del usuario |
| `raidopt/config.py` | Creación y lectura de `configuracion.xlsx` |
| `raidopt/informe.py` | Informe Excel con fórmulas cruzadas e informe HTML para el móvil |
| `raidopt/enums.py` | Tablas de efectos generadas desde los tipos de Raid Toolkit |

## Mejoras pendientes

1. **Aura del líder**: se lee del tipo de campeón (`leaderSkill`) pero no se aplica. También debería elegir el mejor líder de cada equipo.
2. **Maestrías sin RSL Helper**: Raid Toolkit solo da sus IDs. Falta una tabla ID → efecto (Warmaster, Giant Slayer, Lore of Steel…).
3. **Simulador de turnos**: un simulador por velocidad y medidor de turno daría cifras de daño más realistas y permitiría ajustar velocidades exactas.
4. **Mecánicas de Hydra por cabeza**: modelar cada cabeza y su contramedida en vez de pesos genéricos.
5. **Guardianes automáticos**: el asistente guarda `academia.json` (salida de `getAcademy`). Falta interpretarlo para rellenar la hoja Guardianes sola.
6. **Reliquias equipadas automáticas**: RSL Helper las muestra pero no las guarda en archivo. La app ya las toma si Raid Toolkit las incluye en el volcado (cualquier campo «relic» del campeón); falta confirmarlo con una versión de Raid Toolkit que las exponga. También falta calcular solos los efectos de las piedras.
7. **Margen de RES**: la PREC necesaria está contrastada (RES + 25), pero la RES necesaria para resistir a los enemigos aún no tiene fórmula contrastada.
8. **Comprobar el envío a RSL Helper**: verificar con más versiones de RSL Helper cómo trata `selectArtifacts` en modo venta.
9. **Interfaz web local** para elegir modo y bloquear o forzar campeones sin editar el Excel.
10. **Pruebas automáticas** (pytest) del cálculo de stats, etiquetas y limpieza.

## Reglas del proyecto

- **Solo lectura**: la app nunca envía acciones al juego ni automatiza combates. Se rechazará cualquier cambio que lo haga.
- **Venta solo con aprobación**: nada se vende sin un SI explícito del usuario, y la confirmación final siempre la hace el usuario.
- **Datos personales**: no subáis `datos/`, `informes/` ni `cuentas/` (ya están en `.gitignore`).
- **Fuentes**: cada valor de la configuración debe indicar su origen (guía, captura del juego…) en la columna de notas.
11. **Diferencia residual sin Raid Toolkit**: en Galleus, ATQ, VEL y PCRIT coinciden con el juego; HP queda ~5 % por debajo y PREC/DEF algo menos. Revisar bonos de sets de accesorios y la reliquia (comparar más campeones con su ficha).
12. **Nivel de habilidades sin Raid Toolkit**: RSL Helper no lo guarda; se asume nivel máximo.
13. **Ruta de instalación de Raid Toolkit**: confirmar en Windows dónde instala `Raid.Toolkit.exe` la versión actual para que la versión instalada se detecte siempre sin `raidtoolkit_version`.
14. **Raid Toolkit abandonado**: RSL Helper es la fuente principal. Pendiente: leer el registro de batallas de RSL Helper con más datos (equipo usado, desde `FileName`) cuando haya ejemplos, y valorar OCR de capturas del Gran Salón/Guardianes para no rellenarlos a mano.

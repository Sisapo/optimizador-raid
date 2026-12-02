# Ideas de mejora y cómo colaborar

Este documento sirve para que cualquiera que pruebe la herramienta proponga mejoras. Abre una **Issue** en GitHub con tu idea, o un **Pull Request** si ya la tienes programada.

## Cómo probarla sin tocar tu cuenta

```
python pruebas/generar_datos_prueba.py   # crea una cuenta ficticia en datos/
python optimizador.py analizar           # genera el informe en informes/
```

## Mapa del código

| Archivo | Qué hace |
|---|---|
| `raidopt/extraer.py` | Lectura de solo lectura desde Raid Toolkit (websocket local 127.0.0.1:9090) |
| `raidopt/modelo.py` | Stats totales, etiquetado automático de habilidades e índice de daño |
| `raidopt/equipos.py` | Búsqueda de formaciones, detección de equipos guardados y sustituciones |
| `raidopt/equipamiento.py` | Optimizador de artefactos (beam search con sets y mínimos) |
| `raidopt/config.py` | Lectura y creación de `configuracion.xlsx` (todos los parámetros editables) |
| `raidopt/asistente.py` | Revisión guiada de bonos por cuenta y detección de cambios |
| `raidopt/informe.py` | Informe Excel con fórmulas cruzadas e informe HTML para el móvil |
| `raidopt/enums.py` | Tablas de efectos generadas desde los tipos de Raid Toolkit |

## Mejoras pendientes (prioridad orientativa)

1. **Maestrías**: Raid Toolkit solo da sus IDs. Falta una tabla ID → efecto (Warmaster, Giant Slayer, Lore of Steel…) para sumarlas al daño y a las stats.
2. **Aura del líder**: se lee del tipo de campeón (`leaderSkill`) pero aún no se aplica. Debería elegir también el mejor líder de cada equipo.
3. **Simulador de turnos**: hoy el daño es un índice relativo. Un simulador simple por velocidad y medidor de turno (como los calculadores de Clan Boss) daría cifras más realistas y permitiría ajustar velocidades exactas (*speed tune*).
4. **Mecánicas de Hydra por cabeza**: modelar las cabezas (Decay, Torment, Mischief, Suffering…) y qué efecto contrarresta cada una, en vez de pesos genéricos.
5. **Reliquias automáticas**: si Raid Toolkit las expone en alguna versión, leerlas en lugar de la hoja manual.
6. **Calibración automática**: comparar las stats calculadas con las que muestra el juego (desde capturas o desde `getHeroes(snapshot=true)`) y avisar de las diferencias.
7. **Interfaz web local**: una pantalla para elegir modo y bloquear o forzar campeones sin editar el Excel.
8. **Guardianes automáticos**: el asistente guarda `academia.json` (salida de `getAcademy`). Falta interpretar su formato para rellenar la hoja Guardianes sin escribir nada a mano.
9. **Pruebas unitarias**: hay un generador de datos ficticios, pero faltan tests automáticos (pytest) del cálculo de stats y de las etiquetas.

## Reglas del proyecto

- **Solo lectura**: la herramienta nunca envía acciones al juego ni automatiza combates. Se rechazará cualquier PR que lo haga, para no poner en riesgo las cuentas.
- **Datos personales**: no subáis vuestras carpetas `datos/`, `informes/` ni `cuentas/` (ya están en `.gitignore`).
- **Fuentes**: los valores de la configuración deben indicar su origen (guía, captura del juego…) en la columna de notas.

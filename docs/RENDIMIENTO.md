# Rendimiento: método y registro

Cada optimización sigue el mismo ciclo: **medir → elegir el punto más lento → cambiar una sola cosa → comprobar → aceptar o descartar**.

- **Medir.** Perfil con `python -m cProfile -o perfil.out optimizador.py todo --sin-asistente` sobre una cuenta real (unos 1.000 campeones y 7.000 artefactos).
- **Comprobar.** `APP=/ruta/copia_de_la_app herramientas/banco/banco.sh` copia el código a esa copia de la app, la ejecuta y compara la huella del informe Excel (valor **y formato** de cada celda), del informe móvil y de la configuración de la cuenta con la referencia (`banco.sh ref`). Se ignoran solo las fechas de generación.
- **Aceptar** solo si sale `IDENTICO` y tarda menos. Si no, se deshace y se apunta abajo, en «Descartado».

## Aceptado (13/12/2026)

| Cambio | Dónde | Efecto |
|---|---|---|
| Caché del factor de stats por campeón y modo | `equipos.Evaluador.factor_stats` | `stats_en_zona` pasaba de 14,6 M de llamadas a una por campeón y modo. Ejecución completa: 106 s → 38 s |
| Puntuación de equipos con datos precalculados por campeón (aportes con peso, etiquetas y daño), mismo orden de operaciones | `equipos.Evaluador._equipo_rapido` | Búsqueda de equipos: ~10 s menos |
| Memoria de `normalizar` y `nombre_coincide` | `config.py` | 3,5 M de normalizaciones de nombres → unas miles |
| Vectores de artefactos compartidos entre modos del mismo campeón | `equipamiento.optimizar_equipamiento` | `vector_artefacto`: 629.000 → 267.000 llamadas |
| Puntuación de cada rama de la búsqueda por haz calculada una vez y piezas a mover contadas al construirla | `equipamiento.optimizar_equipamiento` | Menos trabajo por rama, mismo orden |
| `rompe_set` una vez por ranura y paso; primero se mira si la pieza arregla algo y solo entonces se calculan todas las stats | `equipamiento._reparar` | Reparación: ~2× más rápida |
| Estilos de celda registrados una vez por libro y copiados | `informe._celda` | Informe Excel: 3,5 s → 1,6 s |

Resultado: **de 106 s a unos 27–31 s** en el mismo equipo, con el informe idéntico.

## Descartado

- **Paralelizar modos o combinaciones en varios procesos.** En Windows obliga a copiar la cuenta y la configuración a cada proceso (arranque lento) y Abyss Devourer reparte campeones entre dificultades en orden, así que los modos no son independientes. Complica la instalación para ganar poco en PCs con pocos núcleos.
- **Reescribir en C/C++ o NumPy.** Ya no compensa: lo que queda está repartido en muchas funciones pequeñas y obligaría a compilar en el PC de cada usuario.
- **Guardar stats absolutas en la búsqueda por haz** (sumar sobre la base en vez de sobre cero). Cambia el redondeo de los decimales y puede cambiar el orden de ramas empatadas: no es idéntico.
- **Acotar la búsqueda de equipos (ramificación y poda).** La puntuación de un equipo no tiene una cota superior sencilla (máximos, bonificación por repetir efecto y multiplicadores), así que no se puede podar sin arriesgar el resultado.

# Reglas del proyecto Optimizador RAID

- La app es de solo lectura: no juega, no lanza batallas, no equipa y no vende nada sin el «SI» del usuario.
- Nunca se suben datos de cuentas (carpetas `datos/`, `informes/`, `cuentas/`).
- **Cada vez que se añade o cambia una función de la app, se actualiza también la guía visual**:
  textos en `docs/guia_visual/generar.py` (español e inglés), capturas en `docs/guia_visual/img/` si cambia la
  pantalla, y se regeneran los PDF con `python docs/guia_visual/generar.py`. También `MANUAL.md` y `README.md`.
- Al publicar una versión nueva se sube `raidopt/__init__.py` (`__version__`): GitHub Actions crea el instalador.

@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
"%PY%" optimizador.py actualizar --auto
"%PY%" optimizador.py analizar
start "" "%~dp0informes"
pause

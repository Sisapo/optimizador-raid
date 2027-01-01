@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
echo Comprueba si hay una version nueva de Optimizador RAID en GitHub. No se instala nada sin que escribas SI.
echo Tus carpetas cuentas, datos e informes no se tocan.
"%PY%" optimizador.py actualizar
pause

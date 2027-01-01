@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
echo Abre RSL Helper con tu cuenta cargada. Te guiare pantalla a pantalla (Gran Salon, Guardianes, Reliquias).
"%PY%" optimizador.py actualizar --auto
"%PY%" optimizador.py configurar
pause

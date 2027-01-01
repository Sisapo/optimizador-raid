@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
echo Abre RSL Helper antes de continuar. Solo se envia lo que hayas aprobado con SI en limpieza.xlsx.
"%PY%" optimizador.py actualizar --auto
"%PY%" optimizador.py vender
pause

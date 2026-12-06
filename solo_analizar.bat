@echo off
chcp 65001 >nul
cd /d "%~dp0"
python optimizador.py actualizar --auto
python optimizador.py analizar
start "" "%~dp0informes"
pause

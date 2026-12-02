@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Comprueba si hay una version nueva de Optimizador RAID. No se instala nada sin que escribas SI.
python optimizador.py actualizar
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Comprueba si hay nueva version de Raid Toolkit y de Optimizador RAID.
echo Nada se instala sin que escribas SI; el instalador de Raid Toolkit lo confirmas tu.
python optimizador.py actualizar
pause

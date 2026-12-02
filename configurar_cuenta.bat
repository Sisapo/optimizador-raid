@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Abre RAID en Plarium Play y Raid Toolkit antes de continuar.
python optimizador.py configurar
pause

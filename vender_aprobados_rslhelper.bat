@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Abre RSL Helper antes de continuar. Solo se envia lo que hayas aprobado con SI en limpieza.xlsx.
python optimizador.py actualizar --auto
python optimizador.py vender
pause

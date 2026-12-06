@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Abre RSL Helper con tu cuenta cargada. Te guiare pantalla a pantalla (Gran Salon, Guardianes, Reliquias).
python optimizador.py actualizar --auto
python optimizador.py configurar
pause

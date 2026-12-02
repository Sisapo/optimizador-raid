@echo off
chcp 65001 >nul
echo Instalando dependencias...
python -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (echo. & echo No se encontro Python. Instalalo desde python.org marcando "Add Python to PATH".)
pause

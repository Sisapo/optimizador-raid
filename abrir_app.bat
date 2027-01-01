@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Optimizador RAID (no cierres esta ventana mientras uses la app)
python optimizador.py actualizar --auto
python -m raidopt.escritorio
if errorlevel 1 (echo. & echo No se pudo abrir la app. Ejecuta instalar.bat y vuelve a probar. & pause)

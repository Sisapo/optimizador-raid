@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
title Optimizador RAID (no cierres esta ventana mientras uses la app)
"%PY%" optimizador.py actualizar --auto
"%PY%" -m raidopt.escritorio
if errorlevel 1 (echo. & echo No se pudo abrir la app. Ejecuta instalar.bat y vuelve a probar. & pause)

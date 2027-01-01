@echo off
chcp 65001 >nul
set "PY=python"
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
echo Instalando dependencias...
"%PY%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (echo. & echo No se encontro Python. Instalalo desde python.org marcando "Add Python to PATH". & pause & exit /b 1)
echo.
echo Creando el acceso directo "Optimizador RAID" en el escritorio...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Optimizador RAID.lnk'); $s.TargetPath='%~dp0abrir_app.bat'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%SystemRoot%\System32\imageres.dll,186'; $s.Save()"
echo Listo. Abre la app con el icono "Optimizador RAID" del escritorio (o con abrir_app.bat).
pause

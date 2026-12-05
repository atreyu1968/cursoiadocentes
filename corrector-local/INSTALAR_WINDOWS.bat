@echo off
cd /d "%~dp0"
py -3 -m venv .venv
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Instalacion local completada. Ejecuta INICIAR_WINDOWS.bat.
pause
exit /b 0
:error
echo Instala Python 3.11 o 3.12 para Windows con Tcl/Tk y el lanzador py.
pause
exit /b 1

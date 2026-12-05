@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta primero INSTALAR_WINDOWS.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6,<7"
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name IAADG_Local --add-data "schemas.json;." --collect-all reportlab app.py
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --console --name extract_worker --collect-all pypdf extract.py
if errorlevel 1 goto error
copy /y "dist\extract_worker.exe" "dist\IAADG_Local\extract_worker.exe" >nul
if errorlevel 1 goto error
echo Compilacion terminada. Conserva TODA la carpeta dist\IAADG_Local.
echo Ejecuta IAADG_Local.exe. Los datos se guardan en LOCALAPPDATA, no en la carpeta portable.
pause
exit /b 0
:error
echo No se ha podido generar el ejecutable. Consulta el error anterior.
pause
exit /b 1

@echo off
cd /d "%~dp0"
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m pip install pillow
py make_icon.py
if errorlevel 1 (echo ICON BUILD FAILED & pause & exit /b 1)
py -m PyInstaller --noconfirm --clean --onefile --windowed --icon=fyro.ico --name FYRO_X3 app.py
if errorlevel 1 (echo BUILD FAILED & pause & exit /b 1)
echo Build complete: dist\FYRO_X3.exe
pause

@echo off
title Build COCONUT AI
py -m pip install --upgrade pip
py -m pip install pyinstaller
py -m PyInstaller --clean --onefile --windowed --name COCONUT_AI desktop\coconut_ai.py
echo.
echo Build finished. Check dist\COCONUT_AI.exe
pause

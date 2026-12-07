@echo off
chcp 65001 >nul
title Automatizacion de Autos - cierre esta ventana para cerrar la app
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo  Falta instalar la app: ejecute instalar_autos.bat
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m app %*
if errorlevel 1 pause

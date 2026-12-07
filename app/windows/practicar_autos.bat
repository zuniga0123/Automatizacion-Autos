@echo off
chcp 65001 >nul
title Automatizacion de Autos - PRACTICA (datos ficticios) - cierre esta ventana para cerrarla
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo  Falta instalar la app: ejecute instalar_autos.bat
  pause
  exit /b 1
)
rem Modo practica: expedientes ficticios en la carpeta practica, aparte de los datos del despacho.
set "AUTOS_PRACTICA=1"
set "AUTOS_DATOS="
set "AUTOS_SALIDA="
set "AUTOS_PUERTO="
".venv\Scripts\python.exe" -m app %*
if errorlevel 1 pause

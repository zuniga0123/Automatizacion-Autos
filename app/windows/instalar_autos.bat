@echo off
setlocal
chcp 65001 >nul
title Automatizacion de Autos - instalacion / actualizacion

rem ======================================================================
rem  Repositorio de GitHub con el CODIGO (solo programa y plantillas en blanco).
rem  Nunca contiene expedientes, modelos reales ni el Excel del despacho.
rem  Si el repositorio se mueve, cambie REPO (usuario/nombre) y RAMA.
rem ======================================================================
set "REPO=zuniga0123/Automatizacion-Autos"
set "RAMA=main"
set "ZIP_CODIGO=https://codeload.github.com/%REPO%/zip/refs/heads/%RAMA%"
rem Para probar con un ZIP local: set AUTOS_ZIP=file:///C:/ruta/codigo.zip
if defined AUTOS_ZIP set "ZIP_CODIGO=%AUTOS_ZIP%"

rem Carpeta de instalacion. Si este archivo esta dentro de una instalacion
rem (actualizar_autos.bat), actualiza esa misma carpeta.
set "DESTINO=%USERPROFILE%\AutomatizacionAutos"
if exist "%~dp0.venv\Scripts\python.exe" if exist "%~dp0app\__main__.py" for %%I in ("%~dp0.") do set "DESTINO=%%~fI"
if not "%~1"=="" set "DESTINO=%~f1"

if exist "%DESTINO%\pruebas\test_recetas.py" (
  echo.
  echo  %DESTINO% es la carpeta de desarrollo: no se actualiza desde GitHub.
  pause
  exit /b 1
)

echo.
echo  ==========================================================
echo    Automatizacion de Autos - instalacion / actualizacion
echo  ==========================================================
echo.
echo  Carpeta: %DESTINO%
echo  Necesita internet solo durante la instalacion (unos 60 MB).
echo  Sus datos (datos), autos generados (salida) y plantillas
echo  modificadas por el despacho NO se tocan.
echo.
pause

rem ---------- La app no debe estar abierta mientras se actualiza ----------
rem Busca la app en los puertos 8000 a 8019 (usa el siguiente libre si otro programa ocupa el 8000)
rem y la de practica en los 8100 a 8119.
call :buscar_app
if defined APP_ABIERTA (
  echo.
  echo  La app esta abierta. Cierre su ventana negra y luego continue.
  pause
  call :buscar_app
)
if defined APP_ABIERTA (
  echo  La app sigue abierta; no se puede actualizar. Cierrela y vuelva a intentarlo.
  pause
  exit /b 1
)

rem ---------- 1. Python ----------
set "PY="
if exist "%DESTINO%\.venv\Scripts\python.exe" set PY="%DESTINO%\.venv\Scripts\python.exe"
if not defined PY py -3.12 -c "import sys" >nul 2>&1 && set "PY=py -3.12"
if not defined PY py -3.13 -c "import sys" >nul 2>&1 && set "PY=py -3.13"
if not defined PY python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info < (3, 14) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY (
  echo  [1/4] No se encontro Python 3.10 a 3.13. Instalando Python 3.12...
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY (
  echo.
  echo  No fue posible instalar Python automaticamente.
  echo  Instale Python 3.12 desde https://www.python.org/downloads/ marcando "Add python.exe to PATH"
  echo  y vuelva a ejecutar este instalador.
  pause
  exit /b 1
)
echo  [1/4] Python listo.

rem ---------- 2. Codigo del programa ----------
if not exist "%DESTINO%" mkdir "%DESTINO%"
set "ZIP=%TEMP%\automatizacion_autos_codigo.zip"
echo  [2/4] Descargando el programa...
curl.exe -L --fail --retry 3 --progress-bar -o "%ZIP%" "%ZIP_CODIGO%"
if errorlevel 1 (
  echo  Fallo la descarga. Revise la conexion a internet y la direccion del repositorio
  echo  (variables REPO y RAMA al inicio de este archivo^).
  pause
  exit /b 1
)
if exist "%DESTINO%\app.nuevo" rmdir /s /q "%DESTINO%\app.nuevo"
rem Extrae solo la carpeta app\ del ZIP (sin la carpeta raiz que agrega GitHub).
%PY% -I -c "import zipfile,sys,pathlib;z=zipfile.ZipFile(sys.argv[1]);d=pathlib.Path(sys.argv[2]);a=[(n,n.split('/',1)[-1][4:]) for n in z.namelist() if n.split('/',1)[-1].startswith('app/') and not n.endswith('/') and '__pycache__' not in n];assert any(r=='__main__.py' for n,r in a),'el ZIP no trae app/__main__.py';[((d/r).parent.mkdir(parents=True,exist_ok=True),(d/r).write_bytes(z.read(n))) for n,r in a]" "%ZIP%" "%DESTINO%\app.nuevo"
if errorlevel 1 (
  echo  No se pudo extraer el programa del ZIP descargado.
  pause
  exit /b 1
)
del "%ZIP%" >nul 2>&1
rem Reemplaza app\ completa (asi no quedan archivos viejos), conservando la anterior si algo falla.
if exist "%DESTINO%\app.anterior" rmdir /s /q "%DESTINO%\app.anterior"
if exist "%DESTINO%\app" move "%DESTINO%\app" "%DESTINO%\app.anterior" >nul || (
  echo  No se pudo reemplazar la carpeta app: cierre la app y cualquier ventana abierta en esa carpeta.
  rmdir /s /q "%DESTINO%\app.nuevo"
  pause
  exit /b 1
)
move "%DESTINO%\app.nuevo" "%DESTINO%\app" >nul || (
  echo  No se pudo instalar la nueva version; se deja la anterior.
  if exist "%DESTINO%\app.anterior" move "%DESTINO%\app.anterior" "%DESTINO%\app" >nul
  pause
  exit /b 1
)
if exist "%DESTINO%\app.anterior" rmdir /s /q "%DESTINO%\app.anterior"

rem ---------- 3. Entorno de Python con las librerias ----------
cd /d "%DESTINO%"
if not exist ".venv\Scripts\python.exe" (
  echo  [3/4] Creando el entorno de Python...
  %PY% -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo  No se pudo crear el entorno de Python en %DESTINO%\.venv
  pause
  exit /b 1
)
echo  [3/4] Instalando librerias...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r app\requirements.txt
if errorlevel 1 (
  echo  No se pudieron instalar las librerias. Revise la conexion a internet.
  pause
  exit /b 1
)

rem ---------- 4. Datos, plantillas y acceso directo ----------
rem Todo en un bloque: este paso puede reemplazar este mismo .bat y cmd ya lo tiene leido.
(
  echo  [4/4] Preparando datos y plantillas...
  ".venv\Scripts\python.exe" -m app.instalar
  echo.
  pause
  exit /b
)

rem ---------- Subrutina: deja en APP_ABIERTA el puerto donde responde la app (vacio si no esta abierta) ----------
:buscar_app
set "APP_ABIERTA="
for /L %%p in (8000,1,8019) do (
  curl.exe -s --max-time 1 "http://127.0.0.1:%%p/api/estado" 2>nul | findstr /c:"automatizacion-autos" >nul && set "APP_ABIERTA=%%p"
)
for /L %%p in (8100,1,8119) do (
  curl.exe -s --max-time 1 "http://127.0.0.1:%%p/api/estado" 2>nul | findstr /c:"automatizacion-autos" >nul && set "APP_ABIERTA=%%p"
)
exit /b 0

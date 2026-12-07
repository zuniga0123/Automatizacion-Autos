"""Pasos de instalación/actualización que corren ya con Python y las librerías instaladas.

Lo llama instalar_autos.bat (y actualizar_autos.bat, que es el mismo archivo). También a mano:
    .venv\\Scripts\\python.exe -m app.instalar [--sin-acceso-directo]

No toca los datos del despacho (carpeta datos), los autos generados (salida) ni las plantillas
que el despacho haya modificado.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import VERSION, config, libros
from .fabrica import crear_plantillas

WINDOWS = Path(__file__).resolve().parent / "windows"
# archivo en app\windows  →  nombre con que queda en la carpeta de instalación
LANZADORES = {"iniciar_autos.bat": "iniciar_autos.bat", "instalar_autos.bat": "actualizar_autos.bat",
              "practicar_autos.bat": "practicar_autos.bat"}
NOMBRE_ACCESO = "Automatización de Autos"


def copiar_lanzadores():
    for origen, destino in LANZADORES.items():
        nuevo, actual = WINDOWS / origen, config.BASE / destino
        # Solo si cambió: así no se reescribe un .bat mientras se está ejecutando.
        if nuevo.exists() and (not actual.exists() or actual.read_bytes() != nuevo.read_bytes()):
            shutil.copy2(nuevo, actual)


def crear_acceso_directo():
    if os.name != "nt":
        return
    destino = config.BASE / "iniciar_autos.bat"

    def comillas(texto) -> str:  # cadena literal de PowerShell
        return "'" + str(texto).replace("'", "''") + "'"

    script = (
        "$e=[Environment]::GetFolderPath('Desktop');"
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $e {comillas(NOMBRE_ACCESO + '.lnk')}));"
        f"$s.TargetPath={comillas(destino)};$s.WorkingDirectory={comillas(config.BASE)};"
        "$s.IconLocation='shell32.dll,1';"
        "$s.Description='Genera autos en Word desde el Excel del despacho (todo en este equipo)';$s.Save()"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, timeout=60)
        print(f"  Acceso directo en el escritorio: '{NOMBRE_ACCESO}'.")
    except (OSError, subprocess.SubprocessError):
        print(f"  No se pudo crear el acceso directo; abra la app con {destino}")


def main():
    print(f"\n  Automatización de Autos {VERSION}")
    print(f"  Carpeta: {config.BASE}\n")
    copiar_lanzadores()
    libros.asegurar_libros()
    creadas = crear_plantillas.crear_todo()
    renovadas, conservadas = crear_plantillas.renovar_plantillas()
    if creadas:
        print("  Plantillas creadas:", ", ".join(creadas))
    if renovadas:
        print("  Plantillas renovadas con los textos de esta versión (copia de las anteriores en plantillas\\copias):",
              ", ".join(renovadas))
    if conservadas:
        print("  Se conservaron sus plantillas modificadas:", ", ".join(conservadas) + ".")
        print("  Si quiere los textos de esta versión: Configuración > Restaurar plantillas de fábrica "
              "(guarda copia de las suyas).")
    if "--sin-acceso-directo" not in sys.argv and not os.environ.get("AUTOS_SIN_ACCESO_DIRECTO"):
        crear_acceso_directo()
    faltan = [n for n in ("logo", "escudo") if not crear_plantillas.imagen_de(n)]
    if len(faltan) == 2:
        print("\n  Faltan las imágenes del logo y del escudo del despacho: cárguelas en Configuración.")
    elif faltan:
        print(f"\n  Falta la imagen del {faltan[0]} del despacho: cárguela en Configuración.")
    print("\n  Todo listo. Abra la app con el acceso directo del escritorio o con iniciar_autos.bat.")
    print("  Primeros pasos: Configuración (datos del despacho y juez) y Calendario (festivos del año).")
    print("  Para aprender sin tocar los datos reales: practicar_autos.bat (expedientes ficticios).")


if __name__ == "__main__":
    main()

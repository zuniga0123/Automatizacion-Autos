"""Rutas del programa. Todo queda dentro de la carpeta de instalación: nada sale del equipo."""
from __future__ import annotations

import os
from pathlib import Path

BASE = Path(os.environ.get("AUTOS_BASE") or Path(__file__).resolve().parent.parent)
APP = BASE / "app"
# Modo práctica (practicar_autos.bat): datos ficticios en practica/, aparte de los del despacho.
PRACTICA = os.environ.get("AUTOS_PRACTICA") == "1"
_RAIZ = BASE / "practica" if PRACTICA else BASE
DATOS = Path(os.environ.get("AUTOS_DATOS") or _RAIZ / "datos")  # AUTOS_DATOS: datos de prueba
EXPEDIENTES = DATOS / "expedientes.xlsx"
DESPACHO = DATOS / "despacho.xlsx"
PLANTILLAS = BASE / "plantillas"
IMAGENES = PLANTILLAS / "imagenes"
BLOQUES = PLANTILLAS / "bloques.docx"
BASE_AUTO = PLANTILLAS / "base_auto.docx"
BASE_TUTELA = PLANTILLAS / "base_tutela.docx"
HUELLAS = PLANTILLAS / "huellas.json"  # qué versión del programa creó cada plantilla
SALIDA_POR_DEFECTO = Path(os.environ.get("AUTOS_SALIDA") or _RAIZ / "salida")  # AUTOS_SALIDA: pruebas
WEB = APP / "web"

PUERTO = int(os.environ.get("AUTOS_PUERTO") or (8100 if PRACTICA else 8000))

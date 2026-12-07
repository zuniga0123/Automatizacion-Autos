"""Los expedientes ficticios viven en app/practica.py (los usa también el modo práctica).

Uso (crea los libros en otra carpeta para no tocar los datos del despacho):
    set AUTOS_DATOS=C:\\ruta\\de\\prueba
    .venv\\Scripts\\python.exe -m app.practica --forzar
"""
from app.practica import *  # noqa: F401,F403
from app.practica import crear  # noqa: F401

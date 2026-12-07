"""Arranque: python -m app  →  abre http://127.0.0.1:8000 en el navegador.

Si el puerto 8000 lo ocupa otro programa, usa el siguiente libre. Si la app ya está abierta (en ese
puerto o en uno de los siguientes), solo abre el navegador en ella.
"""
from __future__ import annotations

import json
import socket
import sys
import threading
import urllib.request
import webbrowser

from . import APLICACION, VERSION, config, libros
from .fabrica import crear_plantillas

INTENTOS = 20  # puertos que se prueban a partir del configurado


def _puerto_ocupado(puerto: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def _es_esta_app(puerto: int) -> bool:
    """¿En ese puerto corre esta app y con los mismos datos? (la de práctica no se confunde con la real)."""
    directo = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # nunca por el proxy de la red
    try:
        with directo.open(f"http://127.0.0.1:{puerto}/api/estado", timeout=2) as r:
            estado = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return False
    return estado.get("aplicacion") == APLICACION and estado.get("expedientes") == str(config.EXPEDIENTES)


def elegir_puerto(inicial: int) -> tuple[int | None, int | None]:
    """Devuelve (puerto donde ya corre la app, primer puerto libre)."""
    libre = None
    for puerto in range(inicial, inicial + INTENTOS):
        if _puerto_ocupado(puerto):
            if _es_esta_app(puerto):
                return puerto, None
        elif libre is None:
            libre = puerto
    return None, libre


def main():
    sin_navegador = "--sin-navegador" in sys.argv
    abierta, libre = elegir_puerto(config.PUERTO)
    if abierta:
        url = f"http://127.0.0.1:{abierta}"
        print(f"La app ya está abierta en {url}")
        if not sin_navegador:
            webbrowser.open(url)
        return
    if libre is None:
        sys.exit(f"No hay un puerto libre entre {config.PUERTO} y {config.PUERTO + INTENTOS - 1}. "
                 "Cierre otros programas y vuelva a intentarlo.")
    url = f"http://127.0.0.1:{libre}"
    if config.PRACTICA and not config.EXPEDIENTES.exists():
        from . import practica
        practica.crear()
    libros.asegurar_libros()
    creadas = crear_plantillas.crear_todo()
    if creadas:
        print("Plantillas creadas:", ", ".join(creadas))
    print(f"Automatización de Autos {VERSION}" + (" - MODO PRÁCTICA (datos ficticios)" if config.PRACTICA else ""))
    if libre != config.PUERTO:
        print(f"El puerto {config.PUERTO} lo usa otro programa: la app usa el {libre}.")
    print(f"Abra {url} en Chrome. Para cerrar la app, cierre esta ventana.")
    print(f"Datos: {config.DATOS}")
    if not sin_navegador:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    import uvicorn
    try:
        uvicorn.run("app.servidor:app", host="127.0.0.1", port=libre, log_level="warning")
    except SystemExit as e:
        # Dos ventanas abiertas casi al mismo tiempo: la otra tomó el puerto primero.
        if e.code == 3 and _es_esta_app(libre):
            print(f"La app ya está abierta en {url}")
            return
        if e.code == 3:
            print(f"No se pudo usar el puerto {libre}. Cierre esta ventana y abra la app de nuevo.")
        raise


if __name__ == "__main__":
    main()

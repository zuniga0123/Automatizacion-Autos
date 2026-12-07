"""Servidor local (solo 127.0.0.1): la API que usan las pantallas de la app.

Nada sale del equipo: no hay llamadas a internet; los archivos se leen y escriben en la carpeta
del programa.
"""
from __future__ import annotations

import inspect
import os
from datetime import date, datetime, time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import APLICACION, VERSION, config, generar, libros
from .calendario import FaltanFestivos, semana_santa, sugerir_festivos, vacancia_por_defecto
from .esquema import DESPACHO_CAMPOS, HOJAS_DESPACHO, HOJAS_EXPEDIENTES, LISTAS, despacho_pendiente
from .fabrica import crear_plantillas
from .modelo import Datos
from .motor import ROLES, ErrorPlantilla, verificar_bases
from .textos import a_fecha, fecha_numerica, ordinal

os.environ["OTEL_SDK_DISABLED"] = "true"  # nada de telemetría OpenTelemetry, aunque el equipo la tenga configurada
_opciones = {}
if "telemetry" in inspect.signature(FastAPI.__init__).parameters:  # FastAPI recientes traen OpenTelemetry
    _opciones["telemetry"] = {"tracing": False, "metrics": False, "logs": False, "operation_spans": False,
                              "auto_configure": False}
app = FastAPI(title="Automatización de Autos", docs_url=None, redoc_url=None, openapi_url=None, **_opciones)

LIBROS = {"expedientes": (lambda: config.EXPEDIENTES, HOJAS_EXPEDIENTES),
          "despacho": (lambda: config.DESPACHO, HOJAS_DESPACHO)}


# ---------------------------------------------------------------------------- errores legibles

@app.exception_handler(libros.ExcelBloqueado)
async def _excel_bloqueado(_: Request, e: libros.ExcelBloqueado):
    return JSONResponse(status_code=423, content={"detail": str(e), "bloqueado": True})


@app.exception_handler(FaltanFestivos)
async def _faltan_festivos(_: Request, e: FaltanFestivos):
    return JSONResponse(status_code=409, content={"detail": str(e), "anio": e.anio})


@app.exception_handler(ErrorPlantilla)
async def _error_plantilla(_: Request, e: ErrorPlantilla):
    return JSONResponse(status_code=400, content={"detail": str(e)})


@app.exception_handler(ValueError)
async def _valor(_: Request, e: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(e)})


# ---------------------------------------------------------------------------- utilidades

def _json(v):
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M") if v.time() != time(0, 0) else v.strftime("%d/%m/%Y")
    if isinstance(v, date):
        return fecha_numerica(v)
    if isinstance(v, time):
        return f"{v.hour}:{v.minute:02d}"
    if isinstance(v, float):
        if v.is_integer():
            return int(v)
        return v
    return v


def _fila_json(fila: dict) -> dict:
    return {k: _json(v) for k, v in fila.items()}


def _hoja(libro: str, nombre: str):
    if libro not in LIBROS:
        raise HTTPException(404, "Libro desconocido.")
    ruta_fn, hojas = LIBROS[libro]
    for h in hojas:
        if h.nombre == nombre:
            return ruta_fn(), h
    raise HTTPException(404, f"No existe la hoja «{nombre}».")


def _listas() -> dict:
    d = libros.leer_despacho()
    listas = dict(LISTAS)
    listas["SUSTANCIADORES"] = [s["iniciales"] for s in d["sustanciadores"]]
    listas["FALENCIAS"] = [f"{c} {f.get('nombre', '')}".strip() for c, f in d["catalogo"].items() if c[:1] in "DT"]
    return listas


def _refrescar_listas():
    listas = _listas()
    return libros.actualizar_listas(config.EXPEDIENTES, listas["FALENCIAS"], listas["SUSTANCIADORES"])


# ---------------------------------------------------------------------------- páginas

@app.get("/")
def inicio():
    return FileResponse(config.WEB / "index.html", headers={"Cache-Control": "no-store"})


app.mount("/web", StaticFiles(directory=config.WEB), name="web")


@app.middleware("http")
async def _sin_cache(request: Request, call_next):
    """Las pantallas se leen siempre de nuevo: tras una actualización no quedan versiones viejas."""
    respuesta = await call_next(request)
    if request.url.path.startswith(("/web/", "/api/")):
        respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


# ---------------------------------------------------------------------------- estado y esquema

@app.get("/api/estado")
def estado():
    campos = libros.leer_despacho()["campos"]
    try:
        alerta = generar.alerta_terminos()
    except Exception:  # un Excel ilegible no debe impedir abrir la app; el error se ve en la pestaña Términos
        alerta = {"vencidos": 0, "hoy": 0}
    return {
        "aplicacion": APLICACION, "terminos_alerta": alerta,
        "version": VERSION, "juzgado": campos.get("juzgado_corto") or campos.get("juzgado", ""),
        "expedientes": str(config.EXPEDIENTES), "despacho": str(config.DESPACHO),
        "salida": str(generar.carpeta_salida()), "plantillas": str(config.PLANTILLAS),
        "anios_pendientes": generar.anios_pendientes(),
        "problemas_plantillas": verificar_bases(config.BASE_AUTO, config.BASE_TUTELA) +
        ([] if config.BLOQUES.exists() else ["Falta plantillas/bloques.docx."]),
        "modo_prueba": bool(os.environ.get("AUTOS_DATOS")), "practica": config.PRACTICA,
        "despacho_pendiente": despacho_pendiente(campos),
        "hoy": fecha_numerica(date.today()),
    }


@app.post("/api/practica/restablecer")
def restablecer_practica():
    """Solo en modo práctica: vuelve a dejar los expedientes ficticios como venían."""
    if not config.PRACTICA:
        raise HTTPException(403, "Esto solo funciona en el modo práctica.")
    from . import practica
    practica.crear(forzar=True)
    _refrescar_listas()
    return {"ok": True, "mensaje": "Se restablecieron los expedientes ficticios de práctica."}


@app.get("/api/esquema")
def esquema():
    def hojas(lista, libro):
        return [{"nombre": h.nombre, "descripcion": h.descripcion, "solo_app": h.solo_app, "libro": libro,
                 "columnas": [{"clave": c.clave, "titulo": c.titulo, "tipo": c.tipo, "lista": c.lista,
                               "ayuda": c.ayuda, "obligatorio": c.obligatorio, "solo_app": c.solo_app,
                               "por_defecto": _json(c.por_defecto)} for c in h.columnas]} for h in lista]
    return {"hojas": hojas(HOJAS_EXPEDIENTES, "expedientes") + hojas(HOJAS_DESPACHO, "despacho"),
            "listas": _listas(), "ordinales": [ordinal(n) for n in range(1, 61)],
            "roles": {k: v for k, v in ROLES.items()}}


# ---------------------------------------------------------------------------- hojas (formularios)

@app.get("/api/hojas/{libro}/{nombre}")
def leer_hoja(libro: str, nombre: str, radicado: str = "", id_auto: str = ""):
    ruta, h = _hoja(libro, nombre)
    filas = libros.leer(ruta, h)
    if radicado:
        dig = "".join(ch for ch in radicado if ch.isdigit())
        filas = [f for f in filas if dig and dig in "".join(ch for ch in str(f.get("radicado", "")) if ch.isdigit())]
    if id_auto:
        filas = [f for f in filas if Datos._id(f.get("id_auto")) == Datos._id(id_auto)]
    return [_fila_json(f) for f in filas]


class Guardar(BaseModel):
    valores: dict
    fila: int | None = None


@app.post("/api/hojas/{libro}/{nombre}")
def guardar_hoja(libro: str, nombre: str, datos: Guardar):
    ruta, h = _hoja(libro, nombre)
    valores = {k: v for k, v in datos.valores.items() if k in {c.clave for c in h.columnas}}
    if nombre == "Autos" and datos.fila is None:
        if not str(valores.get("id") or "").strip():
            valores["id"] = Datos.cargar().siguiente_id()
        valores.setdefault("estado", "Pendiente")
    faltan = [c.titulo for c in h.columnas if c.obligatorio and not str(valores.get(c.clave, "") or "").strip()
              and (datos.fila is None or c.clave in valores)]
    if faltan:
        raise ValueError("Faltan datos obligatorios: " + ", ".join(faltan) + ".")
    for c in h.columnas:  # fechas: se validan antes de escribir
        if c.tipo == "fecha" and valores.get(c.clave):
            valores[c.clave] = a_fecha(valores[c.clave])
    if libro == "expedientes":
        libros.copia_de_seguridad(ruta)
    fila = libros.guardar_fila(ruta, h, valores, datos.fila)
    aviso = ""
    if libro == "despacho" and nombre in ("Catálogo", "Sustanciadores"):
        if not _refrescar_listas():
            aviso = "Guardado. Las listas desplegables del Excel de expedientes se actualizarán cuando lo cierre."
    return {"ok": True, "fila": fila, "id": valores.get("id"), "aviso": aviso}


@app.delete("/api/hojas/{libro}/{nombre}/{fila}")
def borrar_hoja(libro: str, nombre: str, fila: int):
    ruta, h = _hoja(libro, nombre)
    if libro == "expedientes":
        libros.copia_de_seguridad(ruta)
    libros.borrar_fila(ruta, h, fila)
    return {"ok": True}


# ---------------------------------------------------------------------------- autos

@app.get("/api/autos")
def autos():
    return generar.resumen_autos()


@app.get("/api/autos/{id_auto}")
def vista(id_auto: str):
    return generar.vista(id_auto).a_dict()


class Generar(BaseModel):
    informe: list | None = None
    contenido: list | None = None
    forzar: bool = False


@app.post("/api/autos/{id_auto}/generar")
def generar_auto(id_auto: str, datos: Generar):
    return generar.generar(id_auto, datos.informe, datos.contenido, datos.forzar)


@app.post("/api/autos/{id_auto}/docx")
def ver_como_word(id_auto: str, datos: Generar):
    """El Word armado en memoria para la vista «Ver como Word» (no se guarda nada)."""
    contenido, _ = generar.documento_en_memoria(id_auto, datos.informe, datos.contenido)
    return Response(content=contenido, headers={"Cache-Control": "no-store"},
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


class Lote(BaseModel):
    ids: list
    forzar: bool = False


@app.post("/api/lote")
def lote(datos: Lote):
    return generar.lote(datos.ids, datos.forzar)


class Estado(BaseModel):
    estado: str


@app.post("/api/autos/{id_auto}/estado")
def cambiar_estado(id_auto: str, datos: Estado):
    if datos.estado not in LISTAS["ESTADOS_AUTO"]:
        raise ValueError("Estado no válido.")
    fila = Datos.cargar().auto(id_auto)
    if not fila:
        raise HTTPException(404, "No existe ese auto.")
    libros.escribir_varias(config.EXPEDIENTES, cambios={"Autos": [(fila["_fila"], {"estado": datos.estado})]})
    return {"ok": True}


@app.post("/api/autos/{id_auto}/copiar")
def copiar_auto(id_auto: str):
    """Duplica un auto (con sus filas de Falencias, Contestaciones, Tutela y Apoderados) como Pendiente."""
    d = Datos.cargar()
    fila = d.auto(id_auto)
    if not fila:
        raise HTTPException(404, "No existe ese auto.")
    nuevo = d.siguiente_id()
    limpiar = lambda f: {k: v for k, v in f.items() if not k.startswith("_")}
    auto = limpiar(fila) | {"id": nuevo, "estado": "Pendiente", "archivo": "", "generado_el": ""}
    nuevas = {"Autos": [auto]}
    for hoja, filas in (("Falencias", d.falencias), ("Contestaciones", d.contestaciones), ("Tutela", d.tutela),
                        ("Apoderados", d.apoderados)):
        rel = [limpiar(f) | {"id_auto": nuevo} for f in d.de_auto(filas, id_auto)]
        if rel:
            nuevas[hoja] = rel
    libros.escribir_varias(config.EXPEDIENTES, nuevas=nuevas)
    return {"ok": True, "id": nuevo}


# ---------------------------------------------------------------------------- términos

@app.get("/api/terminos")
def terminos():
    return generar.terminos()


@app.post("/api/terminos/{fila}")
def actualizar_termino(fila: int, cambios: dict):
    return generar.actualizar_termino(fila, cambios)


class Siguiente(BaseModel):
    como: str


@app.post("/api/terminos/{fila}/siguiente")
def siguiente(fila: int, datos: Siguiente):
    return generar.preparar_siguiente(fila, datos.como)


# ---------------------------------------------------------------------------- calendario

@app.get("/api/calendario")
def calendario():
    cal = libros.leer_calendario()
    cierres = [{"desde": fecha_numerica(a), "hasta": fecha_numerica(b), "motivo": m} for a, b, m in cal.cierres]
    anios = []
    for anio in sorted(set(cal.anios_confirmados()) | set(cal.vacancias) | set(generar.anios_pendientes())):
        vac = cal.vacancias.get(anio) or vacancia_por_defecto(anio)
        santa = cal.semanas_santas.get(anio) or semana_santa(anio)
        anios.append({"anio": anio, "confirmado": anio in cal.anios_confirmados(),
                      "festivos": [{"fecha": fecha_numerica(d), "nombre": n}
                                   for d, n in sorted(cal.festivos.get(anio, {}).items())],
                      "vacancia": [fecha_numerica(vac[0]), fecha_numerica(vac[1])],
                      "santa": [fecha_numerica(santa[0]), fecha_numerica(santa[1])]})
    return {"anios": anios, "pendientes": generar.anios_pendientes(), "cierres": cierres}


@app.get("/api/calendario/{anio}/sugerencia")
def sugerencia(anio: int):
    vac, santa = vacancia_por_defecto(anio), semana_santa(anio)
    return {"anio": anio, "festivos": [{"fecha": fecha_numerica(d), "nombre": n} for d, n in sugerir_festivos(anio)],
            "vacancia": [fecha_numerica(vac[0]), fecha_numerica(vac[1])],
            "santa": [fecha_numerica(santa[0]), fecha_numerica(santa[1])]}


class Anio(BaseModel):
    festivos: list[dict]
    vacancia: list[str] | None = None
    santa: list[str] | None = None


@app.post("/api/calendario/{anio}")
def registrar_anio(anio: int, datos: Anio):
    festivos = []
    for f in datos.festivos:
        d = a_fecha(f.get("fecha"))
        if d is None:
            continue
        if d.year != anio:
            raise ValueError(f"El festivo {fecha_numerica(d)} no es del año {anio}.")
        festivos.append((d, str(f.get("nombre") or "festivo")))
    par = lambda v: (a_fecha(v[0]), a_fecha(v[1])) if v and v[0] and v[1] else None
    libros.registrar_anio(anio, festivos, par(datos.vacancia), par(datos.santa))
    return {"ok": True, "festivos": len(festivos)}


# ---------------------------------------------------------------------------- historial y despacho

@app.get("/api/historial")
def historial():
    h = next(x for x in HOJAS_EXPEDIENTES if x.nombre == "Historial")
    filas = [_fila_json(f) for f in libros.leer(config.EXPEDIENTES, h)]
    for f in filas:
        f["existe"] = bool(f.get("archivo")) and Path(str(f["archivo"])).exists()
    return list(reversed(filas))


@app.get("/api/despacho")
def despacho():
    actuales = libros.leer_despacho()["campos"]
    return [{"clave": k, "valor": _json(actuales.get(k, v)), "ayuda": a} for k, v, a in DESPACHO_CAMPOS]


class Campo(BaseModel):
    clave: str
    valor: str


@app.post("/api/despacho")
def guardar_despacho(datos: Campo):
    if datos.clave not in {k for k, _, _ in DESPACHO_CAMPOS}:
        raise ValueError("Campo desconocido.")
    if datos.clave == "inicio_ley_2452":
        a_fecha(datos.valor)
    if datos.clave == "carpeta_salida" and datos.valor.strip():
        Path(datos.valor.strip()).mkdir(parents=True, exist_ok=True)
    libros.guardar_campo_despacho(datos.clave, datos.valor.strip())
    return {"ok": True}


# ---------------------------------------------------------------------------- abrir archivos en Windows

class Abrir(BaseModel):
    que: str
    ruta: str = ""


@app.post("/api/abrir")
def abrir(datos: Abrir):
    fijos = {"expedientes": config.EXPEDIENTES, "despacho": config.DESPACHO, "bloques": config.BLOQUES,
             "base_auto": config.BASE_AUTO, "base_tutela": config.BASE_TUTELA, "salida": generar.carpeta_salida(),
             "datos": config.DATOS, "plantillas": config.PLANTILLAS, "imagenes": config.IMAGENES}
    if datos.que in fijos:
        ruta = fijos[datos.que]
        if datos.que in ("salida", "imagenes"):
            ruta.mkdir(parents=True, exist_ok=True)
    elif datos.que in ("archivo", "carpeta"):
        ruta = Path(datos.ruta).resolve()
        permitidas = [generar.carpeta_salida().resolve(), config.SALIDA_POR_DEFECTO.resolve()]
        if not any(ruta == p or p in ruta.parents for p in permitidas):
            raise ValueError("Solo se pueden abrir archivos de la carpeta de salida.")
        if datos.que == "carpeta" and ruta.is_file():
            ruta = ruta.parent
    else:
        raise ValueError("No sé qué abrir.")
    if not ruta.exists():
        raise ValueError(f"No existe {ruta}.")
    os.startfile(str(ruta))  # Windows: abre con el programa predeterminado (Word, Excel, Explorador)
    return {"ok": True}


# ---------------------------------------------------------------------------- plantillas

@app.post("/api/plantillas/restaurar")
def restaurar_plantillas():
    crear_plantillas.crear_todo(forzar=True)
    return {"ok": True, "mensaje": "Se restauraron las plantillas de fábrica. Las anteriores quedaron en "
                                   "plantillas/copias."}


@app.post("/api/imagenes/{cual}")
async def subir_imagen(cual: str, archivo: UploadFile = File(...)):
    if cual not in ("logo", "escudo"):
        raise HTTPException(404, "Imagen desconocida.")
    contenido = await archivo.read()
    if contenido[:8] == b"\x89PNG\r\n\x1a\n":
        ext = ".png"
    elif contenido[:3] == b"\xff\xd8\xff":
        ext = ".jpg"
    else:
        raise ValueError("La imagen debe ser PNG o JPG.")
    if len(contenido) > 5 * 1024 * 1024:
        raise ValueError("La imagen pesa más de 5 MB.")
    config.IMAGENES.mkdir(parents=True, exist_ok=True)
    for viejo in config.IMAGENES.glob(f"{cual}.*"):
        viejo.unlink()
    (config.IMAGENES / f"{cual}{ext}").write_bytes(contenido)
    crear_plantillas.crear_bases()
    return {"ok": True, "mensaje": "Imagen guardada y plantillas base regeneradas (copia en plantillas/copias)."}


@app.get("/api/imagenes/{cual}")
def ver_imagen(cual: str):
    if cual not in ("logo", "escudo"):
        raise HTTPException(404)
    ruta = crear_plantillas.imagen_de(cual)
    if not ruta:
        raise HTTPException(404, "No hay imagen.")
    return FileResponse(ruta, headers={"Cache-Control": "no-store"})

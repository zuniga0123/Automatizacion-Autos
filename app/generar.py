"""Servicio que une todo: arma la vista previa, genera el Word y deja constancia en el Excel
(estado del auto, control de términos e historial)."""
from __future__ import annotations

import getpass
import io
from datetime import date, datetime
from pathlib import Path

from . import config, libros
from .modelo import Datos
from .motor import ROLES, Biblioteca, componer_docx
from .recetas import Resultado, armar
from .terminos import vencimiento_desde_estado
from .textos import Radicado, a_fecha, fecha_numerica

_bib: tuple[float, Biblioteca] | None = None


def biblioteca() -> Biblioteca:
    """Biblioteca de bloques; se vuelve a leer si alguien editó bloques.docx."""
    global _bib
    mtime = config.BLOQUES.stat().st_mtime
    if _bib is None or _bib[0] != mtime:
        _bib = (mtime, Biblioteca(config.BLOQUES))
    return _bib[1]


def carpeta_salida(datos: Datos | None = None) -> Path:
    if config.PRACTICA:  # lo de práctica nunca va a la carpeta real, aunque el despacho haya fijado otra
        return config.SALIDA_POR_DEFECTO
    campos = (datos.despacho if datos else libros.leer_despacho()).get("campos", {})
    otra = str(campos.get("carpeta_salida") or "").strip()
    return Path(otra) if otra else config.SALIDA_POR_DEFECTO


def _ruta_libre(carpeta: Path, nombre: str) -> Path:
    ruta = carpeta / nombre
    n = 2
    while ruta.exists():
        ruta = carpeta / f"{Path(nombre).stem} ({n}){Path(nombre).suffix}"
        n += 1
    return ruta


def vista(id_auto) -> Resultado:
    return armar(Datos.cargar(), biblioteca(), id_auto)


def resumen_autos() -> list[dict]:
    """Lista de autos con su validación rápida, para la pantalla principal."""
    datos = Datos.cargar()
    bib = biblioteca()
    salida = []
    for a in datos.autos:
        fila = {"id": Datos._id(a["id"]), "radicado": a["radicado"], "tipo": a["tipo"],
                "fecha_auto": fecha_numerica(a_fecha_segura(a["fecha_auto"])), "estado": a["estado"] or "Pendiente",
                "sustanciador": a.get("sustanciador", ""), "archivo": a.get("archivo", ""), "_fila": a["_fila"]}
        if fila["estado"] == "Pendiente":
            r = armar(datos, bib, a["id"])
            fila.update(errores=r.errores, avisos=r.avisos, nombre_archivo=r.nombre_archivo,
                        rad_corto=r.rad_corto, falta_anio=r.falta_anio)
        else:
            fila.update(errores=[], avisos=[], nombre_archivo=a.get("archivo", ""))
        salida.append(fila)
    return salida


def a_fecha_segura(v):
    try:
        return a_fecha(v)
    except ValueError:
        return None


def _parrafos(lista) -> list[tuple[str, str]]:
    salida = []
    for p in lista or []:
        rol = p.get("rol", "P") if isinstance(p, dict) else p[0]
        texto = p.get("texto", "") if isinstance(p, dict) else p[1]
        salida.append((rol if rol in ROLES else "P", str(texto)))
    return salida


def generar(id_auto, informe=None, contenido=None, forzar: bool = False) -> dict:
    """Genera el Word de un auto. Si vienen informe/contenido (editados en la vista previa), se usan
    tal cual. Devuelve {ok, archivo, ruta, errores, avisos}."""
    datos = Datos.cargar()
    r = armar(datos, biblioteca(), id_auto)
    if r.errores and not forzar:
        return {"ok": False, "id": r.id, "errores": r.errores, "avisos": r.avisos,
                "mensaje": "El auto tiene errores. Corríjalos o confirme que quiere generarlo así."}
    if not r.nombre_archivo:
        return {"ok": False, "id": r.id, "errores": r.errores or ["No se pudo armar el auto."], "avisos": r.avisos}
    libros.comprobar_escribible(config.EXPEDIENTES)  # antes de crear el Word: si el Excel está abierto, avisa
    editado = informe is not None or contenido is not None
    inf = _parrafos(informe) if informe is not None else r.informe
    cont = _parrafos(contenido) if contenido is not None else r.contenido
    if editado:
        editado = (inf != r.informe) or (cont != r.contenido)
    carpeta = carpeta_salida(datos) / Radicado(r.radicado).guiones
    ruta = _ruta_libre(carpeta, r.nombre_archivo)
    base = config.BASE_TUTELA if r.base == "tutela" else config.BASE_AUTO
    componer_docx(base, r.campos_base, inf, cont, ruta)

    ahora = datetime.now()
    fila_auto = datos.auto(r.id)
    nuevas = {"Historial": [{"fecha_hora": ahora.strftime("%d/%m/%Y %H:%M"), "id_auto": r.id, "radicado": r.radicado,
                             "tipo": r.tipo, "archivo": str(ruta), "editado": "Sí" if editado else "No",
                             "usuario": _usuario()}]}
    if r.registros:
        nuevas["Control_Términos"] = r.registros
    cambios = {"Autos": [(fila_auto["_fila"], {"estado": "Generado", "archivo": ruta.name,
                                                "generado_el": ahora.strftime("%d/%m/%Y %H:%M")})]}
    if r.resolver:
        cambios["Control_Términos"] = r.resolver
    libros.copia_de_seguridad(config.EXPEDIENTES)
    libros.escribir_varias(config.EXPEDIENTES, nuevas=nuevas, cambios=cambios)
    return {"ok": True, "id": r.id, "archivo": ruta.name, "ruta": str(ruta), "carpeta": str(ruta.parent),
            "errores": r.errores, "avisos": r.avisos, "registrados": len(r.registros), "resueltos": len(r.resolver)}


def documento_en_memoria(id_auto, informe=None, contenido=None) -> tuple[bytes, str]:
    """El Word del auto tal como quedaría, para «Ver como Word»: no se guarda en disco ni toca el Excel."""
    r = armar(Datos.cargar(), biblioteca(), id_auto)
    if not r.nombre_archivo:
        raise ValueError("No se pudo armar el auto: " + ("; ".join(r.errores) or "revise sus datos."))
    inf = _parrafos(informe) if informe is not None else r.informe
    cont = _parrafos(contenido) if contenido is not None else r.contenido
    base = config.BASE_TUTELA if r.base == "tutela" else config.BASE_AUTO
    memoria = io.BytesIO()
    componer_docx(base, r.campos_base, inf, cont, memoria)
    return memoria.getvalue(), r.nombre_archivo


def lote(ids: list, forzar: bool = False) -> list[dict]:
    salida = []
    for i in ids:
        try:
            salida.append(generar(i, forzar=forzar))
        except libros.ExcelBloqueado as e:
            salida.append({"ok": False, "id": str(i), "errores": [str(e)], "avisos": []})
            break  # los demás fallarían igual
        except Exception as e:  # que un auto no detenga el lote
            salida.append({"ok": False, "id": str(i), "errores": [f"Error inesperado: {e}"], "avisos": []})
    return salida


def _usuario() -> str:
    try:
        return getpass.getuser()
    except Exception:
        return ""


# ---------------------------------------------------------------------------- control de términos

def terminos() -> list[dict]:
    datos = Datos.cargar()
    hoy = date.today()
    salida = []
    for c in datos.control:
        venc = a_fecha_segura(c.get("vencimiento"))
        estado = c.get("estado") or "En término"
        situacion = estado
        if estado == "En término" and venc:
            situacion = "Vencido" if hoy > venc else ("Vence hoy" if hoy == venc else "En término")
        try:
            rad = Radicado(c.get("radicado")).guiones
        except ValueError:
            rad = c.get("radicado", "")
        salida.append({
            "_fila": c["_fila"], "id_auto": Datos._id(c.get("id_auto")), "radicado": rad,
            "tipo": c.get("tipo", ""), "parte": c.get("parte", ""),
            "fecha_auto": fecha_numerica(a_fecha_segura(c.get("fecha_auto"))),
            "fecha_estado": fecha_numerica(a_fecha_segura(c.get("fecha_estado"))),
            "dias": c.get("dias", ""), "vencimiento": fecha_numerica(venc), "estado": estado, "situacion": situacion,
            "fecha_subsanacion": fecha_numerica(a_fecha_segura(c.get("fecha_subsanacion"))),
            "auto_siguiente": c.get("auto_siguiente", ""), "observaciones": c.get("observaciones", ""),
            "orden": venc.isoformat() if venc else "9999",
        })
    salida.sort(key=lambda x: (x["estado"] == "Resuelto", x["orden"]))
    return salida


def alerta_terminos(filas: list[dict] | None = None) -> dict:
    """Términos vencidos (o que vencen hoy) que todavía no tienen preparado el auto siguiente."""
    filas = terminos() if filas is None else filas
    pendientes = [f for f in filas if f["estado"] == "En término" and not f["auto_siguiente"]]
    return {"vencidos": sum(f["situacion"] == "Vencido" for f in pendientes),
            "hoy": sum(f["situacion"] == "Vence hoy" for f in pendientes)}


def actualizar_termino(fila: int, cambios: dict) -> dict:
    """Cambia la fecha del estado (y recalcula el vencimiento), el estado o la fecha de subsanación."""
    datos = Datos.cargar()
    c = next((x for x in datos.control if x["_fila"] == fila), None)
    if c is None:
        raise ValueError("No se encontró ese registro en el control de términos.")
    valores = {k: v for k, v in cambios.items() if k in ("fecha_estado", "estado", "fecha_subsanacion",
                                                        "observaciones", "auto_siguiente")}
    if "fecha_estado" in valores and valores["fecha_estado"]:
        fe = a_fecha(valores["fecha_estado"])
        dias = int(float(c.get("dias") or 5))
        t = vencimiento_desde_estado(datos.despacho["calendario"], fe, dias, "Término")
        valores["vencimiento"] = t.fecha
    libros.escribir_varias(config.EXPEDIENTES, cambios={"Control_Términos": [(fila, valores)]})
    return {"ok": True}


SIGUIENTE = {
    "Inadmite demanda": {"Subsanado": ("Admite demanda", {"antecedente": "Subsanación"}),
                         "Vencido": ("Rechaza demanda", {"causal": "No subsanó"})},
    "Inadmite tutela": {"Subsanado": ("Admite tutela", {}),
                        "Vencido": ("Rechaza tutela", {"causal": "Tutela: no corrigió"})},
    "Inadmite contestación": {"Subsanado": ("Contestación de la demanda", {}),
                              "Vencido": ("Contestación de la demanda", {})},
}


def preparar_siguiente(fila: int, como: str) -> dict:
    """Crea en la hoja Autos el auto que sigue a un inadmisorio (admite o rechaza), con las fechas del
    control de términos ya puestas. como = 'Subsanado' o 'Vencido'."""
    datos = Datos.cargar()
    c = next((x for x in datos.control if x["_fila"] == fila), None)
    if c is None:
        raise ValueError("No se encontró ese registro en el control de términos.")
    tipo, extra = SIGUIENTE.get(c.get("tipo"), {}).get(como, (None, {}))
    if not tipo:
        raise ValueError("No hay un auto siguiente definido para ese registro.")
    nuevo_id = datos.siguiente_id()
    anterior = datos.auto(c.get("id_auto")) or {}
    hoy = date.today()
    try:
        cal = datos.despacho["calendario"]
        fecha_auto = hoy if cal.es_habil(hoy) else cal.siguiente_habil(hoy)
    except Exception:  # p. ej. faltan los festivos del año siguiente
        fecha_auto = hoy
    valores = {"id": nuevo_id, "estado": "Pendiente", "radicado": c.get("radicado"), "tipo": tipo,
               "fecha_auto": fecha_auto, "sustanciador": anterior.get("sustanciador", ""),
               "fecha_inadmisorio": a_fecha_segura(c.get("fecha_auto")),
               "fecha_estado_inadmisorio": a_fecha_segura(c.get("fecha_estado")),
               "fecha_escrito": a_fecha_segura(c.get("fecha_subsanacion")), **extra}
    if c.get("tipo") == "Inadmite contestación":
        valores.pop("fecha_inadmisorio")
        valores.pop("fecha_estado_inadmisorio")
        valores["observaciones"] = (f"Complete la hoja Contestaciones con el ID {nuevo_id} ({c.get('parte')}: "
                                    f"inadmitida el {fecha_numerica(a_fecha_segura(c.get('fecha_auto')))}).")
    nuevas = {"Autos": [valores]}
    # copia las filas de tutela del auto anterior para no volver a escribirlas
    if tipo.endswith("tutela"):
        filas_t = datos.de_auto(datos.tutela, c.get("id_auto"))
        if filas_t:
            t = {k: v for k, v in filas_t[-1].items() if not k.startswith("_")}
            t["id_auto"] = nuevo_id
            nuevas["Tutela"] = [t]
    libros.escribir_varias(config.EXPEDIENTES, nuevas=nuevas,
                           cambios={"Control_Términos": [(fila, {"auto_siguiente": nuevo_id})]})
    return {"ok": True, "id": nuevo_id, "tipo": tipo}


# ---------------------------------------------------------------------------- años sin festivos

def anios_pendientes() -> list[int]:
    """Años que la app necesitará pronto y cuyos festivos no se han confirmado."""
    cal = libros.leer_calendario()
    hoy = date.today()
    necesarios = {hoy.year}
    if hoy.month >= 11:
        necesarios.add(hoy.year + 1)
    return sorted(a for a in necesarios if a not in cal.anios_confirmados())

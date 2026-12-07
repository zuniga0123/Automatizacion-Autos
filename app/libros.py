"""Lectura y escritura de los libros de Excel (expedientes.xlsx y despacho.xlsx).

- Se lee por el título de la columna, no por su posición: el usuario puede reordenar columnas.
- Si el libro está abierto en Excel, leer funciona; guardar no. En ese caso se lanza ExcelBloqueado
  con un mensaje claro para que el usuario lo cierre.
"""
from __future__ import annotations

import shutil
import unicodedata
from datetime import date, datetime, time
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import VERSION, config
from .calendario import Calendario, semana_santa, sugerir_festivos, vacancia_por_defecto
from .esquema import (CATALOGO_AGREGADOS, CATALOGO_INICIAL, CATALOGO_VERSION, DESPACHO_CAMPOS, HOJAS_DESPACHO,
                      HOJAS_EXPEDIENTES, LISTAS, SUSTANCIADORES_INICIALES, Hoja)
from .textos import a_fecha

FILAS_VALIDADAS = 2000
AZUL = "1F3A68"


class ExcelBloqueado(Exception):
    def __init__(self, ruta: Path):
        self.ruta = ruta
        super().__init__(f"El archivo {ruta.name} está abierto en Excel. Ciérrelo (o guarde y ciérrelo) "
                         "y vuelva a intentarlo.")


def _norm(texto) -> str:
    texto = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return " ".join(texto.lower().split())


def comprobar_escribible(ruta: Path):
    if not ruta.exists():
        return
    try:
        with open(ruta, "r+b"):
            pass
    except PermissionError as e:
        raise ExcelBloqueado(ruta) from e


# ---------------------------------------------------------------------------- lectura

_cache: dict = {}


def _valor(v):
    if isinstance(v, datetime):
        return v.date() if v.time() == time(0, 0) else v
    if isinstance(v, str):
        return v.strip()
    if v is None:
        return ""
    return v


def leer(ruta: Path, hoja: Hoja) -> list[dict]:
    """Filas de una hoja como diccionarios {clave: valor, '_fila': n}."""
    if not ruta.exists():
        return []
    clave_cache = (str(ruta), hoja.nombre)
    mtime = ruta.stat().st_mtime
    if clave_cache in _cache and _cache[clave_cache][0] == mtime:
        return [dict(f) for f in _cache[clave_cache][1]]
    wb = load_workbook(ruta, data_only=True)
    if hoja.nombre not in wb.sheetnames:
        return []
    ws = wb[hoja.nombre]
    titulos = {_norm(c.titulo): c.clave for c in hoja.columnas}
    mapa = {}
    for celda in ws[1]:
        clave = titulos.get(_norm(celda.value))
        if clave:
            mapa[celda.column] = clave
    filas = []
    for fila in ws.iter_rows(min_row=2):
        datos = {c.clave: "" for c in hoja.columnas}
        vacia = True
        for celda in fila:
            clave = mapa.get(celda.column)
            if not clave:
                continue
            v = _valor(celda.value)
            if v != "":
                vacia = False
            datos[clave] = v
        if not vacia:
            datos["_fila"] = fila[0].row
            filas.append(datos)
    _cache[clave_cache] = (mtime, filas)
    return [dict(f) for f in filas]


def _columnas_por_clave(ws, hoja: Hoja) -> dict[str, int]:
    titulos = {_norm(c.titulo): c.clave for c in hoja.columnas}
    salida = {}
    for celda in ws[1]:
        clave = titulos.get(_norm(celda.value))
        if clave:
            salida[clave] = celda.column
    # Columnas que falten (libro antiguo): se agregan al final.
    for c in hoja.columnas:
        if c.clave not in salida:
            col = ws.max_column + 1
            ws.cell(row=1, column=col, value=c.titulo)
            salida[c.clave] = col
    return salida


def _a_celda(v, tipo: str):
    if v is None or v == "":
        return None
    if tipo == "fecha":
        try:
            f = a_fecha(v)
            return datetime(f.year, f.month, f.day) if f else None
        except ValueError:
            return str(v)
    if tipo == "numero":
        try:
            return int(v) if float(v).is_integer() else float(v)
        except (TypeError, ValueError):
            return v
    return v


def guardar_fila(ruta: Path, hoja: Hoja, valores: dict, fila: int | None = None) -> int:
    """Escribe una fila (nueva si fila es None). Devuelve el número de fila."""
    comprobar_escribible(ruta)
    wb = load_workbook(ruta)
    ws = wb[hoja.nombre]
    cols = _columnas_por_clave(ws, hoja)
    if fila is None:
        fila = _ultima_fila(ws) + 1
    for c in hoja.columnas:
        if c.clave in valores:
            celda = ws.cell(row=fila, column=cols[c.clave], value=_a_celda(valores[c.clave], c.tipo))
            if c.tipo == "fecha":
                celda.number_format = "dd/mm/yyyy"
            elif c.tipo == "hora":
                celda.number_format = "h:mm"
            if c.tipo == "largo":
                celda.alignment = Alignment(wrap_text=True, vertical="top")
    _guardar(wb, ruta)
    return fila


def escribir_varias(ruta: Path, nuevas: dict[str, list[dict]] | None = None,
                    cambios: dict[str, list[tuple[int, dict]]] | None = None):
    """Agrega y modifica filas de varias hojas (por nombre) abriendo y guardando el libro una sola vez."""
    hojas = {h.nombre: h for h in HOJAS_EXPEDIENTES + HOJAS_DESPACHO}
    comprobar_escribible(ruta)
    wb = load_workbook(ruta)
    for nombre, lista_cambios in (cambios or {}).items():
        hoja = hojas[nombre]
        ws = wb[hoja.nombre]
        cols = _columnas_por_clave(ws, hoja)
        tipos = {c.clave: c.tipo for c in hoja.columnas}
        for fila, valores in lista_cambios:
            for clave, v in valores.items():
                if clave in cols:
                    celda = ws.cell(row=fila, column=cols[clave], value=_a_celda(v, tipos[clave]))
                    if tipos[clave] == "fecha":
                        celda.number_format = "dd/mm/yyyy"
    for nombre, filas in (nuevas or {}).items():
        hoja = hojas[nombre]
        ws = wb[hoja.nombre]
        cols = _columnas_por_clave(ws, hoja)
        fila = _ultima_fila(ws)
        for valores in filas:
            fila += 1
            for c in hoja.columnas:
                if c.clave in valores:
                    celda = ws.cell(row=fila, column=cols[c.clave], value=_a_celda(valores[c.clave], c.tipo))
                    if c.tipo == "fecha":
                        celda.number_format = "dd/mm/yyyy"
                    elif c.tipo == "hora":
                        celda.number_format = "h:mm"
                    elif c.tipo == "largo":
                        celda.alignment = Alignment(wrap_text=True, vertical="top")
    _guardar(wb, ruta)


def borrar_fila(ruta: Path, hoja: Hoja, fila: int):
    comprobar_escribible(ruta)
    wb = load_workbook(ruta)
    wb[hoja.nombre].delete_rows(fila)
    _guardar(wb, ruta)


def _ultima_fila(ws) -> int:
    for r in range(ws.max_row, 1, -1):
        if any(ws.cell(row=r, column=c).value not in (None, "") for c in range(1, ws.max_column + 1)):
            return r
    return 1


def _guardar(wb, ruta: Path):
    try:
        wb.save(ruta)
    except PermissionError as e:
        raise ExcelBloqueado(ruta) from e
    _cache.clear()


# ---------------------------------------------------------------------------- creación

def _titulo_columna(ws, columna: int, c, hoja: Hoja):
    celda = ws.cell(row=1, column=columna, value=c.titulo)
    celda.font = Font(bold=True, color="FFFFFF")
    celda.fill = PatternFill("solid", fgColor="7F7F7F" if c.solo_app or hoja.solo_app else AZUL)
    celda.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    celda.border = Border(bottom=Side(style="thin", color="BFBFBF"))
    ws.column_dimensions[get_column_letter(columna)].width = c.ancho
    ayuda = c.ayuda
    if c.obligatorio:
        ayuda = ("Obligatorio. " + ayuda).strip()
    if c.solo_app:
        ayuda = ("La llena la app. " + ayuda).strip()
    if ayuda:
        com = Comment(ayuda, "Automatización de Autos")
        com.width, com.height = 300, 120
        celda.comment = com


def _estilo_encabezado(ws, hoja: Hoja):
    for i, c in enumerate(hoja.columnas, start=1):
        _titulo_columna(ws, i, c, hoja)
    ws.row_dimensions[1].height = 48
    ws.freeze_panes = "B2" if hoja.nombre in ("Autos", "Partes", "Apoderados", "Contestaciones") else "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(hoja.columnas))}1"


def _escribir_listas(wb, dinamicas: dict[str, list] | None = None) -> dict[str, str]:
    """Hoja oculta 'Listas' con una columna por lista. Devuelve {nombre: rango}.

    dinamicas: valores actuales de SUSTANCIADORES y FALENCIAS (al rehacer la hoja de un libro existente).
    """
    ws = wb["Listas"] if "Listas" in wb.sheetnames else wb.create_sheet("Listas")
    ws.delete_rows(1, ws.max_row)
    rangos = {}
    for i, (nombre, valores) in enumerate(LISTAS.items(), start=1):
        if dinamicas and nombre in dinamicas:
            valores = dinamicas[nombre]
        letra = get_column_letter(i)
        ws.cell(row=1, column=i, value=nombre)
        for j, v in enumerate(valores, start=2):
            ws.cell(row=j, column=i, value=v)
        ultimo = max(len(valores) + 1, 2) if nombre not in ("SUSTANCIADORES", "FALENCIAS") else 300
        rangos[nombre] = f"Listas!${letra}$2:${letra}${ultimo}"
    ws.sheet_state = "hidden"
    return rangos


def _validaciones(ws, hoja: Hoja, rangos: dict[str, str], posiciones: dict[str, int] | None = None):
    """Listas desplegables y fechas. posiciones: columnas de un libro existente (solo se rehacen las validaciones)."""
    nuevo = posiciones is None
    for i, c in enumerate(hoja.columnas, start=1):
        col = i if nuevo else posiciones.get(c.clave)
        if not col:
            continue
        letra = get_column_letter(col)
        rango = f"{letra}2:{letra}{FILAS_VALIDADAS}"
        dv = None
        if c.tipo in ("lista", "si_no") and c.lista:
            dv = DataValidation(type="list", formula1="=" + rangos[c.lista], allow_blank=True,
                                showErrorMessage=c.lista not in ("SUSTANCIADORES",),
                                errorTitle="Valor no permitido",
                                error="Escoja un valor de la lista desplegable.")
        elif c.tipo == "fecha":
            dv = DataValidation(type="date", operator="greaterThan", formula1="DATE(1990,1,1)", allow_blank=True,
                                showErrorMessage=True, errorTitle="Fecha",
                                error="Escriba una fecha válida (dd/mm/aaaa).")
            if nuevo:
                for r in range(2, 302):
                    ws.cell(row=r, column=col).number_format = "dd/mm/yyyy"
        elif c.tipo == "hora" and nuevo:
            for r in range(2, 302):
                ws.cell(row=r, column=col).number_format = "h:mm"
        if dv:
            dv.add(rango)
            ws.add_data_validation(dv)
        if c.tipo == "largo" and nuevo:
            for r in range(2, 302):
                ws.cell(row=r, column=col).alignment = Alignment(wrap_text=True, vertical="top")


def _es_validacion_de_la_app(dv) -> bool:
    formula = str(dv.formula1 or "")
    return "Listas!" in formula or formula == "DATE(1990,1,1)"


def _leer_listas_dinamicas(wb) -> dict[str, list]:
    """Valores actuales de SUSTANCIADORES y FALENCIAS en la hoja Listas de un libro existente."""
    salida = {}
    if "Listas" not in wb.sheetnames:
        return salida
    ws = wb["Listas"]
    for i in range(1, ws.max_column + 1):
        nombre = ws.cell(row=1, column=i).value
        if nombre in ("SUSTANCIADORES", "FALENCIAS"):
            salida[nombre] = [v for v in (ws.cell(row=r, column=i).value for r in range(2, ws.max_row + 1))
                              if v not in (None, "")]
    return salida


def _completar_columnas(ws, hoja: Hoja) -> dict[str, int]:
    """Agrega al final, con su título y ayuda, las columnas de esta versión que el libro no tiene."""
    titulos = {_norm(c.titulo): c.clave for c in hoja.columnas}
    pos = {}
    for celda in ws[1]:
        clave = titulos.get(_norm(celda.value))
        if clave:
            pos[clave] = celda.column
    ultima = max([0] + [c.column for c in ws[1] if c.value not in (None, "")])
    for c in hoja.columnas:
        if c.clave not in pos:
            ultima += 1
            _titulo_columna(ws, ultima, c, hoja)
            pos[c.clave] = ultima
    return pos


GUIA = [
    ("Cómo se usa este libro", True),
    ("1. Revise el expediente y decida qué auto corresponde.", False),
    ("2. En «Expedientes», registre el proceso una sola vez: radicado, clase de proceso y fecha de radicación "
     "(con ella la app propone el régimen: CPTSS anterior o Ley 2452 de 2025).", False),
    ("3. En «Partes», registre demandantes, demandados, accionantes, accionados, vinculados y organizaciones "
     "sindicales del proceso (una fila por cada uno). Se registran una sola vez y sirven para todos los autos.", False),
    ("4. En «Autos», agregue una fila por cada auto: ID (número único), radicado, tipo y fecha. Llene solo las "
     "columnas que su caso necesita; la app le avisa si falta algo.", False),
    ("5. Según el tipo de auto, complete las hojas relacionadas usando el mismo ID:", False),
    ("   · Inadmite demanda o tutela → «Falencias» (una fila por falencia, escogida del catálogo).", False),
    ("   · Auto sobre la contestación → «Contestaciones» (una fila por demandado).", False),
    ("   · Autos de tutela → «Tutela».", False),
    ("   · Reconocer personería → «Apoderados» (con el ID del auto que la reconoce).", False),
    ("6. Guarde y cierre este Excel, abra la app (http://localhost:8000), revise la vista previa, corrija el "
     "texto si hace falta y genere el Word. La app marca la fila como «Generado».", False),
    ("", False),
    ("Reglas", True),
    ("· Fechas como dd/mm/aaaa. Horas como 9:00 o 14:30.", False),
    ("· Los nombres de las partes deben escribirse igual en todas las hojas (la app avisa si no los encuentra).", False),
    ("· Las columnas grises las llena la app: no las modifique.", False),
    ("· Una celda en amarillo es un dato obligatorio que falta en una fila ya empezada.", False),
    ("· La hoja «Diccionario» explica cada columna: para qué sirve, si es obligatoria y qué valores admite.", False),
    ("· Puede cambiar el orden de las columnas o agregar columnas propias: la app lee por el título.", False),
    ("· Este archivo contiene datos de expedientes: no lo envíe por correo ni lo suba a internet.", False),
]

TIPOS_DATO = {"texto": "Texto", "largo": "Texto largo", "fecha": "Fecha (dd/mm/aaaa)", "hora": "Hora (9:00 o 14:30)",
              "numero": "Número", "lista": "Lista desplegable", "si_no": "Sí / No"}
LISTAS_DINAMICAS = {"SUSTANCIADORES": "Los registrados en la app: Configuración → Sustanciadores.",
                    "FALENCIAS": "El catálogo de la app: Configuración → Catálogo."}
# Obligatorias solo para ciertos tipos de auto (además de las marcadas como obligatorias en el esquema).
OBLIGATORIAS_SI = {("Autos", "causal"): ("tipo", ("Rechaza demanda", "Rechaza tutela"))}
AMARILLO = "FFF176"
MARCA_DICCIONARIO = "Diccionario de datos – versión {} de la app."


def _escribir_diccionario(wb):
    """Hoja «Diccionario»: una fila por columna de cada hoja. Se rehace en cada versión del programa."""
    if "Diccionario" in wb.sheetnames:
        del wb["Diccionario"]
    ws = wb.create_sheet("Diccionario")
    ws.sheet_properties.tabColor = "2E7D32"
    ws["A1"] = (MARCA_DICCIONARIO.format(VERSION) + " Explica cada columna de las hojas. La app rehace esta hoja "
                "cuando se actualiza: no escriba en ella.")
    ws["A1"].font = Font(bold=True, color=AZUL, size=12)
    encabezados = [("Hoja", 16), ("Columna", 34), ("¿Obligatoria?", 24), ("Tipo de dato", 20),
                   ("Valores permitidos", 60), ("Para qué sirve", 70)]
    for i, (titulo, ancho) in enumerate(encabezados, start=1):
        celda = ws.cell(row=2, column=i, value=titulo)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(i)].width = ancho
    fila = 3
    for hoja in HOJAS_EXPEDIENTES:
        valores = [hoja.nombre, "(toda la hoja)", "", "",
                   "La llena la app: no la modifique." if hoja.solo_app else "", hoja.descripcion]
        for i, v in enumerate(valores, start=1):
            ws.cell(row=fila, column=i, value=v).font = Font(bold=True)
            ws.cell(row=fila, column=i).fill = PatternFill("solid", fgColor="E8EEF6")
        fila += 1
        for c in hoja.columnas:
            if c.solo_app or hoja.solo_app:
                obligatoria = "La llena la app"
            elif c.obligatorio:
                obligatoria = "Sí"
            elif (hoja.nombre, c.clave) in OBLIGATORIAS_SI:
                obligatoria = "Si el tipo de auto es " + " o ".join(OBLIGATORIAS_SI[(hoja.nombre, c.clave)][1])
            else:
                obligatoria = ""
            permitidos = ""
            if c.lista:
                permitidos = LISTAS_DINAMICAS.get(c.lista) or " · ".join(LISTAS.get(c.lista, []))
            if c.por_defecto not in (None, ""):
                permitidos = (permitidos + " " if permitidos else "") + f"(Vacío = {c.por_defecto})"
            for i, v in enumerate([hoja.nombre, c.titulo, obligatoria, TIPOS_DATO.get(c.tipo, c.tipo),
                                   permitidos, c.ayuda], start=1):
                ws.cell(row=fila, column=i, value=v).alignment = Alignment(wrap_text=True, vertical="top")
            fila += 1
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:F{fila - 1}"


def _version_diccionario(ruta: Path) -> str:
    wb = load_workbook(ruta, read_only=True)
    try:
        if "Diccionario" not in wb.sheetnames:
            return ""
        texto = ""
        for (valor,) in wb["Diccionario"].iter_rows(max_row=1, max_col=1, values_only=True):
            texto = str(valor or "")
    finally:
        wb.close()
    prefijo = MARCA_DICCIONARIO.split("{}")[0]
    return texto[len(prefijo):].split(" ")[0] if texto.startswith(prefijo) else ""


def _es_regla_de_la_app(regla) -> bool:
    return any("COUNTA($A2:" in f and "LEN(TRIM(" in f for f in (regla.formula or []))


def _resaltar_faltantes(ws, hoja: Hoja):
    """Formato condicional: amarillo en los obligatorios vacíos de una fila que ya tiene algún dato."""
    titulos = {_norm(c.titulo): c.clave for c in hoja.columnas}
    pos = {}
    for celda in ws[1]:
        clave = titulos.get(_norm(celda.value))
        if clave:
            pos[clave] = celda.column
    # Quita las reglas que la app puso antes (columnas que se movieron); conserva las del despacho.
    conservar = ConditionalFormattingList()
    for cf in ws.conditional_formatting:
        for regla in cf.rules:
            if not _es_regla_de_la_app(regla):
                conservar.add(str(cf.sqref), regla)
                conservar.max_priority = max(conservar.max_priority, regla.priority or 0)
    ws.conditional_formatting = conservar
    if not pos:
        return
    ultima = get_column_letter(max(ws.max_column, max(pos.values())))
    relleno = PatternFill(start_color=AMARILLO, end_color=AMARILLO, fill_type="solid")
    for c in hoja.columnas:
        if c.solo_app or c.clave not in pos:
            continue
        condicion = ""
        if not c.obligatorio:
            regla = OBLIGATORIAS_SI.get((hoja.nombre, c.clave))
            if not regla or regla[0] not in pos:
                continue
            otra = get_column_letter(pos[regla[0]])
            condicion = "OR(" + ",".join(f'${otra}2="{v}"' for v in regla[1]) + "),"
        letra = get_column_letter(pos[c.clave])
        formula = f"AND(COUNTA($A2:${ultima}2)>0,{condicion}LEN(TRIM({letra}2))=0)"
        ws.conditional_formatting.add(f"{letra}2:{letra}{FILAS_VALIDADAS}",
                                      FormulaRule(formula=[formula], fill=relleno, stopIfTrue=False))


def actualizar_expedientes(ruta: Path | None = None) -> bool:
    """Tras una actualización, pone al día un libro existente sin tocar ningún dato:

    columnas nuevas (al final), listas desplegables con los valores de esta versión, hoja Diccionario y
    resaltado en amarillo. Solo una vez por versión, con copia de seguridad antes, y nunca si el libro
    está abierto en Excel (se intenta de nuevo en el próximo arranque).
    """
    ruta = ruta or config.EXPEDIENTES
    if not ruta.exists() or _version_diccionario(ruta) == VERSION:
        return False
    try:
        comprobar_escribible(ruta)
    except ExcelBloqueado:
        return False
    copia_de_seguridad(ruta)
    wb = load_workbook(ruta)
    rangos = _escribir_listas(wb, _leer_listas_dinamicas(wb))
    _escribir_diccionario(wb)
    for hoja in HOJAS_EXPEDIENTES:
        if hoja.nombre not in wb.sheetnames:
            continue
        ws = wb[hoja.nombre]
        posiciones = _completar_columnas(ws, hoja)
        if hoja.solo_app:
            continue
        ws.data_validations.dataValidation = [dv for dv in ws.data_validations.dataValidation
                                              if not _es_validacion_de_la_app(dv)]
        _validaciones(ws, hoja, rangos, posiciones)
        _resaltar_faltantes(ws, hoja)
    for nombre in ("Guía", "Diccionario", "Listas"):  # orden al final: Guía, Diccionario, Listas (oculta)
        if nombre in wb.sheetnames:
            wb.move_sheet(nombre, offset=len(wb.sheetnames))
    _guardar(wb, ruta)
    return True


def crear_expedientes(ruta: Path, falencias: list[str] | None = None, sustanciadores: list[str] | None = None):
    LISTAS["FALENCIAS"] = falencias or [f"{c} {n}" for c, _, n, *_ in CATALOGO_INICIAL if c[0] in "DT"]
    LISTAS["SUSTANCIADORES"] = sustanciadores or [i for i, _ in SUSTANCIADORES_INICIALES]
    wb = Workbook()
    guia = wb.active
    guia.title = "Guía"
    rangos = _escribir_listas(wb)
    for hoja in HOJAS_EXPEDIENTES:
        ws = wb.create_sheet(hoja.nombre)
        _estilo_encabezado(ws, hoja)
        if not hoja.solo_app:
            _validaciones(ws, hoja, rangos)
            _resaltar_faltantes(ws, hoja)
        else:
            ws.sheet_properties.tabColor = "7F7F7F"
    guia.column_dimensions["A"].width = 120
    for r, (texto, negrilla) in enumerate(GUIA, start=1):
        celda = guia.cell(row=r, column=1, value=texto)
        celda.font = Font(bold=negrilla, size=13 if negrilla else 11, color=AZUL if negrilla else "000000")
        celda.alignment = Alignment(wrap_text=True, vertical="top")
    _escribir_diccionario(wb)
    # Guía y Diccionario al final y Autos como hoja activa.
    wb.move_sheet("Guía", offset=len(wb.sheetnames))
    wb.move_sheet("Diccionario", offset=len(wb.sheetnames))
    wb.move_sheet("Listas", offset=len(wb.sheetnames))
    wb.active = wb.sheetnames.index("Autos")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _guardar(wb, ruta)


def actualizar_listas(ruta: Path, falencias: list[str], sustanciadores: list[str]) -> bool:
    """Refresca las listas dinámicas (catálogo y sustanciadores). Devuelve False si el Excel está abierto."""
    try:
        comprobar_escribible(ruta)
    except ExcelBloqueado:
        return False
    wb = load_workbook(ruta)
    if "Listas" not in wb.sheetnames:
        return False
    ws = wb["Listas"]
    cambios = False
    for i in range(1, ws.max_column + 1):
        nombre = ws.cell(row=1, column=i).value
        valores = {"FALENCIAS": falencias, "SUSTANCIADORES": sustanciadores}.get(nombre)
        if valores is None:
            continue
        actuales = [ws.cell(row=r, column=i).value for r in range(2, 2 + len(valores))]
        if actuales != valores or ws.cell(row=2 + len(valores), column=i).value:
            cambios = True
            for r in range(2, 301):
                ws.cell(row=r, column=i, value=None)
            for r, v in enumerate(valores, start=2):
                ws.cell(row=r, column=i, value=v)
    if cambios:
        _guardar(wb, ruta)
    return True


def crear_despacho(ruta: Path, anios_confirmados=range(2023, 2027)):
    wb = Workbook()
    wb.remove(wb.active)
    rangos = None
    for hoja in HOJAS_DESPACHO:
        ws = wb.create_sheet(hoja.nombre)
        _estilo_encabezado(ws, hoja)
    rangos = _escribir_listas(wb)
    for hoja in HOJAS_DESPACHO:
        if hoja.nombre != "Despacho":
            _validaciones(wb[hoja.nombre], hoja, rangos)
    ws = wb["Despacho"]
    for r, (clave, valor, ayuda) in enumerate(DESPACHO_CAMPOS, start=2):
        ws.cell(row=r, column=1, value=clave)
        ws.cell(row=r, column=2, value=valor)
        ws.cell(row=r, column=3, value=ayuda).font = Font(italic=True, color="595959")
    _fila_version_catalogo(ws, len(DESPACHO_CAMPOS) + 2)
    ws = wb["Sustanciadores"]
    for r, (ini, nombre) in enumerate(SUSTANCIADORES_INICIALES, start=2):
        ws.cell(row=r, column=1, value=ini)
        ws.cell(row=r, column=2, value=nombre)
        ws.cell(row=r, column=3, value="Sí")
    ws = wb["Catálogo"]
    for r, fila in enumerate(CATALOGO_INICIAL, start=2):
        for c, v in enumerate(fila, start=1):
            celda = ws.cell(row=r, column=c, value=v)
            celda.alignment = Alignment(wrap_text=True, vertical="top")
    wsf, wsc = wb["Festivos"], wb["Calendario"]
    fila_f = 2
    for i, anio in enumerate(anios_confirmados, start=2):
        for d, nombre in sugerir_festivos(anio):
            wsf.cell(row=fila_f, column=1, value=datetime(d.year, d.month, d.day)).number_format = "dd/mm/yyyy"
            wsf.cell(row=fila_f, column=2, value=nombre)
            fila_f += 1
        _fila_calendario(wsc, i, anio, "Sí")
    wb.move_sheet("Listas", offset=len(wb.sheetnames))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _guardar(wb, ruta)


def _fila_calendario(ws, fila: int, anio: int, confirmados: str, obs: str = ""):
    v_ini, v_fin = vacancia_por_defecto(anio)
    s_ini, s_fin = semana_santa(anio)
    valores = [anio, confirmados, v_ini, v_fin, s_ini, s_fin, obs]
    for c, v in enumerate(valores, start=1):
        if isinstance(v, date):
            v = datetime(v.year, v.month, v.day)
        celda = ws.cell(row=fila, column=c, value=v)
        if isinstance(v, datetime):
            celda.number_format = "dd/mm/yyyy"


def asegurar_libros():
    """Crea los libros si no existen (primera ejecución) y completa el catálogo tras una actualización."""
    if not config.DESPACHO.exists():
        crear_despacho(config.DESPACHO)
    else:
        agregados = completar_catalogo()
        if agregados:
            print("Catálogo: se agregaron los códigos de esta versión:", ", ".join(agregados))
    if not config.EXPEDIENTES.exists():
        crear_expedientes(config.EXPEDIENTES)
    elif actualizar_expedientes():
        print("Excel de expedientes: se actualizaron la hoja Diccionario y el resaltado de datos faltantes "
              "(copia de seguridad en datos/copias).")


def _fila_version_catalogo(ws, fila: int):
    ws.cell(row=fila, column=1, value="version_catalogo")
    ws.cell(row=fila, column=2, value=CATALOGO_VERSION)
    ws.cell(row=fila, column=3, value="La llena la app: versión del catálogo de fábrica ya incorporada. "
                                      "No la modifique.").font = Font(italic=True, color="595959")


def completar_catalogo() -> list[str]:
    """Agrega al Catálogo de un despacho.xlsx existente los códigos de fábrica de versiones posteriores a la anotada.

    Cada versión se incorpora una sola vez: un código que el despacho borró a propósito no vuelve a aparecer, y
    un código que ya existe (aunque el despacho haya cambiado su texto) no se toca.
    """
    wb = load_workbook(config.DESPACHO)
    ws = wb["Despacho"]
    fila_v, actual = None, 1
    for r in range(2, ws.max_row + 1):
        if str(ws.cell(row=r, column=1).value or "").strip() == "version_catalogo":
            fila_v = r
            try:
                actual = int(float(ws.cell(row=r, column=2).value))
            except (TypeError, ValueError):
                actual = 1
    if actual >= CATALOGO_VERSION or "Catálogo" not in wb.sheetnames:
        return []
    try:
        comprobar_escribible(config.DESPACHO)
    except ExcelBloqueado:
        return []  # el libro está abierto en Excel: se intenta en el próximo arranque
    copia_de_seguridad(config.DESPACHO)
    hoja_cat = next(h for h in HOJAS_DESPACHO if h.nombre == "Catálogo")
    wsc = wb["Catálogo"]
    cols = _columnas_por_clave(wsc, hoja_cat)
    existentes = {str(wsc.cell(row=r, column=cols["codigo"]).value or "").strip().upper()
                  for r in range(2, wsc.max_row + 1)}
    por_codigo = {fila[0]: fila for fila in CATALOGO_INICIAL}
    claves = [c.clave for c in hoja_cat.columnas]  # mismo orden que las tuplas de CATALOGO_INICIAL
    agregados = []
    fila = _ultima_fila(wsc) + 1
    for version in sorted(v for v in CATALOGO_AGREGADOS if v > actual):
        for codigo in CATALOGO_AGREGADOS[version]:
            if codigo in existentes or codigo not in por_codigo:
                continue
            for clave, valor in zip(claves, por_codigo[codigo]):
                celda = wsc.cell(row=fila, column=cols[clave], value=valor)
                celda.alignment = Alignment(wrap_text=True, vertical="top")
            fila += 1
            agregados.append(codigo)
    if fila_v is None:
        _fila_version_catalogo(ws, _ultima_fila(ws) + 1)
    else:
        ws.cell(row=fila_v, column=2, value=CATALOGO_VERSION)
    _guardar(wb, config.DESPACHO)
    return agregados


# ---------------------------------------------------------------------------- despacho

def leer_despacho() -> dict:
    hojas = {h.nombre: h for h in HOJAS_DESPACHO}
    campos = {clave: valor for clave, valor, _ in DESPACHO_CAMPOS}
    for f in leer(config.DESPACHO, hojas["Despacho"]):
        if f["campo"]:
            campos[str(f["campo"]).strip()] = f["valor"] if f["valor"] != "" else campos.get(f["campo"], "")
    sustanciadores = [f for f in leer(config.DESPACHO, hojas["Sustanciadores"])
                      if f["iniciales"] and str(f["activo"] or "Sí").startswith("S")]
    catalogo = {str(f["codigo"]).strip().upper(): f for f in leer(config.DESPACHO, hojas["Catálogo"]) if f["codigo"]}
    return {"campos": campos, "sustanciadores": sustanciadores, "catalogo": catalogo,
            "calendario": leer_calendario()}


def leer_calendario() -> Calendario:
    hojas = {h.nombre: h for h in HOJAS_DESPACHO}
    cal = Calendario()
    confirmados = set()
    for f in leer(config.DESPACHO, hojas["Calendario"]):
        try:
            anio = int(f["anio"])
        except (TypeError, ValueError):
            continue
        if str(f["confirmados"]).startswith("S"):
            confirmados.add(anio)
        vi, vf = a_fecha(f["vacancia_inicio"]), a_fecha(f["vacancia_fin"])
        if vi and vf:
            cal.vacancias[anio] = (vi, vf)
        si, sf = a_fecha(f["santa_inicio"]), a_fecha(f["santa_fin"])
        if si and sf:
            cal.semanas_santas[anio] = (si, sf)
    for anio in confirmados:
        cal.festivos[anio] = {}
    for f in leer(config.DESPACHO, hojas["Festivos"]):
        d = a_fecha(f["fecha"])
        if d and d.year in confirmados:
            cal.festivos[d.year][d] = f["descripcion"] or "festivo"
    for f in leer(config.DESPACHO, hojas["Cierres"]):
        d1 = a_fecha(f["desde"])
        if d1:
            cal.cierres.append((d1, a_fecha(f["hasta"]) or d1, f["motivo"]))
    return cal


def registrar_anio(anio: int, festivos: list[tuple[date, str]], vacancia: tuple[date, date] | None = None,
                   santa: tuple[date, date] | None = None):
    """Reemplaza los festivos del año, marca el año como confirmado y guarda vacancia y Semana Santa."""
    comprobar_escribible(config.DESPACHO)
    wb = load_workbook(config.DESPACHO)
    wsf = wb["Festivos"]
    for r in range(wsf.max_row, 1, -1):
        d = a_fecha(_valor(wsf.cell(row=r, column=1).value)) if wsf.cell(row=r, column=1).value else None
        if d and d.year == anio:
            wsf.delete_rows(r)
    fila = _ultima_fila(wsf) + 1
    for d, nombre in sorted(festivos):
        wsf.cell(row=fila, column=1, value=datetime(d.year, d.month, d.day)).number_format = "dd/mm/yyyy"
        wsf.cell(row=fila, column=2, value=nombre)
        fila += 1
    wsc = wb["Calendario"]
    fila_c = None
    for r in range(2, wsc.max_row + 1):
        if str(wsc.cell(row=r, column=1).value or "").strip() == str(anio):
            fila_c = r
    if fila_c is None:
        fila_c = _ultima_fila(wsc) + 1
    _fila_calendario(wsc, fila_c, anio, "Sí")
    for col, rango in ((3, vacancia), (5, santa)):
        if rango:
            for k, d in enumerate(rango):
                wsc.cell(row=fila_c, column=col + k, value=datetime(d.year, d.month, d.day)).number_format = "dd/mm/yyyy"
    _guardar(wb, config.DESPACHO)


def guardar_campo_despacho(clave: str, valor):
    comprobar_escribible(config.DESPACHO)
    wb = load_workbook(config.DESPACHO)
    ws = wb["Despacho"]
    for r in range(2, ws.max_row + 1):
        if str(ws.cell(row=r, column=1).value or "").strip() == clave:
            ws.cell(row=r, column=2, value=valor)
            break
    else:
        r = _ultima_fila(ws) + 1
        ws.cell(row=r, column=1, value=clave)
        ws.cell(row=r, column=2, value=valor)
    _guardar(wb, config.DESPACHO)


def copia_de_seguridad(ruta: Path):
    """Copia diaria del libro antes de escribir en él (en datos/copias)."""
    if not ruta.exists():
        return
    destino = ruta.parent / "copias" / f"{ruta.stem}_{date.today():%Y%m%d}{ruta.suffix}"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ruta, destino)

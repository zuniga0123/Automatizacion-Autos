"""Genera las plantillas de fábrica: bloques.docx, base_auto.docx y base_tutela.docx.

Uso: python -m app.fabrica.crear_plantillas [--forzar]
Sin --forzar, no reemplaza plantillas que ya existan (pueden tener cambios del despacho).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor

from .. import VERSION, config
from ..motor import ROLES
from .bloques_fuente import BLOQUES

FUENTE = "Georgia"
GRIS = RGBColor(0x59, 0x59, 0x59)
AZUL = RGBColor(0x1F, 0x3A, 0x68)


# ---------------------------------------------------------------------------- estilos

def _fuente(estilo, tam=12, negrilla=None, cursiva=None, color=None, nombre=FUENTE):
    f = estilo.font
    f.name = nombre
    f.size = Pt(tam)
    if negrilla is not None:
        f.bold = negrilla
    if cursiva is not None:
        f.italic = cursiva
    if color is not None:
        f.color.rgb = color
    rpr = estilo.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for atributo in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(atributo), nombre)


def _estilo_parrafo(doc, nombre, alineacion=WD_ALIGN_PARAGRAPH.JUSTIFY, despues=12, antes=0, negrilla=False,
                    cursiva=False, tam=12, sangria_izq=None, sangria_der=None, primera=None, color=None):
    estilos = doc.styles
    try:
        e = estilos[nombre]
    except KeyError:
        e = estilos.add_style(nombre, WD_STYLE_TYPE.PARAGRAPH)
    e.base_style = estilos["Normal"]
    e.quick_style = True
    _fuente(e, tam, negrilla, cursiva, color)
    pf = e.paragraph_format
    pf.alignment = alineacion
    pf.space_after = Pt(despues)
    pf.space_before = Pt(antes)
    pf.line_spacing = 1.0
    if sangria_izq is not None:
        pf.left_indent = Cm(sangria_izq)
    if sangria_der is not None:
        pf.right_indent = Cm(sangria_der)
    if primera is not None:
        pf.first_line_indent = Cm(primera)
    return e


def definir_estilos(doc):
    normal = doc.styles["Normal"]
    _fuente(normal, 12)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    _estilo_parrafo(doc, ROLES["P"], J, 12)
    _estilo_parrafo(doc, ROLES["O"], J, 12)  # la negrilla (ordinal, verbo, nombres) la pone la app
    _estilo_parrafo(doc, ROLES["N"], J, 12, negrilla=True)
    _estilo_parrafo(doc, ROLES["C"], C, 0, negrilla=True)
    _estilo_parrafo(doc, ROLES["I"], L, 0)
    _estilo_parrafo(doc, ROLES["Q"], J, 6, tam=11, sangria_izq=1.25, sangria_der=1.25)
    _estilo_parrafo(doc, ROLES["L"], J, 8, sangria_izq=1.0, primera=-0.6)
    _estilo_parrafo(doc, ROLES["T"], C, 12, antes=6, negrilla=True)
    _estilo_parrafo(doc, ROLES["E"], L, 0)
    _estilo_parrafo(doc, "Auto Membrete", C, 0, negrilla=True, tam=10)


def _pagina_oficio(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Emu(7772400), Emu(12801600)  # oficio 8,5 x 14"
    s.left_margin = s.right_margin = Emu(900430)
    s.top_margin = Emu(720090)
    s.bottom_margin = Emu(900430)
    s.header_distance = Cm(1.0)
    s.footer_distance = Cm(1.0)


def _parrafo(doc_o_celda, texto="", estilo=None, tam=None, negrilla=None, cursiva=None, color=None,
             alineacion=None):
    p = doc_o_celda.add_paragraph(style=estilo) if estilo else doc_o_celda.add_paragraph()
    if texto:
        r = p.add_run(texto)
        if tam:
            r.font.size = Pt(tam)
        if negrilla is not None:
            r.bold = negrilla
        if cursiva is not None:
            r.italic = cursiva
        if color is not None:
            r.font.color.rgb = color
    if alineacion is not None:
        p.alignment = alineacion
    return p


def imagen_de(nombre: str) -> Path | None:
    """plantillas/imagenes/<nombre>.png, .jpg o .jpeg (la primera que exista)."""
    for ext in (".png", ".jpg", ".jpeg"):
        ruta = config.IMAGENES / f"{nombre}{ext}"
        if ruta.exists():
            return ruta
    return None


def _imagen(doc, nombre: str, ancho_cm: float, respaldo: str):
    p = doc.add_paragraph(style=ROLES["C"])
    ruta = imagen_de(nombre)
    if ruta:
        p.add_run().add_picture(str(ruta), width=Cm(ancho_cm))
    else:
        p.add_run(respaldo)
    return p


def _borde_tabla(tabla):
    tbl = tabla._tbl
    tblPr = tbl.tblPr
    bordes = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{lado}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:color"), "000000")
        bordes.append(b)
    tblPr.append(bordes)


# ---------------------------------------------------------------------------- bases

def _parrafo_final_minimo(doc):
    """Word exige un párrafo después de la tabla final; se deja de 1 punto para que no cree una página
    en blanco cuando la constancia queda al pie."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(1)
    rpr = OxmlElement("w:rPr")  # letra de la marca de párrafo: 1 punto
    p._p.get_or_add_pPr().append(rpr)
    tam = OxmlElement("w:sz")
    tam.set(qn("w:val"), "2")
    rpr.append(tam)


def crear_base(ruta: Path, tutela: bool):
    doc = Document()
    _pagina_oficio(doc)
    definir_estilos(doc)
    sec = doc.sections[0]
    enc = sec.header.paragraphs[0]
    enc.text = ""
    r = enc.add_run("Exp. {{RAD_EXP}}")
    r.font.size = Pt(10)
    r.font.name = FUENTE
    pie = sec.footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = pie.add_run("Correo {{CORREO}}")
    r.font.size = Pt(9)
    r.font.name = FUENTE

    _imagen(doc, "logo", 8.0, "[logo del membrete: plantillas/imagenes/logo.png]")
    _parrafo(doc, "{{JUZGADO}}", ROLES["C"])
    _parrafo(doc, "{{DIRECCION}}", "Auto Membrete")
    _parrafo(doc, "{{LINEA_ESTADOS}}", "Auto Membrete")
    _parrafo(doc, "", ROLES["E"])
    _parrafo(doc, "[[INFORME]]")
    _parrafo(doc, "", ROLES["E"])
    _parrafo(doc, "REPÚBLICA DE COLOMBIA", ROLES["C"])
    _parrafo(doc, "RAMA JUDICIAL", ROLES["C"])
    _imagen(doc, "escudo", 2.6, "[escudo: plantillas/imagenes/escudo.png]")
    _parrafo(doc, "{{JUZGADO}}", ROLES["C"])
    _parrafo(doc, "", ROLES["E"])
    _parrafo(doc, "AUTO", ROLES["C"])
    _parrafo(doc, "", ROLES["E"])
    _parrafo(doc, "{{CIUDAD}}, {{FECHA_AUTO}}.", ROLES["I"])
    _parrafo(doc, "", ROLES["E"])
    _parrafo(doc, "[[CONTENIDO]]")
    _parrafo(doc, "", ROLES["E"])

    tabla = doc.add_table(rows=1, cols=1)
    tabla.alignment = WD_TABLE_ALIGNMENT.LEFT
    _borde_tabla(tabla)
    celda = tabla.cell(0, 0)
    celda.width = Cm(9.5)
    celda.paragraphs[0].text = ""
    if tutela:
        lineas = [("{{JUZGADO_CORTO}}", True), ("La anterior providencia se notifica por anotación en Estado "
                  "Electrónico N. ________ de fecha ____________________", False), ("", False),
                  ("{{CARGO_SECRETARIO}} _______________________________", False), ("{{SECRETARIO}}", True)]
    else:
        lineas = [("{{JUZGADO}}", True), ("", False), ("Hoy ____________________________", False),
                  ("Se notifica el auto anterior por anotación en el estado No. ________", False), ("", False),
                  ("", False), ("{{SECRETARIO}}", True), ("{{CARGO_SECRETARIO}}", False)]
    primero = True
    for texto, negrilla in lineas:
        p = celda.paragraphs[0] if primero else celda.add_paragraph()
        primero = False
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if texto:
            r = p.add_run(texto)
            r.bold = negrilla
            r.font.size = Pt(10)
    _parrafo_final_minimo(doc)
    doc.core_properties.title = "Plantilla base de autos" + (" de tutela" if tutela else "")
    doc.core_properties.author = "Automatización de Autos"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(ruta))


# ---------------------------------------------------------------------------- biblioteca de bloques

GUIA = [
    "Esta es la biblioteca de bloques con la que la app arma los autos. Puede corregir aquí cualquier texto: "
    "la app usa este archivo cada vez que genera un auto.",
    "Cómo está organizada: cada bloque empieza con un título (estilo «Título 1»), que es su nombre: no lo "
    "cambie. Debajo, en gris, una nota que explica para qué sirve (las notas no salen en el auto). Luego el "
    "texto del bloque.",
    "El estilo de cada párrafo define cómo sale en el auto: «Auto Párrafo» (normal justificado), «Auto "
    "Ordinal» (ordinal del resuelve: la app pone en negrilla el ordinal, el verbo y los nombres en mayúsculas, "
    "salvo que usted marque negrillas a mano en el bloque), «Auto Negrilla», «Auto Centrado», «Auto Izquierda», "
    "«Auto Cita», «Auto Lista», «Auto Título» y «Auto Vacío» (renglón en blanco). Para cambiar la letra o el "
    "espaciado de todos los autos, modifique el estilo (en las plantillas base también).",
    "Los datos van entre llaves dobles, por ejemplo {{ rad.guiones }} o {{ demandados.texto }}. Las "
    "condiciones van entre {% %}, por ejemplo {% if nuevo %} … {% else %} … {% endif %}: «nuevo» es verdadero "
    "cuando el expediente sigue la Ley 2452 de 2025. No borre las llaves ni cambie lo que hay dentro, salvo "
    "que sepa lo que hace; si algo falla, la app le dice en qué bloque está el error.",
    "{{ORD}} se reemplaza por PRIMERO, SEGUNDO… según el orden final del resuelve.",
    "Si se equivoca, en la app (Configuración) puede restaurar las plantillas de fábrica; antes de "
    "hacerlo se guarda una copia de las suyas.",
    "Campos más usados: rad.guiones (099-2024-00999-00) · rad.espacios · rad.completo · clase.demanda "
    "(DEMANDA ORDINARIA LABORAL DE PRIMERA INSTANCIA) · clase.proceso (Proceso Ordinario) · demandantes.texto "
    "· demandados.texto · demandados.a_texto (a la sociedad X y al señor Y) · demandados.NOMBRES · "
    "f(fecha) → 3 de octubre de 2025 · fl(fecha) → tres (3) de octubre de dos mil veinticinco (2025) · "
    "FL(fecha) → en mayúsculas · hl(hora) → ONCE DE LA MAÑANA (11:00 A.M.) · cant(5, 'día') → cinco (5) días "
    "· g(persona, 'notificado') → notificado/notificada/notificados/notificadas · CPT → «del C.P.T. y de la "
    "S.S.» · LEY2452 → «del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)» · "
    "auto.<columna del Excel> (por ejemplo auto.fecha_inadmisorio).",
]


def crear_bloques(ruta: Path):
    doc = Document()
    _pagina_oficio(doc)
    definir_estilos(doc)
    nota = _estilo_parrafo(doc, "Nota", WD_ALIGN_PARAGRAPH.LEFT, 6, cursiva=True, tam=9, color=GRIS)
    nota.font.name = "Calibri"
    h1 = doc.styles["Heading 1"]
    _fuente(h1, 13, True, False, AZUL, "Calibri")
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(4)
    h1.paragraph_format.keep_with_next = True
    titulo = doc.styles["Title"]
    _fuente(titulo, 20, True, False, AZUL, "Calibri")
    control = _estilo_parrafo(doc, "Auto Control", WD_ALIGN_PARAGRAPH.LEFT, 2, tam=9, color=RGBColor(0x80, 0x80, 0x80))
    control.font.name = "Consolas"

    doc.add_paragraph("Biblioteca de bloques de los autos", style="Title")
    for texto in GUIA:
        doc.add_paragraph(texto, style="Nota")
    doc.add_paragraph(f"Versión de fábrica generada el {datetime.now():%d/%m/%Y}.", style="Nota")

    for nombre, descripcion, fuente in BLOQUES:
        _escribir_bloque(doc, nombre, descripcion, fuente)
    doc.core_properties.title = "Biblioteca de bloques"
    doc.core_properties.author = "Automatización de Autos"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(ruta))


def _escribir_bloque(doc, nombre: str, descripcion: str, fuente: str):
    doc.add_paragraph(nombre, style="Heading 1")
    doc.add_paragraph(descripcion, style="Nota")
    for linea in fuente.strip("\n").split("\n"):
        if not linea.strip():
            continue
        if linea.lstrip().startswith("{%"):
            doc.add_paragraph(linea.strip(), style="Auto Control")
            continue
        rol, _, texto = linea.partition("|")
        p = doc.add_paragraph(style=ROLES[rol])
        if texto:
            p.add_run(texto)


def agregar_bloques_nuevos(ruta: Path) -> list[str]:
    """En un bloques.docx que el despacho modificó: agrega al final los bloques de fábrica que le faltan.

    No toca ningún bloque existente. Así los textos nuevos de una versión quedan a la vista y editables.
    """
    from ..motor import Biblioteca
    if not ruta.exists():
        return []
    existentes = set(Biblioteca(ruta).fuentes)
    faltan = [b for b in BLOQUES if b[0].upper() not in existentes]
    if not faltan:
        return []
    doc = Document(str(ruta))
    estilos = {s.name for s in doc.styles}
    if not {"Heading 1", "Nota", "Auto Control"} <= estilos or not set(ROLES.values()) <= estilos:
        return []  # el despacho cambió los estilos: la app sigue usando el texto de fábrica sin tocar el Word
    doc.add_paragraph(f"Bloques agregados por la versión {VERSION} ({datetime.now():%d/%m/%Y})", style="Nota")
    for nombre, descripcion, fuente in faltan:
        _escribir_bloque(doc, nombre, descripcion, fuente)
    doc.save(str(ruta))
    return [b[0] for b in faltan]


def _fabricas():
    return ((config.BLOQUES, crear_bloques), (config.BASE_AUTO, lambda r: crear_base(r, False)),
            (config.BASE_TUTELA, lambda r: crear_base(r, True)))


def crear_bases():
    """Vuelve a crear solo las dos plantillas base (p. ej. al cambiar el logo), con copia previa."""
    respaldar()
    crear_base(config.BASE_AUTO, False)
    crear_base(config.BASE_TUTELA, True)
    _anotar([config.BASE_AUTO, config.BASE_TUTELA])


def crear_todo(forzar: bool = False) -> list[str]:
    hechos = []
    if forzar:
        respaldar()
    for ruta, fn in _fabricas():
        if forzar or not ruta.exists():
            fn(ruta)
            hechos.append(ruta)
    _anotar(hechos)
    return [r.name for r in hechos]


# ---------------------------------------------------------------------------- actualizaciones
# Cada plantilla creada por la app queda anotada con la versión del programa que la hizo y su huella.
# Al actualizar el programa, las que el despacho no ha tocado se renuevan solas (con copia previa);
# las que el despacho modificó se conservan y solo se avisa.

def _huella_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def huella_programa() -> str:
    h = hashlib.sha256()
    for archivo in (Path(__file__), Path(__file__).with_name("bloques_fuente.py")):
        h.update(archivo.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def _leer_registro() -> dict:
    try:
        return json.loads(config.HUELLAS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _anotar(rutas: list[Path]):
    if not rutas:
        return
    registro = _leer_registro()
    programa = huella_programa()
    for ruta in rutas:
        registro[ruta.name] = {"programa": programa, "archivo": _huella_archivo(ruta)}
    config.HUELLAS.write_text(json.dumps(registro, indent=1), encoding="utf-8")


def renovar_plantillas() -> tuple[list[str], list[str]]:
    """Tras actualizar el programa: renueva las plantillas no modificadas.

    Devuelve (renovadas, conservadas). Una plantilla sin anotación (de una versión anterior a este
    registro) se trata como modificada: nunca se reemplaza algo que el despacho pudo haber editado.
    """
    registro = _leer_registro()
    programa = huella_programa()
    renovar, conservar = [], []
    for ruta, fn in _fabricas():
        nota = registro.get(ruta.name)
        if not ruta.exists() or (nota and nota.get("programa") == programa):
            continue
        if nota and nota.get("archivo") == _huella_archivo(ruta):
            renovar.append((ruta, fn))
        else:
            conservar.append(ruta.name)
    if renovar or config.BLOQUES.name in conservar:
        respaldar()
    for ruta, fn in renovar:
        fn(ruta)
    _anotar([r for r, _ in renovar])
    if config.BLOQUES.name in conservar:
        agregados = agregar_bloques_nuevos(config.BLOQUES)
        if agregados:
            conservar[conservar.index(config.BLOQUES.name)] += f" (se le agregaron al final los bloques nuevos: " \
                                                               f"{', '.join(agregados)})"
    return [r.name for r, _ in renovar], conservar


def respaldar() -> Path | None:
    existentes = [r for r in (config.BLOQUES, config.BASE_AUTO, config.BASE_TUTELA) if r.exists()]
    if not existentes:
        return None
    destino = config.PLANTILLAS / "copias" / datetime.now().strftime("%Y%m%d_%H%M%S")
    destino.mkdir(parents=True, exist_ok=True)
    for r in existentes:
        shutil.copy2(r, destino / r.name)
    return destino


if __name__ == "__main__":
    print("Plantillas creadas:", crear_todo("--forzar" in sys.argv) or "ninguna (ya existían)")

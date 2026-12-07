"""Motor de plantillas.

1. plantillas/bloques.docx es la biblioteca de bloques, editable en Word:
   - Un párrafo con estilo «Título 1» (Heading 1) abre un bloque; su texto es el nombre del bloque.
   - El estilo de cada párrafo dice su papel en el auto (párrafo, ordinal, negrilla, centrado…).
   - Los párrafos con estilo «Nota» son explicaciones: no salen en el auto.
   - Los campos van entre {{ }} y las condiciones entre {% %} (sintaxis Jinja).
   - La negrilla que se ponga a mano dentro de un párrafo se conserva.
2. plantillas/base_auto.docx y base_tutela.docx traen membrete, encabezado, pie y constancia de
   estado. Tienen los marcadores [[INFORME]] y [[CONTENIDO]] donde se insertan los bloques.
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from jinja2 import ChainableUndefined, Environment, TemplateSyntaxError

ROLES = {
    "P": "Auto Párrafo",
    "O": "Auto Ordinal",
    "N": "Auto Negrilla",
    "C": "Auto Centrado",
    "I": "Auto Izquierda",
    "Q": "Auto Cita",
    "L": "Auto Lista",
    "T": "Auto Título",
    "E": "Auto Vacío",
}
ESTILO_A_ROL = {v.lower(): k for k, v in ROLES.items()}
ESTILOS_NOTA = {"nota", "heading 2", "título 2", "titulo 2", "title", "título", "titulo", "auto ejemplo"}
ESTILOS_BLOQUE = {"heading 1", "título 1", "titulo 1"}
MARCA_ORD = "§ORD§"
SALTO = "⏎"  # ⏎: separa párrafos cuando un dato trae varias líneas

_RE_SOLO_ETIQUETA = re.compile(r"^\s*(\{%-?.*?-?%\}\s*)+$")
_RE_ETIQUETA = re.compile(r"(\{\{.*?\}\}|\{%.*?%\})", re.S)


class Falta(ChainableUndefined):
    """Un dato que no existe se muestra como «¿dato?» en lugar de romper el auto."""

    def __str__(self):
        # «{{ 'x' if condición }}» sin else: si la condición es falsa no se escribe nada.
        if self._undefined_name is None and "inline if" in str(self._undefined_hint or ""):
            return ""
        nombre = self._undefined_name or "dato"
        return f"«¿{nombre}?»"

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0


class ErrorPlantilla(Exception):
    pass


def _finalizar(valor):
    if isinstance(valor, str):
        return valor.replace("\r\n", "\n").replace("\n", SALTO)
    return valor


def entorno() -> Environment:
    env = Environment(trim_blocks=True, lstrip_blocks=True, undefined=Falta, finalize=_finalizar,
                      autoescape=False, keep_trailing_newline=False)
    env.filters["capfirst"] = lambda s: (str(s)[:1].upper() + str(s)[1:]) if s else s
    return env


def _texto_parrafo(p) -> str:
    """Texto del párrafo con la negrilla manual marcada como **…**."""
    segmentos: list[list] = []
    for run in p.runs:
        t = run.text
        if not t:
            continue
        negrilla = bool(run.bold)
        if segmentos and segmentos[-1][1] == negrilla:
            segmentos[-1][0] += t
        else:
            segmentos.append([t, negrilla])
    estilo_negrilla = bool(p.style is not None and p.style.font is not None and p.style.font.bold)
    salida = ""
    for t, negrilla in segmentos:
        if negrilla and not estilo_negrilla and t.strip():
            izq = len(t) - len(t.lstrip())
            der = len(t) - len(t.rstrip())
            salida += t[:izq] + "**" + t.strip() + "**" + (t[len(t) - der:] if der else "")
        else:
            salida += t
    return salida


def _limpiar_etiquetas(texto: str) -> str:
    """Dentro de {{ }} y {% %}: quita marcas de negrilla y comillas tipográficas que pone Word."""
    def arreglar(m):
        s = m.group(0).replace("**", "")
        for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), (" ", " ")):
            s = s.replace(a, b)
        return s
    return _RE_ETIQUETA.sub(arreglar, texto)


class Biblioteca:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        self.env = entorno()
        self.fuentes: dict[str, str] = {}
        self.descripciones: dict[str, list[str]] = {}
        self._plantillas = {}
        self._cargar()

    def _cargar(self):
        doc = Document(str(self.ruta))
        actual = None
        lineas: list[str] = []

        def cerrar():
            if actual:
                self.fuentes[actual] = "\n".join(lineas)

        for p in doc.paragraphs:
            estilo = (p.style.name if p.style is not None else "").strip().lower()
            texto = p.text
            if estilo in ESTILOS_BLOQUE:
                cerrar()
                actual = texto.strip().upper()
                lineas = []
                self.descripciones[actual] = []
                continue
            if actual is None:
                continue
            if estilo in ESTILOS_NOTA:
                self.descripciones[actual].append(texto)
                continue
            contenido = _limpiar_etiquetas(_texto_parrafo(p))
            if _RE_SOLO_ETIQUETA.match(contenido):
                lineas.append(contenido.strip())
                continue
            rol = ESTILO_A_ROL.get(estilo, "P")
            if not contenido.strip() and rol != "E":
                continue
            lineas.append(f"{rol}|{contenido}")
        cerrar()

    def existe(self, nombre: str) -> bool:
        return nombre.upper() in self.fuentes

    def _plantilla(self, nombre: str):
        nombre = nombre.upper()
        if nombre not in self.fuentes:
            # Bloque nuevo de una versión posterior y bloques.docx editado por el despacho (no se renovó):
            # se usa el texto de fábrica para no romper el auto.
            from .fabrica.bloques_fuente import BLOQUES
            fabrica = {n: t.strip("\n") for n, _, t in BLOQUES}
            if nombre not in fabrica:
                raise ErrorPlantilla(f"La biblioteca de bloques no tiene el bloque «{nombre}». "
                                     "Revise plantillas/bloques.docx o restaure la de fábrica.")
            self.fuentes[nombre] = fabrica[nombre]
        if nombre not in self._plantillas:
            try:
                self._plantillas[nombre] = self.env.from_string(self.fuentes[nombre])
            except TemplateSyntaxError as e:
                raise ErrorPlantilla(f"Error de escritura en el bloque «{nombre}» (línea {e.lineno}): "
                                     f"{e.message}. Revise las llaves {{{{ }}}} y {{% %}}.") from e
        return self._plantillas[nombre]

    def render(self, nombre: str, ctx: dict) -> list[tuple[str, str]]:
        try:
            salida = self._plantilla(nombre).render(**ctx)
        except ErrorPlantilla:
            raise
        except Exception as e:  # error de ejecución dentro del bloque
            raise ErrorPlantilla(f"No se pudo llenar el bloque «{nombre}»: {e}") from e
        parrafos: list[tuple[str, str]] = []
        for linea in salida.split("\n"):
            if not linea.strip():
                continue
            rol, sep, texto = linea.partition("|")
            if not sep or rol not in ROLES:
                rol, texto = "P", linea
            for parte in texto.split(SALTO):
                parte = _pulir(parte)
                if parte or rol == "E":
                    parrafos.append((rol, parte))
        return parrafos

    def texto(self, nombre: str, ctx: dict) -> str:
        return " ".join(t for _, t in self.render(nombre, ctx)).strip()


def _pulir(texto: str) -> str:
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    texto = re.sub(r"\s+([,.;:)])", r"\1", texto)
    texto = re.sub(r"\(\s+", "(", texto)
    texto = re.sub(r",\s*,", ",", texto)
    texto = re.sub(r"\.\s*\.(?!\.)", ".", texto)
    return texto.strip()


_SIGNOS_FINALES = ",;)"
_CONECTORES = {"Y", "E", "O", "–", "-", "&"}


def _palabra_mayuscula(palabra: str) -> bool:
    letras = [c for c in palabra if c.isalpha()]
    return bool(letras) and all(c.isupper() for c in letras) or palabra in _CONECTORES


def resaltar(texto: str) -> str:
    """Negrilla como en los modelos del despacho: en los ordinales van en negrilla el ordinal, el verbo
    y los nombres en mayúsculas («**PRIMERO: ADMITIR** la presente **DEMANDA ORDINARIA…**»).
    Si el párrafo ya trae negrillas (**), se respeta tal cual."""
    if "**" in texto:
        return texto
    palabras = texto.split(" ")
    salida, grupo = [], []

    def cerrar():
        if not grupo:
            return
        # quita conectores sueltos en los bordes del grupo
        while grupo and grupo[0] in _CONECTORES:
            salida.append(grupo.pop(0))
        fin = []
        while grupo and grupo[-1] in _CONECTORES:
            fin.insert(0, grupo.pop())
        if grupo:
            letras = sum(1 for c in "".join(grupo) if c.isalpha())
            largas = sum(1 for p in grupo if sum(1 for c in p if c.isalpha()) >= 2)
            if largas >= 2 or (len(grupo) == 1 and letras >= 4 and "." not in grupo[0].rstrip(".,;:)")):
                ultimo = grupo[-1]
                cola = ""
                while ultimo and ultimo[-1] in _SIGNOS_FINALES:
                    cola = ultimo[-1] + cola
                    ultimo = ultimo[:-1]
                inicio = ""
                primero = grupo[0] if len(grupo) > 1 else ultimo
                while primero and primero[0] == "(":
                    inicio += "("
                    primero = primero[1:]
                if len(grupo) > 1:
                    grupo[0], grupo[-1] = primero, ultimo
                    salida.append(f"{inicio}**{' '.join(grupo)}**{cola}")
                else:
                    salida.append(f"{inicio}**{primero}**{cola}")
            else:
                salida.extend(grupo)
        salida.extend(fin)
        grupo.clear()

    for p in palabras:
        if p and _palabra_mayuscula(p):
            grupo.append(p)
        else:
            cerrar()
            salida.append(p)
    cerrar()
    return " ".join(salida).replace("** **", " ")


def numerar(parrafos: list[tuple[str, str]], ordinal) -> list[tuple[str, str]]:
    n = 0
    salida = []
    for rol, texto in parrafos:
        while MARCA_ORD in texto:
            n += 1
            texto = texto.replace(MARCA_ORD, ordinal(n), 1)
        salida.append((rol, texto))
    return salida


# ---------------------------------------------------------------------------- ensamblado del Word

_RE_NEGRILLA = re.compile(r"\*\*(.+?)\*\*", re.S)


def _agregar_runs(p, texto: str):
    pos = 0
    for m in _RE_NEGRILLA.finditer(texto):
        if m.start() > pos:
            p.add_run(texto[pos:m.start()])
        r = p.add_run(m.group(1))
        r.bold = True
        pos = m.end()
    if pos < len(texto):
        p.add_run(texto[pos:])


def _reemplazar_campos(parrafo, campos: dict):
    texto = parrafo.text
    if "{{" not in texto:
        return
    nuevo = re.sub(r"\{\{\s*([A-Z_]+)\s*\}\}", lambda m: str(campos.get(m.group(1), m.group(0))), texto)
    if nuevo == texto:
        return
    runs = parrafo.runs
    if not runs:
        return
    runs[0].text = nuevo
    for r in runs[1:]:
        r.text = ""


def _todos_los_parrafos(doc):
    for p in doc.paragraphs:
        yield p
    for t in doc.tables:
        for fila in t.rows:
            for celda in fila.cells:
                yield from celda.paragraphs
    for s in doc.sections:
        for parte in (s.header, s.footer, s.first_page_header, s.first_page_footer):
            if parte is None:
                continue
            yield from parte.paragraphs
            for t in parte.tables:
                for fila in t.rows:
                    for celda in fila.cells:
                        yield from celda.paragraphs


def _estilo(doc, rol: str):
    nombre = ROLES.get(rol, ROLES["P"])
    try:
        return doc.styles[nombre]
    except KeyError:
        return doc.styles["Normal"]


def _insertar_antes(doc, marcador, parrafos: list[tuple[str, str]]):
    for rol, texto in parrafos:
        nuevo = doc.add_paragraph(style=_estilo(doc, rol))
        _agregar_runs(nuevo, texto)
        marcador._p.addprevious(nuevo._p)
    marcador._p.getparent().remove(marcador._p)


def componer_docx(base: Path, campos: dict, informe: list[tuple[str, str]],
                  contenido: list[tuple[str, str]], salida: Path):
    doc = Document(str(base))
    for p in list(_todos_los_parrafos(doc)):
        _reemplazar_campos(p, campos)
    marcas = {p.text.strip(): p for p in doc.paragraphs if p.text.strip() in ("[[INFORME]]", "[[CONTENIDO]]")}
    if "[[CONTENIDO]]" not in marcas:
        raise ErrorPlantilla(f"La plantilla {base.name} no tiene el marcador [[CONTENIDO]].")
    if "[[INFORME]]" in marcas:
        _insertar_antes(doc, marcas["[[INFORME]]"], informe)
    _insertar_antes(doc, marcas["[[CONTENIDO]]"], contenido)
    doc.core_properties.author = "Automatización de Autos"
    doc.core_properties.comments = ""
    if hasattr(salida, "write"):  # archivo en memoria (Ver como Word)
        doc.save(salida)
        return
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(salida))


def verificar_bases(*rutas: Path) -> list[str]:
    problemas = []
    for r in rutas:
        if not r.exists():
            problemas.append(f"Falta la plantilla {r.name}.")
            continue
        doc = Document(str(r))
        textos = [p.text.strip() for p in doc.paragraphs]
        if "[[CONTENIDO]]" not in textos:
            problemas.append(f"La plantilla {r.name} no tiene el marcador [[CONTENIDO]].")
    return problemas

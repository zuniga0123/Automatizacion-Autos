"""Utilidades de redacción: números y fechas en letras, ordinales, listas, género y número,
formatos de radicado, documentos y horas.

Todo lo que aquí se escribe sale tal cual en los autos, por eso cada función tiene pruebas en
pruebas/test_textos.py.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

_UNIDADES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
             "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
             "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
             "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_DECENAS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta",
            80: "ochenta", 90: "noventa"}
_CENTENAS = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos",
             500: "quinientos", 600: "seiscientos", 700: "setecientos", 800: "ochocientos",
             900: "novecientos"}


def _menor_mil(n: int) -> str:
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d * 10] + ("" if u == 0 else " y " + _UNIDADES[u])
    if n == 100:
        return "cien"
    c, resto = divmod(n, 100)
    return _CENTENAS[c * 100] + ("" if resto == 0 else " " + _menor_mil(resto))


def numero_letras(n: int, apocopar: bool = False) -> str:
    """Número entero en letras (hasta 999.999.999).

    apocopar=True convierte el "uno" final en "un" (un día, veintiún días, treinta y un folios).
    """
    if n < 0:
        raise ValueError("número negativo")
    if n >= 1_000_000_000:
        raise ValueError("número demasiado grande")
    if n < 1000:
        texto = _menor_mil(n)
    elif n < 1_000_000:
        miles, resto = divmod(n, 1000)
        pre = "mil" if miles == 1 else numero_letras(miles, apocopar=True) + " mil"
        texto = pre + ("" if resto == 0 else " " + _menor_mil(resto))
    else:
        millones, resto = divmod(n, 1_000_000)
        pre = "un millón" if millones == 1 else numero_letras(millones, apocopar=True) + " millones"
        texto = pre + ("" if resto == 0 else " " + numero_letras(resto))
    if apocopar:
        if texto.endswith("veintiuno"):
            texto = texto[:-len("veintiuno")] + "veintiún"
        elif texto.endswith("uno"):
            texto = texto[:-3] + "un"
    return texto


def cantidad(n: int, singular: str, plural: str | None = None, mayus: bool = False) -> str:
    """'cinco (5) días', 'un (1) día'. Con mayus=True: 'CINCO (05) días' como en los modelos."""
    plural = plural or singular + "s"
    palabra = singular if n == 1 else plural
    letras = numero_letras(n, apocopar=True)
    if mayus:
        return f"{letras.upper()} ({n:02d}) {palabra}"
    return f"{letras} ({n}) {palabra}"


# ---------------------------------------------------------------------------- fechas

def a_fecha(valor) -> date | None:
    """Convierte lo que venga del Excel o de un formulario en date (o None)."""
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if not texto:
        return None
    for patron in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d", "%d/%m/%y"):
        try:
            return datetime.strptime(texto[:10] if patron.startswith("%Y") else texto, patron).date()
        except ValueError:
            continue
    raise ValueError(f"No entiendo la fecha «{texto}». Escríbala como dd/mm/aaaa.")


def fecha_corta(f) -> str:
    """'3 de octubre de 2025'."""
    f = a_fecha(f)
    if f is None:
        return "«fecha»"
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def fecha_letras(f) -> str:
    """'veintidós (22) de julio de dos mil veintiséis (2026)'."""
    f = a_fecha(f)
    if f is None:
        return "«fecha»"
    dia = "primero" if f.day == 1 else numero_letras(f.day)
    return f"{dia} ({f.day}) de {MESES[f.month - 1]} de {numero_letras(f.year)} ({f.year})"


def fecha_numerica(f) -> str:
    f = a_fecha(f)
    return "" if f is None else f.strftime("%d/%m/%Y")


def hora_letras(h) -> str:
    """'ONCE DE LA MAÑANA (11:00 A.M.)', 'DOS Y TREINTA DE LA TARDE (2:30 P.M.)'."""
    h = a_hora(h)
    if h is None:
        return "«HORA»"
    hora, minuto = h.hour, h.minute
    if hora == 12 and minuto == 0:
        return "DOCE DEL MEDIODÍA (12:00 M.)"
    h12 = hora % 12 or 12
    franja = "DE LA MAÑANA" if hora < 12 else ("DE LA TARDE" if hora < 19 else "DE LA NOCHE")
    sufijo = "A.M." if hora < 12 else "P.M."
    palabras = "UNA" if h12 == 1 else numero_letras(h12).upper()
    if minuto:
        palabras += " Y " + numero_letras(minuto).upper()
    return f"{palabras} {franja} ({h12}:{minuto:02d} {sufijo})"


def a_hora(valor) -> time | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.time()
    if isinstance(valor, time):
        return valor
    if isinstance(valor, (int, float)):  # fracción de día de Excel
        minutos = round(float(valor) * 24 * 60)
        return time(minutos // 60 % 24, minutos % 60)
    texto = str(valor).strip().lower().replace(".", "").replace(" ", "")
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm|m)?", texto)
    if not m:
        raise ValueError(f"No entiendo la hora «{valor}». Escríbala como 9:00 o 14:30.")
    hora, minuto, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm == "pm" and hora < 12:
        hora += 12
    if ampm == "am" and hora == 12:
        hora = 0
    return time(hora, minuto)


# ---------------------------------------------------------------------------- ordinales

_ORD_UNIDAD = ["", "PRIMERO", "SEGUNDO", "TERCERO", "CUARTO", "QUINTO", "SEXTO", "SÉPTIMO",
               "OCTAVO", "NOVENO"]
_ORD_DECENA = ["", "DÉCIMO", "VIGÉSIMO", "TRIGÉSIMO", "CUADRAGÉSIMO", "QUINCUAGÉSIMO", "SEXAGÉSIMO",
               "SEPTUAGÉSIMO", "OCTOGÉSIMO", "NONAGÉSIMO"]


def ordinal(n: int) -> str:
    """1 → PRIMERO … 11 → DÉCIMO PRIMERO … 21 → VIGÉSIMO PRIMERO (estilo de los autos)."""
    if not 1 <= n < 100:
        raise ValueError("ordinal fuera de rango")
    d, u = divmod(n, 10)
    partes = [p for p in (_ORD_DECENA[d], _ORD_UNIDAD[u]) if p]
    return " ".join(partes)


def romano_minuscula(n: int) -> str:
    valores = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    salida = ""
    for v, s in valores:
        while n >= v:
            salida += s
            n -= v
    return salida


# ---------------------------------------------------------------------------- listas

def lista(items, conjuncion: str = "y") -> str:
    """['A','B','C'] → 'A, B y C'. Usa 'e' antes de palabra que empieza por i/hi."""
    items = [str(i) for i in items if str(i).strip()]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    ultimo = items[-1]
    conj = conjuncion
    if conj == "y" and re.match(r"(?i)h?i(?![aeouáéó])", _sin_tildes(ultimo)):
        conj = "e"
    return ", ".join(items[:-1]) + f" {conj} " + ultimo


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def mayusculas(texto: str) -> str:
    return (texto or "").upper()


# ---------------------------------------------------------------------------- documentos

def solo_digitos(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return re.sub(r"\D", "", str(valor))


def miles(valor) -> str:
    """79325927 → '79.325.927'. Deja intacto lo que no sea un número puro (p. ej. pasaportes)."""
    if valor is None or valor == "":
        return ""
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    texto = str(valor).strip()
    digitos = solo_digitos(texto)
    if not digitos or re.search(r"[A-Za-z]", texto):
        return texto
    if "-" in texto and texto.count("-") == 1 and len(texto.split("-")[1].strip()) == 1:
        base, dv = texto.split("-")
        return f"{miles(base)}-{dv.strip()}"  # NIT con dígito de verificación
    return f"{int(digitos):,}".replace(",", ".")


TIPOS_DOCUMENTO = {
    "CC": "cédula de ciudadanía",
    "CE": "cédula de extranjería",
    "TI": "tarjeta de identidad",
    "NUIP": "registro civil con NUIP",
    "PA": "pasaporte",
    "PPT": "permiso por protección temporal",
    "PEP": "permiso especial de permanencia",
    "NIT": "NIT",
}


def documento(tipo, numero) -> str:
    """('CC', 1043015010) → 'cédula de ciudadanía No. 1.043.015.010'."""
    if not numero:
        return ""
    tipo = (tipo or "CC").strip().upper()
    nombre = TIPOS_DOCUMENTO.get(tipo, tipo)
    return f"{nombre} No. {miles(numero)}"


# ---------------------------------------------------------------------------- radicados

class Radicado:
    """Radicado de 23 dígitos: 11001 31 05 099 2024 00999 00.

    ciudad(5) + especialidad(2+2) + despacho(3) + año(4) + consecutivo(5) + instancia(2).
    """

    def __init__(self, valor):
        self.original = str(valor or "").strip()
        self.digitos = solo_digitos(valor)
        if len(self.digitos) != 23:
            raise ValueError(
                f"El radicado «{self.original}» tiene {len(self.digitos)} dígitos; deben ser 23 "
                "(ej.: 11001310509920240099900).")

    @property
    def partes(self):
        d = self.digitos
        return d[0:5], d[5:7], d[7:9], d[9:12], d[12:16], d[16:21], d[21:23]

    @property
    def completo(self) -> str:  # 11001 31 05 099 2024 00999 00
        return " ".join(self.partes)

    @property
    def guiones(self) -> str:  # 099-2024-00999-00
        _, _, _, desp, anio, cons, inst = self.partes
        return f"{desp}-{anio}-{cons}-{inst}"

    @property
    def espacios(self) -> str:  # 099 2024 00999 00
        _, _, _, desp, anio, cons, inst = self.partes
        return f"{desp} {anio} {cons} {inst}"

    @property
    def corto(self) -> str:  # 099-2024-00999 (para nombres de archivo)
        _, _, _, desp, anio, cons, _ = self.partes
        return f"{desp}-{anio}-{cons}"

    @property
    def guiones_completo(self) -> str:  # 11001-31-05-099-2024-00999-00
        return "-".join(self.partes)

    @property
    def anio(self) -> int:
        return int(self.partes[4])

    @property
    def es_tutela(self) -> bool:
        # En el despacho las tutelas se numeran desde 10001 (serie 10xxx).
        return self.partes[5].startswith("1")

    def __str__(self):
        return self.completo


def radicado_valido(valor) -> bool:
    try:
        Radicado(valor)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------------------- género y número

def inflexion(palabra: str, femenino: bool, plural: bool) -> str:
    """Flexiona adjetivos/participios regulares terminados en -o: notificado → notificadas.

    Respeta mayúsculas: NOTIFICADO → NOTIFICADAS.
    """
    if not palabra:
        return palabra
    mayus = palabra.isupper()
    base = palabra.lower()
    if base.endswith("o"):
        base = base[:-1] + ("a" if femenino else "o")
    elif base.endswith("or") and femenino:
        base = base + "a"
    if plural:
        base = base + ("es" if base.endswith(("r", "l", "n", "d")) else "s")
    return base.upper() if mayus else base


def contraer(prep: str, articulo: str) -> str:
    """('a', 'el señor') → 'al señor'; ('de', 'el') → 'del'."""
    articulo = articulo.strip()
    if not articulo:
        return prep
    if articulo == "el" or articulo.startswith("el "):
        return {"a": "al", "de": "del"}.get(prep, prep + " el") + articulo[2:]
    return f"{prep} {articulo}"

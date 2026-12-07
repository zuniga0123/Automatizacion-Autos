"""Datos del Excel convertidos en objetos que entienden las plantillas: personas, grupos de
personas, apoderados, y el conjunto de datos de un auto."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from datetime import date

from . import config, libros
from .esquema import HOJAS_EXPEDIENTES
from .textos import a_fecha, a_hora, contraer, documento, inflexion, lista, miles

HOJAS = {h.nombre: h for h in HOJAS_EXPEDIENTES}


def norm(texto) -> str:
    texto = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return " ".join(texto.upper().replace(".", "").replace(",", "").split())


def si(valor, defecto=False) -> bool:
    if valor in (None, ""):
        return defecto
    return str(valor).strip().lower().startswith(("s", "y", "1", "v"))


class Fila(dict):
    """Diccionario que también se lee con punto (auto.fecha_auto) desde las plantillas."""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e


# ---------------------------------------------------------------------------- personas

TRATO_POR_DEFECTO = {"Sociedad": "la sociedad", "Organización sindical": "la organización sindical"}
MASCULINOS_EN_A = {"SISTEMA", "PROGRAMA", "CLIMA", "DIA", "PLANETA"}


def nombre_femenino(nombre: str) -> bool:
    """Género gramatical de un nombre de entidad por su primera palabra: «la Administradora…»,
    «la Superintendencia…», «la Nación…», pero «el Instituto…», «el Ministerio…», «el Fondo…»."""
    palabras = norm(nombre).split()
    if not palabras:
        return True
    p = palabras[0]
    if p in MASCULINOS_EN_A:
        return False
    return p.endswith(("A", "ION", "DAD", "TUD", "UMBRE", "IE"))


class Persona:
    def __init__(self, fila: dict):
        self.fila = fila
        self.nombre = str(fila.get("nombre", "")).strip()
        self.NOMBRE = self.nombre.upper()
        self.rol = fila.get("rol", "")
        self.tipo = fila.get("tipo_persona") or "Persona natural"
        self.natural = self.tipo == "Persona natural"
        self.entidad = self.tipo == "Entidad pública"
        genero = fila.get("genero", "")
        if genero:
            self.fem = genero == "Femenino"
        elif self.entidad:
            self.fem = nombre_femenino(self.nombre)
        else:
            self.fem = not self.natural
        trato = fila.get("tratamiento") or ""
        if not trato:
            if self.natural:
                trato = "la señora" if self.fem else "el señor"
            elif self.entidad:
                trato = "la" if self.fem else "el"
            else:
                trato = TRATO_POR_DEFECTO.get(self.tipo, "la")
        self.trato = "" if trato == "(ninguno)" else trato
        self.correo = fila.get("correo", "")
        self.doc = documento(fila.get("tipo_doc"), fila.get("documento"))
        valor5 = fila.get("entidad_5", "")
        self.entidad_5 = si(valor5) if valor5 not in (None, "") else self.entidad
        self.plural = False

    @property
    def quien(self) -> str:
        return f"{self.trato} {self.NOMBRE}".strip()

    @property
    def a_quien(self) -> str:
        return f"{contraer('a', self.trato)} {self.NOMBRE}" if self.trato else f"a {self.NOMBRE}"

    @property
    def de_quien(self) -> str:
        return f"{contraer('de', self.trato)} {self.NOMBRE}" if self.trato else f"de {self.NOMBRE}"

    def __str__(self):
        return self.quien


class Grupo:
    def __init__(self, personas: list):
        self.personas = [p for p in personas if p is not None]
        self.n = len(self.personas)
        self.plural = self.n > 1
        self.fem = bool(self.personas) and all(p.fem for p in self.personas)

    def __iter__(self):
        return iter(self.personas)

    def __len__(self):
        return self.n

    def __bool__(self):
        return self.n > 0

    @property
    def texto(self):
        return lista([p.quien for p in self.personas]) or "«¿partes?»"

    @property
    def a_texto(self):
        return lista([p.a_quien for p in self.personas]) or "«¿partes?»"

    @property
    def de_texto(self):
        return lista([p.de_quien for p in self.personas]) or "«¿partes?»"

    @property
    def NOMBRES(self):
        return lista([p.NOMBRE for p in self.personas]) or "«¿partes?»"

    @property
    def tiene_entidad_5(self):
        return any(getattr(p, "entidad_5", False) for p in self.personas)

    def __str__(self):
        return self.texto


class Apoderado:
    def __init__(self, fila: dict, representados: Grupo | None):
        self.fila = fila
        self.NOMBRE = str(fila.get("nombre", "")).strip().upper()
        self.fem = fila.get("genero") == "Femenino"
        self.plural = False
        self.cedula = miles(fila.get("cedula")) or "«cédula»"
        self.tp = miles(fila.get("tp")) or "«tarjeta profesional»"
        self.calidad = fila.get("calidad") or "Apoderado principal"
        self.FIRMA = str(fila.get("firma", "")).strip().upper() or "«FIRMA DE ABOGADOS»"
        self.nit = miles(fila.get("nit_firma"))
        self.escritura = fila.get("escritura", "")
        if isinstance(self.escritura, float) and self.escritura.is_integer():
            self.escritura = int(self.escritura)
        # «escritura pública No. 1234 del 15 de marzo de 2023» (el bloque pone « del »)
        self.fecha_escritura = fila.get("fecha_escritura", "")
        if isinstance(self.fecha_escritura, (int, float)):
            self.fecha_escritura = str(int(self.fecha_escritura))
        try:
            f = a_fecha(self.fecha_escritura)
            if f:
                from .textos import fecha_corta
                self.fecha_escritura = fecha_corta(f)
        except ValueError:
            pass
        self.ubicacion = fila.get("ubicacion_poder") or "«ubicación del poder»"
        self.al_dr = "a la Dra." if self.fem else "al Dr."
        self.representados = representados
        self.representa_actora = representados is None

    @property
    def de_representados(self):
        if self.representa_actora:
            return "de la parte actora"
        return self.representados.de_texto

    @property
    def bloque(self):
        return {
            "Apoderado sustituto": "PERSONERIA_SUSTITUTO",
            "Apoderado general (escritura pública)": "PERSONERIA_GENERAL",
            "Abogado inscrito de firma": "PERSONERIA_FIRMA",
            "Representante legal de firma": "PERSONERIA_REP_LEGAL",
        }.get(self.calidad, "PERSONERIA_PRINCIPAL")


# ---------------------------------------------------------------------------- funciones de plantilla

def g(x, palabra: str) -> str:
    return inflexion(palabra, getattr(x, "fem", False), getattr(x, "plural", False))


def articulo(x) -> str:
    fem, plural = getattr(x, "fem", False), getattr(x, "plural", False)
    return ("las" if fem else "los") if plural else ("la" if fem else "el")


def rol_a(x, sustantivo: str) -> str:
    """rol_a(accionados, 'accionado') → 'a la accionada' / 'a los accionados'."""
    return f"{contraer('a', articulo(x))} {g(x, sustantivo)}"


def rol_el(x, sustantivo: str) -> str:
    return f"{articulo(x)} {g(x, sustantivo)}"


# ---------------------------------------------------------------------------- datos de un libro

FECHAS_AUTO = [c.clave for c in HOJAS["Autos"].columnas if c.tipo == "fecha"]
FECHAS_CONT = [c.clave for c in HOJAS["Contestaciones"].columnas if c.tipo == "fecha"]
FECHAS_TUT = [c.clave for c in HOJAS["Tutela"].columnas if c.tipo == "fecha"]


def _fechas(fila: dict, claves: list[str], errores: list[str], donde: str) -> Fila:
    salida = Fila(fila)
    for k in claves:
        try:
            salida[k] = a_fecha(fila.get(k))
        except ValueError as e:
            errores.append(f"{donde}: {e}")
            salida[k] = None
    return salida


@dataclass
class Datos:
    autos: list[dict] = field(default_factory=list)
    expedientes: list[dict] = field(default_factory=list)
    partes: list[dict] = field(default_factory=list)
    apoderados: list[dict] = field(default_factory=list)
    contestaciones: list[dict] = field(default_factory=list)
    falencias: list[dict] = field(default_factory=list)
    tutela: list[dict] = field(default_factory=list)
    control: list[dict] = field(default_factory=list)
    despacho: dict = field(default_factory=dict)

    @classmethod
    def cargar(cls) -> "Datos":
        ruta = config.EXPEDIENTES
        return cls(
            autos=libros.leer(ruta, HOJAS["Autos"]),
            expedientes=libros.leer(ruta, HOJAS["Expedientes"]),
            partes=libros.leer(ruta, HOJAS["Partes"]),
            apoderados=libros.leer(ruta, HOJAS["Apoderados"]),
            contestaciones=libros.leer(ruta, HOJAS["Contestaciones"]),
            falencias=libros.leer(ruta, HOJAS["Falencias"]),
            tutela=libros.leer(ruta, HOJAS["Tutela"]),
            control=libros.leer(ruta, HOJAS["Control_Términos"]),
            despacho=libros.leer_despacho(),
        )

    # --- búsquedas
    @staticmethod
    def _id(v) -> str:
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        return str(v).strip()

    def auto(self, id_auto) -> dict | None:
        for a in self.autos:
            if self._id(a["id"]) == self._id(id_auto):
                return a
        return None

    def de_auto(self, filas: list[dict], id_auto) -> list[dict]:
        return [f for f in filas if self._id(f.get("id_auto")) == self._id(id_auto)]

    def expediente(self, digitos: str) -> dict | None:
        for e in self.expedientes:
            if libros_digitos(e["radicado"]) == digitos:
                return e
        return None

    def partes_de(self, digitos: str, *roles) -> list[Persona]:
        return [Persona(p) for p in self.partes
                if libros_digitos(p["radicado"]) == digitos and (not roles or p["rol"] in roles)]

    def persona(self, digitos: str, nombre: str) -> Persona | None:
        objetivo = norm(nombre)
        if not objetivo:
            return None
        candidatas = [p for p in self.partes if libros_digitos(p["radicado"]) == digitos]
        for p in candidatas:
            if norm(p["nombre"]) == objetivo:
                return Persona(p)
        for p in candidatas:  # coincidencia parcial (p. ej. «Porvenir S.A.»)
            if objetivo in norm(p["nombre"]) or norm(p["nombre"]) in objetivo:
                return Persona(p)
        return None

    def siguiente_id(self) -> int:
        mayor = 0
        for a in self.autos:
            try:
                mayor = max(mayor, int(float(self._id(a["id"]))))
            except ValueError:
                continue
        return mayor + 1


def libros_digitos(valor) -> str:
    from .textos import solo_digitos
    return solo_digitos(valor)


def hora(valor):
    try:
        return a_hora(valor)
    except ValueError:
        return None

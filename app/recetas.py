"""Recetas: qué bloques lleva cada tipo de auto, en qué orden y con qué datos.

Armador(datos, biblioteca, id).armar() devuelve un Resultado con el informe, el contenido (ya
numerado), los errores y avisos de validación, los términos calculados paso a paso y lo que hay
que anotar en el control de términos al generar el Word.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from . import config
from .calendario import FaltanFestivos, vacancia_por_defecto
from .esquema import despacho_pendiente
from .modelo import Apoderado, Datos, Fila, Grupo, Persona, g, norm, rol_a, rol_el, si
from .modelo import FECHAS_AUTO, FECHAS_CONT, FECHAS_TUT, HOJAS, _fechas
from .motor import MARCA_ORD, Biblioteca, ErrorPlantilla, numerar, resaltar
from .terminos import (Termino, estado_propuesto, vencimiento_contestacion, vencimiento_desde_estado,
                       vencimiento_reforma)
from .textos import (Radicado, a_fecha, cantidad, fecha_corta, fecha_letras, fecha_numerica, hora_letras,
                     lista, ordinal, romano_minuscula)

CPT = "del C.P.T. y de la S.S."
LEY2452 = "del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)"

# clase → (tipo, proceso anterior, demanda anterior, traslado anterior, proceso nuevo, demanda nueva, traslado nuevo)
_ORD = ("Proceso Ordinario", "DEMANDA ORDINARIA LABORAL DE PRIMERA INSTANCIA", 10)
CLASES_INFO = {
    "Ordinario laboral de primera instancia": ("ordinario", *_ORD, *_ORD),
    "Fuero sindical": ("fuero_sindical", "Proceso Especial de Fuero Sindical", "DEMANDA ESPECIAL DE FUERO SINDICAL",
                       None, "Proceso Especial de Fuero Sindical", "DEMANDA ESPECIAL DE FUERO SINDICAL", 5),
    "Fuero de maternidad": ("otro_fuero", *_ORD, "Proceso Especial de Fuero de Maternidad",
                            "DEMANDA ESPECIAL DE FUERO DE MATERNIDAD", 5),
    "Fuero por situación de discapacidad": ("otro_fuero", *_ORD, "Proceso Especial de Fuero por Situación de "
                                            "Discapacidad", "DEMANDA ESPECIAL DE FUERO POR SITUACIÓN DE DISCAPACIDAD", 5),
    "Fuero por prepensionado": ("otro_fuero", *_ORD, "Proceso Especial de Fuero de Prepensionado",
                                "DEMANDA ESPECIAL DE FUERO DE PREPENSIONADO", 5),
    "Acoso laboral": ("acoso", "Proceso Especial de Acoso Laboral", "DEMANDA ESPECIAL DE ACOSO LABORAL", None,
                      "Proceso Especial de Acoso Laboral", "DEMANDA ESPECIAL DE ACOSO LABORAL", 5),
    "Fuero circunstancial": ("otro_fuero", *_ORD, "Proceso Especial de Fuero Circunstancial",
                             "DEMANDA ESPECIAL DE FUERO CIRCUNSTANCIAL", 5),
    "Disolución, liquidación y cancelación del registro sindical": (
        "disolucion", "Proceso Especial de Disolución, Liquidación y Cancelación de la Inscripción del Registro Sindical",
        "DEMANDA ESPECIAL DE DISOLUCIÓN, LIQUIDACIÓN Y CANCELACIÓN DE LA INSCRIPCIÓN DEL REGISTRO SINDICAL", 5,
        "Proceso Especial de Disolución, Liquidación y Cancelación de la Inscripción del Registro Sindical",
        "DEMANDA ESPECIAL DE DISOLUCIÓN, LIQUIDACIÓN Y CANCELACIÓN DE LA INSCRIPCIÓN DEL REGISTRO SINDICAL", 5),
    "Acción de tutela": ("tutela", "Acción de Tutela", "ACCIÓN DE TUTELA", None, "Acción de Tutela", "ACCIÓN DE TUTELA", None),
}

FALTA_DE = {
    "Territorial": "competencia por el factor territorial",
    "Cuantía": "competencia por el factor cuantía",
    "Funcional": "competencia por el factor funcional",
    "Ejecución a continuación": "competencia para adelantar la ejecución a continuación del proceso",
    "Jurisdicción": "jurisdicción",
    "Subjetivo": "competencia por el factor subjetivo",
}

POST_INADMISION = ("No contestada – no subsanó", "No contestada – subsanó deficientemente",
                   "No contestada – subsanó por fuera del término")


@dataclass
class Resultado:
    id: str
    tipo: str = ""
    radicado: str = ""
    rad_corto: str = ""
    nombre_archivo: str = ""
    base: str = "auto"
    regimen: str = ""
    clase: str = ""
    campos_base: dict = field(default_factory=dict)
    informe: list = field(default_factory=list)
    contenido: list = field(default_factory=list)
    errores: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    terminos: list = field(default_factory=list)
    registros: list = field(default_factory=list)  # filas nuevas para Control_Términos
    resolver: list = field(default_factory=list)  # (fila de Control_Términos, campos)
    falta_anio: int | None = None

    def a_dict(self):
        return {
            "id": self.id, "tipo": self.tipo, "radicado": self.radicado, "rad_corto": self.rad_corto,
            "nombre_archivo": self.nombre_archivo, "base": self.base, "regimen": self.regimen, "clase": self.clase,
            "campos_base": self.campos_base,
            "informe": [{"rol": r, "texto": t} for r, t in self.informe],
            "contenido": [{"rol": r, "texto": t} for r, t in self.contenido],
            "errores": self.errores, "avisos": self.avisos,
            "terminos": [{"titulo": t.titulo, "pasos": t.pasos, "fecha": fecha_numerica(t.fecha)} for t in self.terminos],
            "falta_anio": self.falta_anio,
        }


class Clase:
    def __init__(self, nombre: str, nuevo: bool):
        info = CLASES_INFO.get(nombre) or CLASES_INFO["Ordinario laboral de primera instancia"]
        tipo, p_ant, d_ant, t_ant, p_nue, d_nue, t_nue = info
        self.nombre = nombre
        self.tipo_original = tipo
        if not nuevo and tipo == "otro_fuero":
            tipo = "ordinario"  # en el régimen anterior estos fueros iban por el ordinario
        self.tipo = tipo
        self.proceso = p_nue if nuevo else p_ant
        self.demanda = d_nue if nuevo else d_ant
        self.traslado = t_nue if nuevo else t_ant


class Armador:
    def __init__(self, datos: Datos, bib: Biblioteca, id_auto):
        self.datos = datos
        self.bib = bib
        self.r = Resultado(id=Datos._id(id_auto))
        self.informe: list = []
        self.contenido: list = []
        self.cal = datos.despacho.get("calendario")
        self.campos = datos.despacho.get("campos", {})

    # ------------------------------------------------------------------ utilidades
    def error(self, msg):
        if msg not in self.r.errores:
            self.r.errores.append(msg)

    def aviso(self, msg):
        if msg not in self.r.avisos:
            self.r.avisos.append(msg)

    def borrador(self, que: str):
        """Texto nuevo que el despacho todavía no ha aprobado: se avisa en la vista previa."""
        self.aviso(f"BORRADOR PARA REVISIÓN: {que} es un texto nuevo que el despacho aún no ha aprobado. "
                   "Léalo completo antes de firmar.")

    def b(self, nombre: str, **extra):
        ctx = dict(self.ctx)
        ctx.update(extra)
        self.contenido.extend(self.bib.render(nombre, ctx))

    def t(self, nombre: str, **extra) -> str:
        ctx = dict(self.ctx)
        ctx.update(extra)
        return self.bib.texto(nombre, ctx)

    def termino(self, fn, *args, **kw) -> Termino:
        try:
            t = fn(self.cal, *args, **kw)
        except FaltanFestivos as e:
            self.r.falta_anio = e.anio
            self.error(str(e))
            return Termino(None, [str(e)], kw.get("titulo", "Término"))
        self.r.terminos.append(t)
        return t

    def lineas(self, texto) -> list[str]:
        return [l.strip() for l in str(texto or "").replace("\r", "").split("\n") if l.strip()]

    def requerir(self, valor, mensaje):
        if valor in (None, "") or (isinstance(valor, (list, tuple, Grupo)) and not len(valor)):
            self.error(mensaje)
            return False
        return True

    # ------------------------------------------------------------------ coherencia de fechas
    def no_posteriores(self, fila, hoja: str, claves, donde: str | None = None):
        """Hechos que tuvieron que ocurrir antes del auto: una fecha posterior es casi siempre un error de digitación."""
        fa = self.auto.get("fecha_auto")
        if not fa:
            return
        for clave in claves:
            f = fila.get(clave)
            if isinstance(f, date) and f > fa:
                self.error(f"{donde or hoja}: «{HOJAS[hoja].col(clave).titulo}» ({fecha_numerica(f)}) es posterior "
                           f"a la fecha del auto ({fecha_numerica(fa)}).")

    def estado_tras_auto(self, fecha_auto_inad, fecha_estado, donde: str, que="estado"):
        if isinstance(fecha_auto_inad, date) and isinstance(fecha_estado, date) and fecha_estado < fecha_auto_inad:
            self.error(f"{donde}: la fecha del {que} ({fecha_numerica(fecha_estado)}) es anterior al auto "
                       f"inadmisorio ({fecha_numerica(fecha_auto_inad)}).")

    def no_prematuro(self, vencimiento, que: str, estricto=True):
        """El auto que declara vencido un término no puede proferirse antes de que venza."""
        fa = self.auto.get("fecha_auto")
        if not isinstance(vencimiento, date) or not fa:
            return
        if fa < vencimiento:
            msg = (f"{que}: el término vence el {fecha_numerica(vencimiento)} y el auto es del "
                   f"{fecha_numerica(fa)}; todavía no ha vencido.")
            (self.error if estricto else self.aviso)(msg)
        elif fa == vencimiento:
            self.aviso(f"{que}: el auto es del mismo día en que vence el término ({fecha_numerica(vencimiento)}); "
                       "verifique que no haya llegado escrito al final del día.")

    # ------------------------------------------------------------------ armado general
    def armar(self) -> Resultado:
        fila = self.datos.auto(self.r.id)
        if fila is None:
            self.error(f"No existe el auto con ID {self.r.id} en la hoja Autos.")
            return self.r
        self.auto = _fechas(fila, FECHAS_AUTO, self.r.errores, "Autos")
        self.r.tipo = self.auto["tipo"]
        repetidas = [str(a.get("_fila")) for a in self.datos.autos if Datos._id(a["id"]) == self.r.id]
        if len(repetidas) > 1:
            self.error(f"El ID {self.r.id} está repetido en la hoja Autos (filas {', '.join(repetidas)}): cada auto "
                       "necesita un ID propio, porque con él se buscan sus falencias, contestaciones y apoderados.")
        self.no_posteriores(self.auto, "Autos", ("fecha_inadmisorio", "fecha_estado_inadmisorio", "fecha_escrito",
                                                 "fecha_reforma"))
        self.estado_tras_auto(self.auto["fecha_inadmisorio"], self.auto["fecha_estado_inadmisorio"], "Autos",
                              que="estado del inadmisorio")
        try:
            self.rad = Radicado(self.auto["radicado"])
        except ValueError as e:
            self.error(str(e))
            return self.r
        self.r.radicado = self.rad.completo
        self.r.rad_corto = self.rad.corto
        self.dig = self.rad.digitos
        self._contexto()
        try:
            metodo = {
                "Admite demanda": self.admite_demanda, "Inadmite demanda": self.inadmite_demanda,
                "Rechaza demanda": self.rechaza_demanda, "Contestación de la demanda": self.contestacion,
                "Admite tutela": self.admite_tutela, "Inadmite tutela": self.inadmite_tutela,
                "Rechaza tutela": self.rechaza_tutela,
            }.get(self.r.tipo)
            if metodo is None:
                self.error(f"Tipo de auto no reconocido: «{self.r.tipo}».")
                return self.r
            metodo()
        except ErrorPlantilla as e:
            self.error(str(e))
        self.r.informe = self.informe
        self.r.contenido = [(rol, resaltar(t) if rol == "O" else t) for rol, t in numerar(self.contenido, ordinal)]
        return self.r

    def _contexto(self):
        a = self.auto
        exp = self.datos.expediente(self.dig)
        es_tutela = a["tipo"] in ("Admite tutela", "Inadmite tutela", "Rechaza tutela")
        clase_nombre = (exp or {}).get("clase") or ("Acción de tutela" if es_tutela else "")
        if not exp:
            self.aviso(f"El radicado {self.rad.guiones} no está en la hoja Expedientes: se asume "
                       f"«{clase_nombre or 'Ordinario laboral de primera instancia'}».")
        if not clase_nombre:
            clase_nombre = "Ordinario laboral de primera instancia"
        if es_tutela and clase_nombre != "Acción de tutela":
            self.aviso("El expediente no está registrado como «Acción de tutela».")
        nuevo, motivo = (False, "Decreto 2591 de 1991") if es_tutela else self._regimen(exp)
        self.nuevo = nuevo
        self.r.regimen = motivo
        self.r.clase = clase_nombre
        self.r.base = "tutela" if es_tutela else "auto"
        clase = Clase(clase_nombre, nuevo)
        self.clase = clase

        if not a["fecha_auto"]:
            self.error("Falta la fecha del auto.")
        fecha_informe = a["fecha_informe"] or a["fecha_auto"]
        if a["fecha_informe"] and a["fecha_auto"] and a["fecha_informe"] > a["fecha_auto"]:
            self.aviso("La fecha del informe es posterior a la del auto.")
        if a["fecha_auto"] and self.cal:
            try:
                motivo_inh = self.cal.motivo_inhabil(a["fecha_auto"])
                if motivo_inh:
                    self.aviso(f"La fecha del auto cae en día inhábil ({motivo_inh}).")
            except FaltanFestivos as e:
                self.r.falta_anio = e.anio
                self.error(str(e))
        if not a.get("sustanciador"):
            self.aviso("No se indicó el sustanciador (iniciales al pie del auto).")

        campos = Fila(self.campos)
        juez_fem = str(campos.get("juez_genero", "Femenino")).lower().startswith("f")
        roles_dem = ("Demandado", "Litisconsorte o vinculado")
        self.ctx = dict(
            nuevo=nuevo, anterior=not nuevo, rad=self.rad, clase=clase, despacho=campos, juez_fem=juez_fem,
            tratamiento_juez="la señora Juez" if juez_fem else "el señor Juez",
            auto=self.auto, fecha_auto=a["fecha_auto"], fecha_informe=fecha_informe,
            iniciales=a.get("sustanciador") or "", cierre=a.get("cierre") or (
                campos.get("cierre_tutela") if es_tutela else campos.get("cierre_ordinario")) or "NOTIFÍQUESE Y CÚMPLASE",
            demandantes=Grupo(self.datos.partes_de(self.dig, "Demandante")),
            demandados=Grupo(self.datos.partes_de(self.dig, "Demandado")),
            todos_demandados=Grupo(self.datos.partes_de(self.dig, *roles_dem)),
            organizaciones=Grupo(self.datos.partes_de(self.dig, "Organización sindical")),
            intervinientes=Grupo(self.datos.partes_de(self.dig, "Interviniente ad excludendum")),
            accionados=Grupo(self.datos.partes_de(self.dig, "Accionado")),
            vinculados=Grupo(self.datos.partes_de(self.dig, "Vinculado (tutela)")),
            accionante=(self.datos.partes_de(self.dig, "Accionante") or [Persona({"nombre": "«ACCIONANTE»"})])[0],
            art_requisitos=("el artículo 61 " + LEY2452) if nuevo else ("el artículo 25 " + CPT),
            art_contestacion=("el artículo 69 " + LEY2452) if nuevo else ("el artículo 31 " + CPT),
            art_reforma=("el artículo 68 " + LEY2452) if nuevo else ("el artículo 28 " + CPT),
            fundamento_rechazo=("de conformidad con lo previsto en el artículo 66 " + LEY2452) if nuevo else (
                "acudiendo al artículo 90 del C.G.P., por remisión autorizada por el artículo 145 " + CPT +
                ", y a los artículos 25, 26 y 28 de la obra procesal laboral"),
            CPT=CPT, LEY2452=LEY2452, ORD=MARCA_ORD,
            f=fecha_corta, fl=fecha_letras, FL=lambda d: fecha_letras(d).upper(), hl=hora_letras, lista=lista,
            cant=cantidad, CANT=lambda n, s, p=None: cantidad(n, s, p, mayus=True), g=g, rol_a=rol_a, rol_el=rol_el,
            tutela=Fila(), calidad_texto="en nombre propio", informe_cuerpo="", frase_dispone="",
        )
        self.campos_base = {
            "JUZGADO": campos.get("juzgado", ""), "JUZGADO_CORTO": campos.get("juzgado_corto", ""),
            "DIRECCION": campos.get("direccion", ""), "LINEA_ESTADOS": campos.get("linea_estados", ""),
            "CORREO": campos.get("correo", ""), "CIUDAD": campos.get("ciudad", ""),
            "FECHA_AUTO": fecha_letras(a["fecha_auto"]), "RAD_EXP": self.rad.completo,
            "SECRETARIO": campos.get("secretario", ""), "CARGO_SECRETARIO": campos.get("cargo_secretario", ""),
            "JUEZ": campos.get("juez", ""),
        }
        self.r.campos_base = self.campos_base
        faltan = despacho_pendiente(self.campos)
        if faltan:
            self.aviso(f"Faltan datos del despacho en Configuración ({', '.join(faltan)}): el auto sale con "
                       "marcadores «…» en su lugar.")

    def _regimen(self, exp):
        inicio = None
        try:
            inicio = a_fecha(self.campos.get("inicio_ley_2452"))
        except ValueError:
            pass
        inicio = inicio or date(2026, 4, 2)
        if exp and exp.get("regimen"):
            nuevo = exp["regimen"] == "Ley 2452 de 2025"
            return nuevo, f"{exp['regimen']} (indicado en Expedientes)"
        fr = None
        if exp:
            try:
                fr = a_fecha(exp.get("fecha_radicacion"))
            except ValueError as e:
                self.error(f"Expedientes: {e}")
        if fr:
            nuevo = fr >= inicio
            nombre = "Ley 2452 de 2025" if nuevo else "CPTSS anterior"
            return nuevo, f"{nombre} (radicado el {fecha_numerica(fr)})"
        nuevo = self.rad.anio > inicio.year
        if self.rad.anio == inicio.year:
            self.aviso(f"Falta la fecha de radicación del proceso y el radicado es de {inicio.year}: se asume el "
                       "CPTSS anterior. Corríjalo en la hoja Expedientes si es de la Ley 2452.")
        nombre = "Ley 2452 de 2025" if nuevo else "CPTSS anterior"
        return nuevo, f"{nombre} (por el año del radicado)"

    # ------------------------------------------------------------------ piezas comunes
    def poner_informe(self, cuerpo_bloque: str, tutela=False, **extra):
        propio = str(self.auto.get("informe_texto") or "").strip()
        cuerpo = propio or self.t(cuerpo_bloque, **extra)
        if cuerpo and cuerpo[-1] not in ".:;":
            cuerpo += "."
        ctx = dict(self.ctx)
        ctx.update(extra)
        ctx["informe_cuerpo"] = cuerpo
        self.informe = self.bib.render("INFORME_TUTELA" if tutela else "INFORME_PROCESO", ctx)

    def motivacion_adicional(self):
        parrafos = self.lineas(self.auto.get("motivacion"))
        if parrafos:
            self.b("MOTIVACION_ADICIONAL", parrafos=parrafos)

    def ordenes_adicionales(self, como_parrafos=False):
        ordenes = self.lineas(self.auto.get("ordenes"))
        if not ordenes:
            return
        if como_parrafos:
            self.b("MOTIVACION_ADICIONAL", parrafos=ordenes)
        else:
            self.b("ORDENES_ADICIONALES", ordenes=ordenes)

    def apoderados(self) -> list[Apoderado]:
        salida = []
        for fila in self.datos.de_auto(self.datos.apoderados, self.r.id):
            textos = [x.strip() for x in str(fila.get("representa", "")).split(";") if x.strip()]
            if not textos or any(re.search(r"(?i)parte actora|demandante|accionante", x) for x in textos):
                salida.append(Apoderado(fila, None))
                continue
            personas = []
            for nombre in textos:
                p = self.datos.persona(self.dig, nombre)
                if p is None:
                    self.aviso(f"Apoderados: «{nombre}» no está en la hoja Partes de este radicado.")
                    p = Persona({"nombre": nombre, "tipo_persona": "Sociedad"})
                personas.append(p)
            salida.append(Apoderado(fila, Grupo(personas)))
            if not fila.get("ubicacion_poder"):
                self.aviso(f"Apoderados: falta la ubicación del poder de {fila.get('nombre')}.")
        return salida

    def personerias(self):
        for ap in self.apoderados():
            if not ap.fila.get("cedula") or not ap.fila.get("tp"):
                self.aviso(f"Apoderados: falta cédula o tarjeta profesional de {ap.NOMBRE}.")
            self.b(ap.bloque, ap=ap)

    def recordatorio(self, por_defecto: bool):
        if si(self.auto.get("recordatorio"), por_defecto):
            self.b("RECORDATORIO")

    def firma(self, tutela=False):
        self.b("FIRMA_TUTELA" if tutela else "FIRMA")

    def vencimiento_inadmisorio(self, dias=5, titulo="Término para subsanar la demanda") -> date | None:
        a = self.auto
        self._fechas_desde_control("Inadmite demanda" if dias == 5 else "Inadmite tutela")
        if not a["fecha_estado_inadmisorio"] and a["fecha_inadmisorio"] and self.cal:
            try:
                a["fecha_estado_inadmisorio"] = estado_propuesto(self.cal, a["fecha_inadmisorio"])
                self.aviso("No se indicó la fecha del estado del inadmisorio: se usa el día hábil siguiente al "
                           f"auto ({fecha_numerica(a['fecha_estado_inadmisorio'])}). Corríjala si fue otra.")
            except FaltanFestivos as e:
                self.r.falta_anio = e.anio
                self.error(str(e))
        calculado = self.termino(vencimiento_desde_estado, a["fecha_estado_inadmisorio"], dias, titulo=titulo).fecha
        if a["vencimiento"]:
            if calculado and a["vencimiento"] != calculado:
                self.aviso(f"El vencimiento escrito en el Excel ({fecha_numerica(a['vencimiento'])}) no coincide con "
                           f"el calculado ({fecha_numerica(calculado)}). Se usa el del Excel.")
            return a["vencimiento"]
        return calculado

    def _fechas_desde_control(self, tipo):
        """Si faltan las fechas del inadmisorio, las toma del control de términos."""
        a = self.auto
        if a["fecha_inadmisorio"] and a["fecha_estado_inadmisorio"]:
            return
        abiertos = [c for c in self.datos.control if Datos._id(c.get("radicado")) and
                    _dig(c.get("radicado")) == self.dig and c.get("tipo") == tipo and c.get("estado") != "Resuelto"]
        if not abiertos:
            return
        c = abiertos[-1]
        if not a["fecha_inadmisorio"]:
            a["fecha_inadmisorio"] = a_fecha(c.get("fecha_auto"))
        if not a["fecha_estado_inadmisorio"]:
            a["fecha_estado_inadmisorio"] = a_fecha(c.get("fecha_estado"))
        self.aviso(f"Fechas del inadmisorio tomadas del control de términos (auto {c.get('id_auto')}).")

    def resolver_control(self, tipo: str, parte: str | None = None, fecha_subsanacion=None):
        for c in self.datos.control:
            if _dig(c.get("radicado")) != self.dig or c.get("tipo") != tipo or c.get("estado") == "Resuelto":
                continue
            if parte and norm(parte) not in norm(c.get("parte")) and norm(c.get("parte")) not in norm(parte):
                continue
            campos = {"estado": "Resuelto", "auto_siguiente": self.r.id}
            if fecha_subsanacion:
                campos["fecha_subsanacion"] = fecha_subsanacion
            self.r.resolver.append((c["_fila"], campos))

    def registrar(self, tipo: str, parte: str, dias: int, fecha_estado=None):
        a = self.auto
        if not a["fecha_auto"] or not self.cal:
            return
        try:
            fe = fecha_estado or estado_propuesto(self.cal, a["fecha_auto"])
        except FaltanFestivos as e:
            self.r.falta_anio = e.anio
            self.error(str(e))
            return
        t = self.termino(vencimiento_desde_estado, fe, dias,
                         titulo=f"Término para subsanar ({parte}) – estado propuesto {fecha_numerica(fe)}")
        self.r.registros.append({
            "id_auto": self.r.id, "radicado": self.rad.completo, "tipo": tipo, "parte": parte,
            "fecha_auto": a["fecha_auto"], "fecha_estado": fe, "dias": dias, "vencimiento": t.fecha,
            "estado": "En término", "observaciones": "Fecha del estado propuesta por la app: corríjala si fue otra.",
        })

    def nombre_archivo(self, nombre: str):
        prefijo = str(self.auto.get("prefijo") or "").strip()
        if isinstance(self.auto.get("prefijo"), float):
            prefijo = str(int(self.auto["prefijo"]))
        base = f"{prefijo + ' ' if prefijo else ''}Auto {nombre} {self.rad.corto}.docx"
        if config.PRACTICA:  # que un auto de práctica nunca se confunda con uno real
            base = "PRÁCTICA " + base
        self.r.nombre_archivo = re.sub(r'[\\/:*?"<>|]', "-", base)

    def comprobar_partes(self, *grupos):
        for clave, etiqueta in grupos:
            if not len(self.ctx[clave]):
                self.error(f"No hay {etiqueta} registrados en la hoja Partes para el radicado {self.rad.guiones}.")

    # ================================================================== DEMANDA
    def admite_demanda(self):
        a = self.auto
        self.comprobar_partes(("demandantes", "demandantes"), ("demandados", "demandados"))
        antecedente = a.get("antecedente") or "Reparto"
        bloques_informe = {"Reparto": "IC_REPARTO", "Subsanación": "IC_SUBSANACION",
                           "Conflicto de competencia resuelto por el superior": "IC_SUPERIOR",
                           "Remitido por otro despacho": "IC_REMITIDO"}
        self.poner_informe(bloques_informe.get(antecedente, "IC_REPARTO"))
        venc = None
        if antecedente == "Subsanación":
            self.requerir(a["fecha_inadmisorio"], "Falta la fecha del auto inadmisorio.")
            self.requerir(a["fecha_escrito"], "Falta la fecha de la subsanación.")
            venc = self.vencimiento_inadmisorio()
            if venc and a["fecha_escrito"] and a["fecha_escrito"] > venc:
                self.aviso("La subsanación se presentó después del vencimiento: ¿no corresponde rechazar la demanda?")
            self.b("ADM_MOTIVA_SUBSANACION", vencimiento=venc)
        elif antecedente.startswith("Conflicto"):
            self.requerir(a.get("origen"), "Falta el superior que resolvió el conflicto (columna «Superior o despacho de origen»).")
            self.requerir(a.get("providencia_origen"), "Falta la providencia del superior.")
            self.b("ADM_MOTIVA_SUPERIOR")
        elif antecedente.startswith("Remitido"):
            self.requerir(a.get("origen"), "Falta el despacho de origen.")
            self.b("ADM_MOTIVA_REMITIDO")
        else:
            self.b("ADM_MOTIVA_REPARTO")
        self.motivacion_adicional()
        self.b("DISPONE")
        if antecedente.startswith("Conflicto"):
            self.b("ADM_OBEDEZCASE")
        self.personerias()
        self.b("ADM_ADMITIR")
        self._notificacion_admision()
        demandados = self.ctx["demandados"]
        hay_entidad = any(p.entidad for p in demandados)
        if si(a.get("andje")):
            self.b("ADM_ANDJE")
        elif hay_entidad and a.get("andje") in (None, ""):
            self.aviso("Hay una entidad pública demandada: indique si se notifica a la ANDJE (columna «Notificar a la ANDJE»).")
        if si(a.get("oficio_reparto")):
            self.b("ADM_OFICIO_REPARTO")
        self.ordenes_adicionales()
        if si(a.get("advertir_documentos"), True):
            self.b("ADM_ADVERTENCIA")
        if self.clase.tipo == "fuero_sindical" or (self.nuevo and self.clase.tipo in ("otro_fuero", "acoso", "disolucion")):
            self.b("ADM_CIERRE_ESPECIAL")
        self.recordatorio(True)
        self.firma()
        if antecedente == "Subsanación":
            self.resolver_control("Inadmite demanda", fecha_subsanacion=a["fecha_escrito"])
        self.nombre_archivo("Admite Demanda")

    def _notificacion_admision(self):
        a = self.auto
        demandados = self.ctx["demandados"]
        a_cargo = a.get("notificacion_a_cargo") or ""
        entidades = [p for p in demandados if p.entidad]
        privados = [p for p in demandados if not p.entidad]
        if not a_cargo:
            a_cargo = "Parte actora y Secretaría (entidades públicas)" if entidades and privados else (
                "Secretaría" if entidades else "Parte actora")
            self.aviso(f"No se indicó a cargo de quién está la notificación: se usa «{a_cargo}».")
        if a_cargo == "Secretaría":
            por_sec, por_parte = list(demandados), []
        elif a_cargo == "Parte actora":
            por_sec, por_parte = [], list(demandados)
        else:
            por_sec, por_parte = entidades, privados
        tipo = self.clase.tipo
        if tipo == "ordinario":
            for grupo, secretaria in ((Grupo(por_parte), False), (Grupo(por_sec), True)):
                if not grupo.n:
                    continue
                if self.nuevo:
                    self.b("ADM_NOTIF_NUEVO", grupo=grupo, por_secretaria=secretaria,
                           solo_entidades=all(p.entidad for p in grupo))
                elif secretaria:
                    self.b("ADM_NOTIF_SECRETARIA", grupo=grupo, con_cinco=grupo.tiene_entidad_5)
                else:
                    self.b("ADM_NOTIF_PARTE", grupo=grupo)
        elif tipo in ("fuero_sindical", "acoso", "otro_fuero"):
            grupo = Grupo(list(demandados))
            if self.nuevo:
                self.b("ADM_TRASLADO_ESPECIAL_NUEVO", grupo=grupo, por_secretaria=a_cargo == "Secretaría")
            else:
                self.b("ADM_TRASLADO_ESPECIAL_ANTERIOR", grupo=grupo)
            if tipo == "fuero_sindical":
                if self.ctx["organizaciones"].n:
                    self.b("ADM_SINDICATO_NUEVO" if self.nuevo else "ADM_SINDICATO_ANTERIOR")
                else:
                    self.aviso("Fuero sindical sin organización sindical registrada en Partes (rol «Organización "
                               "sindical»): no se incluye la orden de notificarla.")
        elif tipo == "disolucion":
            self.b("ADM_DISOLUCION_NUEVO" if self.nuevo else "ADM_DISOLUCION_ANTERIOR",
                   por_secretaria=a_cargo == "Secretaría")

    def _falencias(self, aplica: str) -> list[str]:
        catalogo = self.datos.despacho.get("catalogo", {})
        textos = []
        for fila in self.datos.de_auto(self.datos.falencias, self.r.id):
            codigo = str(fila.get("codigo") or "").strip().split(" ")[0].upper()
            detalle = str(fila.get("detalle") or "").strip().rstrip(".")
            item = catalogo.get(codigo)
            if item is None:
                self.error(f"Falencias: el código «{codigo}» no está en el catálogo de despacho.xlsx.")
                continue
            if item.get("aplica_a") and item["aplica_a"] != aplica:
                self.aviso(f"Falencias: el código {codigo} es del catálogo de «{item['aplica_a']}», no de «{aplica}».")
            texto = llenar_detalle(str(item.get("texto") or "{detalle}"), detalle)
            if codigo.endswith("99") and not detalle:
                self.error(f"Falencias: la falencia {codigo} (texto libre) no tiene detalle.")
            if aplica != "Demanda":
                textos.append(texto)
                continue
            norma = item.get("norma_nueva") if self.nuevo else item.get("norma_anterior")
            if self.nuevo and not norma and item.get("norma_anterior"):
                self.aviso(f"La falencia {codigo} no tiene norma de la Ley 2452 en el catálogo: se redacta sin norma.")
            if norma:
                textos.append(self.t("FALENCIA_CON_NORMA", norma=norma, texto=texto))
            else:
                textos.append(self.t("FALENCIA_SIN_NORMA", texto=texto))
        return textos

    def inadmite_demanda(self):
        a = self.auto
        self.comprobar_partes(("demandantes", "demandantes"), ("demandados", "demandados"))
        antecedente = a.get("antecedente") or "Reparto"
        self.poner_informe({"Subsanación": "IC_SUBSANACION",
                            "Conflicto de competencia resuelto por el superior": "IC_SUPERIOR",
                            "Remitido por otro despacho": "IC_REMITIDO"}.get(antecedente, "IC_REPARTO"))
        falencias = self._falencias("Demanda")
        if not falencias:
            self.error("Inadmite demanda: no hay falencias en la hoja Falencias para este ID.")
        self.b("INAD_MOTIVA", falencias=falencias)
        self.motivacion_adicional()
        self.b("INAD_CIERRE_MOTIVA")
        self.b("DISPONE", frase_dispone="De acuerdo con lo anterior, se DISPONE:")
        self.personerias()
        self.b("INAD_RESUELVE")
        self.ordenes_adicionales()
        self.recordatorio(False)
        self.firma()
        self.registrar("Inadmite demanda", "parte demandante", 5)
        self.nombre_archivo("Inadmite Demanda")

    def rechaza_demanda(self):
        a = self.auto
        causal = a.get("causal") or ""
        if not causal or causal.startswith("Tutela"):
            self.error("Rechaza demanda: escoja la causal de rechazo (columna «Causal de rechazo»).")
            causal = causal or "No subsanó"
        self.comprobar_partes(("demandantes", "demandantes"))
        if causal in ("No subsanó", "Subsanó por fuera del término", "Subsanación deficiente"):
            self.requerir(a["fecha_inadmisorio"] or self._hay_control("Inadmite demanda"),
                          "Falta la fecha del auto inadmisorio.")
            venc = self.vencimiento_inadmisorio()
            if causal == "No subsanó":
                self.no_prematuro(venc, "Rechazo por no subsanar")
            elif causal == "Subsanación deficiente":
                self.no_prematuro(venc, "Rechazo por subsanación deficiente: la parte aún podía completar la corrección",
                                  estricto=False)
            if causal == "No subsanó":
                self.poner_informe("IC_NO_SUBSANO")
                if a["fecha_escrito"]:
                    self.aviso("Hay fecha de subsanación pero la causal es «No subsanó».")
            elif causal == "Subsanó por fuera del término":
                self.poner_informe("IC_SUBSANO_TARDE")
                self.requerir(a["fecha_escrito"], "Falta la fecha de la subsanación.")
                if venc and a["fecha_escrito"] and a["fecha_escrito"] <= venc:
                    self.aviso("La subsanación está dentro del término: revise la causal.")
            else:
                self.poner_informe("IC_SUBSANO_DEFICIENTE")
                self.requerir(a["fecha_escrito"], "Falta la fecha de la subsanación.")
                self.requerir(a.get("falencias_persisten"), "Escriba las falencias que no se corrigieron.")
                if venc and a["fecha_escrito"] and a["fecha_escrito"] > venc:
                    self.aviso("La subsanación está por fuera del término: ¿la causal no es «Subsanó por fuera del término»?")
            self.b("RECH_ANTECEDENTE", causal=causal)
            self.motivacion_adicional()
            if causal == "No subsanó":
                self.b("RECH_NO_SUBSANO", vencimiento=venc)
                motivo = "no haber sido subsanada"
            elif causal == "Subsanó por fuera del término":
                self.b("RECH_SUBSANO_TARDE", vencimiento=venc)
                motivo = "no haber sido subsanada dentro del término legal"
            else:
                self.b("RECH_DEFICIENTE", persisten=self.lineas(a.get("falencias_persisten")))
                motivo = "no haber sido subsanada en debida forma"
            self.b("RECH_RESUELVE_SUBSANACION", motivo_rechazo=motivo)
            self.ordenes_adicionales()
            self.b("LIBRESE_OFICIO")
            self.firma()
            self.resolver_control("Inadmite demanda", fecha_subsanacion=a["fecha_escrito"])
            self.nombre_archivo("Rechaza Demanda")
        elif causal == "Falta de competencia o jurisdicción":
            self.poner_informe("IC_SUBSANACION" if a["fecha_escrito"] else "IC_REPARTO")
            self.requerir(a.get("factor"), "Falta el factor de competencia.")
            self.requerir(a.get("remitir_a"), "Falta a quién se remite el expediente (columna «Remitir a»).")
            self.requerir(a.get("motivacion"), "Escriba la motivación de la falta de competencia en «Motivación adicional».")
            falta_de = FALTA_DE.get(a.get("factor") or "", "competencia")
            self.b("RECH_COMPETENCIA_MOTIVA", falta_de=falta_de)
            self.motivacion_adicional()
            self.b("RECH_COMPETENCIA_CONCLUSION")
            self.b("DISPONE")
            self.b("RECH_COMPETENCIA_RESUELVE", falta_de=falta_de)
            self.ordenes_adicionales()
            self.b("LIBRESE_OFICIO")
            self.firma()
            self.resolver_control("Inadmite demanda")
            self.nombre_archivo("Rechaza Demanda por Competencia")
        else:  # intervención ad excludendum extemporánea
            self.comprobar_partes(("intervinientes", "intervinientes ad excludendum"))
            self.poner_informe("IC_AD_EXCLUDENDUM")
            self.requerir(a["vencimiento"], "Escriba en «Vencimiento del término» cuándo vencía el término de la interviniente.")
            self.requerir(a["fecha_escrito"], "Falta la fecha de radicación de la demanda de intervención.")
            self.b("RECH_AD_EXCLUDENDUM", vencimiento=a["vencimiento"])
            self.motivacion_adicional()
            self.b("DISPONE", frase_dispone="De conformidad con lo considerado, se DISPONE:")
            self.personerias()
            self.b("RECH_AD_EXCLUDENDUM_RESUELVE")
            self._siguiente_paso(pendientes=0)
            self.firma()
            self.nombre_archivo("Rechaza Intervención Ad Excludendum")

    def _hay_control(self, tipo) -> bool:
        return any(_dig(c.get("radicado")) == self.dig and c.get("tipo") == tipo for c in self.datos.control)

    def _siguiente_paso(self, pendientes: int):
        a = self.auto
        paso = a.get("siguiente_paso") or ""
        if not paso:
            paso = "Ingrese al Despacho al vencer el término" if pendientes else "Ninguno"
            if not pendientes:
                self.aviso("No se indicó el siguiente paso: ¿fijar fecha de audiencia?")
        if paso == "Fijar fecha de audiencia":
            self.requerir(a["fecha_audiencia"], "Falta la fecha de la audiencia.")
            self.requerir(a.get("hora_audiencia"), "Falta la hora de la audiencia.")
            self.b("AUDIENCIA_FIJAR", continuacion=si(a.get("audiencia_continuacion")))
            self.ordenes_adicionales()
        else:
            self.ordenes_adicionales()
            if paso.startswith("Ingrese"):
                texto = "Vencidos los términos anteriores" if pendientes > 1 else "Vencido el término concedido"
                self.b("VENCIDO_INGRESE", texto_vencido=texto)

    # ================================================================== CONTESTACIÓN
    def contestacion(self):
        a = self.auto
        filas = self.datos.de_auto(self.datos.contestaciones, self.r.id)
        if not filas:
            self.error("No hay filas en la hoja Contestaciones para este ID.")
        catalogo = self.datos.despacho.get("catalogo", {})
        ds = []
        for i, fila in enumerate(filas, start=1):
            fila = _fechas(fila, FECHAS_CONT, self.r.errores, f"Contestaciones fila {fila.get('_fila')}")
            persona = self.datos.persona(self.dig, fila.get("demandado"))
            if persona is None:
                self.error(f"Contestaciones: «{fila.get('demandado')}» no está en la hoja Partes de este radicado.")
                persona = Persona({"nombre": fila.get("demandado") or "«DEMANDADO»", "tipo_persona": "Sociedad"})
            donde = f"Contestaciones ({persona.NOMBRE})"
            self.no_posteriores(fila, "Contestaciones", ("fecha_envio", "fecha_acuse", "fecha_contestacion",
                                                         "fecha_inadmisorio", "fecha_estado", "fecha_subsanacion"), donde)
            self.estado_tras_auto(fila.get("fecha_inadmisorio"), fila.get("fecha_estado"), donde)
            if isinstance(fila.get("fecha_envio"), date) and isinstance(fila.get("fecha_acuse"), date) \
                    and fila["fecha_acuse"] < fila["fecha_envio"]:
                self.error(f"{donde}: el acuse de recibo ({fecha_numerica(fila['fecha_acuse'])}) es anterior al envío "
                           f"({fecha_numerica(fila['fecha_envio'])}).")
            d = Fila(fila)
            d.update(quien=persona.quien, a_quien=persona.a_quien, de_quien=persona.de_quien, fem=persona.fem,
                     plural=False, NOMBRE=persona.NOMBRE, persona=persona)
            d["correo"] = fila.get("correo") or persona.correo
            forma = fila.get("forma_notificacion") or ""
            d["forma"] = forma
            d["por_secretaria"] = forma == "Electrónica por Secretaría"
            resultado = fila.get("resultado") or ""
            d["resultado"] = resultado
            if not resultado:
                self.error(f"Contestaciones: falta el resultado para {persona.NOMBRE}.")
            # Término para contestar
            d["en_termino"] = True
            if forma in ("Electrónica por la parte actora", "Electrónica por Secretaría", "Curador ad litem") \
                    and resultado not in POST_INADMISION:
                base = d["fecha_acuse"] or d["fecha_envio"]
                if not base:
                    self.error(f"Contestaciones: falta la fecha del acuse o del envío para {persona.NOMBRE}.")
                traslado = self.clase.traslado
                calculado = None
                if traslado and base:
                    t = self.termino(vencimiento_contestacion, base, traslado,
                                     entidad_5=persona.entidad_5 and forma != "Curador ad litem",
                                     nuevo=self.nuevo, quien=persona.NOMBRE, base_es_envio=not d["fecha_acuse"])
                    calculado = t.fecha
                elif not traslado:
                    self.aviso(f"En esta clase de proceso y régimen la contestación no tiene término escrito: "
                               f"escriba el vencimiento de {persona.NOMBRE} si lo necesita.")
                venc = d["vencimiento"] or calculado
                if d["vencimiento"] and calculado and d["vencimiento"] != calculado:
                    self.aviso(f"{persona.NOMBRE}: el vencimiento del Excel ({fecha_numerica(d['vencimiento'])}) no "
                               f"coincide con el calculado ({fecha_numerica(calculado)}). Se usa el del Excel.")
                d["vencimiento"] = venc
                if resultado == "No contestó":
                    self.no_prematuro(venc, f"{persona.NOMBRE}: tener por no contestada la demanda")
                if d["fecha_contestacion"] and venc:
                    d["en_termino"] = d["fecha_contestacion"] <= venc
                if resultado == "Contestada en término" and not d["en_termino"]:
                    self.aviso(f"{persona.NOMBRE}: la contestación está por fuera del término pero el resultado dice «en término».")
                if resultado == "No contestada – extemporánea" and d["en_termino"] and d["fecha_contestacion"]:
                    self.aviso(f"{persona.NOMBRE}: la contestación está dentro del término pero el resultado dice «extemporánea».")
                if resultado == "No contestada – extemporánea":
                    d["en_termino"] = False
            elif forma == "Conducta concluyente" and not d["fecha_contestacion"]:
                self.aviso(f"{persona.NOMBRE}: falta la fecha en que allegó poder y contestación.")
            # Defectos de la contestación
            if resultado == "Inadmitida":
                textos = []
                for codigo in re.split(r"[,;\s]+", str(fila.get("defectos") or "")):
                    codigo = codigo.strip().upper()
                    if not codigo:
                        continue
                    item = catalogo.get(codigo)
                    if item is None:
                        self.error(f"Contestaciones: el defecto «{codigo}» no está en el catálogo.")
                        continue
                    textos.append(llenar_detalle(str(item.get("texto") or "{detalle}"), ""))
                detalle = str(fila.get("detalle_defectos") or "").strip().rstrip(".")
                if not textos and not detalle:
                    self.error(f"Contestaciones: indique los defectos de la contestación de {persona.NOMBRE}.")
                texto = "; además, ".join(textos)
                if detalle:
                    texto = f"{texto}; en particular, {detalle}" if texto else detalle
                d["defectos_texto"] = texto or "«defectos»"
            # Subsanación de la contestación
            if resultado in POST_INADMISION:
                if not d["fecha_inadmisorio"]:
                    self._fechas_contestacion_desde_control(d)
                self.requerir(d["fecha_inadmisorio"], f"Contestaciones: falta la fecha del auto que inadmitió la "
                                                      f"contestación de {persona.NOMBRE}.")
                if not d["fecha_estado"] and d["fecha_inadmisorio"] and self.cal:
                    try:
                        d["fecha_estado"] = estado_propuesto(self.cal, d["fecha_inadmisorio"])
                        self.aviso(f"{persona.NOMBRE}: se usa como estado del inadmisorio el día hábil siguiente "
                                   f"({fecha_numerica(d['fecha_estado'])}).")
                    except FaltanFestivos as e:
                        self.r.falta_anio = e.anio
                d["venc_subsanacion"] = self.termino(vencimiento_desde_estado, d["fecha_estado"], 5,
                                                     titulo=f"Subsanar la contestación – {persona.NOMBRE}").fecha
                vs = d["venc_subsanacion"]
                if resultado == "No contestada – no subsanó":
                    self.no_prematuro(vs, f"{persona.NOMBRE}: no subsanó la contestación")
                elif resultado == "No contestada – subsanó deficientemente":
                    self.no_prematuro(vs, f"{persona.NOMBRE}: subsanación deficiente (aún podía completarla)",
                                      estricto=False)
                if resultado != "No contestada – no subsanó":
                    self.requerir(d["fecha_subsanacion"], f"Contestaciones: falta la fecha de la subsanación de {persona.NOMBRE}.")
                if resultado == "No contestada – subsanó deficientemente":
                    self.requerir(d.get("defecto_persiste"), f"Contestaciones: escriba el defecto que persiste ({persona.NOMBRE}).")
                    if vs and d["fecha_subsanacion"] and d["fecha_subsanacion"] > vs:
                        self.aviso(f"{persona.NOMBRE}: la subsanación está por fuera del término.")
                if resultado == "No contestada – subsanó por fuera del término" and vs and d["fecha_subsanacion"] \
                        and d["fecha_subsanacion"] <= vs:
                    self.aviso(f"{persona.NOMBRE}: la subsanación está dentro del término.")
            ds.append(d)

        # --- informe
        hechos = []
        if any(d["forma"] == "Electrónica por Secretaría" and d["resultado"] not in POST_INADMISION for d in ds):
            hechos.append("la Secretaría del Despacho efectuó trámite de notificación")
        if any(d["forma"] == "Electrónica por la parte actora" and d["resultado"] not in POST_INADMISION for d in ds):
            hechos.append("la parte actora aportó trámite de notificación")
        contestaron = [d for d in ds if d["fecha_contestacion"] and d["resultado"] not in POST_INADMISION]
        if contestaron:
            gc = _grupo(contestaron)
            hechos.append(f"{rol_el(gc, 'demandado')} presentaron escritos" if gc.plural else
                          "la parte demandada presentó escrito")
            hechos[-1] += " de contestación de la demanda"
        for d in ds:
            if d["resultado"] == "No contestada – no subsanó":
                hechos.append(f"venció el término concedido a {d['quien']} para subsanar la contestación de la demanda "
                              "sin que allegara escrito de subsanación")
            elif d["resultado"] in POST_INADMISION:
                hechos.append(f"{d['quien']} allegó escrito de subsanación de la contestación de la demanda")
            elif d["resultado"] == "No contestó":
                hechos.append(f"venció el término para contestar la demanda sin que {d['quien']} presentara escrito de contestación")
        reforma = a.get("reforma") or "No hay reforma"
        if reforma != "No hay reforma":
            hechos.append("la parte actora presentó reforma de la demanda")
        self.poner_informe("IC_CONTESTACION", hechos_informe=hechos or ["obran actuaciones pendientes por resolver"])

        # --- parte motiva
        primero = True
        for d in ds:
            res, forma = d["resultado"], d["forma"]
            if res in POST_INADMISION:
                self.b("CONT_INADMISORIO_PREVIO", d=d, primero=primero)
                primero = False
                if res == "No contestada – subsanó deficientemente":
                    self.b("CONT_SUBSANACION_DEFICIENTE", d=d)
                elif res == "No contestada – subsanó por fuera del término":
                    self.b("CONT_SUBSANACION_TARDIA", d=d)
                self.b("CONT_EFECTO_NO_CONTESTADA", d=d, por_subsanacion=True)
                continue
            if forma in ("Electrónica por la parte actora", "Electrónica por Secretaría"):
                self.b("CONT_NOTIF_ELECTRONICA", d=d, primero=primero)
                primero = False
                self.b("CONT_TERMINO", d=d)
            elif forma == "Curador ad litem":
                self.b("CONT_CURADOR", d=d, primero=primero)
                primero = False
                self.b("CONT_TERMINO", d=d)
            elif forma == "Conducta concluyente":
                self.b("CONT_CONDUCTA", d=d, primero=primero)
                primero = False
            if res in ("No contestada – extemporánea", "No contestó"):
                self.b("CONT_EFECTO_NO_CONTESTADA", d=d, por_subsanacion=False)
        contestadas = [d for d in ds if d["resultado"] == "Contestada en término"]
        inadmitidas = [d for d in ds if d["resultado"] == "Inadmitida"]
        if contestadas:
            self.b("CONT_CONTESTADAS", grupo=_grupo(contestadas))
        for d in inadmitidas:
            self.b("CONT_INADMITIDA", d=d)

        venc_reforma = None
        demandados_reforma = notificados_estado = nuevos = Grupo([])
        if reforma != "No hay reforma":
            self.requerir(a["fecha_reforma"], "Falta la fecha de la reforma de la demanda.")
            vencs = [d["vencimiento"] for d in ds if d.get("vencimiento") and d["forma"] != "Conducta concluyente"]
            if any(d["forma"] == "Conducta concluyente" for d in ds):
                self.aviso("Hay demandados notificados por conducta concluyente en este auto: el término para "
                           "reformar aún no ha empezado a correr para ellos.")
            elif vencs:
                venc_reforma = self.termino(vencimiento_reforma, max(vencs)).fecha
                if venc_reforma and a["fecha_reforma"] and reforma == "Admitir" and a["fecha_reforma"] > venc_reforma:
                    self.aviso("La reforma se presentó después del término calculado: ¿no corresponde rechazarla?")
            nombres_nuevos = [x.strip() for x in str(a.get("nuevos_demandados") or "").split(";") if x.strip()]
            lista_nuevos = []
            for n in nombres_nuevos:
                p = self.datos.persona(self.dig, n)
                if p is None:
                    self.aviso(f"Reforma: «{n}» no está en la hoja Partes.")
                    p = Persona({"nombre": n, "tipo_persona": "Sociedad"})
                lista_nuevos.append(p)
            nuevos = Grupo(lista_nuevos)
            existentes = [p for p in self.ctx["todos_demandados"] if norm(p.nombre) not in {norm(x.nombre) for x in lista_nuevos}]
            notificados_estado = Grupo(existentes)
            demandados_reforma = Grupo(existentes + lista_nuevos)
            if reforma == "Admitir":
                self.b("REFORMA_ADMITE_MOTIVA", venc_reforma=venc_reforma)
            else:
                self.requerir(venc_reforma or a["vencimiento"], "No se pudo calcular el término para reformar: "
                              "escríbalo en «Vencimiento del término».")
                self.b("REFORMA_RECHAZA_MOTIVA", venc_reforma=venc_reforma or a["vencimiento"])
        if a["audiencia_cancelada"]:
            self.b("AUDIENCIA_CANCELADA")
        self.motivacion_adicional()
        self.b("DISPONE")

        # --- resuelve
        notificadas = [d for d in ds if d["forma"] in ("Electrónica por la parte actora", "Electrónica por Secretaría",
                                                         "Curador ad litem") and d["resultado"] not in POST_INADMISION]
        conducta = [d for d in ds if d["forma"] == "Conducta concluyente" and d["resultado"] not in POST_INADMISION]
        if notificadas:
            self.b("CONT_ORD_NOTIFICADAS", grupo=_grupo(notificadas))
        if conducta:
            self.b("CONT_ORD_CONDUCTA", grupo=_grupo(conducta))
        self.personerias()
        if contestadas:
            self.b("CONT_ORD_CONTESTADA", grupo=_grupo(contestadas))
        if inadmitidas:
            self.b("CONT_ORD_INADMITE", grupo=_grupo(inadmitidas))
        for d in ds:
            motivo = {
                "No contestada – extemporánea": "por haberse presentado el escrito de contestación por fuera del término legal",
                "No contestó": "por no haber presentado escrito de contestación dentro del término legal",
                "No contestada – no subsanó": f"por no haber subsanado, dentro del término legal, los defectos señalados en auto del {fecha_corta(d['fecha_inadmisorio'])}",
                "No contestada – subsanó deficientemente": f"por no haber subsanado en debida forma los defectos señalados en auto del {fecha_corta(d['fecha_inadmisorio'])}",
                "No contestada – subsanó por fuera del término": f"por no haber subsanado dentro del término legal los defectos señalados en auto del {fecha_corta(d['fecha_inadmisorio'])}",
            }.get(d["resultado"])
            if motivo:
                self.b("CONT_ORD_NO_CONTESTADA", d=d, motivo=motivo)
        if reforma == "Admitir":
            self.b("REFORMA_ADMITE", demandados_reforma=demandados_reforma, notificados_estado=notificados_estado,
                   nuevos=nuevos)
        elif reforma == "Rechazar por extemporánea":
            self.b("REFORMA_RECHAZA")
        pendientes = len(inadmitidas) + (1 if reforma == "Admitir" else 0)
        self._siguiente_paso(pendientes)
        self.recordatorio(True)
        self.firma()

        # --- control de términos
        for d in inadmitidas:
            self.registrar("Inadmite contestación", d["NOMBRE"], 5)
        for d in ds:
            if d["resultado"] in POST_INADMISION or d["resultado"] == "Contestada en término":
                self.resolver_control("Inadmite contestación", d["NOMBRE"], d.get("fecha_subsanacion"))

        partes_nombre = []
        if inadmitidas:
            partes_nombre.append("Inadmite Contestación")
        elif any(d["resultado"].startswith("No contest") for d in ds):
            partes_nombre.append("Tiene por No Contestada")
        else:
            partes_nombre.append("Tiene por Contestada")
        if reforma == "Admitir":
            partes_nombre.append("Admite Reforma")
        elif reforma == "Rechazar por extemporánea":
            partes_nombre.append("Rechaza Reforma")
        if (a.get("siguiente_paso") or "") == "Fijar fecha de audiencia":
            partes_nombre.append("Fija Fecha")
        self.nombre_archivo(" ".join(partes_nombre))

    def _fechas_contestacion_desde_control(self, d):
        for c in reversed(self.datos.control):
            if _dig(c.get("radicado")) == self.dig and c.get("tipo") == "Inadmite contestación" and \
                    norm(d["NOMBRE"]) in norm(c.get("parte")):
                d["fecha_inadmisorio"] = a_fecha(c.get("fecha_auto"))
                d["fecha_estado"] = d["fecha_estado"] or a_fecha(c.get("fecha_estado"))
                self.aviso(f"{d['NOMBRE']}: fechas del inadmisorio tomadas del control de términos.")
                return

    # ================================================================== TUTELA
    def _tutela(self):
        filas = self.datos.de_auto(self.datos.tutela, self.r.id)
        if not filas:  # se reutiliza la del último auto de tutela del mismo radicado
            ids = [Datos._id(x["id"]) for x in self.datos.autos if _dig(x["radicado"]) == self.dig]
            filas = [f for f in self.datos.tutela if Datos._id(f.get("id_auto")) in ids]
            if filas:
                self.aviso(f"Se usan los datos de tutela del auto {filas[-1].get('id_auto')}.")
        fila = _fechas(filas[-1] if filas else {}, FECHAS_TUT, self.r.errores, "Tutela")
        tutela = Fila(fila)
        accionante = self.ctx["accionante"]
        if not self.datos.partes_de(self.dig, "Accionante"):
            self.error("No hay accionante en la hoja Partes para este radicado.")
        calidad = fila.get("calidad") or "En nombre propio"
        repr_ = str(fila.get("representado") or "").strip().upper()
        doc_repr = str(fila.get("doc_representado") or "").strip()
        if calidad == "En representación de menor de edad":
            texto = f"en representación de la persona menor de edad {repr_ or '«REPRESENTADO»'}"
            if doc_repr:
                texto += f", identificada con {doc_repr}"
        elif calidad == "A través de apoderado":
            aps = self.apoderados()
            fem = aps[0].fem if aps else False
            texto = f"a través de {'apoderada' if fem else 'apoderado'} judicial"
        elif calidad == "Como agente oficioso":
            texto = f"como {'agente oficiosa' if accionante.fem else 'agente oficioso'} de {repr_ or '«AGENCIADO»'}"
        else:
            texto = "en nombre propio"
        origen = fila.get("origen") or "Oficina de reparto (correo electrónico)"
        if origen == "Tutela en Línea":
            origen_texto = "la oficina de reparto, a través de la plataforma Tutela en Línea"
        elif origen == "Remitida por otro despacho":
            origen_texto = str(fila.get("despacho_remitente") or "«despacho que la remitió»")
        else:
            origen_texto = "la oficina de reparto"
        pretension = str(fila.get("pretension") or "").strip()
        if pretension and pretension[-1] not in ".”\"":
            pretension += "."
        elif pretension.endswith(("”", '"')):
            pretension += "."
        tutela["pretension"] = pretension
        self.ctx.update(tutela=tutela, calidad_texto=texto, origen_texto=origen_texto)
        if not len(self.ctx["accionados"]):
            self.error("No hay accionados en la hoja Partes para este radicado.")
        return tutela

    def admite_tutela(self):
        tutela = self._tutela()
        self.poner_informe("IC_TUTELA_REPARTO", tutela=True)
        if not tutela.get("archivos"):
            self.aviso("Tutela: falta la descripción de archivos y folios del reparto.")
        self.requerir(tutela.get("derechos"), "Tutela: faltan los derechos invocados.")
        self.requerir(tutela.get("pretension"), "Tutela: falta la pretensión.")
        dias_informe = tutela.get("termino_informe")
        if dias_informe not in (None, ""):
            try:
                n = float(str(dias_informe).replace(",", "."))
            except ValueError:
                n = 0
            if not (1 <= n <= 3) or not n.is_integer():
                self.error(f"Tutela: el término para rendir el informe es de uno a tres días (art. 19 del Decreto "
                           f"2591 de 1991); en la hoja dice «{dias_informe}».")
        self.b("TUT_ASUMIR")
        for ap in self.apoderados():
            self.b("TUT_PERSONERIA", ap=ap)
        self.b("TUT_ADMITIR")
        self.motivacion_adicional()
        medida = tutela.get("medida") or "No solicitada"
        razones = self.lineas(tutela.get("medida_razones"))
        if medida != "No solicitada":
            self.requerir(tutela.get("medida_solicitada"), "Tutela: describa la medida provisional solicitada.")
            if medida == "Se resolverá en el fallo":
                self.b("TUT_MEDIDA_DIFERIDA", razones=razones)
                self.borrador("la medida provisional que se resolverá en el fallo")
            else:
                self.requerir(razones, "Tutela: escriba las razones de la decisión sobre la medida provisional.")
                self.b("TUT_MEDIDA_NEGADA" if medida == "Negada" else "TUT_MEDIDA_CONCEDIDA", razones=razones)
        self.ordenes_adicionales(como_parrafos=True)
        acc, vin = self.ctx["accionados"], self.ctx["vinculados"]
        destinatarios = rol_el(acc, "accionado") + (" y " + rol_el(vin, "vinculado") if vin.n else "")
        self.b("TUT_ACUERDO", destinatarios=destinatarios, destinatarios_plural=(acc.n + vin.n) > 1,
               que_remitir="la contestación de la tutela", **self._vacancia(tutela))
        self.b("LIBRESE_OFICIO")
        self.firma(tutela=True)
        self.resolver_control("Inadmite tutela")
        extra = {"Negada": " Niega Medida", "Concedida": " Concede Medida",
                 "Se resolverá en el fallo": " Difiere Medida"}.get(medida, "")
        self.nombre_archivo("Admite Tutela" + extra)

    def _vacancia(self, tutela):
        aviso = si(tutela.get("aviso_vacancia"))
        fa = self.auto["fecha_auto"]
        if not aviso or not fa:
            return {"aviso_vacancia": False, "vacancia": (None, None)}
        anio = fa.year if fa.month == 12 else fa.year - 1
        rango = (self.cal.vacancias.get(anio) if self.cal else None) or vacancia_por_defecto(anio)
        return {"aviso_vacancia": True, "vacancia": rango}

    def inadmite_tutela(self):
        tutela = self._tutela()
        self.poner_informe("IC_TUTELA_REPARTO", tutela=True)
        reqs = self._falencias("Tutela")
        if not reqs:
            self.error("Inadmite tutela: no hay requerimientos en la hoja Falencias (códigos T…) para este ID.")
        partes = [f"{romano_minuscula(i)}) {t}" for i, t in enumerate(reqs, start=1)]
        requerimientos = "; ".join(partes[:-1]) + (", y " + partes[-1] if len(partes) > 1 else (partes[0] if partes else ""))
        motivos = self.lineas(self.auto.get("motivacion"))
        motivo = motivos[0] if motivos else "la solicitud no reúne los requisitos previstos en el artículo 14 del Decreto 2591 de 1991."
        if motivo[-1] not in ".:":
            motivo += "."
        self.b("TUT_INADMITE_MOTIVA", motivo_inadmision=motivo, parrafos=motivos[1:])
        self.b("DISPONE", frase_dispone="En atención a lo anterior, se DISPONE:")
        self.b("TUT_INADMITE_RESUELVE", requerimientos=requerimientos)
        self.ordenes_adicionales()
        self.b("TUT_ACUERDO", destinatarios="la parte accionante", destinatarios_plural=False,
               que_remitir="el pronunciamiento", **self._vacancia(tutela))
        self.b("LIBRESE_OFICIO")
        self.firma(tutela=True)
        fc = tutela.get("fecha_comunicacion") or self.auto["fecha_auto"]
        if not tutela.get("fecha_comunicacion"):
            self.aviso("Inadmite tutela: el término de 3 días se cuenta desde la fecha del auto; corrija en el "
                       "control de términos la fecha de comunicación cuando la tenga.")
        self.registrar("Inadmite tutela", "parte accionante", 3, fecha_estado=fc)
        self.nombre_archivo("Inadmite Tutela")

    def rechaza_tutela(self):
        tutela = self._tutela()
        a = self.auto
        causal = a.get("causal") or ""
        if not causal.startswith("Tutela"):
            self.error("Rechaza tutela: escoja la causal «Tutela: …» en la columna «Causal de rechazo».")
            causal = "Tutela: no corrigió"
        if causal == "Tutela: falta de competencia":
            self.poner_informe("IC_TUTELA_REPARTO", tutela=True)
            self.requerir(a.get("factor"), "Falta el factor de competencia.")
            self.requerir(a.get("remitir_a"), "Falta a quién se remite la tutela (columna «Remitir a»).")
            self.requerir(a.get("motivacion"), "Escriba los hechos que definen la competencia en «Motivación adicional».")
            self.b("TUT_COMPETENCIA_MOTIVA")
            self.motivacion_adicional()
            if a.get("factor") == "Territorial":
                self.b("TUT_MARCO_TERRITORIAL")
            self.b("TUT_COMPETENCIA_CONCLUSION")
            self.ordenes_adicionales()
            self.firma(tutela=True)
            self.nombre_archivo("Remite Tutela por Competencia")
            return
        if causal in ("Tutela: temeridad", "Tutela: cosa juzgada"):
            self._rechazo_por_tutela_anterior(tutela, temeridad=causal == "Tutela: temeridad")
            return
        variante = "A" if causal == "Tutela: no corrigió" else "B"
        self.requerir(a["fecha_inadmisorio"] or self._hay_control("Inadmite tutela"), "Falta la fecha del auto inadmisorio.")
        if not a["fecha_inadmisorio"]:
            self._fechas_desde_control("Inadmite tutela")
        fc = tutela.get("fecha_comunicacion") or a["fecha_estado_inadmisorio"] or a["fecha_inadmisorio"]
        if not tutela.get("fecha_comunicacion"):
            tutela["fecha_comunicacion"] = fc
            self.aviso("Falta la fecha de comunicación del inadmisorio (hoja Tutela): se usa la del auto.")
        venc = a["vencimiento"] or self.termino(vencimiento_desde_estado, fc, 3,
                                                titulo="Término para corregir la tutela").fecha
        self.no_posteriores(tutela, "Tutela", ("fecha_comunicacion",))
        self.estado_tras_auto(a["fecha_inadmisorio"], tutela.get("fecha_comunicacion"), "Tutela",
                              que="comunicación del inadmisorio")
        if variante == "A":
            self.no_prematuro(venc, "Rechazo de la tutela por no corregirla")
        else:
            self.no_prematuro(venc, "Rechazo de la tutela por corrección insuficiente (aún podía completarla)",
                              estricto=False)
        if variante == "B":
            self.requerir(a["fecha_escrito"], "Falta la fecha del escrito de corrección.")
            self.requerir(a.get("falencias_persisten"), "Escriba qué no se corrigió (columna «Falencias no corregidas»).")
        self.poner_informe("IC_TUTELA_RECHAZO", tutela=True, variante=variante)
        self.b("TUT_RECHAZA_NO_CORRIGIO", variante=variante, vencimiento=venc)
        self.ordenes_adicionales()
        self.b("LIBRESE_OFICIO")
        self.firma(tutela=True)
        self.resolver_control("Inadmite tutela", fecha_subsanacion=a["fecha_escrito"])
        self.nombre_archivo("Rechaza Tutela")

    def _rechazo_por_tutela_anterior(self, tutela, temeridad: bool):
        """Rechazo por temeridad (art. 38 del Decreto 2591 de 1991) o por cosa juzgada constitucional. BORRADOR."""
        a = self.auto
        self.poner_informe("IC_TUTELA_REPARTO", tutela=True)
        previa = str(tutela.get("previa_radicado") or "").strip()
        despacho = str(tutela.get("previa_despacho") or "").strip()
        self.requerir(previa, "Falta el radicado de la tutela anterior (hoja Tutela, «Tutela anterior – radicado»).")
        self.requerir(despacho, "Falta el despacho que conoció la tutela anterior (hoja Tutela, «Tutela anterior – "
                                "despacho»).")
        if previa and _dig(previa) == self.dig:
            self.error("El radicado de la tutela anterior es el mismo de esta tutela: escriba el de la otra acción.")
        try:
            previa_texto = Radicado(previa).guiones_completo if previa else ""
        except ValueError:
            previa_texto = previa
            self.aviso(f"El radicado de la tutela anterior («{previa}») no tiene 23 dígitos: revíselo.")
        parrafos = self.lineas(a.get("motivacion"))
        self.requerir(parrafos, "Explique en «Motivación adicional» en qué coinciden las dos tutelas (partes, hechos "
                                "y pretensiones): ese texto va en la parte motiva.")
        self.no_posteriores(tutela, "Tutela", ("previa_fecha",))
        estado = tutela.get("previa_estado") or ""
        if temeridad:
            ap = None
            if si(tutela.get("compulsar_copias")):
                aps = self.apoderados()
                if aps:
                    ap = aps[0]
                else:
                    self.error("Para compulsar copias, registre al abogado en la hoja Apoderados con el ID de este "
                               "auto (nombre, cédula y tarjeta profesional).")
            self.aviso("Temeridad: la ley exige que la nueva tutela no tenga un motivo que la justifique, y la buena "
                       "fe se presume. Muchos despachos la declaran en la sentencia, después de oír a las partes; "
                       "use este rechazo solo si la duplicidad es evidente y la verificó en el sistema.")
            texto = despacho[3:] if despacho.lower().startswith("el ") else despacho
            a_despacho = ("al " if despacho.lower().startswith("el ") else "a ") + texto if despacho else "a «despacho»"
            self.b("TUT_RECHAZA_TEMERIDAD", parrafos=parrafos, ap=ap, a_despacho=a_despacho, previa=previa_texto)
            self.borrador("el rechazo de la tutela por temeridad")
        else:
            self.requerir(tutela.get("previa_fecha"), "Cosa juzgada: falta la fecha del fallo de la tutela anterior "
                                                      "(hoja Tutela).")
            if estado == "En trámite":
                self.error("Cosa juzgada: la tutela anterior sigue en trámite, así que no hay un fallo que haga "
                           "tránsito a cosa juzgada. Si es la misma tutela presentada dos veces, la causal es "
                           "«Tutela: temeridad».")
            elif not estado:
                self.error("Cosa juzgada: indique el estado de la tutela anterior (hoja Tutela, «Tutela anterior – "
                           "estado»).")
            elif estado == "Fallada (sin noticia de revisión)":
                self.aviso("Cosa juzgada: verifique si la Corte Constitucional ya decidió sobre la selección de la "
                           "tutela anterior. La cosa juzgada constitucional se produce cuando la excluye de revisión "
                           "o cuando dicta el fallo de revisión.")
            self.aviso("Cosa juzgada: con frecuencia se declara en la sentencia (improcedencia), después de oír a "
                       "las partes; use este rechazo solo si la identidad con la tutela anterior es evidente.")
            self.b("TUT_RECHAZA_COSA_JUZGADA", parrafos=parrafos, previa=previa_texto)
            self.borrador("el rechazo de la tutela por cosa juzgada")
        self.ordenes_adicionales()
        self.b("LIBRESE_OFICIO")
        self.firma(tutela=True)
        self.nombre_archivo("Rechaza Tutela por " + ("Temeridad" if temeridad else "Cosa Juzgada"))


# ---------------------------------------------------------------------------- ayudas

def _dig(v) -> str:
    from .textos import solo_digitos
    return solo_digitos(v)


def _grupo(ds) -> Grupo:
    return Grupo([d["persona"] for d in ds])


def llenar_detalle(texto: str, detalle: str) -> str:
    """Pone el detalle del caso en el texto del catálogo ({detalle})."""
    detalle = (detalle or "").strip()
    if "{detalle}" not in texto:
        return texto + (", " + detalle if detalle else "")
    i = texto.index("{detalle}")
    antes = texto[:i]
    if not detalle:
        salida = re.sub(r"[,;:]?\s*$", "", antes) + texto[i + len("{detalle}"):]
        return re.sub(r"\s{2,}", " ", salida).strip()
    if antes and (antes[-1].isalnum() or antes[-1] in ")»”"):
        return antes + ", " + detalle + texto[i + len("{detalle}"):]
    return antes + detalle + texto[i + len("{detalle}"):]


def armar(datos: Datos, bib: Biblioteca, id_auto) -> Resultado:
    return Armador(datos, bib, id_auto).armar()

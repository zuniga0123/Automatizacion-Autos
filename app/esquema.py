"""Estructura de los dos libros de Excel. Esta misma definición crea los libros, valida lo que se
lee y arma los formularios de la app. Para agregar una columna basta con agregarla aquí.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------- listas cerradas

TIPOS_AUTO = ["Admite demanda", "Inadmite demanda", "Rechaza demanda", "Contestación de la demanda",
              "Admite tutela", "Inadmite tutela", "Rechaza tutela"]
CLASES = [
    "Ordinario laboral de primera instancia",
    "Fuero sindical",
    "Fuero de maternidad",
    "Fuero por situación de discapacidad",
    "Fuero por prepensionado",
    "Acoso laboral",
    "Fuero circunstancial",
    "Disolución, liquidación y cancelación del registro sindical",
    "Acción de tutela",
]
REGIMENES = ["CPTSS anterior", "Ley 2452 de 2025"]
ROLES = ["Demandante", "Demandado", "Litisconsorte o vinculado", "Organización sindical",
         "Interviniente ad excludendum", "Accionante", "Accionado", "Vinculado (tutela)"]
TIPOS_PERSONA = ["Persona natural", "Sociedad", "Entidad pública", "Organización sindical"]
GENEROS = ["Masculino", "Femenino"]
TRATAMIENTOS = ["el señor", "la señora", "la sociedad", "la entidad", "la organización sindical",
                "el sindicato", "la", "el", "(ninguno)"]
TIPOS_DOC = ["CC", "CE", "NIT", "TI", "NUIP", "PA", "PPT", "PEP"]
SI_NO = ["Sí", "No"]
CALIDADES_APODERADO = ["Apoderado principal", "Apoderado sustituto", "Apoderado general (escritura pública)",
                       "Abogado inscrito de firma", "Representante legal de firma"]
ANTECEDENTES = ["Reparto", "Subsanación", "Conflicto de competencia resuelto por el superior",
                "Remitido por otro despacho"]
CAUSALES = ["No subsanó", "Subsanó por fuera del término", "Subsanación deficiente",
            "Falta de competencia o jurisdicción", "Intervención ad excludendum extemporánea",
            "Tutela: no corrigió", "Tutela: corrección insuficiente", "Tutela: falta de competencia",
            "Tutela: temeridad", "Tutela: cosa juzgada"]
FACTORES = ["Territorial", "Cuantía", "Funcional", "Ejecución a continuación", "Jurisdicción", "Subjetivo"]
NOTIF_A_CARGO = ["Parte actora", "Secretaría", "Parte actora y Secretaría (entidades públicas)"]
REFORMA = ["No hay reforma", "Admitir", "Rechazar por extemporánea"]
SIGUIENTE = ["Ingrese al Despacho al vencer el término", "Fijar fecha de audiencia", "Ninguno"]
FORMAS_NOTIF = ["Electrónica por la parte actora", "Electrónica por Secretaría", "Conducta concluyente",
                "Curador ad litem", "Ya resuelta en auto anterior"]
RESULTADOS = ["Contestada en término", "Inadmitida", "No contestada – extemporánea",
              "No contestada – no subsanó", "No contestada – subsanó deficientemente",
              "No contestada – subsanó por fuera del término", "No contestó"]
CALIDAD_ACCIONANTE = ["En nombre propio", "En representación de menor de edad", "A través de apoderado",
                      "Como agente oficioso"]
ORIGEN_TUTELA = ["Oficina de reparto (correo electrónico)", "Tutela en Línea", "Remitida por otro despacho"]
FUNDAMENTO_VINC = ["los hechos", "los hechos y pretensiones", "los hechos y las pruebas"]
MEDIDA = ["No solicitada", "Negada", "Concedida", "Se resolverá en el fallo"]
TUTELA_PREVIA = ["En trámite", "Fallada (sin noticia de revisión)", "Fallada y excluida de revisión",
                 "Fallada en revisión por la Corte Constitucional"]
ESTADOS_AUTO = ["Pendiente", "Generado", "Anulado"]
ESTADOS_TERMINO = ["En término", "Vencido sin subsanar", "Subsanado", "Resuelto"]
APLICA_A = ["Demanda", "Contestación", "Tutela"]

LISTAS = {
    "TIPOS_AUTO": TIPOS_AUTO, "CLASES": CLASES, "REGIMENES": REGIMENES, "ROLES": ROLES,
    "TIPOS_PERSONA": TIPOS_PERSONA, "GENEROS": GENEROS, "TRATAMIENTOS": TRATAMIENTOS,
    "TIPOS_DOC": TIPOS_DOC, "SI_NO": SI_NO, "CALIDADES_APODERADO": CALIDADES_APODERADO,
    "ANTECEDENTES": ANTECEDENTES, "CAUSALES": CAUSALES, "FACTORES": FACTORES,
    "NOTIF_A_CARGO": NOTIF_A_CARGO, "REFORMA": REFORMA, "SIGUIENTE": SIGUIENTE,
    "FORMAS_NOTIF": FORMAS_NOTIF, "RESULTADOS": RESULTADOS, "CALIDAD_ACCIONANTE": CALIDAD_ACCIONANTE,
    "ORIGEN_TUTELA": ORIGEN_TUTELA, "FUNDAMENTO_VINC": FUNDAMENTO_VINC, "MEDIDA": MEDIDA,
    "ESTADOS_AUTO": ESTADOS_AUTO, "ESTADOS_TERMINO": ESTADOS_TERMINO, "APLICA_A": APLICA_A,
    # Dinámicas: se llenan desde despacho.xlsx
    "SUSTANCIADORES": [], "FALENCIAS": [],
    # Las listas nuevas van al final: así no se corren las columnas de la hoja Listas de libros anteriores.
    "TUTELA_PREVIA": TUTELA_PREVIA,
}


@dataclass
class Col:
    clave: str
    titulo: str
    tipo: str = "texto"  # texto | largo | fecha | hora | numero | lista | si_no
    lista: str | None = None
    ayuda: str = ""
    ancho: int = 18
    obligatorio: bool = False
    por_defecto: object = None
    solo_app: bool = False  # la llena la app


@dataclass
class Hoja:
    nombre: str
    descripcion: str
    columnas: list[Col] = field(default_factory=list)
    solo_app: bool = False

    def col(self, clave: str) -> Col:
        for c in self.columnas:
            if c.clave == clave:
                return c
        raise KeyError(clave)


def _sn(clave, titulo, ayuda="", por_defecto=None):
    return Col(clave, titulo, "si_no", "SI_NO", ayuda, 12, por_defecto=por_defecto)


HOJAS_EXPEDIENTES: list[Hoja] = [
    Hoja("Autos", "Una fila por cada auto que se va a generar.", [
        Col("id", "ID", ayuda="Número único del auto (1, 2, 3…). Las hojas Contestaciones, Falencias, Tutela y "
            "Apoderados lo usan para saber a qué auto pertenecen.", ancho=7, obligatorio=True),
        Col("estado", "Estado", "lista", "ESTADOS_AUTO", "Pendiente: por generar. La app lo cambia a Generado.",
            12, por_defecto="Pendiente"),
        Col("radicado", "Radicado", ayuda="23 dígitos, con o sin espacios. Ej.: 11001310509920240099900",
            ancho=27, obligatorio=True),
        Col("tipo", "Tipo de auto", "lista", "TIPOS_AUTO", ancho=24, obligatorio=True),
        Col("fecha_auto", "Fecha del auto", "fecha", obligatorio=True, ancho=13),
        Col("sustanciador", "Sustanciador", "lista", "SUSTANCIADORES", "Iniciales que van al pie del auto.", 12),
        Col("fecha_informe", "Fecha del informe", "fecha", ayuda="Vacía = la misma fecha del auto.", ancho=13),
        Col("informe_texto", "Informe – texto propio", "largo",
            ayuda="Vacío = la app redacta el informe según el caso. Si escribe algo, ponga solo lo que va "
                  "después de «informándole que».", ancho=30),
        Col("antecedente", "Antecedente", "lista", "ANTECEDENTES",
            "Para admitir o inadmitir la demanda: cómo llegó el proceso al despacho.", 24),
        Col("origen", "Superior o despacho de origen",
            ayuda="Ej.: la Sala de Casación Laboral de la Corte Suprema de Justicia / el Juzgado 25 Laboral "
                  "del Circuito de Medellín", ancho=28),
        Col("providencia_origen", "Providencia del superior o de origen",
            ayuda="Ej.: AL5186-2024 / auto del 19 de marzo de 2024", ancho=22),
        Col("fecha_inadmisorio", "Fecha del auto inadmisorio", "fecha", ancho=13),
        Col("fecha_estado_inadmisorio", "Fecha del estado del inadmisorio", "fecha", ancho=13),
        Col("vencimiento", "Vencimiento del término", "fecha",
            ayuda="Vacío = la app lo calcula y muestra el cálculo paso a paso.", ancho=13),
        Col("fecha_escrito", "Fecha de la subsanación o del escrito", "fecha", ancho=13),
        Col("ubicacion", "Ubicación en el expediente",
            ayuda="Ej.: archivos 11 a 13 / folios 1 a 3 del archivo 07", ancho=22),
        Col("causal", "Causal de rechazo", "lista", "CAUSALES", ancho=26),
        Col("falencias_persisten", "Falencias no corregidas", "largo",
            "Para rechazo por subsanación deficiente o corrección insuficiente: qué sigue sin corregirse.", 30),
        Col("factor", "Factor de competencia", "lista", "FACTORES", ancho=16),
        Col("remitir_a", "Remitir a",
            ayuda="Ej.: la Oficina Judicial de Reparto de Bogotá D.C., para que sea asignada a los Jueces "
                  "Laborales del Circuito", ancho=28),
        Col("motivacion", "Motivación adicional", "largo",
            "Párrafos que se agregan a la parte motiva. Un párrafo por línea (Alt+Enter en Excel).", 34),
        Col("notificacion_a_cargo", "Notificación a cargo de", "lista", "NOTIF_A_CARGO", ancho=22),
        _sn("andje", "Notificar a la ANDJE", "Sí cuando hay una entidad pública de la Nación demandada."),
        _sn("advertir_documentos", "Advertir aportar documentos",
            "Advierte a la demandada que con la contestación allegue los documentos en su poder.", "Sí"),
        _sn("oficio_reparto", "Oficio a reparto para reclasificar",
            "Acoso laboral: pide a reparto corregir la clase de proceso."),
        Col("reforma", "Reforma de la demanda", "lista", "REFORMA", ancho=20),
        Col("fecha_reforma", "Fecha de la reforma", "fecha", ancho=13),
        Col("ubicacion_reforma", "Ubicación de la reforma", ancho=18),
        Col("nuevos_demandados", "Nuevos demandados en la reforma",
            ayuda="Nombres separados por punto y coma, tal como están en la hoja Partes.", ancho=24),
        Col("siguiente_paso", "Siguiente paso", "lista", "SIGUIENTE", ancho=24),
        Col("fecha_audiencia", "Fecha de audiencia", "fecha", ancho=13),
        Col("hora_audiencia", "Hora de audiencia", "hora", ayuda="Ej.: 9:00 o 14:30", ancho=10),
        _sn("audiencia_continuacion", "Trámite y juzgamiento a continuación",
            "Solo Ley 2452: advierte que a continuación de la audiencia inicial se hará la de trámite y "
            "juzgamiento."),
        Col("audiencia_cancelada", "Audiencia programada que no se realizará", "fecha", ancho=13),
        Col("motivo_cancelacion", "Motivo para no realizarla",
            ayuda="Vacío = «falta que se surta el término para contestar la reforma de la demanda».", ancho=24),
        Col("ordenes", "Órdenes adicionales", "largo", "Cada línea se convierte en un ordinal del resuelve.", 30),
        _sn("recordatorio", "Recordatorio Ley 2213 / SIUGJ", "Vacío = según el tipo de auto."),
        Col("cierre", "Fórmula de cierre", ayuda="Vacío = la de la configuración (NOTIFÍQUESE Y CÚMPLASE).",
            ancho=18),
        Col("prefijo", "Prefijo del archivo", ayuda="Ej.: 08 → «08 Auto Admite Demanda 099-2024-00999.docx»",
            ancho=10),
        Col("archivo", "Archivo generado", ancho=30, solo_app=True),
        Col("generado_el", "Generado el", ancho=16, solo_app=True),
        Col("observaciones", "Observaciones (no salen en el auto)", "largo", ancho=24),
    ]),
    Hoja("Expedientes", "Una fila por proceso. Define la clase de proceso y el régimen procesal.", [
        Col("radicado", "Radicado", ancho=27, obligatorio=True),
        Col("clase", "Clase de proceso", "lista", "CLASES", ancho=34, obligatorio=True),
        Col("fecha_radicacion", "Fecha de radicación (reparto)", "fecha",
            "Define el régimen: antes del 2 de abril de 2026 → CPTSS anterior.", 14),
        Col("regimen", "Régimen", "lista", "REGIMENES",
            "Vacío = la app lo propone según la fecha de radicación. Escríbalo solo para corregirlo.", 18),
        Col("observaciones", "Observaciones", "largo", ancho=30),
    ]),
    Hoja("Partes", "Una fila por persona o entidad de cada proceso (de 1 a 62 demandantes, de 1 a 12 demandados).", [
        Col("radicado", "Radicado", ancho=27, obligatorio=True),
        Col("rol", "Rol", "lista", "ROLES", ancho=22, obligatorio=True),
        Col("nombre", "Nombre", ayuda="Tal como debe salir en el auto. La app lo pone en mayúsculas.", ancho=40,
            obligatorio=True),
        Col("tipo_persona", "Tipo de persona", "lista", "TIPOS_PERSONA", ancho=16, por_defecto="Persona natural"),
        Col("genero", "Género", "lista", "GENEROS",
            "Para concordar «identificado/identificada», «notificado/notificada». Sociedades y entidades: "
            "Femenino (la sociedad, la entidad).", 11),
        Col("tratamiento", "Tratamiento", "lista", "TRATAMIENTOS",
            "Cómo se nombra: «el señor», «la sociedad», «la» (a la ADMINISTRADORA…), «(ninguno)» (contra "
            "ECOPETROL S.A.). Vacío = según el tipo de persona y el género.", 16),
        Col("tipo_doc", "Tipo de documento", "lista", "TIPOS_DOC", ancho=10, por_defecto="CC"),
        Col("documento", "Número de documento", ancho=16),
        Col("correo", "Correo de notificación", ancho=30),
        _sn("entidad_5", "5 días adicionales (entidad pública)",
            "Solo régimen anterior (parágrafo art. 41 CPTSS). Vacío = Sí para entidades públicas."),
        Col("observaciones", "Observaciones", "largo", ancho=24),
    ]),
    Hoja("Apoderados", "Una fila por apoderado al que se reconoce personería en un auto.", [
        Col("radicado", "Radicado", ancho=27, obligatorio=True),
        Col("id_auto", "ID del auto", ayuda="ID del auto (hoja Autos) que le reconoce personería.", ancho=8,
            obligatorio=True),
        Col("nombre", "Nombre del apoderado", ancho=34, obligatorio=True),
        Col("genero", "Género", "lista", "GENEROS", ancho=11, obligatorio=True),
        Col("cedula", "Cédula", ancho=15),
        Col("tp", "Tarjeta profesional", ancho=12),
        Col("representa", "Representa a",
            ayuda="Nombre de la parte tal como está en Partes, o «parte actora». Varios: sepárelos con «;».",
            ancho=34, obligatorio=True),
        Col("calidad", "Calidad", "lista", "CALIDADES_APODERADO", ancho=26, por_defecto="Apoderado principal"),
        Col("firma", "Firma de abogados", ancho=28),
        Col("nit_firma", "NIT de la firma", ancho=14),
        Col("escritura", "Escritura pública No.", ancho=12),
        Col("fecha_escritura", "Escritura: fecha o año", ayuda="Ej.: 2025 / 27 de junio de 2024", ancho=14),
        Col("ubicacion_poder", "Ubicación del poder",
            ayuda="Ej.: a folio 72 del archivo 14 / en el archivo 13 / a folios 01 y ss. del archivo 16", ancho=26),
        Col("observaciones", "Observaciones", "largo", ancho=20),
    ]),
    Hoja("Contestaciones", "Auto sobre la contestación: una fila por cada demandado que se resuelve en el auto.", [
        Col("id_auto", "ID del auto", ancho=8, obligatorio=True),
        Col("demandado", "Demandado", ayuda="Nombre tal como está en Partes.", ancho=36, obligatorio=True),
        Col("forma_notificacion", "Forma de notificación", "lista", "FORMAS_NOTIF", ancho=26, obligatorio=True),
        Col("correo", "Correo al que se notificó", ayuda="Vacío = el de la hoja Partes.", ancho=28),
        Col("fecha_envio", "Fecha de envío", "fecha", ancho=13),
        Col("fecha_acuse", "Fecha del acuse de recibo", "fecha", ancho=13),
        Col("vencimiento", "Vencimiento para contestar", "fecha", "Vacío = lo calcula la app.", 13),
        Col("fecha_contestacion", "Fecha de la contestación", "fecha", ancho=13),
        Col("ubicacion", "Ubicación de la contestación", ayuda="Ej.: archivos 16 y 17", ancho=18),
        Col("resultado", "Resultado", "lista", "RESULTADOS", ancho=30, obligatorio=True),
        Col("defectos", "Defectos (códigos)", ayuda="Si se inadmite: códigos del catálogo separados por coma "
            "(C01, C04). La lista está en la app, en Configuración → Catálogo.", ancho=14),
        Col("detalle_defectos", "Detalle de los defectos", "largo",
            "Ej.: se abstuvo de pronunciarse sobre los hechos 7 y 8.", 30),
        Col("fecha_inadmisorio", "Fecha del auto que inadmitió la contestación", "fecha", ancho=13),
        Col("fecha_estado", "Fecha del estado de ese auto", "fecha", ancho=13),
        Col("fecha_subsanacion", "Fecha de la subsanación", "fecha", ancho=13),
        Col("defecto_persiste", "Defecto que persiste", "largo", ancho=26),
        Col("observaciones", "Observaciones", "largo", ancho=20),
    ]),
    Hoja("Falencias", "Inadmisión de demanda o de tutela: una fila por falencia o requerimiento.", [
        Col("id_auto", "ID del auto", ancho=8, obligatorio=True),
        Col("codigo", "Falencia (catálogo)", "lista", "FALENCIAS", ancho=40, obligatorio=True),
        Col("detalle", "Detalle", "largo", "Lo propio del caso. Ej.: «señaladas en los numerales 9, 11, 12 y 14 del "
            "acápite de pruebas».", 60),
    ]),
    Hoja("Tutela", "Autos de tutela: una fila por auto (admite, inadmite o rechaza).", [
        Col("id_auto", "ID del auto", ancho=8, obligatorio=True),
        Col("calidad", "Calidad del accionante", "lista", "CALIDAD_ACCIONANTE", ancho=26, por_defecto="En nombre propio"),
        Col("representado", "Representado", ayuda="Nombre del menor o de la persona agenciada.", ancho=28),
        Col("doc_representado", "Documento del representado", ayuda="Ej.: NUIP 1.234.567.890", ancho=18),
        Col("origen", "Origen", "lista", "ORIGEN_TUTELA", ancho=26, por_defecto="Oficina de reparto (correo electrónico)"),
        Col("despacho_remitente", "Despacho que la remitió", ancho=24),
        Col("archivos", "Archivos y folios del reparto", ayuda="Ej.: un (01) archivo, contentivo de 6 folios", ancho=26),
        Col("fundamento_vinc", "Fundamento de la vinculación", "lista", "FUNDAMENTO_VINC", ancho=20,
            por_defecto="los hechos y pretensiones"),
        Col("derechos", "Derechos invocados", ayuda="Ej.: debido proceso administrativo y petición", ancho=28),
        Col("pretension", "Pretensión", "largo", "Lo que pide. Puede ir entre comillas si es textual.", 40),
        Col("termino_informe", "Término del informe (días)", "numero", por_defecto=1, ancho=10),
        Col("medida", "Medida provisional", "lista", "MEDIDA", ancho=14, por_defecto="No solicitada"),
        Col("medida_solicitada", "Medida solicitada", "largo", ancho=30),
        Col("medida_razones", "Razones (negada) u orden (concedida)", "largo",
            "Negada o concedida: obligatorio. «Se resolverá en el fallo»: opcional, párrafos propios del caso.",
            ancho=40),
        _sn("aviso_vacancia", "Aviso de vacancia judicial", "Agrega el aviso de inicio y fin de la vacancia."),
        Col("fecha_comunicacion", "Fecha de comunicación del inadmisorio", "fecha", ancho=13),
        Col("correo_accionante", "Correo del accionante", ancho=26),
        Col("previa_radicado", "Tutela anterior – radicado",
            ayuda="Rechazo por temeridad o cosa juzgada: radicado de la otra tutela por los mismos hechos.", ancho=27),
        Col("previa_despacho", "Tutela anterior – despacho",
            ayuda="Ej.: el Juzgado 12 Laboral del Circuito de Bogotá D.C.", ancho=28),
        Col("previa_fecha", "Tutela anterior – fecha del fallo", "fecha", ancho=13),
        Col("previa_estado", "Tutela anterior – estado", "lista", "TUTELA_PREVIA",
            "Cosa juzgada: la tutela anterior debe estar fallada y excluida de revisión o fallada en revisión.", 24),
        _sn("compulsar_copias", "Temeridad: compulsar copias al abogado",
            "Sí cuando un abogado presentó las dos tutelas (art. 38, inciso 2.º, del Decreto 2591 de 1991)."),
    ]),
    Hoja("Control_Términos", "La llena la app: autos inadmisorios y su término.", solo_app=True, columnas=[
        Col("id_auto", "ID del auto", ancho=8),
        Col("radicado", "Radicado", ancho=27),
        Col("tipo", "Qué se inadmitió", ancho=22),
        Col("parte", "Parte que debe subsanar", ancho=30),
        Col("fecha_auto", "Fecha del auto", "fecha", ancho=13),
        Col("fecha_estado", "Fecha del estado o comunicación", "fecha", ancho=13),
        Col("dias", "Días", "numero", ancho=6),
        Col("vencimiento", "Vence", "fecha", ancho=13),
        Col("estado", "Estado", "lista", "ESTADOS_TERMINO", ancho=18),
        Col("fecha_subsanacion", "Fecha de la subsanación", "fecha", ancho=13),
        Col("auto_siguiente", "Auto siguiente (ID)", ancho=10),
        Col("observaciones", "Observaciones", "largo", ancho=30),
    ]),
    Hoja("Historial", "La llena la app: cada auto generado.", solo_app=True, columnas=[
        Col("fecha_hora", "Fecha y hora", ancho=18),
        Col("id_auto", "ID del auto", ancho=8),
        Col("radicado", "Radicado", ancho=27),
        Col("tipo", "Tipo de auto", ancho=24),
        Col("archivo", "Archivo", ancho=50),
        Col("editado", "Editado en la vista previa", ancho=12),
        Col("usuario", "Usuario de Windows", ancho=16),
    ]),
]

HOJAS_DESPACHO: list[Hoja] = [
    Hoja("Despacho", "Datos del despacho. Otro despacho solo cambia esta hoja.", [
        Col("campo", "Campo", ancho=30), Col("valor", "Valor", ancho=80), Col("ayuda", "Ayuda", ancho=60),
    ]),
    Hoja("Sustanciadores", "Iniciales que van al pie de los autos.", [
        Col("iniciales", "Iniciales", ancho=10, obligatorio=True), Col("nombre", "Nombre", ancho=36),
        _sn("activo", "Activo", por_defecto="Sí"),
    ]),
    Hoja("Catálogo", "Falencias de la demanda, defectos de la contestación y requerimientos de la tutela.", [
        Col("codigo", "Código", ancho=8, obligatorio=True),
        Col("aplica_a", "Aplica a", "lista", "APLICA_A", ancho=13, obligatorio=True),
        Col("nombre", "Nombre corto", ancho=30, obligatorio=True),
        Col("norma_anterior", "Norma – régimen anterior", ancho=45),
        Col("norma_nueva", "Norma – Ley 2452 de 2025", ancho=45),
        Col("texto", "Texto", "largo", "Use {detalle} donde va lo propio del caso.", 80),
    ]),
    Hoja("Festivos", "Festivos confirmados por el usuario.", [
        Col("fecha", "Fecha", "fecha", ancho=13, obligatorio=True), Col("descripcion", "Descripción", ancho=34),
    ]),
    Hoja("Calendario", "Un renglón por año: confirmación de festivos, vacancia y Semana Santa.", [
        Col("anio", "Año", "numero", ancho=8, obligatorio=True),
        _sn("confirmados", "Festivos confirmados"),
        Col("vacancia_inicio", "Vacancia: inicio", "fecha", "Vacancia que empieza en diciembre de ese año.", 13),
        Col("vacancia_fin", "Vacancia: fin", "fecha", ancho=13),
        Col("santa_inicio", "Semana Santa: inicio", "fecha", ancho=13),
        Col("santa_fin", "Semana Santa: fin", "fecha", ancho=13),
        Col("observaciones", "Observaciones", ancho=30),
    ]),
    Hoja("Cierres", "Cierres extraordinarios del despacho (paros, suspensiones de términos, traslados).", [
        Col("desde", "Desde", "fecha", ancho=13, obligatorio=True), Col("hasta", "Hasta", "fecha", ancho=13),
        Col("motivo", "Motivo", ancho=50),
    ]),
]

DESPACHO_CAMPOS = [
    # clave, valor por defecto, ayuda. Los datos propios de cada despacho vienen con un marcador «…»: la app avisa
    # hasta que se escriben en Configuración (quedan en datos/despacho.xlsx, que nunca sale del equipo).
    ("juzgado", "«NOMBRE DEL JUZGADO»", "Nombre completo, en mayúsculas, como va en el membrete."),
    ("juzgado_corto", "«Nombre corto del juzgado»", "Para la constancia de estado de tutela. "
     "Ej.: Juzgado … Laboral del Circuito de …"),
    ("ciudad", "Bogotá D.C.", "Va antes de la fecha del auto y del informe."),
    ("direccion", "«Dirección y teléfono del despacho»", "Segunda línea del membrete."),
    ("linea_estados", "Estados Electrónicos: Inicio - Publicaciones Procesales (ramajudicial.gov.co)",
     "Tercera línea del membrete."),
    ("correo", "«correo del despacho»", "Correo del despacho (pie de página y autos de tutela)."),
    ("juez", "«NOMBRE DEL JUEZ»", "Nombre que va en la firma."),
    ("juez_genero", "Femenino", "Masculino o Femenino: «La juez,» / «El juez,»; «la señora Juez»."),
    ("cargo_juez", "JUEZ", "Cargo bajo el nombre en los autos de tutela."),
    ("secretario", "«NOMBRE DEL SECRETARIO»", "Firma el informe secretarial y la constancia de estado."),
    ("cargo_secretario", "SECRETARIO", "SECRETARIO o SECRETARIA."),
    ("inicio_ley_2452", "02/04/2026", "Procesos radicados desde esta fecha siguen la Ley 2452 de 2025."),
    ("cierre_ordinario", "NOTIFÍQUESE Y CÚMPLASE", "Fórmula de cierre de los autos de proceso."),
    ("cierre_tutela", "NOTIFÍQUESE Y CÚMPLASE,", "Fórmula de cierre de los autos de tutela."),
    ("carpeta_salida", "", "Vacío = carpeta «salida» del programa. Puede poner otra ruta."),
]

# Datos que cada despacho debe escribir en Configuración (vienen con marcador «…»).
DATOS_PROPIOS = {"juzgado": "nombre del juzgado", "juzgado_corto": "nombre corto", "direccion": "dirección",
                 "correo": "correo", "juez": "juez", "secretario": "secretario"}


def despacho_pendiente(campos: dict) -> list[str]:
    """Nombres de los datos propios del despacho que siguen vacíos o con el marcador «…» de fábrica."""
    faltan = []
    for clave, nombre in DATOS_PROPIOS.items():
        valor = str(campos.get(clave) or "").strip()
        if not valor or valor.startswith("«"):
            faltan.append(nombre)
    return faltan

CATALOGO_INICIAL = [
    # código, aplica a, nombre, norma anterior, norma Ley 2452, texto
    ("D01", "Demanda", "Clase de proceso", "el numeral 5º del artículo 25 del C.P.T. y de la S.S.",
     "el artículo 61 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "no es clara la clase de proceso que se pretende adelantar, {detalle}; razón por la cual deberá aclararla"),
    ("D02", "Demanda", "Pruebas enunciadas no aportadas",
     "el numeral 9º del artículo 25 del C.P.T. y de la S.S., ni al numeral 3º del artículo 26 de la misma obra",
     "los artículos 61 y 63 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "no se aportaron las pruebas documentales {detalle}"),
    ("D03", "Demanda", "Indebida acumulación de pretensiones",
     "el artículo 25 A del C.P.T. y de la S.S.",
     "el artículo 62 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "existe una indebida acumulación de pretensiones, {detalle}, razón por la cual deberán ser excluidas de la "
     "demanda, so pena de rechazo"),
    ("D04", "Demanda", "Hechos", "el numeral 7º del artículo 25 del C.P.T. y de la S.S.",
     "el artículo 61 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "los hechos no se encuentran debidamente clasificados y enumerados, {detalle}"),
    ("D05", "Demanda", "Pretensiones", "el numeral 6º del artículo 25 del C.P.T. y de la S.S.",
     "el artículo 61 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "las pretensiones no se expresan con precisión y claridad, {detalle}"),
    ("D06", "Demanda", "Cuantía", "el numeral 10 del artículo 25 del C.P.T. y de la S.S.",
     "el artículo 61 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "no se estimó la cuantía de las pretensiones, {detalle}"),
    ("D07", "Demanda", "Poder", "el numeral 1º del artículo 26 del C.P.T. y de la S.S.",
     "el artículo 63 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "no se aportó el poder para iniciar el proceso, {detalle}"),
    ("D08", "Demanda", "Canal digital de notificaciones", "el artículo 6º de la Ley 2213 de 2022",
     "el numeral 10 del artículo 61 del Código Procesal del Trabajo y de la Seguridad Social (Ley 2452 de 2025)",
     "no se indicó el canal digital en el que deben ser notificadas las partes, sus representantes y "
     "apoderados, {detalle}"),
    ("D09", "Demanda", "Envío previo de la demanda", "el inciso 5º del artículo 6º de la Ley 2213 de 2022",
     "", "no se acreditó el envío de la demanda y sus anexos a la parte demandada, {detalle}"),
    ("D10", "Demanda", "Reclamación administrativa", "el artículo 6º del C.P.T. y de la S.S.", "",
     "no se acreditó el agotamiento de la reclamación administrativa ante la entidad demandada, {detalle}"),
    ("D11", "Demanda", "Pretensiones ajenas al acoso laboral", "la Ley 1010 de 2006", "",
     "en caso de que la demanda interpuesta sea la prevista en la Ley 1010 de 2006, deberá excluir de la misma "
     "las pretensiones indemnizatorias, las cuales no son propias de esta clase de proceso{detalle}"),
    ("D99", "Demanda", "Otra (texto libre)", "", "", "{detalle}"),
    ("C01", "Contestación", "Pronunciamiento sobre los hechos", "", "",
     "no se efectuó un pronunciamiento expreso e individual sobre todos y cada uno de los hechos de la demanda"
     "{detalle}"),
    ("C02", "Contestación", "Pronunciamiento sobre las pretensiones", "", "",
     "no se pronunció expresamente sobre las pretensiones de la demanda{detalle}"),
    ("C03", "Contestación", "Poder", "", "", "no se aportó el poder para actuar{detalle}"),
    ("C04", "Contestación", "Pruebas enunciadas no aportadas", "", "",
     "no se aportaron las pruebas documentales enunciadas en la contestación{detalle}"),
    ("C05", "Contestación", "Hechos y razones de la defensa", "", "",
     "no se indicaron los hechos, fundamentos y razones de derecho de la defensa{detalle}"),
    ("C06", "Contestación", "Se refiere a otra persona", "", "",
     "al parecer por error de digitación se hace alusión a otra persona que no es la parte demandante{detalle}"),
    ("C07", "Contestación", "Archivo ilegible o incompleto", "", "",
     "el escrito de contestación o sus anexos se encuentran ilegibles o incompletos{detalle}"),
    # C08 a C11: art. 31 del CPTSS (numerales 1, 5 y 6, y numeral 4 del parágrafo 1º).
    ("C08", "Contestación", "Datos de notificación", "", "",
     "no se indicaron el domicilio y la dirección de notificaciones de la parte demandada, de su representante o "
     "de su apoderado, incluido el canal digital{detalle}"),
    ("C09", "Contestación", "Petición individualizada de pruebas", "", "",
     "no se solicitaron en forma individualizada y concreta los medios de prueba{detalle}"),
    ("C10", "Contestación", "Excepciones sin fundamento", "", "",
     "las excepciones propuestas no se encuentran debidamente fundamentadas{detalle}"),
    ("C11", "Contestación", "Existencia y representación legal", "", "",
     "no se aportó la prueba de la existencia y representación legal de la persona jurídica demandada{detalle}"),
    ("C99", "Contestación", "Otro (texto libre)", "", "", "{detalle}"),
    ("T01", "Tutela", "Acción u omisión", "", "", "indique la acción u omisión que motiva la acción{detalle}"),
    ("T02", "Tutela", "Derechos vulnerados", "", "", "señale el derecho o derechos que considera vulnerados{detalle}"),
    ("T03", "Tutela", "Datos del accionante", "", "",
     "proporcione su nombre, identificación y domicilio, informando la dirección electrónica y física en la "
     "cual reside{detalle}"),
    ("T04", "Tutela", "Datos del accionado", "", "",
     "indique el nombre y dirección de notificación de quien considera autor del agravio o amenaza{detalle}"),
    ("T05", "Tutela", "Hechos y pretensiones", "", "",
     "indique cuáles son sus pretensiones y los hechos que las sustentan{detalle}"),
    ("T06", "Tutela", "Juramento del artículo 37", "", "",
     "manifieste bajo la gravedad del juramento que no ha presentado otra acción de tutela por los mismos hechos y "
     "derechos (art. 37 del Decreto 2591 de 1991){detalle}"),
    ("T07", "Tutela", "Legitimación o poder", "", "",
     "acredite la calidad en la que actúa{detalle}"),
    ("T99", "Tutela", "Otro (texto libre)", "", "", "{detalle}"),
]

# Versión del catálogo de fábrica → códigos que esa versión agregó. Al actualizar el programa, los códigos
# nuevos se añaden al Catálogo de un despacho.xlsx ya existente (una sola vez: si el despacho borra uno, no vuelve).
CATALOGO_AGREGADOS = {2: ["C08", "C09", "C10", "C11"]}
CATALOGO_VERSION = max(CATALOGO_AGREGADOS)

# Ejemplo para una instalación nueva: el despacho lo cambia en Configuración → Sustanciadores.
SUSTANCIADORES_INICIALES = [("ABC", "Ejemplo: cámbielo por las iniciales y el nombre reales")]


def hoja(nombre: str, hojas=None) -> Hoja:
    for h in (hojas or HOJAS_EXPEDIENTES + HOJAS_DESPACHO):
        if h.nombre == nombre:
            return h
    raise KeyError(nombre)

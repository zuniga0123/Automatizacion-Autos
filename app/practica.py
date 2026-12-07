"""Modo práctica: expedientes FICTICIOS. Ningún nombre, documento ni radicado es real.

Los usa practicar_autos.bat (carpeta practica/, separada de los datos del despacho) y las pruebas
automáticas. Nunca escribe en datos/: crear() se niega si no está en modo práctica o de prueba.

Uso manual (crea los libros en otra carpeta para no tocar los datos del despacho):
    set AUTOS_DATOS=C:\\ruta\\de\\prueba
    .venv\\Scripts\\python.exe -m app.practica --forzar
"""
from __future__ import annotations

import os
import shutil
import sys

from . import config, libros

R_A = "11001310509920259000100"  # ordinario, CPTSS anterior
R_B = "11001310509920269000200"  # ordinario, Ley 2452
R_C = "11001310509920259000300"  # competencia
R_D = "11001310509920269000400"  # fuero sindical, Ley 2452
R_E = "11001310509920261090100"  # tutela admite
R_F = "11001310509920261090200"  # tutela inadmite / rechaza
R_G = "11001310509920261090300"  # tutela competencia
R_H = "11001310509920249000500"  # contestación con audiencia
R_I = "11001310509920259000600"  # admite por subsanación
R_J = "11001310509920261090400"  # tutela rechazo por temeridad (BORRADOR)
R_K = "11001310509920261090500"  # tutela rechazo por cosa juzgada (BORRADOR)
R_L = "11001310509920261090600"  # tutela admite, medida al fallo (BORRADOR)

EXPEDIENTES = [
    {"radicado": R_A, "clase": "Ordinario laboral de primera instancia", "fecha_radicacion": "10/03/2025"},
    {"radicado": R_B, "clase": "Ordinario laboral de primera instancia", "fecha_radicacion": "04/05/2026"},
    {"radicado": R_C, "clase": "Ordinario laboral de primera instancia", "fecha_radicacion": "01/08/2025"},
    {"radicado": R_D, "clase": "Fuero sindical", "fecha_radicacion": "01/06/2026"},
    {"radicado": R_E, "clase": "Acción de tutela", "fecha_radicacion": "03/12/2026"},
    {"radicado": R_F, "clase": "Acción de tutela", "fecha_radicacion": "13/11/2026"},
    {"radicado": R_G, "clase": "Acción de tutela", "fecha_radicacion": "20/11/2026"},
    {"radicado": R_H, "clase": "Ordinario laboral de primera instancia", "fecha_radicacion": "01/02/2024"},
    {"radicado": R_I, "clase": "Ordinario laboral de primera instancia", "fecha_radicacion": "01/09/2025"},
    {"radicado": R_J, "clase": "Acción de tutela", "fecha_radicacion": "01/12/2026"},
    {"radicado": R_K, "clase": "Acción de tutela", "fecha_radicacion": "02/12/2026"},
    {"radicado": R_L, "clase": "Acción de tutela", "fecha_radicacion": "03/12/2026"},
]


def _p(rad, rol, nombre, tipo="Persona natural", genero="", doc="", tipo_doc="CC", correo="", entidad_5=""):
    return {"radicado": rad, "rol": rol, "nombre": nombre, "tipo_persona": tipo, "genero": genero,
            "tipo_doc": tipo_doc if doc else "", "documento": doc, "correo": correo, "entidad_5": entidad_5}


PARTES = [
    _p(R_A, "Demandante", "Ana María Ruiz Torres", genero="Femenino", doc="52123456"),
    _p(R_A, "Demandante", "Luis Felipe Mora Díaz", genero="Masculino", doc="80123456"),
    _p(R_A, "Demandado", "Comercializadora Andina de Prueba S.A.S.", "Sociedad", correo="notificaciones@andina.prueba"),
    _p(R_A, "Demandado", "Instituto Nacional de Pruebas", "Entidad pública", correo="judicial@inp.prueba", entidad_5="Sí"),
    _p(R_B, "Demandante", "Marta Lucía Gómez Rojas", genero="Femenino", doc="39123456"),
    _p(R_B, "Demandado", "Transportes del Oriente de Prueba Ltda.", "Sociedad"),
    _p(R_C, "Demandante", "Julián Andrés Prieto Suárez", genero="Masculino"),
    _p(R_C, "Demandado", "Servicios Integrales de Prueba S.A.", "Sociedad"),
    _p(R_D, "Demandante", "Industrias Metálicas de Prueba S.A.S.", "Sociedad"),
    _p(R_D, "Demandado", "Pedro Pablo Castro Niño", genero="Masculino", doc="79123456"),
    _p(R_D, "Organización sindical", "Sindicato Nacional de Trabajadores de Prueba – SINTRAPRUEBA", "Organización sindical"),
    _p(R_E, "Accionante", "Rosa Elena Vargas Pinto", genero="Femenino", doc="41123456"),
    _p(R_E, "Accionado", "Entidad Promotora de Salud de Prueba S.A.", "Sociedad"),
    _p(R_E, "Vinculado (tutela)", "Superintendencia de Pruebas", "Entidad pública"),
    _p(R_F, "Accionante", "Carlos Arturo Méndez Luna", genero="Masculino", doc="1012345678"),
    _p(R_F, "Accionado", "Fondo de Pruebas S.A.", "Sociedad"),
    _p(R_G, "Accionante", "Laura Milena Soto Cruz", genero="Femenino", doc="1023456789"),
    _p(R_G, "Accionado", "Alcaldía Municipal de Prueba", "Entidad pública"),
    _p(R_H, "Demandante", "Oscar Iván Peña Rubio", genero="Masculino"),
    _p(R_H, "Demandado", "Banco de Prueba S.A.", "Sociedad", correo="notificaciones@banco.prueba"),
    _p(R_H, "Demandado", "Administradora de Fondos de Prueba S.A.", "Sociedad", correo="judicial@afp.prueba"),
    _p(R_I, "Demandante", "Hernán Darío Quintero Gil", genero="Masculino"),
    _p(R_I, "Demandado", "Constructora de Prueba S.A.S.", "Sociedad"),
    _p(R_J, "Accionante", "Gloria Inés Bermúdez Rincón", genero="Femenino", doc="1034567890"),
    _p(R_J, "Accionado", "Administradora de Pensiones de Prueba S.A.", "Sociedad"),
    _p(R_K, "Accionante", "Fernando José Ortiz Lara", genero="Masculino", doc="80234567"),
    _p(R_K, "Accionado", "Aseguradora de Riesgos Laborales de Prueba S.A.", "Sociedad"),
    _p(R_L, "Accionante", "Patricia Elena Cuervo Mesa", genero="Femenino", doc="52234567"),
    _p(R_L, "Accionado", "Entidad Promotora de Salud de Prueba S.A.", "Sociedad"),
]

AUTOS = [
    {"id": 1, "estado": "Pendiente", "radicado": R_A, "tipo": "Admite demanda", "fecha_auto": "14/05/2025",
     "fecha_informe": "13/05/2025", "sustanciador": "ABC", "antecedente": "Reparto",
     "notificacion_a_cargo": "Parte actora y Secretaría (entidades públicas)", "andje": "Sí"},
    {"id": 2, "estado": "Pendiente", "radicado": R_B, "tipo": "Inadmite demanda", "fecha_auto": "10/06/2026",
     "sustanciador": "DEF", "antecedente": "Reparto"},
    {"id": 3, "estado": "Pendiente", "radicado": R_B, "tipo": "Rechaza demanda", "fecha_auto": "01/07/2026",
     "sustanciador": "DEF", "causal": "No subsanó", "fecha_inadmisorio": "10/06/2026",
     "fecha_estado_inadmisorio": "11/06/2026"},
    {"id": 4, "estado": "Pendiente", "radicado": R_C, "tipo": "Rechaza demanda", "fecha_auto": "20/08/2025",
     "sustanciador": "GHI", "causal": "Falta de competencia o jurisdicción", "factor": "Territorial",
     "remitir_a": "los Juzgados Laborales del Circuito de Villavicencio (Reparto)",
     "motivacion": "Revisado el escrito de demanda, se advierte que el demandante prestó sus servicios en la "
                   "ciudad de Villavicencio, lugar donde además tiene su domicilio la sociedad demandada.\n"
                   "En ese sentido, conforme al artículo 5º del C.P.T. y de la S.S., la competencia por razón del "
                   "lugar se determina por el último lugar donde se haya prestado el servicio o por el domicilio "
                   "del demandado, a elección del demandante, ninguno de los cuales corresponde a esta ciudad."},
    {"id": 5, "estado": "Pendiente", "radicado": R_A, "tipo": "Contestación de la demanda",
     "fecha_auto": "15/09/2025", "sustanciador": "ABC", "reforma": "Admitir", "fecha_reforma": "10/07/2025",
     "ubicacion_reforma": "archivo 12 del expediente digital", "siguiente_paso": "Ingrese al Despacho al vencer el término"},
    {"id": 6, "estado": "Pendiente", "radicado": R_D, "tipo": "Admite demanda", "fecha_auto": "19/06/2026",
     "sustanciador": "JKL", "antecedente": "Reparto", "notificacion_a_cargo": "Parte actora"},
    {"id": 7, "estado": "Pendiente", "radicado": R_E, "tipo": "Admite tutela", "fecha_auto": "04/12/2026",
     "sustanciador": "GHI"},
    {"id": 8, "estado": "Pendiente", "radicado": R_F, "tipo": "Inadmite tutela", "fecha_auto": "17/11/2026",
     "sustanciador": "GHI",
     "motivacion": "la solicitud no permite establecer con claridad la acción u omisión que se le atribuye a la "
                   "entidad accionada ni los derechos fundamentales cuya protección se pretende."},
    {"id": 9, "estado": "Pendiente", "radicado": R_F, "tipo": "Rechaza tutela", "fecha_auto": "24/11/2026",
     "sustanciador": "GHI", "causal": "Tutela: no corrigió", "fecha_inadmisorio": "17/11/2026"},
    {"id": 10, "estado": "Pendiente", "radicado": R_G, "tipo": "Rechaza tutela", "fecha_auto": "23/11/2026",
     "sustanciador": "ABC", "causal": "Tutela: falta de competencia", "factor": "Territorial",
     "remitir_a": "los Juzgados del Circuito de Tunja (Reparto)",
     "motivacion": "En el presente asunto, la accionante reside en el municipio de Tunja, donde la entidad "
                   "accionada negó la solicitud que origina la acción, de modo que la presunta vulneración "
                   "ocurrió y produce sus efectos en ese lugar."},
    {"id": 11, "estado": "Pendiente", "radicado": R_H, "tipo": "Contestación de la demanda",
     "fecha_auto": "10/09/2024", "sustanciador": "JKL", "reforma": "No hay reforma",
     "siguiente_paso": "Fijar fecha de audiencia", "fecha_audiencia": "12/11/2024", "hora_audiencia": "9:00"},
    {"id": 12, "estado": "Pendiente", "radicado": R_I, "tipo": "Admite demanda", "fecha_auto": "08/10/2025",
     "sustanciador": "DEF", "antecedente": "Subsanación", "fecha_inadmisorio": "22/09/2025",
     "fecha_estado_inadmisorio": "23/09/2025", "fecha_escrito": "29/09/2025", "ubicacion": "archivo 05",
     "notificacion_a_cargo": "Parte actora"},
    {"id": 13, "estado": "Pendiente", "radicado": R_J, "tipo": "Rechaza tutela", "fecha_auto": "02/12/2026",
     "sustanciador": "GHI", "causal": "Tutela: temeridad",
     "motivacion": "En las dos acciones la señora Gloria Inés Bermúdez Rincón, por intermedio del mismo apoderado, "
                   "dirige la tutela contra la Administradora de Pensiones de Prueba S.A.\n"
                   "Ambas se fundan en la falta de respuesta a la petición radicada el 3 de septiembre de 2026 y en "
                   "ambas se pide que se ordene a la accionada responderla de fondo."},
    {"id": 14, "estado": "Pendiente", "radicado": R_K, "tipo": "Rechaza tutela", "fecha_auto": "03/12/2026",
     "sustanciador": "ABC", "causal": "Tutela: cosa juzgada",
     "motivacion": "En las dos acciones el señor Fernando José Ortiz Lara reclama a la Aseguradora de Riesgos "
                   "Laborales de Prueba S.A. el pago de las incapacidades causadas entre enero y marzo de 2026, con "
                   "los mismos hechos y la misma pretensión."},
    {"id": 15, "estado": "Pendiente", "radicado": R_L, "tipo": "Admite tutela", "fecha_auto": "04/12/2026",
     "sustanciador": "JKL"},
]

APODERADOS = [
    {"radicado": R_A, "id_auto": 1, "nombre": "Carolina Pérez López", "genero": "Femenino", "cedula": "1020304050",
     "tp": "234567", "representa": "parte actora", "calidad": "Apoderado principal",
     "ubicacion_poder": "en el archivo 01, página 15"},
    {"radicado": R_A, "id_auto": 5, "nombre": "Jorge Enrique Salas Vega", "genero": "Masculino", "cedula": "79555666",
     "tp": "112233", "representa": "Comercializadora Andina", "calidad": "Abogado inscrito de firma",
     "firma": "Salas & Asociados Abogados S.A.S.", "nit_firma": "9001234567", "ubicacion_poder": "en el archivo 08"},
    {"radicado": R_B, "id_auto": 2, "nombre": "Andrés Camilo Ríos Parra", "genero": "Masculino", "cedula": "1030405060",
     "tp": "345678", "representa": "parte actora", "calidad": "Apoderado principal",
     "ubicacion_poder": "en el archivo 01, página 3"},
    {"radicado": R_H, "id_auto": 11, "nombre": "María Fernanda León Arias", "genero": "Femenino",
     "cedula": "52999888", "tp": "998877", "representa": "Banco de Prueba S.A.",
     "calidad": "Apoderado general (escritura pública)", "escritura": "1234", "fecha_escritura": "15/03/2023",
     "ubicacion_poder": "en el archivo 06"},
    {"radicado": R_J, "id_auto": 13, "nombre": "Ricardo Andrés Pardo Silva", "genero": "Masculino",
     "cedula": "79888777", "tp": "445566", "representa": "parte actora", "calidad": "Apoderado principal",
     "ubicacion_poder": "en el archivo 02"},
]

CONTESTACIONES = [
    {"id_auto": 5, "demandado": "Comercializadora Andina de Prueba S.A.S.", "forma_notificacion":
     "Electrónica por la parte actora", "fecha_envio": "04/06/2025", "fecha_acuse": "04/06/2025",
     "fecha_contestacion": "20/06/2025", "ubicacion": "archivo 09", "resultado": "Contestada en término"},
    {"id_auto": 5, "demandado": "Instituto Nacional de Pruebas", "forma_notificacion": "Electrónica por Secretaría",
     "fecha_envio": "05/06/2025", "fecha_acuse": "05/06/2025", "fecha_contestacion": "01/07/2025",
     "ubicacion": "archivo 10", "resultado": "Inadmitida", "defectos": "C01, C03",
     "detalle_defectos": "no se pronunció sobre los hechos 5 a 9"},
    {"id_auto": 11, "demandado": "Banco de Prueba S.A.", "forma_notificacion": "Conducta concluyente",
     "fecha_contestacion": "10/06/2024", "ubicacion": "archivo 06", "resultado": "Contestada en término"},
    {"id_auto": 11, "demandado": "Administradora de Fondos de Prueba S.A.", "forma_notificacion":
     "Electrónica por la parte actora", "resultado": "No contestada – no subsanó",
     "fecha_inadmisorio": "01/08/2024", "fecha_estado": "02/08/2024"},
]

FALENCIAS = [
    {"id_auto": 2, "codigo": "D01", "detalle": ""},
    {"id_auto": 2, "codigo": "D04", "detalle": "los hechos 3 y 7 contienen varias situaciones fácticas"},
    {"id_auto": 2, "codigo": "D99", "detalle": "no se allegó el certificado de existencia y representación legal "
                                               "de la demandada"},
    {"id_auto": 8, "codigo": "T01", "detalle": ""},
    {"id_auto": 8, "codigo": "T02", "detalle": ""},
    {"id_auto": 8, "codigo": "T99", "detalle": "aclare si presentó otra acción de tutela por los mismos hechos"},
]

TUTELA = [
    {"id_auto": 7, "calidad": "En nombre propio", "origen": "Oficina de reparto (correo electrónico)",
     "archivos": "un (1) archivo PDF de veinticinco (25) folios", "fundamento_vinc": "los hechos y pretensiones",
     "derechos": "a la salud, a la vida en condiciones dignas y a la seguridad social",
     "pretension": "se ordene a la accionada autorizar y entregar el medicamento prescrito por su médico tratante",
     "termino_informe": 1, "medida": "Negada",
     "medida_solicitada": "la entrega inmediata del medicamento mientras se decide la acción",
     "medida_razones": "Además, de la historia clínica aportada no se desprende que la falta del medicamento "
                       "ponga en riesgo inminente la vida de la accionante.",
     "aviso_vacancia": "Sí"},
    {"id_auto": 8, "calidad": "En nombre propio", "origen": "Tutela en Línea",
     "archivos": "dos (2) archivos PDF de diez (10) folios", "fecha_comunicacion": "18/11/2026",
     "correo_accionante": "accionante@correo.prueba"},
    {"id_auto": 10, "calidad": "En nombre propio", "origen": "Oficina de reparto (correo electrónico)",
     "archivos": "un (1) archivo PDF de doce (12) folios"},
    {"id_auto": 13, "calidad": "A través de apoderado", "origen": "Oficina de reparto (correo electrónico)",
     "archivos": "un (1) archivo PDF de ocho (8) folios", "previa_radicado": "11001310501220261099900",
     "previa_despacho": "el Juzgado 12 Laboral del Circuito de Bogotá D.C.", "previa_estado": "En trámite",
     "compulsar_copias": "Sí"},
    {"id_auto": 14, "calidad": "En nombre propio", "origen": "Tutela en Línea",
     "archivos": "un (1) archivo PDF de catorce (14) folios", "previa_radicado": "11001310502520261088800",
     "previa_despacho": "el Juzgado 25 Laboral del Circuito de Bogotá D.C.", "previa_fecha": "15/04/2026",
     "previa_estado": "Fallada y excluida de revisión"},
    {"id_auto": 15, "calidad": "En nombre propio", "origen": "Tutela en Línea",
     "archivos": "un (1) archivo PDF de quince (15) folios", "derechos": "a la salud y a la seguridad social",
     "pretension": "se ordene a la accionada programar la cirugía ordenada por su médico tratante",
     "termino_informe": 2, "medida": "Se resolverá en el fallo",
     "medida_solicitada": "que se ordene a la accionada programar la cirugía de manera inmediata",
     "aviso_vacancia": "Sí"},
]


def permitido() -> bool:
    """Solo en la carpeta de práctica o en una de prueba (AUTOS_DATOS): nunca en datos/ del despacho."""
    return config.PRACTICA or bool(os.environ.get("AUTOS_DATOS"))


def crear(forzar: bool = False):
    """Crea el libro de expedientes ficticio. Con forzar, reemplaza el que haya (y sus copias)."""
    if not permitido():
        raise ValueError("Los datos ficticios solo se crean en modo práctica (practicar_autos.bat).")
    if config.EXPEDIENTES.exists():
        if not forzar:
            raise FileExistsError(f"Ya existe {config.EXPEDIENTES}.")
        libros.comprobar_escribible(config.EXPEDIENTES)
        config.EXPEDIENTES.unlink()
    real = config.BASE / "datos" / "despacho.xlsx"
    if config.PRACTICA and not config.DESPACHO.exists() and real.exists():
        # Membrete, firmas, catálogo y festivos del despacho (solo se leen: se trabaja sobre una copia).
        config.DESPACHO.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(real, config.DESPACHO)
    libros.asegurar_libros()
    libros.escribir_varias(config.EXPEDIENTES, nuevas={
        "Expedientes": EXPEDIENTES, "Partes": PARTES, "Autos": AUTOS, "Apoderados": APODERADOS,
        "Contestaciones": CONTESTACIONES, "Falencias": FALENCIAS, "Tutela": TUTELA,
    })
    return config.EXPEDIENTES


if __name__ == "__main__":
    if not permitido():
        sys.exit("Defina AUTOS_DATOS con una carpeta de prueba: estos datos no deben ir al libro del despacho.")
    try:
        print(f"Libro de práctica creado en {crear('--forzar' in sys.argv)}")
    except FileExistsError as e:
        sys.exit(f"{e} Use --forzar para reemplazarlo.")

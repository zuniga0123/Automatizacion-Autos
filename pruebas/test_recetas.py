"""Pruebas de las recetas y del ciclo completo con expedientes FICTICIOS. Ejecutar:
    .venv\\Scripts\\python.exe -m pruebas.test_recetas

Crea los libros en una carpeta temporal: no toca los datos del despacho.
"""
import os
import re
import shutil
import tempfile

_TMP = tempfile.mkdtemp(prefix="autos_prueba_")
os.environ["AUTOS_DATOS"] = os.path.join(_TMP, "datos")
os.environ["AUTOS_SALIDA"] = os.path.join(_TMP, "salida")

from app import config, generar  # noqa: E402  (después de fijar las carpetas de prueba)
from app.modelo import Datos, nombre_femenino  # noqa: E402
from app.motor import resaltar  # noqa: E402
from app.recetas import armar, llenar_detalle  # noqa: E402
from pruebas import datos_ficticios  # noqa: E402

datos_ficticios.crear(forzar=True)

ESPERADOS = {  # id → (nombre del archivo, frases que deben aparecer)
    "1": ("Auto Admite Demanda 099-2025-90001.docx", ["POR SECRETARÍA NOTIFÍQUESE", "al **INSTITUTO NACIONAL",
                                                       "después de cinco (5) días", "AGENCIA NACIONAL"]),
    "2": ("Auto Inadmite Demanda 099-2026-90002.docx", ["artículo 61 del Código Procesal", "so pena de ser rechazada"]),
    "3": ("Auto Rechaza Demanda 099-2026-90002.docx", ["diecinueve (19) de junio de dos mil veintiséis",
                                                        "artículo 66"]),
    "4": ("Auto Rechaza Demanda por Competencia 099-2025-90003.docx", ["Villavicencio", "factor territorial"]),
    "5": ("Auto Inadmite Contestación Admite Reforma 099-2025-90001.docx", ["TENER POR CONTESTADA",
                                                                             "INADMITIR** la contestación"]),
    "6": ("Auto Admite Demanda 099-2026-90004.docx", ["artículo 294", "SINTRAPRUEBA"]),
    "7": ("Auto Admite Tutela Niega Medida 099-2026-10901.docx", ["SE NIEGA la MEDIDA PROVISIONAL",
                                                                   "vacancia judicial inicia el 20 de diciembre de 2026"]),
    "8": ("Auto Inadmite Tutela 099-2026-10902.docx", ["i) indique la acción u omisión", "iii) aclare"]),
    "9": ("Auto Rechaza Tutela 099-2026-10902.docx", ["guardó silencio"]),
    "10": ("Auto Remite Tutela por Competencia 099-2026-10903.docx", ["FALTA DE COMPETENCIA POR FACTOR TERRITORIAL"]),
    "11": ("Auto Tiene por No Contestada Fija Fecha 099-2024-90005.docx", ["indicio grave",
                                                                            "NUEVE DE LA MAÑANA (9:00 A.M.)",
                                                                            "escritura pública No. 1234 del 15 de marzo de 2023"]),
    "12": ("Auto Admite Demanda 099-2025-90006.docx", ["dentro del término establecido"]),
    # Borradores para revisión (v1.2.0)
    "13": ("Auto Rechaza Tutela por Temeridad 099-2026-10904.docx", ["RECHAZAR POR TEMERIDAD", "COMPULSAR COPIAS",
                                                                     "correspondió al Juzgado 12 Laboral",
                                                                     "T.P. No. 445.566",
                                                                     "radicado No. 11001-31-05-012-2026-10999-00."]),
    "14": ("Auto Rechaza Tutela por Cosa Juzgada 099-2026-10905.docx", ["cosa juzgada constitucional",
                                                                         "excluida de revisión",
                                                                         "sentencia del 15 de abril de 2026"]),
    "15": ("Auto Admite Tutela Difiere Medida 099-2026-10906.docx", ["se resolverá en la sentencia",
                                                                      "dos (2) días"]),
}


def test_ayudas():
    assert llenar_detalle("no se aportó el poder{detalle}", "") == "no se aportó el poder"
    assert llenar_detalle("no se aportó el poder{detalle}", "del demandante") == "no se aportó el poder, del demandante"
    assert llenar_detalle("hechos mal numerados, {detalle}", "el 3") == "hechos mal numerados, el 3"
    assert llenar_detalle("hechos mal numerados, {detalle}", "") == "hechos mal numerados"
    assert nombre_femenino("Administradora Colombiana de Pensiones")
    assert nombre_femenino("Superintendencia de Salud") and nombre_femenino("Nación – Ministerio")
    assert not nombre_femenino("Instituto de Desarrollo Urbano") and not nombre_femenino("Ministerio de Trabajo")
    assert resaltar("PRIMERO: ADMITIR la presente DEMANDA ORDINARIA promovida por la señora ANA RUIZ.") == \
        "**PRIMERO: ADMITIR** la presente **DEMANDA ORDINARIA** promovida por la señora **ANA RUIZ.**"
    assert resaltar("SEGUNDO: Por Secretaría efectúense las desanotaciones.") == \
        "**SEGUNDO:** Por Secretaría efectúense las desanotaciones."
    assert resaltar("TERCERO: conforme al C.P.T. y de la S.S., a la sociedad X S.A.S., hoy.").count("**") == 2
    assert resaltar("Ya tiene **negrilla** PROPIA AQUÍ") == "Ya tiene **negrilla** PROPIA AQUÍ"


def test_todos_los_tipos():
    datos = Datos.cargar()
    bib = generar.biblioteca()
    for id_auto, (archivo, frases) in ESPERADOS.items():
        r = armar(datos, bib, id_auto)
        assert not r.errores, (id_auto, r.errores)
        assert r.nombre_archivo == archivo, (id_auto, r.nombre_archivo)
        texto = "\n".join(t for _, t in r.informe + r.contenido)
        plano = texto.replace("**", "")
        for frase in frases:
            assert frase in texto or frase in plano, (id_auto, frase)
        faltan = re.findall(r"«¿[^»]*»", texto)
        assert not faltan, (id_auto, faltan)
        assert "§ORD§" not in texto and "{{" not in texto


def test_revisiones_de_fechas():
    bib = generar.biblioteca()

    def con(id_auto, hoja="autos", clave="id", **cambios):
        """Arma el auto con cambios en memoria (no toca el Excel). Devuelve el resultado."""
        datos = Datos.cargar()
        for fila in getattr(datos, hoja):
            if Datos._id(fila.get(clave)) == str(id_auto):
                fila.update(cambios)
        return armar(datos, bib, id_auto)

    def hay(lista, texto):
        return any(texto in x for x in lista)

    # Rechazo antes de que venza el término para subsanar (vence el 19/06/2026).
    r = con(3, fecha_auto="16/06/2026")
    assert hay(r.errores, "todavía no ha vencido"), r.errores
    r = con(3, fecha_auto="19/06/2026")
    assert not hay(r.errores, "todavía no ha vencido") and hay(r.avisos, "mismo día"), (r.errores, r.avisos)
    # Estado anterior al auto inadmisorio.
    r = con(3, fecha_estado_inadmisorio="09/06/2026")
    assert hay(r.errores, "anterior al auto inadmisorio"), r.errores
    # Subsanación posterior a la fecha del auto.
    r = con(12, fecha_escrito="10/10/2025")
    assert hay(r.errores, "es posterior a la fecha del auto"), r.errores
    # Término del informe de tutela por fuera de 1 a 3 días.
    r = con(7, hoja="tutela", clave="id_auto", termino_informe=5)
    assert hay(r.errores, "uno a tres días"), r.errores
    # Rechazo de tutela antes de que venzan los 3 días para corregir.
    r = con(9, fecha_auto="18/11/2026")
    assert hay(r.errores, "todavía no ha vencido"), r.errores
    # Tener por no contestada antes de que venza el término para subsanar la contestación.
    r = con(11, fecha_auto="06/08/2024")
    assert hay(r.errores, "no subsanó la contestación: el término vence"), r.errores
    # ID repetido en la hoja Autos.
    datos = Datos.cargar()
    datos.autos.append({**datos.auto(1), "_fila": 999})
    r = armar(datos, bib, 1)
    assert hay(r.errores, "está repetido en la hoja Autos"), r.errores


def test_borradores_tutela():
    bib = generar.biblioteca()

    def con(id_auto, hoja, clave, **cambios):
        datos = Datos.cargar()
        for fila in getattr(datos, hoja):
            if Datos._id(fila.get(clave)) == str(id_auto):
                fila.update(cambios)
        return armar(datos, bib, id_auto)

    def hay(lista, texto):
        return any(texto in x for x in lista)

    for id_auto in ("13", "14", "15"):  # los tres avisan que son borradores
        r = armar(Datos.cargar(), bib, id_auto)
        assert hay(r.avisos, "BORRADOR PARA REVISIÓN"), (id_auto, r.avisos)
    # Cosa juzgada con la tutela anterior todavía en trámite: no procede (sería temeridad).
    r = con(14, "tutela", "id_auto", previa_estado="En trámite")
    assert hay(r.errores, "sigue en trámite"), r.errores
    r = con(14, "tutela", "id_auto", previa_estado="Fallada (sin noticia de revisión)")
    assert not r.errores and hay(r.avisos, "selección de la tutela anterior"), (r.errores, r.avisos)
    # Temeridad: compulsar copias exige el abogado en la hoja Apoderados; sin compulsar no sale el ordinal.
    datos = Datos.cargar()
    datos.apoderados = [a for a in datos.apoderados if Datos._id(a.get("id_auto")) != "13"]
    r = armar(datos, bib, 13)
    assert hay(r.errores, "registre al abogado en la hoja Apoderados"), r.errores
    r = con(13, "tutela", "id_auto", compulsar_copias="No")
    texto = "\n".join(t for _, t in r.contenido)
    assert not r.errores and "COMPULSAR" not in texto, r.errores
    # Sin comparación de las dos tutelas en «Motivación adicional».
    r = con(13, "autos", "id", motivacion="")
    assert hay(r.errores, "en qué coinciden las dos tutelas"), r.errores
    # El mismo radicado como «tutela anterior».
    r = con(13, "tutela", "id_auto", previa_radicado="11001310509920261090400")
    assert hay(r.errores, "es el mismo de esta tutela"), r.errores


def test_catalogo_nuevos_defectos():
    from openpyxl import load_workbook
    from app import libros
    # Simula un despacho.xlsx de la versión 1: sin los códigos C08 a C11 ni la versión del catálogo.
    wb = load_workbook(config.DESPACHO)
    ws, wsc = wb["Despacho"], wb["Catálogo"]
    for r in range(ws.max_row, 1, -1):
        if ws.cell(row=r, column=1).value == "version_catalogo":
            ws.delete_rows(r)
    for r in range(wsc.max_row, 1, -1):
        if str(wsc.cell(row=r, column=1).value) in ("C08", "C09", "C10", "C11"):
            wsc.delete_rows(r)
    wb.save(config.DESPACHO)
    assert libros.completar_catalogo() == ["C08", "C09", "C10", "C11"]
    assert libros.completar_catalogo() == []  # una sola vez
    # Un código que el despacho borre después no vuelve.
    wb = load_workbook(config.DESPACHO)
    wsc = wb["Catálogo"]
    fila_c09 = next(r for r in range(2, wsc.max_row + 1) if wsc.cell(row=r, column=1).value == "C09")
    wsc.delete_rows(fila_c09)
    wb.save(config.DESPACHO)
    assert libros.completar_catalogo() == [] and "C09" not in libros.leer_despacho()["catalogo"]
    # Los nuevos defectos se redactan en el auto que inadmite la contestación.
    datos = Datos.cargar()
    for fila in datos.contestaciones:
        if Datos._id(fila.get("id_auto")) == "5" and fila.get("resultado") == "Inadmitida":
            fila["defectos"] = "C10, C11"
    r = armar(datos, generar.biblioteca(), 5)
    texto = " ".join(t for _, t in r.contenido)
    assert not r.errores, r.errores
    assert "debidamente fundamentadas; además, no se aportó la prueba de la existencia" in texto, texto


def test_ciclo_inadmision_rechazo():
    res = generar.generar(2)
    assert res["ok"] and res["registrados"] == 1
    (t,) = [x for x in generar.terminos() if x["id_auto"] == "2"]
    assert t["fecha_estado"] == "11/06/2026" and t["vencimiento"] == "19/06/2026"
    generar.actualizar_termino(t["_fila"], {"fecha_estado": "12/06/2026"})
    (t,) = [x for x in generar.terminos() if x["id_auto"] == "2"]
    assert t["vencimiento"] == "22/06/2026"
    nuevo = generar.preparar_siguiente(t["_fila"], "Vencido")
    r = generar.vista(nuevo["id"])
    assert r.tipo == "Rechaza demanda" and not r.errores
    assert any("veintidós (22) de junio" in x for _, x in r.contenido)
    res = generar.generar(nuevo["id"])
    assert res["ok"] and res["resueltos"] == 1
    (t,) = [x for x in generar.terminos() if x["id_auto"] == "2"]
    assert t["estado"] == "Resuelto" and str(t["auto_siguiente"]) == str(nuevo["id"])
    assert os.path.exists(res["ruta"]) and res["ruta"].startswith(str(config.SALIDA_POR_DEFECTO))


if __name__ == "__main__":
    try:
        for nombre, fn in list(globals().items()):
            if nombre.startswith("test_"):
                fn()
                print("ok", nombre)
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)

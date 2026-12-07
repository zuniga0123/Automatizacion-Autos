"""Pruebas de utilidades y términos. Ejecutar:  .venv\\Scripts\\python.exe -m pruebas.test_textos_terminos

Los términos esperados salen de autos reales del despacho (solo se usan las fechas, no datos de
las partes).
"""
from datetime import date, time

from app.calendario import Calendario, FaltanFestivos, sugerir_festivos
from app.terminos import vencimiento_contestacion, vencimiento_desde_estado, vencimiento_reforma
from app.textos import (Radicado, cantidad, contraer, fecha_letras, hora_letras, inflexion, lista,
                        miles, numero_letras, ordinal)


def calendario_prueba():
    cal = Calendario()
    for anio in range(2023, 2028):
        cal.festivos[anio] = {d: n for d, n in sugerir_festivos(anio)}
    return cal


def test_textos():
    assert numero_letras(22) == "veintidós"
    assert numero_letras(2026) == "dos mil veintiséis"
    assert numero_letras(1) == "uno" and numero_letras(1, apocopar=True) == "un"
    assert numero_letras(21, apocopar=True) == "veintiún"
    assert numero_letras(100) == "cien" and numero_letras(101) == "ciento uno"
    assert numero_letras(83625205) == "ochenta y tres millones seiscientos veinticinco mil doscientos cinco"
    assert fecha_letras(date(2026, 7, 22)) == "veintidós (22) de julio de dos mil veintiséis (2026)"
    assert fecha_letras(date(2025, 10, 1)) == "primero (1) de octubre de dos mil veinticinco (2025)"
    assert cantidad(5, "día") == "cinco (5) días"
    assert cantidad(1, "día") == "un (1) día"
    assert cantidad(5, "día", mayus=True) == "CINCO (05) días"
    assert ordinal(1) == "PRIMERO" and ordinal(7) == "SÉPTIMO" and ordinal(11) == "DÉCIMO PRIMERO"
    assert ordinal(10) == "DÉCIMO" and ordinal(20) == "VIGÉSIMO" and ordinal(23) == "VIGÉSIMO TERCERO"
    assert lista(["A", "B", "C"]) == "A, B y C"
    assert lista(["A", "Isabel"]) == "A e Isabel"
    assert miles(1043015010) == "1.043.015.010" and miles("79325927") == "79.325.927"
    assert miles("830515294-1") == "830.515.294-1"
    assert hora_letras(time(11, 0)) == "ONCE DE LA MAÑANA (11:00 A.M.)"
    assert hora_letras(time(14, 30)) == "DOS Y TREINTA DE LA TARDE (2:30 P.M.)"
    assert hora_letras("8:00") == "OCHO DE LA MAÑANA (8:00 A.M.)"
    assert inflexion("NOTIFICADO", True, True) == "NOTIFICADAS"
    assert inflexion("identificado", True, False) == "identificada"
    assert contraer("a", "el señor") == "al señor" and contraer("a", "la sociedad") == "a la sociedad"
    r = Radicado("11001310509920240099900")
    assert r.guiones == "099-2024-00999-00" and r.espacios == "099 2024 00999 00"
    assert r.completo == "11001 31 05 099 2024 00999 00" and r.corto == "099-2024-00999"
    assert not r.es_tutela and Radicado("11001310509920261099900").es_tutela


def test_festivos():
    f2026 = dict(sugerir_festivos(2026))
    assert date(2026, 1, 12) in f2026  # Reyes trasladado al lunes
    assert date(2026, 4, 2) in f2026 and date(2026, 4, 3) in f2026  # jueves y viernes santo
    f2025 = dict(sugerir_festivos(2025))
    assert date(2025, 10, 13) in f2025  # Día de la Raza


def test_terminos_modelos():
    cal = calendario_prueba()
    # Caso 1: acuse 3 oct 2025 → vence traslado 22 oct; reforma 29 oct (particulares).
    t = vencimiento_contestacion(cal, date(2025, 10, 3), 10, entidad_5=False, nuevo=False)
    assert t.fecha == date(2025, 10, 22), t.texto()
    assert vencimiento_reforma(cal, t.fecha).fecha == date(2025, 10, 29)
    # Caso 2: entidad pública notificada 31 mar 2025 → 30 abr 2025 (2+5+10, Semana Santa).
    t = vencimiento_contestacion(cal, date(2025, 3, 31), 10, entidad_5=True, nuevo=False)
    assert t.fecha == date(2025, 4, 30), t.texto()
    # Caso 3: estado 29 jul 2025 + 5 días → 5 ago 2025.
    t = vencimiento_desde_estado(cal, date(2025, 7, 29), 5, "Subsanar")
    assert t.fecha == date(2025, 8, 5), t.texto()


def test_falta_anio():
    cal = Calendario()
    cal.festivos[2026] = dict(sugerir_festivos(2026))
    try:
        vencimiento_desde_estado(cal, date(2026, 12, 18), 5, "x")
    except FaltanFestivos as e:
        assert e.anio == 2027
    else:
        raise AssertionError("debió pedir los festivos de 2027")


if __name__ == "__main__":
    for nombre, fn in list(globals().items()):
        if nombre.startswith("test_"):
            fn()
            print("ok", nombre)

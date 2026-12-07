"""Calendario judicial: días hábiles e inhábiles.

Inhábiles: sábados, domingos, festivos registrados por el usuario, vacancia judicial (20 dic – 10 ene,
editable por año), Semana Santa completa y cierres extraordinarios.

Regla del despacho: cada año hay que registrar (confirmar) sus festivos. Si un cálculo toca un año
sin festivos confirmados, se lanza FaltanFestivos y la app le pide al usuario registrarlos, con una
lista sugerida por sugerir_festivos().
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from .textos import fecha_numerica


class FaltanFestivos(Exception):
    def __init__(self, anio: int):
        self.anio = anio
        super().__init__(
            f"No hay festivos confirmados para {anio}. Regístrelos en la pestaña Calendario "
            f"antes de calcular términos que lleguen a ese año.")


# ---------------------------------------------------------------------------- festivos sugeridos

def pascua(anio: int) -> date:
    """Domingo de Pascua (algoritmo anónimo gregoriano)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(anio, mes, dia)


def _lunes_siguiente(d: date) -> date:
    return d + timedelta(days=(7 - d.weekday()) % 7)


def sugerir_festivos(anio: int) -> list[tuple[date, str]]:
    """Festivos de Colombia según la Ley 51 de 1983 (Ley Emiliani). Es una sugerencia: el
    usuario la confirma o corrige antes de que la app la use."""
    p = pascua(anio)
    fijos = [
        (date(anio, 1, 1), "Año Nuevo"),
        (date(anio, 5, 1), "Día del Trabajo"),
        (date(anio, 7, 20), "Día de la Independencia"),
        (date(anio, 8, 7), "Batalla de Boyacá"),
        (date(anio, 12, 8), "Inmaculada Concepción"),
        (date(anio, 12, 25), "Navidad"),
        (p - timedelta(days=3), "Jueves Santo"),
        (p - timedelta(days=2), "Viernes Santo"),
    ]
    trasladables = [
        (date(anio, 1, 6), "Reyes Magos"),
        (date(anio, 3, 19), "San José"),
        (date(anio, 6, 29), "San Pedro y San Pablo"),
        (date(anio, 8, 15), "Asunción de la Virgen"),
        (date(anio, 10, 12), "Día de la Raza"),
        (date(anio, 11, 1), "Todos los Santos"),
        (date(anio, 11, 11), "Independencia de Cartagena"),
        (p + timedelta(days=39), "Ascensión del Señor"),
        (p + timedelta(days=60), "Corpus Christi"),
        (p + timedelta(days=68), "Sagrado Corazón"),
    ]
    todos = fijos + [(_lunes_siguiente(d), n) for d, n in trasladables]
    return sorted(todos)


def semana_santa(anio: int) -> tuple[date, date]:
    p = pascua(anio)
    return p - timedelta(days=6), p  # lunes santo a domingo de resurrección


def vacancia_por_defecto(anio: int) -> tuple[date, date]:
    """Vacancia que empieza en diciembre de `anio`."""
    return date(anio, 12, 20), date(anio + 1, 1, 10)


# ---------------------------------------------------------------------------- calendario

@dataclass
class Calendario:
    festivos: dict[int, dict[date, str]] = field(default_factory=dict)  # solo años confirmados
    vacancias: dict[int, tuple[date, date]] = field(default_factory=dict)  # año de inicio → rango
    semanas_santas: dict[int, tuple[date, date]] = field(default_factory=dict)
    cierres: list[tuple[date, date, str]] = field(default_factory=list)

    def anios_confirmados(self) -> list[int]:
        return sorted(self.festivos)

    def _vacancia(self, d: date) -> bool:
        for anio in (d.year - 1, d.year):
            ini, fin = self.vacancias.get(anio) or vacancia_por_defecto(anio)
            if ini <= d <= fin:
                return True
        return False

    def motivo_inhabil(self, d: date) -> str | None:
        """None si el día es hábil; si no, el motivo ('domingo', 'festivo: Reyes Magos'...)."""
        if d.year not in self.festivos:
            raise FaltanFestivos(d.year)
        if d.weekday() == 5:
            return "sábado"
        if d.weekday() == 6:
            return "domingo"
        if d in self.festivos[d.year]:
            return "festivo: " + self.festivos[d.year][d]
        if self._vacancia(d):
            return "vacancia judicial"
        ini, fin = self.semanas_santas.get(d.year) or semana_santa(d.year)
        if ini <= d <= fin:
            return "Semana Santa"
        for c_ini, c_fin, motivo in self.cierres:
            if c_ini <= d <= c_fin:
                return "cierre: " + (motivo or "cierre extraordinario")
        return None

    def es_habil(self, d: date) -> bool:
        return self.motivo_inhabil(d) is None

    def siguiente_habil(self, d: date) -> date:
        """Primer día hábil estrictamente posterior a d."""
        x = d + timedelta(days=1)
        while not self.es_habil(x):
            x += timedelta(days=1)
        return x

    def sumar_habiles(self, desde: date, n: int, pasos: list[str] | None = None,
                      etiqueta: str = "") -> date:
        """Cuenta n días hábiles empezando el día siguiente a `desde` y devuelve el último.

        Si se pasa una lista `pasos`, agrega el detalle del conteo (agrupando los inhábiles).
        """
        if n <= 0:
            return desde
        x = desde
        contados = 0
        bloque_ini = bloque_fin = None
        bloque_motivo = None
        habiles: list[date] = []

        def cerrar_bloque():
            nonlocal bloque_ini, bloque_fin, bloque_motivo
            if pasos is not None and bloque_ini:
                rango = fecha_numerica(bloque_ini) if bloque_ini == bloque_fin else \
                    f"{fecha_numerica(bloque_ini)} a {fecha_numerica(bloque_fin)}"
                pasos.append(f"   · {rango}: no cuenta ({bloque_motivo})")
            bloque_ini = bloque_fin = bloque_motivo = None

        while contados < n:
            x += timedelta(days=1)
            motivo = self.motivo_inhabil(x)
            if motivo:
                if motivo in ("sábado", "domingo"):
                    continue  # los fines de semana no se listan para no llenar el detalle
                if bloque_motivo and motivo != bloque_motivo:
                    cerrar_bloque()
                bloque_ini = bloque_ini or x
                bloque_fin = x
                bloque_motivo = motivo
                continue
            cerrar_bloque()
            contados += 1
            habiles.append(x)
        cerrar_bloque()
        if pasos is not None:
            lista_dias = ", ".join(f"{i + 1}: {d.strftime('%d/%m')}" for i, d in enumerate(habiles))
            pasos.append(f"   {etiqueta or 'Días hábiles'} ({n}) → {lista_dias}")
        return x

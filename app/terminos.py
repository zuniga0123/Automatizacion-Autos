"""Cálculo de términos con el paso a paso que se muestra al usuario.

Reglas verificadas en los modelos del despacho (régimen anterior):
- Notificación electrónica: se entiende surtida al cabo de 2 días hábiles contados desde el día
  siguiente al acuse de recibo (art. 8 Ley 2213 de 2022; C-420 de 2020).
- Entidad pública con la marca de 5 días: 5 días hábiles adicionales (parágrafo art. 41 CPTSS).
- Traslado: 10 días hábiles en el ordinario (art. 74 CPTSS).
- Reforma: 5 días hábiles siguientes al vencimiento del traslado (art. 28 CPTSS).
- Inadmisorio: 5 días hábiles desde el día siguiente al estado.
Con la Ley 2452 de 2025: 2 días (art. 209) + traslado, sin los 5 días adicionales.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .calendario import Calendario
from .textos import a_fecha, fecha_numerica


@dataclass
class Termino:
    fecha: date | None
    pasos: list[str] = field(default_factory=list)
    titulo: str = ""

    def texto(self) -> str:
        return "\n".join([self.titulo] + self.pasos) if self.titulo else "\n".join(self.pasos)


def vencimiento_contestacion(cal: Calendario, base, dias_traslado: int, entidad_5: bool,
                             nuevo: bool, quien: str = "", base_es_envio: bool = False) -> Termino:
    """Vence el término para contestar: base (acuse) + 2 + [5] + traslado."""
    base = a_fecha(base)
    t = Termino(None, titulo=f"Término para contestar{(' – ' + quien) if quien else ''}")
    if base is None:
        t.pasos.append("Falta la fecha del acuse de recibo (o del envío).")
        return t
    t.pasos.append(f"1. {'Envío' if base_es_envio else 'Acuse de recibo'}: {fecha_numerica(base)}")
    norma = "art. 209 Ley 2452 de 2025" if nuevo else "art. 8 Ley 2213 de 2022"
    t.pasos.append(f"2. Notificación surtida a los 2 días hábiles siguientes ({norma}):")
    notif = cal.sumar_habiles(base, 2, t.pasos, "Días de notificación")
    t.pasos.append(f"   → notificada el {fecha_numerica(notif)}")
    paso = 3
    inicio_traslado = notif
    if entidad_5 and not nuevo:
        t.pasos.append(f"{paso}. Entidad pública: 5 días hábiles adicionales (parágrafo art. 41 CPTSS):")
        inicio_traslado = cal.sumar_habiles(notif, 5, t.pasos, "Días adicionales")
        t.pasos.append(f"   → terminan el {fecha_numerica(inicio_traslado)}")
        paso += 1
    elif entidad_5 and nuevo:
        t.pasos.append(f"{paso}. Entidad pública: con la Ley 2452 no hay 5 días adicionales.")
        paso += 1
    t.pasos.append(f"{paso}. Traslado de {dias_traslado} días hábiles:")
    venc = cal.sumar_habiles(inicio_traslado, dias_traslado, t.pasos, "Días de traslado")
    t.pasos.append(f"   → VENCE EL {fecha_numerica(venc)}")
    t.fecha = venc
    return t


def vencimiento_desde_estado(cal: Calendario, fecha_estado, dias: int, titulo: str) -> Termino:
    """Término que corre desde el día siguiente a la notificación por estado (inadmisorios,
    reforma, traslados por estado)."""
    fe = a_fecha(fecha_estado)
    t = Termino(None, titulo=titulo)
    if fe is None:
        t.pasos.append("Falta la fecha del estado.")
        return t
    t.pasos.append(f"1. Notificación por estado: {fecha_numerica(fe)}")
    t.pasos.append(f"2. {dias} días hábiles desde el día siguiente:")
    venc = cal.sumar_habiles(fe, dias, t.pasos)
    t.pasos.append(f"   → VENCE EL {fecha_numerica(venc)}")
    t.fecha = venc
    return t


def vencimiento_reforma(cal: Calendario, venc_traslado, titulo="Término para reformar la demanda") -> Termino:
    vt = a_fecha(venc_traslado)
    t = Termino(None, titulo=titulo)
    if vt is None:
        t.pasos.append("Falta el vencimiento del traslado.")
        return t
    t.pasos.append(f"1. Vencimiento del traslado: {fecha_numerica(vt)}")
    t.pasos.append("2. 5 días hábiles siguientes (art. 28 CPTSS / art. 68 Ley 2452):")
    venc = cal.sumar_habiles(vt, 5, t.pasos)
    t.pasos.append(f"   → VENCE EL {fecha_numerica(venc)}")
    t.fecha = venc
    return t


def estado_propuesto(cal: Calendario, fecha_auto) -> date | None:
    """El estado se propone para el día hábil siguiente al auto (el usuario lo corrige)."""
    fa = a_fecha(fecha_auto)
    return None if fa is None else cal.siguiente_habil(fa)

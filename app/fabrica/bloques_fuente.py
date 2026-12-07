"""Textos de fábrica de la biblioteca de bloques.

Con estos textos se genera plantillas/bloques.docx la primera vez (o al pulsar «Restaurar plantillas
de fábrica»). Después, el despacho edita el Word directamente; este archivo no se vuelve a leer.

Formato de cada línea:
    R|texto      R = papel del párrafo (ver motor.ROLES): P párrafo, O ordinal, N negrilla,
                 C centrado, I izquierda, Q cita, L lista, T título, E renglón vacío.
    {% ... %}    línea de control (condiciones y repeticiones).
Las citas de la Ley 2452 de 2025 deben cotejarse con el Diario Oficial 53.077 (ver notas).
"""

VERIFICAR_2452 = ("Cita de la Ley 2452 de 2025 tomada de una compilación no oficial: cotéjela con el "
                  "Diario Oficial 53.077 antes de usar el bloque en firme.")
BORRADOR = ("BORRADOR PARA REVISIÓN: texto nuevo, pendiente de aprobación del despacho. Las citas del "
            "Decreto 2591 de 1991 están cotejadas; no se citan sentencias: agregue las que el despacho use.")

BLOQUES: list[tuple[str, str, str]] = [
    # ======================================================================= INFORME SECRETARIAL
    ("INFORME_PROCESO", "Informe secretarial de los autos de proceso. «informe_cuerpo» es el texto tipo "
     "del caso (bloques IC_…) o el que el usuario escribió en el Excel.", """
N|INFORME SECRETARIAL. {{ despacho.ciudad }}, {{ fl(fecha_informe) }}. Al Despacho de {{ tratamiento_juez }} el {{ clase.proceso }} No. {{ rad.guiones }}, informándole que {{ informe_cuerpo }}
P|Sírvase proveer.
E|
C|{{ despacho.secretario }}
C|{{ despacho.cargo_secretario }}
"""),
    ("INFORME_TUTELA", "Informe secretarial de los autos de tutela.", """
N|INFORME SECRETARIAL: {{ despacho.ciudad }}, {{ fl(fecha_informe) }}, pasa al Despacho la acción de tutela No. {{ rad.espacios }} de {{ accionante.NOMBRE }}, quien actúa {{ calidad_texto }} en contra de {{ accionados.texto }}, {{ informe_cuerpo }}
P|Sírvase proveer.
E|
C|{{ despacho.secretario }}
C|{{ despacho.cargo_secretario }}
"""),
    ("IC_REPARTO", "Texto tipo del informe: demanda recibida por reparto.", """
P|nos correspondió el conocimiento del presente proceso, previa diligencia de reparto.
"""),
    ("IC_SUBSANACION", "Texto tipo del informe: llegó la subsanación de la demanda.", """
P|la parte actora allegó escrito de subsanación de la demanda.
"""),
    ("IC_SUPERIOR", "Texto tipo del informe: el superior resolvió un conflicto de competencia.", """
P|{{ auto.origen }}, mediante providencia {{ auto.providencia_origen }}, resolvió el conflicto de competencia suscitado dentro del presente proceso, en el sentido de remitir el expediente a este Juzgado.
"""),
    ("IC_REMITIDO", "Texto tipo del informe: proceso remitido por otro despacho.", """
P|el presente proceso fue remitido por {{ auto.origen }}, que declaró su falta de competencia{{ ' mediante ' ~ auto.providencia_origen if auto.providencia_origen }}.
"""),
    ("IC_NO_SUBSANO", "Texto tipo del informe: venció el término sin subsanación.", """
P|vencido el término legal, la parte demandante no presentó subsanación de la demanda.
"""),
    ("IC_SUBSANO_TARDE", "Texto tipo del informe: subsanación por fuera del término.", """
P|la parte demandante allegó escrito de subsanación de la demanda por fuera del término concedido.
"""),
    ("IC_SUBSANO_DEFICIENTE", "Texto tipo del informe: subsanación en término (que no corrige todo).", """
P|la parte demandante allegó escrito de subsanación de la demanda dentro del término concedido.
"""),
    ("IC_AD_EXCLUDENDUM", "Texto tipo del informe: demanda de intervención ad excludendum.", """
P|{{ intervinientes.texto }}, {{ g(intervinientes, 'vinculado') }} al proceso como interviniente ad excludendum, presentó escrito de intervención.
"""),
    ("IC_CONTESTACION", "Texto tipo del informe del auto sobre la contestación. «hechos_informe» lo arma "
     "la app según lo que pasó con cada demandado.", """
P|{{ lista(hechos_informe) }}.
"""),
    ("IC_TUTELA_REPARTO", "Texto tipo del informe de tutela: origen y archivos recibidos.", """
P|proveniente de {{ origen_texto }}, en {{ tutela.archivos or '«archivos y folios»' }}, descargado del correo electrónico institucional, y acta de reparto.
"""),
    ("IC_TUTELA_RECHAZO", "Texto tipo del informe de tutela: venció el término para corregir.", """
P|informando que mediante auto del {{ f(auto.fecha_inadmisorio) }} se inadmitió la acción y se concedió el término de tres (3) días para su corrección, {{ 'sin que la parte accionante se hubiera pronunciado' if variante == 'A' else 'y la parte accionante allegó escrito el ' ~ f(auto.fecha_escrito) }}.
"""),

    # ======================================================================= COMUNES
    ("DISPONE", "Frase que abre la parte resolutiva.", """
N|{{ frase_dispone or 'Al tenor de lo considerado, se DISPONE:' }}
"""),
    ("MOTIVACION_ADICIONAL", "Párrafos libres que el usuario escribe en la columna «Motivación adicional».", """
{% for p in parrafos %}
P|{{ p }}
{% endfor %}
"""),
    ("ORDENES_ADICIONALES", "Cada línea de la columna «Órdenes adicionales» es un ordinal.", """
{% for o in ordenes %}
O|{{ORD}}: {{ o }}
{% endfor %}
"""),
    ("PERSONERIA_PRINCIPAL", "Reconoce personería al apoderado principal.", """
O|{{ORD}}: RECONOCER PERSONERÍA adjetiva para actuar {{ ap.al_dr }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con cédula de ciudadanía No. {{ ap.cedula }} y {{ g(ap, 'portador') }} de la Tarjeta Profesional No. {{ ap.tp }} del C. S. de la J., para actuar como {{ g(ap, 'apoderado') }} {{ ap.de_representados }}, de conformidad con el poder allegado y visible {{ ap.ubicacion }} del expediente digital.
"""),
    ("PERSONERIA_SUSTITUTO", "Reconoce personería al apoderado sustituto.", """
O|{{ORD}}: RECONOCER PERSONERÍA adjetiva para actuar {{ ap.al_dr }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con cédula de ciudadanía No. {{ ap.cedula }} y {{ g(ap, 'portador') }} de la Tarjeta Profesional No. {{ ap.tp }} del C. S. de la J., en condición de {{ g(ap, 'apoderado') }} {{ 'sustituta' if ap.fem else 'sustituto' }} {{ ap.de_representados }}, conforme a la sustitución de poder visible {{ ap.ubicacion }} del expediente digital.
"""),
    ("PERSONERIA_GENERAL", "Reconoce personería al apoderado general (escritura pública).", """
O|{{ORD}}: RECONOCER PERSONERÍA adjetiva para actuar {{ ap.al_dr }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con cédula de ciudadanía No. {{ ap.cedula }} y {{ g(ap, 'portador') }} de la Tarjeta Profesional No. {{ ap.tp }} del C. S. de la J., en condición de {{ g(ap, 'apoderado') }} general {{ ap.de_representados }}, conforme al poder general otorgado mediante escritura pública No. {{ ap.escritura }}{{ ' del ' ~ ap.fecha_escritura if ap.fecha_escritura }}, visible {{ ap.ubicacion }} del expediente digital.
"""),
    ("PERSONERIA_FIRMA", "Reconoce personería al abogado inscrito de una firma de abogados.", """
O|{{ORD}}: RECONOCER PERSONERÍA adjetiva para actuar {{ ap.al_dr }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con cédula de ciudadanía No. {{ ap.cedula }} y {{ g(ap, 'portador') }} de la Tarjeta Profesional No. {{ ap.tp }} del C. S. de la J., en condición de {{ g(ap, 'apoderado') }} judicial de la firma {{ ap.FIRMA }}{{ ', identificada con NIT. ' ~ ap.nit if ap.nit }}, quien actúa en representación {{ ap.de_representados }}{{ ', conforme al poder general otorgado mediante escritura pública No. ' ~ ap.escritura ~ (' del ' ~ ap.fecha_escritura if ap.fecha_escritura else '') if ap.escritura else ', conforme al poder conferido' }}, visible {{ ap.ubicacion }} del expediente digital.
"""),
    ("PERSONERIA_REP_LEGAL", "Reconoce personería al representante legal de una firma de abogados.", """
O|{{ORD}}: RECONOCER PERSONERÍA adjetiva para actuar {{ ap.al_dr }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con cédula de ciudadanía No. {{ ap.cedula }} y {{ g(ap, 'portador') }} de la Tarjeta Profesional No. {{ ap.tp }} del C. S. de la J., en condición de representante legal de la sociedad {{ ap.FIRMA }}{{ ', identificada con NIT. ' ~ ap.nit if ap.nit }}, quien actúa en representación {{ ap.de_representados }}{{ ', conforme al poder general otorgado mediante escritura pública No. ' ~ ap.escritura ~ (' del ' ~ ap.fecha_escritura if ap.fecha_escritura else '') if ap.escritura else ', conforme al poder conferido' }}, visible {{ ap.ubicacion }} del expediente digital.
"""),
    ("RECORDATORIO", "Recordatorio de la Ley 2213 de 2022 y del SIUGJ.", """
N|Se les recuerda a las partes dar cumplimiento a lo establecido en el artículo 3º de la Ley 2213 de 2022, en cuanto deben enviar todos los memoriales a todas las partes del proceso y remitir prueba de ello al Despacho, y que las demandas radicadas a partir del 05 de diciembre de 2023 serán tramitadas exclusivamente en el Sistema SIUGJ y todos los memoriales asociados a estas deberán ser radicados de manera directa por el sujeto procesal, dentro del término legal concedido para ello, en el Sistema SIUGJ, en el cual podrán conocer el número de radicado del proceso y solicitar acceso al expediente.
"""),
    ("LIBRESE_OFICIO", "Orden a la Secretaría de librar oficio.", """
N|POR SECRETARÍA LÍBRESE OFICIO.
"""),
    ("VENCIDO_INGRESE", "Cierre cuando el proceso debe volver al despacho al vencer un término.", """
P|{{ texto_vencido }}, ingrese el proceso al Despacho para continuar con el trámite correspondiente.
"""),
    ("FIRMA", "Cierre y firma de los autos de proceso. Sin imagen de firma (decisión del despacho).", """
N|{{ cierre }}
E|
I|{{ 'La juez,' if juez_fem else 'El juez,' }}
E|
E|
C|{{ despacho.juez }}
E|
I|{{ iniciales }}
"""),
    ("FIRMA_TUTELA", "Cierre y firma de los autos de tutela.", """
N|{{ cierre }}
E|
E|
C|{{ despacho.juez }}
C|{{ despacho.cargo_juez }}
E|
I|{{ iniciales }}
"""),

    # ======================================================================= ADMITE DEMANDA
    ("ADM_MOTIVA_REPARTO", "Admite demanda recibida por reparto.", """
P|Visto el informe secretarial que antecede, como quiera que revisada la demanda se verifica que reúne los requisitos exigidos por {{ art_requisitos }}, se procederá a su admisión.
"""),
    ("ADM_MOTIVA_SUBSANACION", "Admite demanda subsanada en término.", """
P|Visto el informe secretarial que antecede, se advierte que mediante auto de fecha {{ f(auto.fecha_inadmisorio) }}, notificado por estado de fecha {{ f(auto.fecha_estado_inadmisorio) }}, se concedió el término de cinco (5) días para que la parte actora corrigiera los yerros del escrito de demanda; es decir que el término para subsanar la demanda venció el {{ f(vencimiento) }}.
P|Verificado el expediente digital, se observa que la parte demandante aportó subsanación de la demanda el día {{ f(auto.fecha_escrito) }}, es decir, dentro del término establecido{{ ' (' ~ auto.ubicacion ~ ')' if auto.ubicacion }}.
P|Como quiera que, revisada la subsanación de la demanda, esta reúne los requisitos exigidos por {{ art_requisitos }}, se procederá a su admisión.
"""),
    ("ADM_MOTIVA_SUPERIOR", "Admite demanda tras conflicto de competencia.", """
P|Visto el informe secretarial, se advierte que {{ auto.origen }}, mediante providencia {{ auto.providencia_origen }}, resolvió el conflicto de competencia suscitado dentro del presente proceso, en el sentido de indicar que el juzgado competente para asumir su conocimiento es este Despacho, razón por la cual se obedecerá y cumplirá lo resuelto por el superior.
P|Así pues, una vez verificado el escrito de demanda{{ ' y su subsanación' if auto.fecha_escrito }}, se evidencia que cumple con los requisitos contenidos en {{ art_requisitos }}, razón por la cual se procederá a su admisión.
"""),
    ("ADM_MOTIVA_REMITIDO", "Admite demanda remitida por otro despacho.", """
P|De conformidad con el informe secretarial que antecede, se advierte que el presente proceso fue conocido en forma primigenia por {{ auto.origen }}, que{{ ' mediante ' ~ auto.providencia_origen if auto.providencia_origen }} declaró su falta de competencia y dispuso su remisión a este Despacho.
P|En ese orden, verificado el escrito de demanda, se evidencia que cumple con los requisitos contenidos en {{ art_requisitos }}, razón por la cual se procederá a su admisión.
"""),
    ("ADM_OBEDEZCASE", "Ordinal de obedecimiento al superior.", """
O|{{ORD}}: OBEDÉZCASE Y CÚMPLASE lo resuelto por el superior.
"""),
    ("ADM_ADMITIR", "Ordinal que admite la demanda.", """
O|{{ORD}}: ADMITIR la presente {{ clase.demanda }} promovida por {{ demandantes.texto }} contra {{ demandados.texto }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
"""),
    ("ADM_NOTIF_PARTE", "Régimen anterior. Notificación a cargo de la parte actora.", """
O|{{ORD}}: NOTIFÍQUESE PERSONALMENTE {{ grupo.a_texto }} el contenido de la demanda y del presente auto, conforme lo dispone el literal A del numeral 1º del artículo 41 {{ CPT }}, corriéndo{{ 'les' if grupo.plural else 'le' }} traslado por el término de {{ cant(clase.traslado or 10, 'día') }} hábiles para que la conteste{{ 'n' if grupo.plural }}; para ese efecto, atendiendo lo establecido en los artículos 6º y 8º de la Ley 2213 de 2022, la parte demandante podrá remitir copia del presente auto que admite la demanda, el cuerpo de la misma y todos sus anexos al canal digital (dirección o correo electrónico) de la parte demandada, informándole que la notificación se entenderá surtida una vez transcurridos dos (2) días hábiles siguientes al momento en que el iniciador recepcione acuse de recibo o se pueda por otro medio constatar el acceso del destinatario al mensaje enviado, envío del cual deberá remitirse constancia al Despacho, realizando el mismo a la parte demandada con copia al correo electrónico de este Juzgado o bien suministrando, por el mismo medio, la prueba del envío respectivo, acompañado de la afirmación bajo la gravedad del juramento de que la dirección electrónica a la cual hizo la remisión es de titularidad o es utilizada por la persona a notificar, e informando la forma como la obtuvo, si no lo indicó en el escrito de demanda; lo anterior no obsta para que adelante la notificación de conformidad con lo previsto en los artículos 291 y 292 del C.G.P., en caso de no contar con la dirección de correo electrónico de la parte demandada.
"""),
    ("ADM_NOTIF_SECRETARIA", "Régimen anterior. Notificación por Secretaría, en especial a entidades públicas. Los 5 días adicionales solo se mencionan si alguna "
     "demandada tiene la marca.", """
O|{{ORD}}: POR SECRETARÍA NOTIFÍQUESE PERSONALMENTE {{ grupo.a_texto }} el contenido de la demanda y del presente auto, de conformidad con lo dispuesto en el parágrafo del artículo 41 {{ CPT }}, corriéndo{{ 'les' if grupo.plural else 'le' }} traslado por el término de {{ cant(clase.traslado or 10, 'día') }} hábiles para que la conteste{{ 'n' if grupo.plural }}.
P|Para efecto de la notificación, atendiendo igualmente lo establecido en los artículos 6º y 8º de la Ley 2213 de 2022, por Secretaría del Despacho remítase comunicación de enteramiento, copia del presente auto que admite la demanda, el cuerpo de la misma y todos sus anexos a las direcciones electrónicas dispuestas para notificaciones judiciales, advirtiendo que la notificación se entenderá surtida {{ 'después de cinco (5) días, que empezarán a correr transcurridos dos (2) días de la fecha' if con_cinco else 'una vez transcurridos dos (2) días hábiles siguientes a la fecha' }} en que el iniciador recepcione acuse de recibo o se pueda por otro medio constatar el acceso del destinatario al mensaje de datos enviado, en este contexto, mediante la confirmación de entrega y/o de lectura que proporcione la plataforma de correo institucional Microsoft con que cuenta el Juzgado, en armonía con la regla expresa consagrada en el artículo 41 {{ CPT }}.
"""),
    ("ADM_NOTIF_NUEVO", "Ley 2452 de 2025. Notificación personal por medios electrónicos (art. 209). "
     + VERIFICAR_2452, """
O|{{ORD}}: NOTIFÍQUESE PERSONALMENTE {{ grupo.a_texto }} el contenido de la demanda y del presente auto, {{ 'por intermedio de la Secretaría del Despacho' if por_secretaria else 'diligencia que estará a cargo de la parte demandante' }}, en la forma prevista en el artículo 209 {{ LEY2452 }}, mediante el envío de la presente providencia, de la demanda y de sus anexos a {{ 'la dirección electrónica para notificaciones judiciales de la entidad' if solo_entidades else 'la dirección electrónica informada para notificaciones' }}, advirtiendo que la notificación se entenderá surtida una vez transcurridos dos (2) días hábiles siguientes al envío del mensaje{{ ' y que el término de ' ~ cant(clase.traslado, 'día') ~ ' hábiles para contestar la demanda correrá a partir del día siguiente al de la notificación' if clase.traslado }}.
{% if not por_secretaria %}
P|La parte demandante deberá allegar al Despacho la constancia del envío, con copia al correo electrónico de este Juzgado, y manifestar bajo la gravedad del juramento que la dirección electrónica a la cual hizo la remisión es la utilizada por la persona a notificar, informando la forma como la obtuvo.
{% endif %}
"""),
    ("ADM_TRASLADO_ESPECIAL_ANTERIOR", "Régimen anterior. Fuero sindical y acoso laboral: contestación en "
     "audiencia.", """
O|{{ORD}}: CÓRRASE TRASLADO de la demanda {{ grupo.a_texto }}, en la forma prevista por el parágrafo del artículo 41 {{ CPT }}, modificado por el artículo 20 de la Ley 712 de 2001, o con el artículo 8º de la Ley 2213 de 2022, para que se sirva{{ 'n' if grupo.plural }} contestarla por intermedio de apoderado judicial dentro de la audiencia pública especial, la cual tendrá lugar al quinto (5º) día hábil siguiente a la constancia de la notificación personal del auto admisorio, que deberá acreditar la parte actora.
"""),
    ("ADM_TRASLADO_ESPECIAL_NUEVO", "Ley 2452 de 2025. Fueros y acoso laboral: contestación escrita en 5 días "
     "(arts. 294 y 300). " + VERIFICAR_2452, """
O|{{ORD}}: CÓRRASE TRASLADO de la demanda {{ grupo.a_texto }} por el término de cinco (5) días hábiles, para que la conteste{{ 'n' if grupo.plural }} por escrito por intermedio de apoderado judicial, de conformidad con el artículo 294 {{ LEY2452 }}{{ ', aplicable por remisión del artículo 300 de la misma codificación' if clase.tipo in ('otro_fuero', 'acoso') }}. La notificación personal {{ 'se surtirá por intermedio de la Secretaría del Despacho' if por_secretaria else 'estará a cargo de la parte demandante' }}, en la forma prevista en el artículo 209 de la misma codificación.
"""),
    ("ADM_SINDICATO_ANTERIOR", "Régimen anterior. Notificación a la organización sindical (art. 118B).", """
O|{{ORD}}: Igualmente, la parte demandante deberá notificar la presente demanda a la organización sindical {{ organizaciones.NOMBRES }}, en los mismos términos anteriormente enunciados y en concordancia con el artículo 118B {{ CPT }}.
"""),
    ("ADM_SINDICATO_NUEVO", "Ley 2452 de 2025. Notificación a la organización sindical (art. 299). "
     + VERIFICAR_2452, """
O|{{ORD}}: NOTIFÍQUESE la presente demanda a la organización sindical {{ organizaciones.NOMBRES }}, de conformidad con el artículo 299 {{ LEY2452 }}.
"""),
    ("ADM_DISOLUCION_ANTERIOR", "Régimen anterior. Disolución, liquidación y cancelación del registro "
     "sindical.", """
O|{{ORD}}: CÓRRASE TRASLADO de la demanda a la organización sindical demandada {{ demandados.NOMBRES }}, en la forma prevista por el literal A del numeral 1º del artículo 41 {{ CPT }}, modificado por el artículo 20 de la Ley 712 de 2001, en armonía con el artículo 8º de la Ley 2213 de 2022, para que se sirva contestarla en el término perentorio e improrrogable de cinco (5) días hábiles contados a partir de la notificación, de conformidad con lo previsto en el literal e) del numeral 2º del artículo 380 del C.S.T.
"""),
    ("ADM_DISOLUCION_NUEVO", "Ley 2452 de 2025. Disolución del sindicato (art. 313). " + VERIFICAR_2452, """
O|{{ORD}}: CÓRRASE TRASLADO de la demanda a la organización sindical demandada {{ demandados.NOMBRES }} por el término de cinco (5) días hábiles contados a partir de su notificación personal, de conformidad con el artículo 313 {{ LEY2452 }}; la notificación {{ 'se surtirá por intermedio de la Secretaría del Despacho' if por_secretaria else 'estará a cargo de la parte demandante' }}, en la forma prevista en el artículo 209 de la misma codificación.
"""),
    ("ADM_ANDJE", "Notificación a la Agencia Nacional de Defensa Jurídica del Estado.", """
{% if nuevo %}
O|{{ORD}}: COMUNÍQUESE a la AGENCIA NACIONAL DE DEFENSA JURÍDICA DEL ESTADO la existencia del presente proceso, remitiéndole copia del presente auto y de la demanda, de conformidad con el parágrafo 2º del artículo 209 {{ LEY2452 }}.
{% else %}
O|{{ORD}}: NOTIFICAR A LA AGENCIA NACIONAL DE DEFENSA JURÍDICA DEL ESTADO la existencia del presente proceso, de conformidad con lo señalado en el artículo 610 del Código General del Proceso. Hágase entrega de copia del auto admisorio y del libelo de demanda.
{% endif %}
"""),
    ("ADM_OFICIO_REPARTO", "Acoso laboral: oficio a reparto para corregir la clase de proceso.", """
O|{{ORD}}: POR SECRETARÍA líbrese oficio a la Oficina de Reparto del SIUGJ con el fin de que modifique el acta de reparto y la clasificación del proceso, como quiera que corresponde a un proceso especial de acoso laboral y no a un proceso ordinario de primera instancia.
"""),
    ("ADM_ADVERTENCIA", "Advertencia de aportar los documentos en poder de la demandada.", """
P|Se advierte a la parte demandada que, con la contestación de la demanda, deberá allegar la documentación que obre en su poder, de conformidad con lo establecido en {{ 'el artículo 69 ' ~ LEY2452 if nuevo else 'el numeral 2º del parágrafo 1º del artículo 31 ' ~ CPT }}.
"""),
    ("ADM_CIERRE_ESPECIAL", "Cierre de los procesos especiales: cuándo vuelve el proceso al despacho.", """
{% if nuevo %}
P|Vencido el término de traslado, ingrese el proceso al Despacho para fijar fecha de audiencia.
{% else %}
P|Acreditada la respectiva notificación en legal forma por la parte demandante, ingrese el proceso al Despacho para fijar fecha para llevar a cabo la audiencia de que trata el artículo 114 {{ CPT }}.
{% endif %}
"""),

    # ======================================================================= INADMITE DEMANDA
    ("FALENCIA_CON_NORMA", "Cómo se redacta cada falencia que tiene norma en el catálogo.", """
P|No se da cumplimiento a lo establecido en {{ norma }}, como quiera que {{ texto }}.
"""),
    ("FALENCIA_SIN_NORMA", "Cómo se redacta cada falencia sin norma (texto libre).", """
P|{{ texto|capfirst }}.
"""),
    ("INAD_MOTIVA", "Inadmite demanda: encabezado y lista de falencias.", """
P|De conformidad con el informe secretarial que antecede y, una vez verificado el escrito de demanda, se evidencia que el mismo no cumple con los requisitos contenidos en {{ art_requisitos }}, como quiera que presenta {{ 'la siguiente falencia' if falencias|length == 1 else 'las siguientes falencias' }}:
{% for fa in falencias %}
L|{{ loop.index }}. {{ fa }}
{% endfor %}
"""),
    ("INAD_CIERRE_MOTIVA", "Inadmite demanda: cierre de la parte motiva.", """
{% if nuevo %}
P|En virtud de lo considerado, se inadmitirá la demanda para que se subsanen los yerros indicados, en los términos del artículo 66 {{ LEY2452 }}.
{% else %}
P|En virtud de lo considerado, se dispondrá devolver la demanda para que se subsanen los yerros indicados.
{% endif %}
"""),
    ("INAD_RESUELVE", "Inadmite demanda: ordinales.", """
O|{{ORD}}: INADMITIR la {{ clase.demanda }} promovida por {{ demandantes.texto }} contra {{ demandados.texto }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
O|{{ORD}}: CONCEDER a la parte demandante el término perentorio de CINCO (05) días hábiles para subsanar los yerros de que adolece la demanda, so pena de {{ 'ser rechazada, de conformidad con el artículo 66 ' ~ LEY2452 if nuevo else 'rechazo' }}.
"""),

    # ======================================================================= RECHAZA DEMANDA
    ("RECH_ANTECEDENTE", "Rechazo por subsanación: recuento del inadmisorio.", """
P|Evidenciado el informe secretarial que antecede y verificadas las actuaciones que refiere, este Despacho constata que a través de auto del {{ fl(auto.fecha_inadmisorio) }}, notificado en estado electrónico del día {{ fl(auto.fecha_estado_inadmisorio) }}, se inadmitió la demanda impetrada por {{ demandantes.texto }} y se dispuso conceder el término de cinco (5) días para que se adecuara la demanda, conforme a lo observado en el escrito inaugural, so pena de rechazo{{ ' (' ~ auto.ubicacion ~ ')' if auto.ubicacion and causal == 'No subsanó' }}{{ ', sin que dentro del término legal se hubiera presentado la enmienda solicitada' if causal == 'No subsanó' }}.
"""),
    ("RECH_NO_SUBSANO", "Rechazo: no se presentó subsanación.", """
P|Conforme a lo anterior, se tiene que la parte demandante no presentó la adecuación de la demanda dentro del término concedido, el cual venció el día {{ fl(vencimiento) }}, razón por la cual, este Despacho, {{ fundamento_rechazo }}, DISPONE:
"""),
    ("RECH_SUBSANO_TARDE", "Rechazo: subsanación presentada por fuera del término.", """
P|Si bien la parte demandante allegó escrito de subsanación el {{ f(auto.fecha_escrito) }}{{ ' (' ~ auto.ubicacion ~ ')' if auto.ubicacion }}, lo hizo por fuera del término concedido, el cual venció el día {{ fl(vencimiento) }}, razón por la cual el escrito no puede ser tenido en cuenta y, en consecuencia, este Despacho, {{ fundamento_rechazo }}, DISPONE:
"""),
    ("RECH_DEFICIENTE", "Rechazo: subsanación que no corrige todas las falencias (borrador 5 aprobado).", """
P|Si bien la parte demandante allegó escrito de subsanación el {{ f(auto.fecha_escrito) }}, dentro del término concedido{{ ' (' ~ auto.ubicacion ~ ')' if auto.ubicacion }}, revisado el mismo se advierte que no corrigió la totalidad de las falencias señaladas, toda vez que {{ persisten[0] if persisten else '«falencias no corregidas»' }}
{% for p in persisten[1:] %}
P|{{ p }}
{% endfor %}
P|Conforme a lo anterior, como quiera que la demanda no fue subsanada en debida forma, este Despacho, {{ fundamento_rechazo }}, DISPONE:
"""),
    ("RECH_RESUELVE_SUBSANACION", "Rechazo por subsanación: ordinales.", """
O|{{ORD}}: RECHAZAR la presente demanda por {{ motivo_rechazo }}.
O|{{ORD}}: Por Secretaría efectúense las desanotaciones correspondientes.
O|{{ORD}}: Por cuanto la demanda fue presentada de manera virtual y habida cuenta de su rechazo, entiéndase que la misma y sus anexos quedan devueltos a la parte demandante y retirados por ésta. Para ello, se informa que las demandas radicadas a partir del 05 de diciembre de 2023 serán tramitadas exclusivamente en el Sistema SIUGJ y todos los memoriales asociados a estas deberán ser radicados de manera directa por el sujeto procesal, dentro del término legal concedido para ello, en el Sistema SIUGJ, en el cual podrán conocer el número de radicado del proceso y solicitar acceso al expediente.
"""),
    ("RECH_COMPETENCIA_MOTIVA", "Rechazo por falta de competencia o jurisdicción: apertura. La "
     "motivación del caso va en la columna «Motivación adicional».", """
P|De conformidad con el informe secretarial que antecede, sería del caso pronunciarse sobre la admisión de la demanda, de no ser porque se advierte que este Despacho carece de {{ falta_de }} para conocer del presente asunto, por las razones que pasan a exponerse.
"""),
    ("RECH_COMPETENCIA_CONCLUSION", "Rechazo por falta de competencia: conclusión de la parte motiva.", """
P|En consecuencia, de conformidad con lo previsto en {{ 'el artículo 66 ' ~ LEY2452 if nuevo else 'el inciso 2º del artículo 90 del C.G.P., aplicable por remisión del artículo 145 ' ~ CPT }}, se rechazará la demanda y se ordenará su remisión a {{ auto.remitir_a }}.
"""),
    ("RECH_COMPETENCIA_RESUELVE", "Rechazo por falta de competencia: ordinales.", """
O|{{ORD}}: RECHAZAR la presente demanda por falta de {{ falta_de }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
O|{{ORD}}: REMITIR el expediente a {{ auto.remitir_a }}, para lo de su cargo.
O|{{ORD}}: Por Secretaría efectúense las desanotaciones correspondientes.
"""),
    ("RECH_AD_EXCLUDENDUM", "Rechazo por extemporánea de la demanda de intervención ad excludendum.", """
P|Visto el informe secretarial, se advierte que a {{ intervinientes.texto }}, {{ g(intervinientes, 'vinculado') }} al proceso en condición de interviniente ad excludendum, se le vencía el término para presentar su demanda de intervención el {{ f(vencimiento) }}.
P|Advierte el Despacho que la demanda de intervención ad excludendum se radicó el {{ f(auto.fecha_escrito) }}{{ ' (' ~ auto.ubicacion ~ ')' if auto.ubicacion }}, es decir, por fuera del término legal, por lo tanto, deberá rechazarse por extemporánea.
"""),
    ("RECH_AD_EXCLUDENDUM_RESUELVE", "Ordinal del rechazo de la intervención ad excludendum.", """
O|{{ORD}}: RECHAZAR POR EXTEMPORÁNEA la demanda instaurada por {{ 'la' if intervinientes.fem else 'el' }} interviniente ad excludendum {{ intervinientes.NOMBRES }}{{ ' contra ' ~ demandados.NOMBRES if demandados.n }}.
"""),

    # ======================================================================= CONTESTACIÓN
    ("CONT_NOTIF_ELECTRONICA", "Notificación electrónica de un demandado.", """
P|{{ 'Visto el informe secretarial, se advierte que' if primero else 'De otra parte, se advierte que' }} el día {{ f(d.fecha_envio or d.fecha_acuse) }} {{ 'la Secretaría del Despacho' if d.por_secretaria else 'la parte actora' }} procedió a notificar {{ d.a_quien }} al correo electrónico de notificaciones judiciales {{ d.correo or '«correo»' }}, trámite que tiene constancia de acuse de recibo{{ ' de fecha ' ~ f(d.fecha_acuse) if d.fecha_acuse and d.fecha_acuse != d.fecha_envio }}{{ ' (entendiéndose esta como certificado de entrega del mensaje), conforme a lo dispuesto por la Corte Constitucional en el numeral tercero de la sentencia C-420 de 2020' if anterior else ', de conformidad con lo previsto en el artículo 209 ' ~ LEY2452 }}.
"""),
    ("CONT_CURADOR", "Notificación por curador ad litem tras el emplazamiento.", """
P|{{ 'Visto el informe secretarial, se advierte que' if primero else 'De otra parte, se advierte que' }}, surtido el emplazamiento de {{ d.quien }}, el curador ad litem designado para su representación se notificó personalmente del auto admisorio de la demanda el {{ f(d.fecha_acuse or d.fecha_envio) }}{{ ', de conformidad con el artículo 213 ' ~ LEY2452 if nuevo }}.
"""),
    ("CONT_TERMINO", "Vencimiento del término para contestar y fecha de la contestación.", """
{% if d.fecha_contestacion %}
P|Así las cosas, debido a que fue {{ g(d, 'notificado') }} en debida forma, se le vencía el término para contestar la demanda el {{ f(d.vencimiento) }} y, revisado el expediente, se evidencia que el {{ f(d.fecha_contestacion) }} {{ d.quien }} presentó escrito de contestación{{ ' (' ~ d.ubicacion ~ ' del expediente digital)' if d.ubicacion }}, {{ 'es decir, dentro del término legal' if d.en_termino else 'esto es, por fuera del término legal' }}.
{% else %}
P|Así las cosas, debido a que fue {{ g(d, 'notificado') }} en debida forma, se le vencía el término para contestar la demanda el {{ f(d.vencimiento) }}, sin que {{ d.quien }} hubiera presentado escrito de contestación.
{% endif %}
"""),
    ("CONT_CONDUCTA", "Notificación por conducta concluyente.", """
P|{{ 'Visto el informe secretarial, se advierte que' if primero else 'De otro lado,' }} la parte demandante no aportó trámite de notificación {{ d.a_quien }}; no obstante, {{ d.quien }} allegó poder y escrito de contestación de la demanda{{ ' el ' ~ f(d.fecha_contestacion) if d.fecha_contestacion }}{{ ' (' ~ d.ubicacion ~ ' del expediente digital)' if d.ubicacion }}; por lo tanto, de conformidad con {{ 'el artículo 212 ' ~ LEY2452 if nuevo else 'el artículo 301 del C.G.P., aplicable a la especialidad laboral por disposición expresa del artículo 145 ' ~ CPT }}, se dispondrá tenerl{{ 'a' if d.fem else 'o' }} por {{ g(d, 'notificado') }} por conducta concluyente.
"""),
    ("CONT_CONTESTADAS", "Contestaciones que cumplen los requisitos (se agrupan).", """
P|Una vez {{ 'revisados los escritos' if grupo.plural else 'revisado el escrito' }} de contestación {{ 'allegados' if grupo.plural else 'allegado' }} por {{ grupo.texto }}, se evidencia que {{ 'cumplen' if grupo.plural else 'cumple' }} con los requisitos previstos en {{ art_contestacion }}; por lo tanto, se tendrá por contestada la demanda en debida forma.
"""),
    ("CONT_INADMITIDA", "Contestación que no cumple los requisitos.", """
P|Respecto del escrito de contestación de la demanda presentado por {{ d.quien }}, se evidencia que no cumple con los requisitos previstos en {{ art_contestacion }}, debido a que {{ d.defectos_texto }}. Por lo tanto, se inadmitirá la contestación para que se subsane dentro del término legal.
"""),
    ("CONT_INADMISORIO_PREVIO", "Recuento del auto que inadmitió la contestación (borradores 2 y 3).", """
P|{{ 'Visto el informe secretarial, se advierte que' if primero else 'De otra parte, se advierte que' }} mediante auto del {{ f(d.fecha_inadmisorio) }}, notificado por anotación en estado del {{ f(d.fecha_estado) }}, se inadmitió la contestación de la demanda presentada por {{ d.quien }} y se le concedió el término de cinco (5) días para subsanar los defectos allí señalados, término que venció el {{ f(d.venc_subsanacion) }}{{ ', sin que ' ~ d.quien ~ ' hubiera allegado escrito de subsanación' if d.resultado == 'No contestada – no subsanó' }}.
"""),
    ("CONT_SUBSANACION_DEFICIENTE", "Borrador 3, variante A: subsanó en término pero no corrigió todo.", """
P|Revisado el expediente, se evidencia que el {{ f(d.fecha_subsanacion) }}, dentro del término concedido, {{ d.quien }} allegó escrito de subsanación{{ ' (' ~ d.ubicacion ~ ' del expediente digital)' if d.ubicacion }}; sin embargo, no corrigió la totalidad de los defectos advertidos, como quiera que {{ d.defecto_persiste or '«defecto que persiste»' }}.
"""),
    ("CONT_SUBSANACION_TARDIA", "Borrador 3, variante B: subsanó por fuera del término.", """
P|Revisado el expediente, se evidencia que {{ d.quien }} allegó escrito de subsanación el {{ f(d.fecha_subsanacion) }}{{ ' (' ~ d.ubicacion ~ ' del expediente digital)' if d.ubicacion }}, esto es, por fuera del término concedido, razón por la cual no puede ser tenido en cuenta.
"""),
    ("CONT_EFECTO_NO_CONTESTADA", "Consecuencia de tener por no contestada la demanda (borradores 1 a 3). "
     "Régimen anterior: indicio grave (par. 2 art. 31). Ley 2452: hechos probados salvo prueba solemne "
     "(art. 69). " + VERIFICAR_2452, """
{% if por_subsanacion %}
P|En consecuencia, {{ 'al no haberse subsanado en debida forma la contestación, ' if d.resultado != 'No contestada – no subsanó' }}de conformidad con lo dispuesto en el parágrafo 3º del artículo {{ '69 ' ~ LEY2452 if nuevo else '31 ' ~ CPT }}, se tendrá por no contestada la demanda por parte de {{ d.quien }}{{ ', con los efectos señalados en dicha disposición, esto es, se tendrán como probados los hechos de la demanda, siempre y cuando no requieran prueba solemne' if nuevo else ', lo cual se apreciará como indicio grave en su contra, en los términos del parágrafo 2º de la misma disposición' }}.
{% else %}
P|En consecuencia, se tendrá por no contestada la demanda por parte de {{ d.quien }}{{ ', con la consecuencia prevista en el parágrafo 2º del artículo 69 ' ~ LEY2452 ~ ', esto es, se tendrán como probados los hechos de la demanda, siempre y cuando no requieran prueba solemne' if nuevo else ', circunstancia que se apreciará como indicio grave en su contra, de conformidad con lo previsto en el parágrafo 2º del artículo 31 ' ~ CPT }}.
{% endif %}
"""),
    ("CONT_ORD_NOTIFICADAS", "Ordinal: tener por notificados (notificación electrónica o curador).", """
O|{{ORD}}: TENER POR {{ g(grupo, 'NOTIFICADO') }} en debida forma {{ grupo.a_texto }}.
"""),
    ("CONT_ORD_CONDUCTA", "Ordinal: tener por notificados por conducta concluyente.", """
O|{{ORD}}: TENER POR {{ g(grupo, 'NOTIFICADO') }} POR CONDUCTA CONCLUYENTE {{ grupo.a_texto }}.
"""),
    ("CONT_ORD_CONTESTADA", "Ordinal: tener por contestada la demanda.", """
O|{{ORD}}: TENER POR CONTESTADA LA DEMANDA por parte de {{ grupo.texto }}.
"""),
    ("CONT_ORD_INADMITE", "Ordinales: inadmitir la contestación y conceder 5 días (consecuencia "
     "estandarizada: tener por no contestada).", """
O|{{ORD}}: INADMITIR la contestación de la demanda presentada por {{ grupo.texto }}, conforme a lo expuesto en la parte motiva del presente proveído.
O|{{ORD}}: CONCEDER {{ grupo.a_texto }} el término perentorio de CINCO (05) días hábiles para subsanar los yerros de que adolece el escrito de contestación de la demanda, so pena de tener por no contestada la demanda.
"""),
    ("CONT_ORD_NO_CONTESTADA", "Ordinal: tener por no contestada la demanda.", """
O|{{ORD}}: TENER POR NO CONTESTADA LA DEMANDA por parte de {{ d.quien }}, {{ motivo }}, con las consecuencias señaladas en la parte motiva del presente proveído.
"""),
    ("REFORMA_ADMITE_MOTIVA", "Reforma de la demanda presentada en término.", """
P|De otra parte, se observa que la parte actora presentó reforma de la demanda el {{ f(auto.fecha_reforma) }}{{ ' (' ~ auto.ubicacion_reforma ~ ')' if auto.ubicacion_reforma }}, dentro del término legal{{ ', que fenecía el ' ~ f(venc_reforma) if venc_reforma }}, por lo que se admitirá y se procederá a correr traslado, de conformidad con {{ art_reforma }}.
"""),
    ("REFORMA_RECHAZA_MOTIVA", "Reforma de la demanda presentada por fuera del término.", """
P|De otra parte, se observa que la parte actora presentó reforma de la demanda el {{ f(auto.fecha_reforma) }}{{ ' (' ~ auto.ubicacion_reforma ~ ')' if auto.ubicacion_reforma }}, esto es, por fuera del término previsto en {{ art_reforma }}, que fenecía el {{ f(venc_reforma) }}, razón por la cual se rechazará por extemporánea.
"""),
    ("REFORMA_ADMITE", "Ordinales que admiten la reforma y corren traslado.", """
O|{{ORD}}: ADMITIR la reforma de la {{ clase.demanda }} instaurada por {{ demandantes.texto }} en contra de {{ demandados_reforma.texto }}.
O|{{ORD}}: NOTIFICAR POR ESTADO Y CORRER TRASLADO de la reforma de la demanda {{ notificados_estado.a_texto }}, a través de su representante legal o quien haga sus veces, por el término de cinco (5) días hábiles para su contestación, de conformidad con {{ art_reforma }}.
{% if nuevos.n %}
O|{{ORD}}: NOTIFÍQUESE PERSONALMENTE {{ nuevos.a_texto }} el contenido del presente auto y del escrito de reforma de la demanda con sus anexos, {{ 'en la forma prevista en el artículo 209 ' ~ LEY2452 if nuevo else 'de conformidad con lo dispuesto en el artículo 41 ' ~ CPT ~ ' y en el artículo 8º de la Ley 2213 de 2022' }}, corriéndo{{ 'les' if nuevos.plural else 'le' }} traslado por el término de {{ cant(clase.traslado or 10, 'día') }} hábiles.
{% endif %}
"""),
    ("REFORMA_RECHAZA", "Ordinal que rechaza la reforma por extemporánea.", """
O|{{ORD}}: RECHAZAR POR EXTEMPORÁNEA la reforma de la demanda presentada por la parte demandante el {{ f(auto.fecha_reforma) }}.
"""),
    ("AUDIENCIA_CANCELADA", "No se realizará la audiencia ya programada.", """
P|Finalmente, teniendo en cuenta lo considerado de manera precedente, no se llevará a cabo la audiencia fijada para el {{ f(auto.audiencia_cancelada) }}, por cuanto {{ auto.motivo_cancelacion or 'falta que se surta el término para contestar la reforma de la demanda' }}.
"""),
    ("AUDIENCIA_FIJAR", "Fija fecha de audiencia, con los párrafos fijos de la audiencia virtual.", """
{% if nuevo %}
O|{{ORD}}: SEÑALAR como fecha para llevar a cabo la audiencia inicial de que trata el artículo 258 {{ LEY2452 }} el día {{ FL(auto.fecha_audiencia) }} A LAS {{ hl(auto.hora_audiencia) }}{{ ', advirtiendo a las partes que, a continuación, se llevará a cabo la audiencia de trámite y juzgamiento, de conformidad con el artículo 124 de la misma codificación' if continuacion }}.
{% else %}
O|{{ORD}}: SEÑALAR como fecha para llevar a cabo las audiencias de que tratan los artículos 77 y 80 {{ CPT }} el día {{ FL(auto.fecha_audiencia) }} A LAS {{ hl(auto.hora_audiencia) }}.
{% endif %}
P|Se requiere a las partes para que informen los correos electrónicos de las partes, apoderados judiciales y testigos, y manifiesten si se encuentran domiciliados en el territorio nacional.
N|Para lo cual se remitirá por correo electrónico a las partes el enlace para la realización de la audiencia por la aplicación Microsoft Teams, que deberán descargar y estar atentos a la citación; el expediente ya fue remitido a todos los apoderados judiciales y, en caso negativo, lo pueden descargar del enlace adjunto a esta providencia.
P|Adviértase a las partes que deberán presentar a dicha audiencia los medios probatorios que pretendan hacer valer; por lo tanto, deberán concurrir en compañía de quienes serán presentados como testigos. En consecuencia, se requiere a las partes y a sus apoderados a fin de que garanticen la comparecencia de los testigos solicitados y de las personas que deben absolver interrogatorio.
P|Se recuerda que deben contar con servicio de internet con amplio ancho de banda y conexión wifi de uso exclusivo durante el desarrollo de la audiencia, para evitar interferencias en la señal.
"""),

    # ======================================================================= TUTELA
    ("TUT_ASUMIR", "Admite tutela: asume conocimiento.", """
P|De conformidad con el informe secretarial que antecede, por ser de nuestra competencia, se ordena ASUMIR el conocimiento de la presente acción constitucional.
"""),
    ("TUT_PERSONERIA", "Personería al apoderado de la parte accionante.", """
P|Se DISPONE RECONOCER PERSONERÍA {{ 'a la doctora' if ap.fem else 'al doctor' }} {{ ap.NOMBRE }}, {{ g(ap, 'identificado') }} con C.C. No. {{ ap.cedula }} y T.P. No. {{ ap.tp }} del C. S. de la J., para actuar en condición de {{ g(ap, 'apoderado') }} {{ 'de la accionante' if accionante.fem else 'del accionante' }} {{ accionante.NOMBRE }}, en los términos y para los efectos del memorial poder conferido, que obra {{ ap.ubicacion }} del expediente digital.
"""),
    ("TUT_ADMITIR", "Admite tutela.", """
P|En virtud de lo anterior, por reunir los requisitos exigidos en el artículo 14 del Decreto 2591 de 1991, se dispone ADMITIR la acción de tutela instaurada por {{ accionante.NOMBRE }}{{ ', ' ~ g(accionante, 'identificado') ~ ' con ' ~ accionante.doc if accionante.doc }}, quien actúa {{ calidad_texto }} en contra de {{ accionados.texto }}.
{% if vinculados.n %}
P|Teniendo en cuenta {{ tutela.fundamento_vinc or 'los hechos y pretensiones' }} planteados en la acción, VINCÚLESE al trámite constitucional {{ vinculados.a_texto }}.
{% endif %}
P|NOTIFÍQUESE {{ rol_a(accionados, 'accionado') }} {{ accionados.NOMBRES }}{{ ' y ' ~ rol_a(vinculados, 'vinculado') ~ ' ' ~ vinculados.NOMBRES if vinculados.n }}, de conformidad con lo normado en el artículo 16 del Decreto 2591 de 1991, vía fax, correo electrónico o por el medio más eficaz y expedito, allegando copia del escrito de tutela, sus anexos y del presente auto, a fin de que dentro del término de {{ cant(tutela.termino_informe or 1, 'día') }} (conforme a lo establecido en el artículo 19 del Decreto 2591 de 1991) rindan un informe en relación con los hechos aducidos en la acción y expongan las razones de defensa que les asisten frente a las pretensiones {{ 'de la accionante' if accionante.fem else 'del accionante' }}, relacionadas con el amparo de sus derechos fundamentales {{ tutela.derechos or '«derechos invocados»' }}, en virtud de lo cual solicita {{ tutela.pretension or '«pretensión»' }}
P|Dentro del mismo término deberán allegar las pruebas que pretendan hacer valer.
P|Igualmente, líbrese comunicación a la parte accionante informando la admisión de la presente acción.
"""),
    ("TUT_MEDIDA_NEGADA", "Niega la medida provisional. Las razones del caso salen "
     "de la columna «Razones (negada) u orden (concedida)».", """
T|MEDIDA PROVISIONAL
P|Se advierte que {{ 'la accionante' if accionante.fem else 'el accionante' }} solicita medida provisional consistente en {{ tutela.medida_solicitada or '«medida solicitada»' }}.
P|Para resolver, es conveniente memorar que, en materia de decreto de medidas provisionales, el artículo 7º del Decreto 2591 de 1991 le otorga al juez constitucional la potestad de su ordenación cuando: (i) la medida tenga vocación aparente de viabilidad; (ii) sea de carácter urgente para proteger el derecho fundamental amenazado y el transcurrir del tiempo lo pueda perturbar; y finalmente (iii) no irrogue un daño desproporcionado al destinatario de la orden provisoria. Por ello se ha indicado que con aquellas se pretende evitar que la amenaza contra un derecho fundamental se convierta en vulneración o que, al haberse constatado la existencia de una violación, ésta se torne más gravosa.
P|En paralelo, se precisa que la adopción o no de una medida provisional no implica prejuzgamiento ni la anticipación de la decisión de fondo, en tanto su teleología es evitar un daño irreparable mientras se desata el asunto planteado en el estadio constitucional; de ahí que este instrumento tenga cariz transitorio y sea susceptible de modificación en cualquier momento.
P|Conforme lo previsto en el artículo 7º del Decreto 2591 de 1991, se precisa que la medida provisional procede cuando el juez lo considere necesario y urgente para la protección de los derechos y para evitar perjuicios ciertos, inminentes e irremediables; a su turno, la Corte Constitucional señala cinco requisitos que el juez de tutela debe satisfacer para aplicar dicho artículo (Auto A259 de 2021):
Q|“(i) Que estén encaminadas a proteger un derecho fundamental, evitar perjuicios ciertos e inminentes al interés público, con el fin de garantizar que la decisión definitiva no resulte inocua o superflua por la consumación de un daño. (…).
Q|(ii) Que se esté en presencia de un perjuicio irremediable por su gravedad e inminencia, de manera que se requieran medidas urgentes e impostergables para evitarlo. (…).
Q|(iii) Que exista certeza respecto de la existencia de la amenaza del perjuicio irremediable. (…).
Q|(iv) Que exista conexidad entre la medida provisional y la protección de los derechos fundamentales vulnerados o amenazados. (…).
Q|(v) Que la medida provisional se adopte solamente para el caso concreto objeto de revisión. Si bien es cierto que en el trámite de revisión de tutela la Corte ha suspendido excepcionalmente los efectos de fallos de jueces de instancia, también lo es que lo ha ordenado sólo frente a las particularidades de cada asunto.”
P|En esa línea, se anuncia de antemano que el Despacho no accederá a dicho pedimento precautelativo, como quiera que no se aprecia ninguno de los requisitos mencionados para beneficiarse del carácter de medida provisional; de igual manera, no se encuentra acreditada una inminente amenaza de vulneración o que se requiera de la intervención inmediata del juez constitucional, aunado a que de los elementos de juicio allegados no se puede determinar, en esta temprana etapa, que la pasiva haya incurrido en una flagrante vulneración de los derechos fundamentales {{ 'de la accionante' if accionante.fem else 'del accionante' }}.
{% for p in razones %}
P|{{ p }}
{% endfor %}
P|A lo anterior se suma que, por ahora, la pasiva no ha tenido oportunidad de ejercer su derecho de defensa y no ha aportado los medios de prueba que pretende hacer valer, por lo que una decisión del talante solicitado a estas alturas vulneraría sus derechos fundamentales; en atención al trámite preferente y sumario de la acción de tutela, lo peticionado deberá ser resuelto al momento de proferir la respectiva sentencia.
P|De conformidad con lo considerado, no se considera procedente acceder a la solicitud elevada; por lo tanto, SE NIEGA la MEDIDA PROVISIONAL solicitada.
"""),
    ("TUT_MEDIDA_CONCEDIDA", "Concede la medida provisional. Escriba en «Razones (negada) u orden "
     "(concedida)» por qué procede y qué se ordena.", """
T|MEDIDA PROVISIONAL
P|Se advierte que {{ 'la accionante' if accionante.fem else 'el accionante' }} solicita medida provisional consistente en {{ tutela.medida_solicitada or '«medida solicitada»' }}.
P|Para resolver, es conveniente memorar que, en materia de decreto de medidas provisionales, el artículo 7º del Decreto 2591 de 1991 le otorga al juez constitucional la potestad de su ordenación cuando: (i) la medida tenga vocación aparente de viabilidad; (ii) sea de carácter urgente para proteger el derecho fundamental amenazado y el transcurrir del tiempo lo pueda perturbar; y finalmente (iii) no irrogue un daño desproporcionado al destinatario de la orden provisoria.
{% for p in razones %}
P|{{ p }}
{% endfor %}
P|En consecuencia, por encontrarse reunidos los presupuestos del artículo 7º del Decreto 2591 de 1991, SE CONCEDE la MEDIDA PROVISIONAL solicitada, en los términos señalados en precedencia.
"""),
    ("TUT_MEDIDA_DIFERIDA", "La medida provisional se resolverá en el fallo. «Razones» es opcional: párrafos "
     "propios del caso. " + BORRADOR, """
T|MEDIDA PROVISIONAL
P|Se advierte que {{ 'la accionante' if accionante.fem else 'el accionante' }} solicita medida provisional consistente en {{ tutela.medida_solicitada or '«medida solicitada»' }}.
P|Al respecto, el artículo 7º del Decreto 2591 de 1991 faculta al juez para adoptar medidas provisionales desde la presentación de la solicitud, “cuando el juez expresamente lo considere necesario y urgente para proteger el derecho”.
P|En el presente caso, con los elementos aportados hasta ahora no se advierte una urgencia que imponga una decisión inmediata, antes de conocer el informe de la parte accionada, máxime cuando la acción de tutela debe resolverse dentro de los diez (10) días siguientes a su presentación (artículo 86 de la Constitución Política y artículo 29 del Decreto 2591 de 1991).
{% for p in razones %}
P|{{ p }}
{% endfor %}
P|Por lo anterior, la solicitud de medida provisional se resolverá en la sentencia, una vez se cuente con el informe de la parte accionada y con las pruebas que se alleguen, sin perjuicio de que el Despacho se pronuncie antes si sobrevienen elementos que demuestren la urgencia de la medida.
"""),
    ("TUT_ACUERDO", "Párrafos del Acuerdo PCSJA20-11567 y del horario del correo institucional.", """
N|Teniendo en cuenta la decisión adoptada por el Consejo Superior de la Judicatura mediante Acuerdo PCSJA20-11567 del cinco (5) de junio de dos mil veinte (2020), {{ destinatarios }} deberá{{ 'n' if destinatarios_plural }} remitir {{ que_remitir }} al correo electrónico {{ despacho.correo }}, dentro del término concedido en la presente decisión.
N|Se informa que, por directriz de esa misma Corporación, la cuenta de correo electrónico institucional se encuentra habilitada para recepción de solicitudes, memoriales y mensajes de datos únicamente en el horario judicial, es decir, entre las 8:00 a.m. y las 5:00 p.m.{{ ', y que la vacancia judicial inicia el ' ~ f(vacancia[0]) ~ ' y termina el ' ~ f(vacancia[1]) if aviso_vacancia }}.
"""),
    ("TUT_INADMITE_MOTIVA", "Inadmite tutela. La descripción del caso puede ir en "
     "«Motivación adicional».", """
P|Sería del caso proceder a asumir el conocimiento de la presente acción constitucional, de no ser porque se observa que {{ motivo_inadmision }}
{% for p in parrafos %}
P|{{ p }}
{% endfor %}
P|Resulta entonces imprescindible que {{ 'la accionante' if accionante.fem else 'el accionante' }} corrija su solicitud a efecto de dar cumplimiento a lo previsto en el artículo 14 del Decreto 2591 de 1991, en los términos que se indican en la parte resolutiva de esta providencia.
"""),
    ("TUT_INADMITE_RESUELVE", "Inadmite tutela: ordinales. Los requerimientos salen de la hoja Falencias "
     "(códigos T…).", """
O|{{ORD}}: INADMITIR la presente acción de tutela, al tenor de lo dispuesto en los artículos 14 y 17 del Decreto 2591 de 1991.
O|{{ORD}}: REQUERIR {{ 'a la accionante' if accionante.fem else 'al accionante' }} para que, en el término de tres (3) días, so pena de rechazo de la acción: {{ requerimientos }}.
O|{{ORD}}: NOTIFÍQUESE este auto a la parte accionante por el medio más expedito, al correo electrónico suministrado, de conformidad con lo normado en el artículo 16 del Decreto 2591 de 1991.
"""),
    ("TUT_RECHAZA_NO_CORRIGIO", "Rechaza tutela porque no se corrigió (borrador 4 aprobado).", """
P|Evidenciado el informe secretarial que antecede, se advierte que mediante auto del {{ f(auto.fecha_inadmisorio) }} se inadmitió la presente acción de tutela, al no reunir los requisitos previstos en el artículo 14 del Decreto 2591 de 1991, y se requirió a la parte accionante para que, en el término de tres (3) días, corrigiera la solicitud en los términos allí indicados, so pena de rechazo. Dicha providencia le fue comunicada el {{ f(tutela.fecha_comunicacion) }}{{ ' al correo electrónico ' ~ tutela.correo_accionante if tutela.correo_accionante }}.
{% if variante == 'A' %}
P|No obstante, vencido el término concedido, que feneció el {{ f(vencimiento) }}, la parte accionante guardó silencio.
{% else %}
P|Si bien la parte accionante allegó escrito el {{ f(auto.fecha_escrito) }}, con el mismo no corrigió la solicitud en los términos requeridos, como quiera que {{ auto.falencias_persisten or '«aspecto que sigue sin corregirse»' }}.
{% endif %}
P|Al respecto, el artículo 17 del Decreto 2591 de 1991 dispone: “Si no pudiere determinarse el hecho o la razón que motiva la solicitud de tutela se prevendrá al solicitante para que la corrija en el término de tres días, los cuales deberán señalarse concretamente en la correspondiente providencia. Si no la corrigiere, la solicitud podrá ser rechazada de plano. (…)”.
P|En consecuencia, al no haberse corregido la solicitud de amparo dentro del término concedido, se impone su rechazo.
N|En atención a lo anterior, se DISPONE:
O|{{ORD}}: RECHAZAR la acción de tutela instaurada por {{ accionante.NOMBRE }} en contra de {{ accionados.texto }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
O|{{ORD}}: NOTIFÍQUESE esta decisión a la parte accionante por el medio más expedito, al correo electrónico suministrado, de conformidad con lo previsto en el artículo 16 del Decreto 2591 de 1991.
O|{{ORD}}: En firme la presente decisión, ARCHÍVENSE las diligencias, previas las desanotaciones de rigor.
"""),
    ("TUT_COMPETENCIA_MOTIVA", "Rechaza tutela por competencia: apertura. Los "
     "hechos del caso van en «Motivación adicional».", """
P|De conformidad con el informe secretarial que antecede, sería del caso asumir el conocimiento de la presente acción constitucional, de no ser porque se advierte que este Despacho carece de competencia {{ 'territorial' if auto.factor == 'Territorial' else 'por el factor ' ~ (auto.factor or '«factor»')|lower }} para ello.
"""),
    ("TUT_MARCO_TERRITORIAL", "Marco normativo y jurisprudencial de la competencia territorial en tutela.", """
P|En efecto, el artículo 86 de la Constitución Política consagra que el reclamo constitucional podrá ser interpuesto ante los jueces “en todo momento y lugar”, canon desarrollado por el artículo 37 del Decreto 2591 de 1991, que delimita el factor territorial de competencia en el sentido de corresponder el conocimiento de la acción de tutela a “los jueces o tribunales con jurisdicción en el lugar donde ocurriere la violación o la amenaza que motivaren la presentación de la solicitud”.
P|En torno a ello, la Corte Constitucional ha determinado los criterios que definen el lugar en el que debe ser interpuesta la acción, bien por el sitio en el que se produce la actual o inminente violación del derecho, ora por aquél donde la vulneración extiende sus efectos (Auto A-256 de 2012).
P|Por ello, se ha reiterado que “de conformidad con los artículos 86 de la Constitución y 8° transitorio del título transitorio de la misma, así como los artículos 32 y 37 del Decreto 2591 de 1991, existen tres factores de asignación de competencia en materia de tutela, a saber: (i) el factor territorial, en virtud del cual son competentes ‘a prevención’ los jueces con jurisdicción en el lugar donde (a) ocurre la vulneración o la amenaza que motiva la presentación de la solicitud, o (b) donde se produzcan sus efectos; (ii) el factor subjetivo (…) y (iii) el factor funcional (…)” (Auto 529 de 2018, Corte Constitucional).
P|Además, conforme lo tiene decantado el Tribunal Constitucional, la competencia en materia de tutela por el mencionado factor territorial “(…) no puede determinarse acudiendo sin más al lugar de residencia de la parte accionante o al lugar donde tenga su sede el ente que presuntamente vulnera los derechos fundamentales (…)” (Auto 057 de 2019); a partir de lo cual deben valorarse las situaciones particulares según las condiciones específicas en que se encuentre la parte accionante.
P|En igual sentido, la Corte Constitucional ha señalado que, cuando la divergencia de criterios entre los jueces se presente en virtud del factor territorial, se le debe otorgar prevalencia a la elección hecha por el demandante, en virtud del criterio a prevención dispuesto por el artículo 37 del Decreto 2591 de 1991.
"""),
    ("TUT_COMPETENCIA_CONCLUSION", "Rechaza tutela por competencia: conclusión y ordinales.", """
P|Aplicadas las premisas anteriores al asunto sub examine, se tiene que la presente acción de tutela debe ser remitida, para su trámite en primera instancia, a {{ auto.remitir_a or '«despacho u oficina de destino»' }}.
N|De conformidad con lo considerado, se DISPONE:
O|{{ORD}}: DECLARAR LA FALTA DE COMPETENCIA POR FACTOR {{ (auto.factor or '«factor»')|upper }} de este Juzgado para asumir el conocimiento de la presente acción de tutela.
O|{{ORD}}: REMITIR la presente acción de tutela instaurada por {{ accionante.NOMBRE }}, quien actúa {{ calidad_texto }}, en contra de {{ accionados.texto }}, a {{ auto.remitir_a|upper if auto.remitir_a else '«DESTINO»' }}.
O|{{ORD}}: NOTIFÍQUESE esta decisión a {{ 'la accionante' if accionante.fem else 'el accionante' }}.
"""),
    ("TUT_RECHAZA_TEMERIDAD", "Rechaza tutela por temeridad (art. 38 del Decreto 2591 de 1991). La comparación "
     "de las dos tutelas sale de «Motivación adicional»; los datos de la anterior, de la hoja Tutela. " + BORRADOR, """
P|Evidenciado el informe secretarial que antecede, sería del caso pronunciarse sobre la admisión de la presente acción constitucional, de no ser porque se advierte que {{ 'la accionante' if accionante.fem else 'el accionante' }} ya había promovido otra acción de tutela por los mismos hechos y con las mismas pretensiones, cuyo conocimiento correspondió {{ a_despacho }} bajo el radicado No. {{ previa or '«radicado»' }}{{ ', en la cual se profirió fallo el ' ~ f(tutela.previa_fecha) if tutela.previa_fecha }}.
P|Al respecto, el artículo 38 del Decreto 2591 de 1991 dispone: “Cuando, sin motivo expresamente justificado, la misma acción de tutela sea presentada por la misma persona o su representante ante varios jueces o tribunales, se rechazarán o decidirán desfavorablemente todas las solicitudes”. Con el mismo propósito, el artículo 37 ibidem exige a quien interpone la acción manifestar, bajo la gravedad del juramento, que no ha presentado otra respecto de los mismos hechos y derechos.
P|La jurisprudencia constitucional ha precisado que la actuación temeraria se configura cuando entre dos o más acciones de tutela concurren identidad de partes, de hechos y de pretensiones, sin que exista un motivo que justifique la nueva presentación; su análisis debe atender a las circunstancias del caso y a la buena fe de quien acude al juez constitucional, de modo que solo procede declararla cuando la duplicidad carece de justificación.
P|En el presente caso, cotejadas ambas solicitudes, se encuentra que coinciden las partes, los hechos y lo pretendido:
{% for p in parrafos %}
P|{{ p }}
{% endfor %}
P|A ello se suma que no se expresó, ni se advierte, motivo alguno que justifique la presentación de una nueva acción de tutela. En consecuencia, se configura la actuación temeraria prevista en el artículo 38 del Decreto 2591 de 1991, lo que impone el rechazo de la presente solicitud.
{% if ap %}
P|Asimismo, como quiera que las acciones fueron promovidas por {{ 'la abogada' if ap.fem else 'el abogado' }} {{ ap.NOMBRE }}, se compulsarán copias con destino a la Comisión Seccional de Disciplina Judicial de Bogotá, para lo de su competencia, conforme al inciso segundo del artículo 38 del Decreto 2591 de 1991.
{% endif %}
N|En atención a lo anterior, se DISPONE:
O|{{ORD}}: RECHAZAR POR TEMERIDAD la acción de tutela instaurada por {{ accionante.NOMBRE }} en contra de {{ accionados.texto }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
{% if ap %}
O|{{ORD}}: COMPULSAR COPIAS de la presente actuación con destino a la Comisión Seccional de Disciplina Judicial de Bogotá, para que, si lo encuentra procedente, investigue la conducta {{ 'de la abogada' if ap.fem else 'del abogado' }} {{ ap.NOMBRE }}{{ ', ' ~ g(ap, 'identificado') ~ ' con C.C. No. ' ~ ap.cedula if ap.cedula }}{{ ' y T.P. No. ' ~ ap.tp ~ ' del C. S. de la J.' if ap.tp }}, por la presentación de varias acciones de tutela respecto de los mismos hechos y derechos.
{% endif %}
O|{{ORD}}: NOTIFÍQUESE esta decisión a la parte accionante por el medio más expedito, al correo electrónico suministrado, de conformidad con lo previsto en el artículo 16 del Decreto 2591 de 1991.
O|{{ORD}}: En firme la presente decisión, ARCHÍVENSE las diligencias, previas las desanotaciones de rigor.
"""),
    ("TUT_RECHAZA_COSA_JUZGADA", "Rechaza tutela por cosa juzgada constitucional. La comparación de las dos "
     "tutelas sale de «Motivación adicional». Con frecuencia esto se decide en la sentencia (improcedencia), "
     "después de oír a las partes. " + BORRADOR, """
P|Evidenciado el informe secretarial que antecede, sería del caso pronunciarse sobre la admisión de la presente acción constitucional, de no ser porque se advierte que el asunto planteado ya fue decidido por {{ tutela.previa_despacho or '«despacho»' }} mediante sentencia del {{ f(tutela.previa_fecha) }}, proferida dentro de la acción de tutela No. {{ previa or '«radicado»' }}, promovida por {{ 'la misma accionante' if accionante.fem else 'el mismo accionante' }} en contra de {{ accionados.texto }}{{ ', decisión que fue excluida de revisión por la Corte Constitucional' if tutela.previa_estado == 'Fallada y excluida de revisión' }}{{ ', decisión que fue objeto de revisión por la Corte Constitucional' if tutela.previa_estado == 'Fallada en revisión por la Corte Constitucional' }}.
P|Las sentencias de tutela hacen tránsito a cosa juzgada constitucional cuando la Corte Constitucional decide no seleccionarlas para revisión o, una vez seleccionadas, profiere el fallo de revisión correspondiente (artículos 33 a 36 del Decreto 2591 de 1991). A partir de ese momento, el mismo asunto no puede someterse de nuevo al juez constitucional, pues ello desconocería la seguridad jurídica y el carácter definitivo de la decisión ya adoptada.
P|En el presente caso, cotejada la nueva solicitud con la acción ya decidida, se encuentra que coinciden las partes, los hechos y lo pretendido:
{% for p in parrafos %}
P|{{ p }}
{% endfor %}
P|En consecuencia, por existir cosa juzgada constitucional sobre lo pretendido, la presente acción de tutela será rechazada.
N|En atención a lo anterior, se DISPONE:
O|{{ORD}}: RECHAZAR la acción de tutela instaurada por {{ accionante.NOMBRE }} en contra de {{ accionados.texto }}, por existir cosa juzgada constitucional respecto de lo decidido en la acción de tutela No. {{ previa or '«radicado»' }}, de conformidad con lo expuesto en la parte motiva del presente proveído.
O|{{ORD}}: NOTIFÍQUESE esta decisión a la parte accionante por el medio más expedito, al correo electrónico suministrado, de conformidad con lo previsto en el artículo 16 del Decreto 2591 de 1991.
O|{{ORD}}: En firme la presente decisión, ARCHÍVENSE las diligencias, previas las desanotaciones de rigor.
"""),
]

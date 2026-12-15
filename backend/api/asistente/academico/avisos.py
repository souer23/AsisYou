"""Consulta de avisos publicados; la prioridad es institucional, no inferida."""
from api.asistente.academico.proveedor_datos import avisos_visibles


def serializar_aviso(aviso):
    return {
        'id': aviso.pk, 'titulo': aviso.titulo, 'contenido': aviso.contenido,
        'remitente': aviso.remitente, 'prioridad': aviso.prioridad,
        'fecha_publicacion': aviso.fecha_publicacion.isoformat(),
        'asignatura': aviso.seccion.asignatura.nombre if aviso.seccion_id else None,
        'seccion': aviso.seccion.nombre_seccion if aviso.seccion_id else None,
    }


def describir_avisos(avisos, solo_importantes=False, mas=False, nombre=None):
    if not avisos:
        alcance = f' de {nombre}' if nombre else ''
        return f'No tienes avisos {"de prioridad alta " if solo_importantes else ""}publicados{alcance}.'
    partes = []
    for a in avisos:
        alcance = f'{a["asignatura"]}' if a['asignatura'] else 'General de la universidad'
        partes.append(f'{a["titulo"]} ({alcance}; prioridad {a["prioridad"].lower()}). '
                      f'Remitente: {a["remitente"]}. {a["contenido"]}')
    texto = '\n\n'.join(partes)
    if mas:
        texto += '\n\nHay más avisos disponibles en la sección Avisos del portal.'
    return texto


class ResultadoAvisos(str):
    """Texto de respaldo con los registros autorizados para la redacción."""
    def __new__(cls, texto, registros, total, solo_importantes):
        obj = super().__new__(cls, texto)
        obj.registros = tuple(registros)
        obj.total = total
        obj.solo_importantes = solo_importantes
        return obj


def consultar_avisos(inscripciones, *, incluir_generales=True, solo_importantes=False):
    inscripciones = list(inscripciones)
    consulta = avisos_visibles(inscripciones, incluir_generales=incluir_generales,
                               solo_importantes=solo_importantes)
    # El conteo corresponde a todos los avisos visibles, no solo al resumen.
    total = consulta.count() if not isinstance(consulta, list) else len(consulta)
    registros = [serializar_aviso(a) for a in consulta[:5]]
    nombre = inscripciones[0].seccion.asignatura.nombre if not incluir_generales and len(inscripciones) == 1 else None
    texto = describir_avisos(registros, solo_importantes, mas=total>5, nombre=nombre)
    return ResultadoAvisos(texto, registros, total, solo_importantes)


def consultar_avisos_importantes(inscripciones, *, incluir_generales=True):
    return consultar_avisos(inscripciones, incluir_generales=incluir_generales, solo_importantes=True)


def listar_resumen(resultado):
    """Lista fiel de títulos; el total corresponde al conjunto autorizado."""
    if not resultado.registros:
        return str(resultado)
    n = resultado.total
    cabecera = f'Tienes {n} aviso' + ('s' if n != 1 else '')
    if resultado.solo_importantes:
        cabecera += ' de prioridad alta'
    lineas = [cabecera + '.']
    for i, aviso in enumerate(resultado.registros, 1):
        prioridad = ' — Importante' if aviso['prioridad'] == 'ALTA' else ''
        lineas.append(f'{i}. {aviso["titulo"]} ({aviso["asignatura"] or "Institucional"}){prioridad}')
    if n > len(resultado.registros):
        lineas.append('Hay más avisos en el portal.')
    lineas.append('Si quieres, pregúntame por el número o título de un aviso para leerlo completo.')
    return '\n'.join(lineas)


def detalle_aviso(mensaje, contexto, inscripciones):
    """Resuelve referencias a la última lista y vuelve a verificar permisos en BD."""
    import re
    from api.asistente.conversacion.identificacion import normalizar_texto
    ids = contexto.get('avisos_ids')
    if contexto.get('intencion') != 'AVISOS' or not isinstance(ids, list) or not ids:
        return None
    t = normalizar_texto(mensaje)
    m = re.fullmatch(r'(?:y )?(?:que dice|dime|muestrame|explicame|dame (?:el )?detalle de|quiero (?:ver|leer)|(?:mas )?detalle(?: de)?|hablame de) (?:el |la |del )?(?:aviso )?(.+)', t)
    if not m:
        m = re.fullmatch(r'(?:y )?(?:el |la |aviso )?(primero|primer|primera|segundo|segunda|tercero|tercer|tercera|cuarto|cuarta|quinto|quinta|[1-5])(?: aviso)?', t)
    if not m:
        return None
    ref = m[1]
    posiciones = {'primero':1,'primer':1,'primera':1,'segundo':2,'segunda':2,'tercero':3,'tercer':3,'tercera':3,'cuarto':4,'cuarta':4,'quinto':5,'quinta':5}
    ref = re.sub(r'^(?:numero |nro )| aviso$', '', ref)
    pos = int(ref) if ref.isdigit() and len(ref) <= 2 else posiciones.get(ref)
    consulta = avisos_visibles(inscripciones).filter(pk__in=[i for i in ids if type(i) is int])
    visibles = {a.pk: serializar_aviso(a) for a in consulta}
    if pos is not None:
        a = visibles.get(ids[pos-1]) if 1 <= pos <= len(ids) else None
    else:
        # Solo título exacto de la lista previa; no confundir preguntas académicas nuevas.
        candidatos = [a for a in visibles.values() if normalizar_texto(a['titulo']) == ref]
        if len(candidatos) != 1:
            return None
        a = candidatos[0]
    if a is None:
        return 'Ese aviso ya no está disponible en la lista. Puedes pedirme tus avisos nuevamente.'
    return f'{a["titulo"]}\n\n{a["contenido"]}\n\nRemitente: {a["remitente"]}. Prioridad: {a["prioridad"].lower()}.'

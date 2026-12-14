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

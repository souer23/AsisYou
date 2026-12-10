"""Resuelve alcance y aclaraciones sin acceder directamente a Django ni Ollama."""
import re
from collections import Counter
from .enrutador import interpretar_directo, ALCANCES_GENERALES
from .identificacion import normalizar_texto, resolver_asignatura, etiqueta
from .respuestas import saludar, fuera_de_alcance

OPERACIONES = {'NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES'}
AFIRMACIONES = {'si', 'si ese', 'si esa', 'si correcto', 'correcto', 'exacto', 'asi es', 'si por favor'}
NEGACIONES = {'no', 'no ese', 'no esa', 'no es ese', 'no es esa'}
ORDINALES = {'primero': 0, 'primera': 0, 'segundo': 1, 'segunda': 1,
             'tercero': 2, 'tercera': 2, 'cuarto': 3, 'cuarta': 3, 'quinto': 4, 'quinta': 4}


def _nombre(ins):
    return ins.seccion.asignatura.nombre


def _datos(intencion, alcance='IMPLICITO', mencion=None):
    return {'intencion': intencion, 'alcance': alcance, 'asignatura': mencion}


def _directa(texto, anterior):
    """Conserva la ruta de etapa 2.1 y distingue el alcance explícito."""
    continua = texto.startswith('y ')
    base = texto[2:] if continua else texto
    directa = interpretar_directo(base)
    if directa:
        intencion, mencion = directa
        if mencion is not None:
            return _datos(intencion, 'ESPECIFICO', mencion)
        general = (any(base.endswith(' ' + p) for p in ALCANCES_GENERALES)
                   or base.startswith(('todas mis notas', 'muestrame todas mis notas')))
        return _datos(intencion, 'GENERAL' if general else 'CONTEXTUAL' if continua else 'IMPLICITO')
    if continua and anterior in OPERACIONES:
        ref = re.fullmatch(r'(?:en|de) (.+)', base)
        if ref:
            mencion = ref.group(1)
            return _datos(anterior, 'GENERAL' if mencion in ALCANCES_GENERALES else 'ESPECIFICO',
                          None if mencion in ALCANCES_GENERALES else mencion)
    return None


def _pendiente(tipo, intencion, mencion=None, opciones=()):
    return {'pendiente': {'tipo': tipo, 'intencion': intencion, 'mencion': mencion,
                          'opciones': [i.pk for i in opciones]}}


def _etiquetas(opciones):
    nombres = Counter(normalizar_texto(_nombre(i)) for i in opciones)
    return [etiqueta(i) if nombres[normalizar_texto(_nombre(i))] > 1 else _nombre(i) for i in opciones]


def conversar(estudiante, mensaje, contexto, inscripciones, operaciones, interpretar, simular):
    """Devuelve (respuesta, nuevo contexto). Las inscripciones ya están autorizadas."""
    texto = normalizar_texto(mensaje)
    nombre = estudiante.usuario.first_name
    cursos = list(inscripciones)
    por_id = {i.pk: i for i in cursos}
    p = contexto.get('pendiente') or {}
    anterior = p.get('intencion') or contexto.get('intencion')
    ultima = por_id.get(contexto.get('inscripcion_id'))

    def ejecutar(intencion, seleccion, contextual=False):
        if intencion == 'INSCRIPCION':
            respuesta = f'{_nombre(seleccion[0])} sí aparece entre tus inscripciones activas.'
            return respuesta, {'inscripcion_id': seleccion[0].pk}
        respuesta = operaciones[intencion](seleccion)
        nuevo = {'intencion': intencion}
        if len(seleccion) == 1 and contextual != 'GENERAL':
            nuevo['inscripcion_id'] = seleccion[0].pk
        if contextual is True:
            respuesta += '\n\nSi te referías a todos tus ramos, puedes pedirme la consulta en general.'
        return respuesta, nuevo

    def por_mencion(intencion, mencion, revision=False):
        r = resolver_asignatura(mencion, cursos)
        if r.estado == 'resuelta':
            return ejecutar(intencion, r.opciones)
        if r.estado == 'sugerencia':
            return f'¿Te refieres a {_nombre(r.opciones[0])}?', _pendiente('SUGERENCIA', intencion, mencion, r.opciones)
        if r.estado == 'ambigua':
            opciones = _etiquetas(r.opciones)
            return ('¿Cuál de estos ramos quieres consultar? ' + '; '.join(opciones) + '.',
                    _pendiente('AMBIGUA', intencion, mencion, r.opciones))
        ramo = str(mencion or '')[:160].strip()
        if revision:
            respuesta = (f'Volví a revisar tus inscripciones activas y «{ramo}» no aparece. '
                         'Si debería estar entre tus asignaturas, te recomiendo verificarlo con administración académica.')
        else:
            respuesta = (f'No encontré «{ramo}» entre tus inscripciones activas. '
                         'Puedes indicarme otro ramo o revisar tus asignaturas en el portal.')
        return respuesta, _pendiente('NO_ENCONTRADA', intencion, ramo)

    if texto in {'nueva conversacion', 'reiniciar conversacion', 'borrar contexto'}:
        return 'Listo, podemos empezar una nueva consulta. ¿En qué te ayudo?', {}
    datos = _directa(texto, anterior)
    if datos and datos['intencion'] == 'SALUDO':
        return saludar(nombre), contexto
    if datos and datos['intencion'] == 'AGRADECIMIENTO':
        return f'¡De nada, {nombre}! Estoy aquí para ayudarte con tus consultas académicas.' if nombre else '¡De nada! Estoy aquí para ayudarte.', contexto
    if texto in {'chao', 'adios', 'hasta luego', 'nos vemos'}:
        return '¡Hasta luego! Mucho éxito con tus estudios.', {}

    # Una consulta explícita nueva tiene prioridad sobre las aclaraciones.
    if datos is None and p and anterior in OPERACIONES | {'INSCRIPCION'}:
        if texto in AFIRMACIONES and p['tipo'] == 'SUGERENCIA':
            candidatas = [por_id[i] for i in p['opciones'] if i in por_id]
            if len(candidatas) == 1:
                return ejecutar(anterior, candidatas)
            return 'Esa inscripción ya no está disponible. Indícame el ramo que quieres consultar.', {}
        if texto in NEGACIONES:
            return 'Entendido. Indícame el ramo correcto o inicia otra consulta.', _pendiente('ELEGIR', anterior)
        ordinal = re.fullmatch(r'(?:(?:el|la) )?(' + '|'.join(ORDINALES) + r')', texto)
        if ordinal and p['tipo'] == 'AMBIGUA':
            pos = ORDINALES[ordinal.group(1)]
            ids = p['opciones']
            if pos < len(ids) and ids[pos] in por_id:
                return ejecutar(anterior, [por_id[ids[pos]]])
            return 'No pude identificar esa opción. Indícame el nombre del ramo.', contexto
        if texto in AFIRMACIONES and p['tipo'] == 'NO_ENCONTRADA':
            return por_mencion(anterior, p['mencion'], revision=True)
        # Si el estudiante corrige el nombre o insiste, volver a consultar datos reales.
        afirmacion = re.fullmatch(r'(?:oye )?(?:pero )?(?:si )?(?:yo )?(?:tengo|curso|estoy inscrit[oa] en) (.+)', texto)
        correccion = re.fullmatch(r'(?:ah )?(?:entonces|me refiero a|quise decir|era) (.+)', texto)
        if afirmacion and not re.match(r'(?:un|una) \d', afirmacion.group(1)):
            return por_mencion(anterior, afirmacion.group(1), revision=True)
        if correccion:
            return por_mencion(anterior, correccion.group(1))
        if p.get('mencion') and texto == normalizar_texto(p['mencion']):
            return por_mencion(anterior, texto, revision=p['tipo'] == 'NO_ENCONTRADA')
        if texto in ALCANCES_GENERALES and anterior in OPERACIONES:
            return ejecutar(anterior, cursos, 'GENERAL')
        # Solo una referencia a ramo reconocida; no tratar cualquier frase como un nombre.
        r = resolver_asignatura(texto, cursos)
        if r.estado in {'resuelta', 'ambigua'}:
            return por_mencion(anterior, texto)

    if datos is None and texto.startswith(('si me saco ', 'si saco ', 'si obtengo ', 'si tengo un ', 'si tuviera ')):
        return simular(estudiante, mensaje), {}

    if datos is None:
        resumen = {'ultima_intencion': contexto.get('intencion'),
                   'ultimo_ramo': _nombre(ultima) if ultima else None,
                   'aclaracion': {'tipo': p.get('tipo'), 'intencion': p.get('intencion'),
                                  'mencion': p.get('mencion')} if p else None}
        datos = interpretar(mensaje, resumen)
        if datos is None:
            return 'No pude interpretar esa consulta. ¿Puedes plantearla indicando qué necesitas saber?', contexto

    intencion, alcance, mencion = datos['intencion'], datos['alcance'], datos['asignatura']
    if intencion == 'SIMULACION':
        # La simulación previa conserva su contrato; su memoria se integra en otra etapa.
        return simular(estudiante, mensaje), {}
    if intencion == 'ACLARACION':
        if not p or anterior not in OPERACIONES | {'INSCRIPCION'}:
            return '¿Qué información de ese ramo quieres consultar?', {}
        if mencion:
            return por_mencion(anterior, mencion)
        return 'Indícame el nombre del ramo que quieres consultar.', contexto
    if intencion == 'INSCRIPCION':
        if mencion:
            return por_mencion(anterior if p and anterior in OPERACIONES else 'INSCRIPCION', mencion, revision=bool(p))
        return '¿Qué asignatura quieres verificar?', _pendiente('ELEGIR', 'INSCRIPCION')
    if intencion not in OPERACIONES:
        return fuera_de_alcance(), {}
    if mencion is not None:
        return por_mencion(intencion, mencion)
    if alcance == 'GENERAL':
        return ejecutar(intencion, cursos, 'GENERAL')
    if alcance == 'CONTEXTUAL':
        if ultima:
            return ejecutar(intencion, [ultima])
        # No reutilizar una asignatura que ya no está activa.
        return '¿De qué ramo estamos hablando? También puedes pedirme todos.', _pendiente('ELEGIR', intencion)
    # Sin una referencia explícita, notas y evaluaciones suelen ser generales;
    # una pregunta de asistencia/promedio tras un ramo reciente puede ser contextual.
    if ultima and intencion in {'ASISTENCIA', 'PROMEDIO'}:
        return ejecutar(intencion, [ultima], True)
    if contexto.get('inscripcion_id') and not ultima and intencion in {'ASISTENCIA', 'PROMEDIO'}:
        return 'La inscripción anterior ya no está disponible. Indícame el ramo que quieres consultar.', _pendiente('ELEGIR', intencion)
    return ejecutar(intencion, cursos, 'GENERAL')

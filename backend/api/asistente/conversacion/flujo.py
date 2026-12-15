"""Resuelve alcance y aclaraciones sin acceder directamente a Django ni Ollama."""
import re
from collections import Counter
from api.asistente.conversacion.enrutador import interpretar_directo, ALCANCES_GENERALES
from api.asistente.conversacion.identificacion import normalizar_texto, resolver_asignatura, etiqueta
from api.asistente.respuestas import saludar, fuera_de_alcance
from api.asistente.conversacion.cortesia import responder_cortesia, respuesta_social
from api.asistente.academico.detalles import detectar_detalle, DETALLES
from api.asistente.conversacion.privacidad import consulta_ajena, MENSAJE_PRIVACIDAD
from api.asistente.documental.recuperacion import consulta_documental_explicita

OPERACIONES = {'NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES', 'AVISOS'}
AFIRMACIONES = {'si', 'si ese', 'si esa', 'si correcto', 'correcto', 'exacto', 'asi es', 'si por favor'}
NEGACIONES = {'no', 'no ese', 'no esa', 'no es ese', 'no es esa'}
REFERENCIAS = {'ese ramo', 'esa materia', 'esa asignatura', 'el ramo anterior', 'la materia anterior', 'la asignatura anterior', 'ese curso'}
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
    # Una referencia contextual al principio puede introducir una operación nueva.
    # No interpretar la frase completa como nombre de asignatura.
    for referencia in sorted(REFERENCIAS, key=len, reverse=True):
        for preposicion in ('en ', 'de '):
            prefijo = preposicion + referencia + ' '
            if base.startswith(prefijo):
                nueva = interpretar_directo(base[len(prefijo):])
                if nueva and nueva[0] in OPERACIONES and nueva[1] is None:
                    return _datos(nueva[0], 'CONTEXTUAL')
                return None  # La interpretación compleja corresponde al LLM.
    # Preguntar por aprobar un ramo no equivale a pedir un listado de promedios.
    # Reconocer referencias inequívocas; nunca convertir «el ramo» en un nombre.
    requisito = re.fullmatch(
        r'(?:que (?:nota |promedio )?(?:necesito|debo sacar)|cuanto necesito) (?:para|pa) (?:pasar|aprobar)(?: (.*))?', base)
    if requisito:
        ref = requisito.group(1) or ''
        if ref in {'el ramo', 'la asignatura', 'la materia', 'el curso'} | REFERENCIAS or (not ref and continua):
            return {**_datos('PROMEDIO', 'CONTEXTUAL'), 'detalle': 'NOTA_NECESARIA'}
        if ref in ALCANCES_GENERALES:
            return {**_datos('PROMEDIO', 'GENERAL'), 'detalle': 'NOTA_NECESARIA'}
        ref = re.sub(r'^(?:el ramo|la asignatura|la materia|el curso)(?: de)? ', '', ref)
        ref = re.sub(r'^(?:en|de) ', '', ref)
        if ref:
            return {**_datos('PROMEDIO', 'ESPECIFICO', ref), 'detalle': 'NOTA_NECESARIA'}
    directa = interpretar_directo(base)
    if directa:
        intencion, mencion = directa
        if intencion == 'AVISOS' and mencion in {'la universidad', 'la u', 'universidad', 'la utm', 'utm'}:
            return _datos(intencion, 'GENERAL')
        if mencion in REFERENCIAS:
            return _datos(intencion, 'CONTEXTUAL')
        if mencion is not None:
            return _datos(intencion, 'ESPECIFICO', mencion)
        general = (any(base.endswith(' ' + p) for p in ALCANCES_GENERALES)
                   or base.startswith(('todas mis notas', 'muestrame todas mis notas')))
        return _datos(intencion, 'GENERAL' if general else 'CONTEXTUAL' if continua else 'IMPLICITO')
    if continua and anterior in OPERACIONES:
        ref = re.fullmatch(r'(?:en|de) (.+)', base)
        if ref:
            mencion = ref.group(1)
            # En una continuación, separar una pregunta de estado del nombre del ramo.
            mencion = re.sub(r' (?:como (?:ando|voy|estoy)|que tal (?:ando|voy|estoy))$', '', mencion)
            if mencion in REFERENCIAS:
                return _datos(anterior, 'CONTEXTUAL')
            return _datos(anterior, 'GENERAL' if mencion in ALCANCES_GENERALES else 'ESPECIFICO',
                          None if mencion in ALCANCES_GENERALES else mencion)
    return None


def _pendiente(tipo, intencion, mencion=None, opciones=()):
    return {'pendiente': {'tipo': tipo, 'intencion': intencion, 'mencion': mencion,
                          'opciones': [i.pk for i in opciones]}}


def _etiquetas(opciones):
    nombres = Counter(normalizar_texto(_nombre(i)) for i in opciones)
    return [etiqueta(i) if nombres[normalizar_texto(_nombre(i))] > 1 else _nombre(i) for i in opciones]


def conversar(estudiante, mensaje, contexto, inscripciones, operaciones, interpretar, simular, operaciones_detalle=None, consultar_documento=None):
    """Devuelve (respuesta, nuevo contexto). Las inscripciones ya están autorizadas."""
    texto = normalizar_texto(mensaje)
    nombre = estudiante.usuario.first_name
    cursos = list(inscripciones)
    por_id = {i.pk: i for i in cursos}
    p = contexto.get('pendiente') or {}
    anterior = p.get('intencion') or contexto.get('intencion')
    if anterior not in OPERACIONES | {'INSCRIPCION', 'REGLAMENTO', 'SIMULACION'}:
        p, anterior = {}, None
    ultima = por_id.get(contexto.get('inscripcion_id'))
    operaciones_detalle = operaciones_detalle or {}
    detalle_actual = None

    def ejecutar(intencion, seleccion, contextual=False):
        if intencion == 'INSCRIPCION':
            respuesta = f'{_nombre(seleccion[0])} sí aparece entre tus inscripciones activas.'
            return respuesta, {'inscripcion_id': seleccion[0].pk}
        detalle = detalle_actual if detalle_actual in DETALLES.get(intencion, set()) else None
        funcion = operaciones_detalle.get((intencion, detalle), operaciones[intencion])
        respuesta = funcion(seleccion, incluir_generales=contextual == 'GENERAL') if intencion == 'AVISOS' else funcion(seleccion)
        nuevo = {'intencion': intencion}
        if contextual == 'GENERAL' and intencion == 'AVISOS':
            nuevo['alcance_general'] = True
        if detalle:
            nuevo['detalle'] = detalle
        if len(seleccion) == 1 and contextual != 'GENERAL':
            nuevo['inscripcion_id'] = seleccion[0].pk
        return respuesta, nuevo

    def por_mencion(intencion, mencion, revision=False):
        # El detalle pertenece a la operación pendiente, no a cualquier tema nuevo.
        def pendiente(tipo, opciones=()):
            nuevo = _pendiente(tipo, intencion, mencion, opciones)
            if detalle_actual in DETALLES.get(intencion, set()):
                nuevo['pendiente']['detalle'] = detalle_actual
            return nuevo
        r = resolver_asignatura(mencion, cursos)
        if r.estado == 'resuelta':
            return ejecutar(intencion, r.opciones)
        if r.estado == 'sugerencia':
            return f'¿Te refieres a {_nombre(r.opciones[0])}?', pendiente('SUGERENCIA', r.opciones)
        if r.estado == 'ambigua':
            opciones = _etiquetas(r.opciones)
            return ('¿Cuál de estos ramos quieres consultar? ' + '; '.join(opciones) + '.',
                    pendiente('AMBIGUA', r.opciones))
        ramo = str(mencion or '')[:160].strip()
        if revision:
            respuesta = (f'Volví a revisar tus inscripciones activas y «{ramo}» no aparece. '
                         'Si debería estar entre tus asignaturas, te recomiendo verificarlo con administración académica.')
        else:
            respuesta = (f'No encontré «{ramo}» entre tus inscripciones activas. '
                         'Puedes indicarme otro ramo o revisar tus asignaturas en el portal.')
        return respuesta, pendiente('NO_ENCONTRADA')

    if texto in {'nueva conversacion', 'reiniciar conversacion', 'borrar contexto'} or re.fullmatch(r'(?:podemos|podriamos|quiero|puedo) (?:hacer|iniciar|empezar|tener) (?:una )?nueva conversacion', texto):
        return 'Listo, podemos empezar una nueva consulta. ¿En qué te ayudo?', {}
    if consulta_ajena(mensaje):
        return MENSAJE_PRIVACIDAD, {}
    cortesia = responder_cortesia(estudiante.usuario, mensaje, contexto)
    if cortesia is not None:
        return cortesia
    if consultar_documento and consulta_documental_explicita(mensaje) and (interpretar_directo(texto) or (None, None))[0] != 'AVISOS':
        return consultar_documento(mensaje), {'intencion': 'REGLAMENTO'}
    datos = _directa(texto, anterior)
    if datos is None and re.fullmatch(r'(?:como (?:voy|ando|estoy)(?: academicamente)?(?: en .+)?|voy a (?:pasar|aprobar|reprobar)|puedo aprobar|que (?:deberia|debo) priorizar|como voy en general)', texto):
        return '¿Quieres revisar tus notas, el promedio necesario para aprobar o tu asistencia?', contexto
    if datos and datos['intencion'] == 'SALUDO':
        return saludar(nombre), contexto
    if datos and datos['intencion'] == 'AGRADECIMIENTO':
        return f'¡De nada, {nombre}! Estoy aquí para ayudarte con tus consultas académicas.' if nombre else '¡De nada! Estoy aquí para ayudarte.', contexto

    # Una consulta explícita nueva tiene prioridad sobre las aclaraciones.
    if datos is None and p and anterior in OPERACIONES | {'INSCRIPCION'}:
        detalle_actual = p.get('detalle')
        if texto in AFIRMACIONES and p['tipo'] == 'SUGERENCIA':
            candidatas = [por_id[i] for i in p['opciones'] if i in por_id]
            if len(candidatas) == 1:
                return ejecutar(anterior, candidatas)
            return 'Esa inscripción ya no está disponible. Indícame el ramo que quieres consultar.', {}
        if texto in NEGACIONES:
            nuevo = _pendiente('ELEGIR', anterior)
            if detalle_actual:
                nuevo['pendiente']['detalle'] = detalle_actual
            return 'Entendido. Indícame el ramo correcto o inicia otra consulta.', nuevo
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
            fragmento = re.sub(r'^(?:dime|muestrame|consulta|revisa|sobre|en|de)(?: (?:sobre|en|de))? ', '', correccion.group(1), count=1)
            # Solo aceptar correcciones reconocibles o que repitan la mención previa.
            candidato = resolver_asignatura(fragmento, cursos)
            if candidato.estado != 'no_encontrada' or fragmento == normalizar_texto(p.get('mencion')):
                return por_mencion(anterior, fragmento)
        if p.get('mencion') and texto == normalizar_texto(p['mencion']):
            return por_mencion(anterior, texto, revision=p['tipo'] == 'NO_ENCONTRADA')
        if texto in ALCANCES_GENERALES and anterior in OPERACIONES:
            return ejecutar(anterior, cursos, 'GENERAL')
        # Solo una referencia a ramo reconocida; no tratar cualquier frase como un nombre.
        r = resolver_asignatura(texto, cursos)
        if r.estado in {'resuelta', 'ambigua'}:
            return por_mencion(anterior, texto)

    detalle_actual = None
    if datos is None and not p and texto in AFIRMACIONES:
        return 'Entendido. ¿Qué más quieres consultar?', contexto
    # Una petición de confirmación vuelve a consultar el ramo autorizado.
    if not p and ultima and anterior in OPERACIONES and texto in {
            'seguro', 'segura', 'estas seguro', 'estas segura', 'de verdad', 'en serio', 'realmente', 'confirmame', 'puedes confirmarlo'}:
        # Si preguntaba por margen de faltas, mostrar el cálculo completo que lo explica.
        detalle_actual = None if anterior == 'ASISTENCIA' and contexto.get('detalle') == 'MARGEN' else contexto.get('detalle')
        return ejecutar(anterior, [ultima])
    if datos is None and re.sub(r'^y ', '', texto).startswith(('si me saco ', 'si saco ', 'si obtengo ', 'si tengo un ', 'si tuviera ')):
        return simular(estudiante, mensaje), {}

    if datos is None:
        resumen = {'ultima_intencion': contexto.get('intencion'),
                   'ultimo_ramo': _nombre(ultima) if ultima else None,
                   'ultimo_detalle': contexto.get('detalle'),
                   'aclaracion': {'tipo': p.get('tipo'), 'intencion': p.get('intencion'),
                                  'mencion': p.get('mencion')} if p else None}
        datos = interpretar(mensaje, resumen)
        if datos is None:
            return 'No pude interpretar esa consulta. ¿Puedes plantearla indicando qué necesitas saber?', contexto

    intencion, alcance, mencion = datos['intencion'], datos['alcance'], datos['asignatura']
    social = respuesta_social(estudiante.usuario, intencion, contexto)
    if social is not None:
        return social
    detalle_actual = detectar_detalle(mensaje, intencion) or datos.get('detalle')
    if not detalle_actual and re.fullmatch(r'y (?:en|de) .+', texto) and not re.search(r' (?:como|que tal) (?:ando|voy|estoy)$', texto) and intencion == contexto.get('intencion'):
        detalle_actual = contexto.get('detalle')
    if intencion == 'PRIVACIDAD':
        return MENSAJE_PRIVACIDAD, {}
    if intencion == 'REGLAMENTO' and consultar_documento:
        return consultar_documento(mensaje), {'intencion': 'REGLAMENTO'}
    if intencion == 'SIMULACION':
        # La simulación previa conserva su contrato; su memoria se integra en otra etapa.
        return simular(estudiante, mensaje), {}
    if intencion == 'ACLARACION':
        detalle_actual = p.get('detalle')
        if not p or anterior not in OPERACIONES | {'INSCRIPCION'}:
            return '¿Qué información de ese ramo quieres consultar?', {}
        if mencion:
            return por_mencion(anterior, mencion)
        return 'Indícame el nombre del ramo que quieres consultar.', contexto
    if intencion == 'INSCRIPCION':
        detalle_actual = p.get('detalle')
        if mencion:
            return por_mencion(anterior if p and anterior in OPERACIONES else 'INSCRIPCION', mencion, revision=bool(p))
        return '¿Qué asignatura quieres verificar?', _pendiente('ELEGIR', 'INSCRIPCION')
    if intencion not in OPERACIONES or intencion not in operaciones:
        return fuera_de_alcance(), {}
    if mencion is not None and normalizar_texto(mencion) in REFERENCIAS | {'el ramo', 'la asignatura', 'la materia', 'el curso'}:
        alcance, mencion = 'CONTEXTUAL', None
    if mencion is not None:
        return por_mencion(intencion, mencion)
    if alcance == 'GENERAL':
        return ejecutar(intencion, cursos, 'GENERAL')
    if intencion == 'AVISOS' and not ultima and contexto.get('alcance_general') and contexto.get('intencion') == 'AVISOS':
        return ejecutar(intencion, cursos, 'GENERAL')
    if alcance == 'CONTEXTUAL':
        if ultima:
            return ejecutar(intencion, [ultima])
        # No reutilizar una asignatura que ya no está activa.
        nuevo = _pendiente('ELEGIR', intencion)
        if detalle_actual:
            nuevo['pendiente']['detalle'] = detalle_actual
        return '¿De qué ramo estamos hablando? También puedes pedirme todos.', nuevo
    # Sin una referencia explícita, notas y evaluaciones suelen ser generales;
    # una pregunta de asistencia/promedio tras un ramo reciente puede ser contextual.
    if ultima and intencion in {'ASISTENCIA', 'PROMEDIO'}:
        return ejecutar(intencion, [ultima], True)
    if contexto.get('inscripcion_id') and not ultima and intencion in {'ASISTENCIA', 'PROMEDIO'}:
        nuevo = _pendiente('ELEGIR', intencion)
        if detalle_actual:
            nuevo['pendiente']['detalle'] = detalle_actual
        return 'La inscripción anterior ya no está disponible. Indícame el ramo que quieres consultar.', nuevo
    return ejecutar(intencion, cursos, 'GENERAL')

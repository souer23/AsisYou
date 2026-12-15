"""Interpretación estructurada de consultas no cubiertas por la ruta rápida."""
import json
from api.asistente.ia.cliente import llamar_ollama, registrar_interpretacion
from api.asistente.conversacion.identificacion import normalizar_texto
from api.asistente.academico.detalles import DETALLES

INTENCIONES = {'NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES', 'AVISOS', 'SIMULACION',
               'ACLARACION', 'INSCRIPCION', 'PRIVACIDAD', 'REGLAMENTO', 'OTRA',
               'SALUDO', 'DESPEDIDA', 'AGRADECIMIENTO', 'ESTADO'}
ALCANCES = {'ESPECIFICO', 'GENERAL', 'CONTEXTUAL', 'IMPLICITO'}
ESQUEMA = {
    'type': 'object',
    'properties': {
        'intencion': {'type': 'string', 'enum': sorted(INTENCIONES)},
        'alcance': {'type': 'string', 'enum': sorted(ALCANCES)},
        'asignatura': {'type': ['string', 'null']},
        'detalle': {'type': ['string', 'null'], 'enum': [None, 'NOTA_NECESARIA', 'FALTAS', 'MARGEN', 'PROYECCION', 'IMPORTANTE']},
    },
    'required': ['intencion', 'alcance', 'asignatura', 'detalle'],
    'additionalProperties': False,
}


def validar_interpretacion(datos, mensaje):
    if not isinstance(datos, dict):
        return None
    intencion, alcance = datos.get('intencion'), datos.get('alcance')
    if not isinstance(intencion, str) or intencion not in INTENCIONES:
        return None
    if not isinstance(alcance, str) or alcance not in ALCANCES:
        return None
    if intencion in {'PRIVACIDAD', 'REGLAMENTO', 'SALUDO', 'DESPEDIDA', 'AGRADECIMIENTO', 'ESTADO'}:
        return {'intencion': intencion, 'alcance': 'IMPLICITO', 'asignatura': None}
    mencion = datos.get('asignatura')
    if mencion is not None:
        if not isinstance(mencion, str) or not 0 < len(mencion.strip()) <= 160:
            return None
        # Qwen extrae, no elige asignaturas ni inventa nombres.
        fragmento = normalizar_texto(mencion)
        if not fragmento or f' {fragmento} ' not in f' {normalizar_texto(mensaje)} ':
            return None
    if alcance == 'ESPECIFICO' and mencion is None:
        return None
    if alcance == 'GENERAL' and mencion is not None:
        return None
    if mencion is not None:
        alcance = 'ESPECIFICO'
    resultado = {'intencion': intencion, 'alcance': alcance, 'asignatura': mencion}
    detalle = datos.get('detalle')
    if isinstance(detalle, str) and detalle in DETALLES.get(intencion, set()):
        resultado['detalle'] = detalle
    return resultado


def interpretar_consulta(mensaje, contexto):
    instrucciones = '''Clasifica la consulta de AsisYou; no la respondas. Devuelve JSON según el esquema.
NOTAS: notas individuales. PROMEDIO: promedio, o NOTA_NECESARIA si pregunta cuánto necesita para aprobar. ASISTENCIA: asistencia personal; detalle FALTAS (pasadas), MARGEN (cuántas puede faltar), PROYECCION (asistiendo a todas). EVALUACIONES: pruebas, fechas y pendientes de calificación.
AVISOS: comunicaciones del portal; IMPORTANTE si pide urgentes. Sin ramo explícito, GENERAL. SIMULACION: notas hipotéticas. INSCRIPCION: si cursa un ramo. ACLARACION: selecciona o corrige un ramo de una pregunta anterior.
PRIVACIDAD: solicita datos de otra persona. REGLAMENTO: normas, trámites, justificaciones, plazos, enfermedad en una prueba. OTRA: fuera de alcance o consulta ambigua. SALUDO, ESTADO, AGRADECIMIENTO y DESPEDIDA solo si el mensaje es puramente social. Si incluye una consulta académica, clasifica esa consulta.
ESPECIFICO: copia literalmente el nombre/código del ramo del mensaje, incluso con errores. GENERAL: todos o en general. CONTEXTUAL: continuación clara (ese ramo, y en...). IMPLICITO: alcance no indicado. Si no menciona ramo, asignatura=null; nunca copies el ramo anterior. No uses yo, proyecto, otra clase ni evaluación como ramo. Detalle=null si no corresponde. Una pregunta nueva tiene prioridad.'''
    texto = llamar_ollama([
        {'role': 'system', 'content': instrucciones},
        {'role': 'user', 'content': json.dumps({'contexto': contexto, 'mensaje': mensaje}, ensure_ascii=False)}
    ], etapa='interpretacion', formato_json=ESQUEMA, max_tokens=180, timeout=30)
    if texto is None:
        registrar_interpretacion('fallo_modelo')
        return None
    try:
        resultado = validar_interpretacion(json.loads(texto), mensaje)
        registrar_interpretacion('valida' if resultado else 'rechazada')
        return resultado
    except (ValueError, TypeError):
        registrar_interpretacion('json_invalido')
        return None

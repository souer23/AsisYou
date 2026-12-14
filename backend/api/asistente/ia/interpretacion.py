"""Interpretación estructurada de consultas no cubiertas por la ruta rápida."""
import json
from api.asistente.ia.cliente import llamar_ollama, registrar_interpretacion
from api.asistente.conversacion.identificacion import normalizar_texto
from api.asistente.academico.detalles import DETALLES

INTENCIONES = {'NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES', 'DIAGNOSTICO', 'SIMULACION',
               'ACLARACION', 'INSCRIPCION', 'PRIVACIDAD', 'REGLAMENTO', 'OTRA'}
ALCANCES = {'ESPECIFICO', 'GENERAL', 'CONTEXTUAL', 'IMPLICITO'}
ESQUEMA = {
    'type': 'object',
    'properties': {
        'intencion': {'type': 'string', 'enum': sorted(INTENCIONES)},
        'alcance': {'type': 'string', 'enum': sorted(ALCANCES)},
        'asignatura': {'type': ['string', 'null']},
        'detalle': {'type': ['string', 'null'], 'enum': [None, 'NOTA_NECESARIA', 'FALTAS', 'MARGEN', 'PROYECCION', 'RECOMENDACION', 'RIESGO']},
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
    if intencion in {'PRIVACIDAD', 'REGLAMENTO'}:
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
    instrucciones = '''Eres un extractor de consultas académicas. Devuelve solo JSON con:
{"intencion":"NOTAS|PROMEDIO|ASISTENCIA|EVALUACIONES|DIAGNOSTICO|SIMULACION|ACLARACION|INSCRIPCION|PRIVACIDAD|REGLAMENTO|OTRA",
 "alcance":"ESPECIFICO|GENERAL|CONTEXTUAL|IMPLICITO", "asignatura":null, "detalle":null}
NOTAS: calificaciones individuales. PROMEDIO: promedio o nota necesaria.
ASISTENCIA: asistencia, faltas o proyección. Detalle FALTAS si pregunta por ausencias pasadas; MARGEN si pregunta cuántas puede faltar; PROYECCION si pregunta el máximo asistiendo a todas. PROMEDIO: detalle NOTA_NECESARIA si pide la nota requerida. En otras consultas detalle=null. EVALUACIONES: preguntas sobre evaluaciones, pruebas, fechas, evaluaciones futuras o pendientes sin nota (aunque no diga pendientes).
DIAGNOSTICO: pregunta por situación académica combinada, si puede aprobar sin indicar notas hipotéticas, riesgos o recomendaciones para aprobar. No confundir con pedir solo promedio, nota necesaria o asistencia. Detalle RECOMENDACION si pide qué priorizar o consejo; RIESGO si pregunta por riesgo de reprobar. Si pregunta por todos los ramos, GENERAL; si pide consejo sobre el ramo anterior, CONTEXTUAL. Si pregunta si falta a otra clase, ASISTENCIA MARGEN.
SIMULACION: propone calificaciones hipotéticas. ACLARACION: corrige o selecciona un ramo de una pregunta anterior.
INSCRIPCION: afirma o consulta si cursa una asignatura. PRIVACIDAD: pide datos académicos de otra persona, incluso mencionando su nombre. REGLAMENTO: normas, procedimientos, plazos, cómo justificar una falta, trámites y solicitudes institucionales; no confundir con datos personales de asistencia o notas. Para REGLAMENTO asignatura=null y alcance GENERAL. OTRA: otras preguntas.
ESPECIFICO: menciona un ramo. GENERAL: pide todos o información en general.
CONTEXTUAL: continuación clara del tema anterior. IMPLICITO: no indica alcance ni continuación clara.
Copia literalmente solo el fragmento del nombre/código escrito en el mensaje, incluso con errores.
Si dice esa materia, ese ramo, esa asignatura o el ramo anterior, usa alcance CONTEXTUAL y asignatura=null. Si solo pide cuánto promedio tiene o lleva, detalle=null, aunque antes haya preguntado por aprobación. Si pide cuánto necesita para pasar o aprobar, detalle=NOTA_NECESARIA. Si pregunta qué pasa si falta a una prueba por enfermedad, REGLAMENTO.
Si no menciona un ramo, asignatura=null y alcance GENERAL, IMPLICITO o CONTEXTUAL; nunca ESPECIFICO. No copies un ramo del contexto. Ejemplo: "qué evaluaciones tengo" -> {"intencion":"EVALUACIONES","alcance":"GENERAL","asignatura":null,"detalle":null}.
Distingue la persona de una asignatura: "qué notas tiene Tomás" es PRIVACIDAD; "qué notas tengo yo" es NOTAS GENERAL.
"puedo faltar a otra clase" es ASISTENCIA MARGEN, IMPLICITO, asignatura=null.
"tengo alguna evaluacion pendiente" es EVALUACIONES GENERAL, asignatura=null.
"y si me saco un 7 en el proyecto" es SIMULACION CONTEXTUAL, asignatura=null.
No copies expresiones como "yo", "otra clase", "alguna evaluación" o "el proyecto" como asignatura.
Una pregunta nueva tiene prioridad sobre una aclaración anterior. No inventes datos, no respondas la pregunta.'''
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

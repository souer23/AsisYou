"""Interpretación estructurada de consultas no cubiertas por la ruta rápida."""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError
from ..llm import MODELO, OLLAMA_URL
from .identificacion import normalizar_texto
from .detalles import DETALLES

INTENCIONES = {'NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES', 'SIMULACION',
               'ACLARACION', 'INSCRIPCION', 'OTRA'}
ALCANCES = {'ESPECIFICO', 'GENERAL', 'CONTEXTUAL', 'IMPLICITO'}


def validar_interpretacion(datos, mensaje):
    if not isinstance(datos, dict):
        return None
    intencion, alcance = datos.get('intencion'), datos.get('alcance')
    if not isinstance(intencion, str) or intencion not in INTENCIONES:
        return None
    if not isinstance(alcance, str) or alcance not in ALCANCES:
        return None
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
{"intencion":"NOTAS|PROMEDIO|ASISTENCIA|EVALUACIONES|SIMULACION|ACLARACION|INSCRIPCION|OTRA",
 "alcance":"ESPECIFICO|GENERAL|CONTEXTUAL|IMPLICITO", "asignatura":null, "detalle":null}
NOTAS: calificaciones individuales. PROMEDIO: promedio o nota necesaria.
ASISTENCIA: asistencia, faltas o proyección. Detalle FALTAS si pregunta por ausencias pasadas; MARGEN si pregunta cuántas puede faltar; PROYECCION si pregunta el máximo asistiendo a todas. PROMEDIO: detalle NOTA_NECESARIA si pide la nota requerida. En otras consultas detalle=null. EVALUACIONES: evaluaciones pendientes sin nota.
SIMULACION: propone calificaciones hipotéticas. ACLARACION: corrige o selecciona un ramo de una pregunta anterior.
INSCRIPCION: afirma o consulta si cursa una asignatura. OTRA: otras preguntas.
ESPECIFICO: menciona un ramo. GENERAL: pide todos o información en general.
CONTEXTUAL: continuación clara del tema anterior. IMPLICITO: no indica alcance ni continuación clara.
Copia literalmente solo el fragmento del nombre/código escrito en el mensaje, incluso con errores.
Si no menciona un ramo, asignatura=null; no copies un ramo del contexto.
Una pregunta nueva tiene prioridad sobre una aclaración anterior. No inventes datos, no respondas la pregunta.'''
    carga = {'model': MODELO, 'messages': [
        {'role': 'system', 'content': instrucciones},
        {'role': 'user', 'content': json.dumps({'contexto': contexto, 'mensaje': mensaje}, ensure_ascii=False)}],
        'format': 'json', 'stream': False,
        'options': {'temperature': 0, 'num_predict': 150}}
    solicitud = Request(OLLAMA_URL, data=json.dumps(carga).encode('utf-8'),
                        headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(solicitud, timeout=30) as respuesta:
            contenido = json.load(respuesta)
        return validar_interpretacion(json.loads(contenido['message']['content']), mensaje)
    except (URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError):
        return None

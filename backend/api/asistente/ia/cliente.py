"""Cliente único de Ollama y métricas aisladas por solicitud."""
import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter
from urllib.error import URLError
from urllib.request import Request, urlopen

from api.asistente.configuracion import MODELO, OLLAMA_URL, KEEP_ALIVE, entero, activo
_metricas = ContextVar('asisyou_metricas', default=None)
logger = logging.getLogger('asisyou.rendimiento')
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)
logger.propagate = False


def _segundos(valor):
    return round(valor / 1_000_000_000, 4) if isinstance(valor, (int, float)) and valor >= 0 else None


def _timeout(valor, etapa=None):
    if etapa == 'generacion_reintento':
        return entero('ASISYOU_LLM_RETRY_TIMEOUT', 90)
    return entero('ASISYOU_LLM_TIMEOUT', 150)


def depurar_llm(evento, **datos):
    """Activar solo con cuentas ficticias y en entorno local. Puede incluir datos personales."""
    if activo('ASISYOU_DEBUG_LLM', False):
        logger.info('[ASISYOU_DEBUG] %s', json.dumps({'evento': evento, **datos}, ensure_ascii=False, default=str))


def registrar_interpretacion(estado):
    registro = _metricas.get()
    if registro is not None:
        registro['interpretacion_estado'] = estado


def registrar_generacion(estado, motivo=None):
    registro = _metricas.get()
    if registro is not None:
        registro['generacion'] = estado
        if motivo:
            registro['motivo_validacion'] = motivo


def registrar_reintento(motivo):
    registro = _metricas.get()
    if registro is not None:
        registro['reintento_motivo'] = motivo


@contextmanager
def medir_solicitud():
    registro = {'modelo': MODELO, 'llamadas': [], 'generacion': 'no_aplica'}
    token = _metricas.set(registro)
    inicio = perf_counter()
    try:
        yield registro
    finally:
        total = perf_counter() - inicio
        llm = sum(x['segundos'] for x in registro['llamadas'])
        registro.update(total_s=round(total, 4), llm_s=round(llm, 4),
                        resto_backend_s=round(max(0, total-llm), 4),
                        porcentaje_llm=round(min(100, llm/total*100), 2) if total else 0)
        _metricas.reset(token)
        if activo('ASISYOU_LOG_METRICS'):
            logger.info('[ASISYOU] %s', json.dumps(registro, ensure_ascii=False))


def llamar_ollama(mensajes, *, etapa, formato_json=False, temperatura=0.0,
                  max_tokens=250, timeout=45):
    carga = {'model': MODELO, 'messages': mensajes, 'stream': False,
             'keep_alive': KEEP_ALIVE,
             'options': {'temperature': temperatura, 'num_predict': max_tokens}}
    if formato_json:
        carga['format'] = formato_json if isinstance(formato_json, dict) else 'json'
    solicitud = Request(OLLAMA_URL, data=json.dumps(carga).encode('utf-8'),
                        headers={'Content-Type': 'application/json'}, method='POST')
    inicio = perf_counter()
    registro = {'etapa': etapa, 'estado': 'error'}
    try:
        with urlopen(solicitud, timeout=_timeout(timeout, etapa)) as respuesta:
            datos = json.load(respuesta)
        if not isinstance(datos, dict):
            return None
        for campo in ('total_duration', 'load_duration', 'prompt_eval_duration', 'eval_duration'):
            registro[campo.replace('_duration', '_s')] = _segundos(datos.get(campo))
        for campo in ('prompt_eval_count', 'eval_count'):
            registro[campo] = datos.get(campo)
        if registro['eval_s'] and isinstance(registro['eval_count'], int):
            registro['tokens_por_s'] = round(registro['eval_count']/registro['eval_s'], 2)
        texto = datos['message']['content']
        depurar_llm('salida_modelo', etapa=etapa, fin=datos.get('done_reason'), texto=texto)
        if datos.get('done_reason') == 'length' or not isinstance(texto, str) or not texto.strip():
            registro['estado'] = 'incompleta'
            return None
        registro['estado'] = 'ok'
        return texto.strip()
    except (URLError, TimeoutError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    finally:
        registro['segundos'] = round(perf_counter()-inicio, 4)
        actual = _metricas.get()
        if actual is not None:
            actual['llamadas'].append(registro)

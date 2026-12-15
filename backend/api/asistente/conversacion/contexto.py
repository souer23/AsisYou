"""Contexto breve por sesión autenticada; no almacena notas reales; puede conservar parámetros hipotéticos."""
import time
from api.asistente.configuracion import entero

CLAVE = 'asisyou_contexto'
DURACION = entero('ASISYOU_CONTEXTO_SEGUNDOS', 30 * 60)


def cargar_contexto(sesion, estudiante_id, ahora=None):
    ahora = time.time() if ahora is None else ahora
    datos = sesion.get(CLAVE)
    if (not isinstance(datos, dict) or datos.get('estudiante_id') != estudiante_id
            or not isinstance(datos.get('actualizado'), (int, float))
            or not 0 <= ahora - datos['actualizado'] <= DURACION):
        sesion.pop(CLAVE, None)
        return {}
    return {k: datos[k] for k in ('intencion', 'inscripcion_id', 'pendiente', 'detalle', 'simulacion_pendiente', 'alcance_general', 'avisos_ids') if k in datos}


def guardar_contexto(sesion, estudiante_id, contexto, ahora=None):
    if not contexto:
        sesion.pop(CLAVE, None)
        return
    sesion[CLAVE] = {**contexto, 'estudiante_id': estudiante_id,
                    'actualizado': time.time() if ahora is None else ahora}

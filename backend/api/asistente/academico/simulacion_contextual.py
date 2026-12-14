"""Resuelve el ramo de una simulación sin perder sus parámetros hipotéticos."""
import re
from decimal import Decimal, InvalidOperation
from api.asistente.conversacion.identificacion import normalizar_texto, resolver_asignatura


def datos_validos(datos):
    if not isinstance(datos, dict) or not isinstance(datos.get('notas'), list):
        return None
    if not 1 <= len(datos['notas']) <= 20:
        return None
    notas = []
    for item in datos['notas']:
        if not isinstance(item, dict):
            return None
        ev = item.get('evaluacion')
        if not isinstance(ev, str) or not 0 < len(ev.strip()) <= 160:
            return None
        try:
            n = Decimal(str(item.get('nota')).replace(',', '.'))
            if not n.is_finite() or not Decimal(1) <= n <= Decimal(7) or n != n.quantize(Decimal('.1')):
                return None
        except (InvalidOperation, ValueError):
            return None
        notas.append({'evaluacion': ev.strip(), 'nota': str(n)})
    ramo = datos.get('asignatura')
    if ramo is not None and (not isinstance(ramo, str) or not 0 < len(ramo.strip()) <= 160):
        return None
    return {'asignatura': ramo, 'notas': notas}


def ramo_pendiente(mensaje, contexto, cursos):
    if not contexto.get('simulacion_pendiente'):
        return None
    texto = re.sub(r'^(?:en|de|es|me refiero a) ', '', normalizar_texto(mensaje))
    r = resolver_asignatura(texto, cursos)
    return r.opciones[0] if r.estado == 'resuelta' else None


def resolver_simulacion(datos, contexto, cursos):
    datos = datos_validos(datos)
    if datos is None:
        return None, {}, 'Indícame las evaluaciones pendientes y notas hipotéticas válidas entre 1,0 y 7,0.'
    ramo = datos['asignatura']
    if ramo:
        r = resolver_asignatura(ramo, cursos)
        if r.estado != 'resuelta':
            return None, {'simulacion_pendiente': datos['notas']}, 'No pude identificar un único ramo inscrito para la simulación. ¿En qué asignatura quieres simular las notas?'
        ins = r.opciones[0]
    else:
        ins = next((i for i in cursos if i.pk == contexto.get('inscripcion_id')), None)
        if ins is None:
            return None, {'simulacion_pendiente': datos['notas']}, '¿En qué asignatura quieres simular las notas?'
    datos['asignatura'] = ins.seccion.asignatura.nombre
    # El simulador anterior vuelve a verificar permisos y unicidad de la sección.
    return datos, {'intencion': 'SIMULACION', 'inscripcion_id': ins.pk}, None

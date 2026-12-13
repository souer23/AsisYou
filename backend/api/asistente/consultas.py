"""Consultas y presentación académica. Reciben inscripciones ya autorizadas."""
from django.utils import timezone
from ..calculos import calcular_notas
from ..asistencia_calculos import calcular_asistencia
from ..models import Evaluacion, Nota
from .respuestas import formato_nota, formato_porcentaje


def consultar_promedio(inscripciones):
    textos = []
    for ins in inscripciones:
        r = calcular_notas(ins)
        nombre = ins.seccion.asignatura.nombre
        if 'error' in r:
            textos.append(f'En {nombre}: {r["error"]}')
            continue
        if r['promedio_actual'] is None:
            texto = f'Aún no tienes notas registradas en {nombre}.'
        else:
            texto = f'En {nombre} tienes un promedio actual de {formato_nota(r["promedio_actual"])}.'
        if r['nota_necesaria'] is not None:
            texto += (f' Te queda el {formato_porcentaje(r["peso_pendiente"])}% de las evaluaciones y '
                      f'necesitas promediar al menos un {formato_nota(r["nota_necesaria"])} en ellas para alcanzar la nota mínima.')
        elif r['alcanzable'] is False:
            texto += ' No alcanzarías la nota mínima incluso obteniendo un 7,0 en las evaluaciones pendientes.'
        elif r['nota_final'] is not None:
            texto += f' Tu nota final es {formato_nota(r["nota_final"])}.'
        textos.append(texto)
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_asistencia(inscripciones):
    textos = []
    for ins in inscripciones:
        r = calcular_asistencia(ins)
        nombre = ins.seccion.asignatura.nombre
        if 'error' in r:
            textos.append(f'En {nombre}: {r["error"]}')
            continue
        if not r['requiere_asistencia']:
            textos.append(f'En {nombre} no se exige un porcentaje mínimo de asistencia.')
            continue
        actual, maximo = r['porcentaje_actual'], r['porcentaje_maximo']
        restantes, necesarias = r['clases_restantes'], r['clases_necesarias']
        if actual is None:
            texto = f'En {nombre} todavía no hay clases realizadas.'
        else:
            texto = (f'En {nombre} has asistido a {r["clases_presentes"]} de las '
                     f'{r["clases_realizadas"]} clases realizadas. Tu asistencia actual es {formato_porcentaje(actual)}%.')
        texto += f' Todavía quedan {restantes} clases programadas y el mínimo exigido es {formato_porcentaje(r["asistencia_minima"])}%.'
        if restantes and maximo is not None:
            texto += f' Si asistes a todas las clases restantes, alcanzarías un {formato_porcentaje(maximo)}%.'
        if r['alcanzable']:
            if necesarias == 0:
                texto += ' Ya tienes suficientes asistencias para cumplir el mínimo al finalizar las clases programadas.'
            elif necesarias == restantes:
                texto += ' Necesitas asistir a todas las clases restantes para cumplir el requisito.'
            else:
                texto += f' Debes asistir al menos a {necesarias} de las {restantes} clases restantes para cumplir el requisito.'
        else:
            texto += ' No alcanzarías el mínimo exigido, incluso asistiendo a todas las clases restantes.'
        textos.append(texto)
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def _evaluaciones_y_notas(ins):
    evaluaciones = list(Evaluacion.objects.filter(seccion=ins.seccion).order_by('fecha', 'id'))
    notas = {n.evaluacion_id: n for n in Nota.objects.filter(inscripcion=ins, evaluacion__in=evaluaciones)}
    return evaluaciones, notas


def consultar_notas(inscripciones):
    textos = []
    for ins in inscripciones:
        nombre = ins.seccion.asignatura.nombre
        evaluaciones, notas = _evaluaciones_y_notas(ins)
        realizadas = [f'{ev.nombre}: {formato_nota(notas[ev.id].calificacion)} ({formato_porcentaje(ev.ponderacion)}%)' for ev in evaluaciones if ev.id in notas]
        pendientes = [f'{ev.nombre} ({formato_porcentaje(ev.ponderacion)}%)' for ev in evaluaciones if ev.id not in notas]
        texto = f'En {nombre}, '
        texto += ('tienes las siguientes notas: ' + '; '.join(realizadas) + '.') if realizadas else 'aún no tienes notas registradas.'
        if pendientes:
            texto += ' Sin calificación registrada: ' + '; '.join(pendientes) + '.'
        # El promedio parcial es válido aunque existan evaluaciones aún sin nota.
        r = calcular_notas(ins)
        if 'error' in r:
            texto += f' No puedo calcular el promedio: {r["error"]}'
        elif r['nota_final'] is not None:
            texto += f' Tu nota final es {formato_nota(r["nota_final"])}.'
        elif r['promedio_actual'] is not None:
            texto += f' Tu promedio actual es {formato_nota(r["promedio_actual"])}.'
        textos.append(texto)
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_evaluaciones(inscripciones):
    textos = []
    hoy = timezone.localdate()
    for ins in inscripciones:
        evaluaciones, notas = _evaluaciones_y_notas(ins)
        pendientes = [f'{e.nombre} ({e.fecha.strftime("%d/%m/%Y")}, {formato_porcentaje(e.ponderacion)}%{"; fecha pasada" if e.fecha < hoy else ""})' for e in evaluaciones if e.id not in notas]
        if pendientes:
            textos.append(f'En {ins.seccion.asignatura.nombre} tienes estas evaluaciones sin calificación registrada: ' + '; '.join(pendientes) + '.')
        else:
            textos.append(f'En {ins.seccion.asignatura.nombre} no encontré evaluaciones sin calificación registrada.')
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'

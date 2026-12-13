"""Consultas con distinción explícita entre requisitos y resultados."""
from django.utils import timezone
from ..calculos import calcular_notas
from .consultas import _evaluaciones_y_notas
from .evaluaciones import describir_evaluaciones, describir_promedio, resumen_notas
from .respuestas import formato_nota, formato_porcentaje


def _unir(textos):
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_promedio(inscripciones, solo_necesaria=False):
    textos = []
    for i in inscripciones:
        resultado = calcular_notas(i)
        detalle = ''
        if not solo_necesaria and 'error' not in resultado:
            evs, notas = _evaluaciones_y_notas(i)
            detalle = resumen_notas([ev for ev in evs if ev.tipo != 'RECUPERACION'], notas)
        textos.append(describir_promedio(i.seccion.asignatura.nombre, resultado, solo_necesaria, detalle))
    return _unir(textos)


def consultar_nota_necesaria(inscripciones):
    return consultar_promedio(inscripciones, True)


def consultar_evaluaciones(inscripciones, incluir_fechas_pasadas=False):
    hoy = timezone.localdate()
    return _unir(describir_evaluaciones(i.seccion.asignatura.nombre, *_evaluaciones_y_notas(i), hoy, formato_porcentaje,
                                         incluir_fechas_pasadas=incluir_fechas_pasadas) for i in inscripciones)

"""Consultas con distinción explícita entre requisitos y resultados."""
from django.utils import timezone
from ..calculos import calcular_notas
from .consultas import _evaluaciones_y_notas
from .evaluaciones import describir_evaluaciones, describir_promedio
from .respuestas import formato_nota, formato_porcentaje


def _unir(textos):
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_promedio(inscripciones, solo_necesaria=False):
    return _unir(describir_promedio(i.seccion.asignatura.nombre, calcular_notas(i), solo_necesaria) for i in inscripciones)


def consultar_nota_necesaria(inscripciones):
    return consultar_promedio(inscripciones, True)


def consultar_evaluaciones(inscripciones):
    hoy = timezone.localdate()
    return _unir(describir_evaluaciones(i.seccion.asignatura.nombre, *_evaluaciones_y_notas(i), hoy, formato_porcentaje) for i in inscripciones)

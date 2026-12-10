"""Consultas específicas sobre inscripciones previamente autorizadas."""
from collections import Counter
from functools import partial
from ..calculos import calcular_notas
from ..asistencia_calculos import calcular_asistencia
from ..models import Clase, Asistencia
from .detalles import nota_necesaria, asistencia_detallada, faltas_registradas


def _unir(textos):
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_nota_necesaria(inscripciones):
    return _unir(nota_necesaria(i.seccion.asignatura.nombre, calcular_notas(i)) for i in inscripciones)


def consultar_proyeccion(inscripciones, detalle):
    return _unir(asistencia_detallada(i.seccion.asignatura.nombre, calcular_asistencia(i), detalle) for i in inscripciones)


def consultar_faltas(inscripciones):
    textos = []
    for ins in inscripciones:
        # No inferir que no hay faltas solo porque no se exige asistencia mínima.
        clases = Clase.objects.filter(seccion=ins.seccion, estado='REALIZADA')
        realizadas = clases.count()
        estados = Counter(Asistencia.objects.filter(inscripcion=ins, clase__in=clases)
                          .values_list('estado', flat=True))
        presentes = estados.pop('PRESENTE', 0)
        ausentes = estados.pop('AUSENTE', 0)
        justificadas = estados.pop('JUSTIFICADA', 0)
        textos.append(faltas_registradas(ins.seccion.asignatura.nombre, realizadas,
                      presentes, ausentes, justificadas, sum(estados.values()), ins.seccion.requiere_asistencia))
    return _unir(textos)


OPERACIONES_DETALLE = {
    ('PROMEDIO', 'NOTA_NECESARIA'): consultar_nota_necesaria,
    ('ASISTENCIA', 'FALTAS'): consultar_faltas,
    ('ASISTENCIA', 'MARGEN'): partial(consultar_proyeccion, detalle='MARGEN'),
    ('ASISTENCIA', 'PROYECCION'): partial(consultar_proyeccion, detalle='PROYECCION'),
}

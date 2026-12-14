"""Adaptador ORM: acceso a inscripciones y registros autorizados del prototipo.
Las funciones reciben el estudiante autenticado o una inscripción autorizada.
En una integración real, adaptar estas consultas y los cálculos compartidos.
"""
from collections import Counter

def inscripciones_activas(estudiante):
    from api.models import Inscripcion
    return list(Inscripcion.objects.filter(estudiante=estudiante, estado='Activa')
                .select_related('seccion__asignatura').order_by('pk'))

def evaluaciones_y_notas(ins):
    from api.models import Evaluacion, Nota
    evaluaciones = list(Evaluacion.objects.filter(seccion=ins.seccion).order_by('fecha', 'id'))
    notas = {n.evaluacion_id: n for n in Nota.objects.filter(inscripcion=ins, evaluacion__in=evaluaciones)}
    return evaluaciones, notas

def registros_asistencia(ins):
    from api.models import Clase, Asistencia
    clases = Clase.objects.filter(seccion=ins.seccion, estado='REALIZADA')
    realizadas = clases.count()
    estados = Counter(Asistencia.objects.filter(inscripcion=ins, clase__in=clases).values_list('estado', flat=True))
    return realizadas, estados

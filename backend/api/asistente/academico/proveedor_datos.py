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


def avisos_visibles(inscripciones, *, incluir_generales=True, solo_importantes=False):
    """Solo avisos publicados de secciones autorizadas o generales, no futuros."""
    from django.db.models import Q, Case, When, Value, IntegerField
    from django.utils import timezone
    from api.models import Aviso
    ids = {i.seccion_id for i in inscripciones}
    alcance = Q(seccion_id__in=ids)
    if incluir_generales:
        alcance |= Q(seccion__isnull=True)
    consulta = Aviso.objects.filter(alcance, estado='PUBLICADO', fecha_publicacion__lte=timezone.now())
    if solo_importantes:
        consulta = consulta.filter(prioridad='ALTA')
    return consulta.select_related('seccion__asignatura').annotate(
        orden_prioridad=Case(When(prioridad='ALTA', then=Value(0)),
                            When(prioridad='MEDIA', then=Value(1)),
                            default=Value(2), output_field=IntegerField())
    ).order_by('orden_prioridad', '-fecha_publicacion', '-pk')

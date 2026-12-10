"""Coordina el chat y persiste el contexto en la sesión autenticada."""
from ..models import Inscripcion
from ..simulaciones import responder_simulacion
from .consultas import consultar_asistencia, consultar_evaluaciones, consultar_notas, consultar_promedio
from .consultas_detalle import OPERACIONES_DETALLE
from .contexto import cargar_contexto, guardar_contexto
from .conversacion import conversar
from .interpretacion import interpretar_consulta

OPERACIONES = {'NOTAS': consultar_notas, 'PROMEDIO': consultar_promedio,
               'ASISTENCIA': consultar_asistencia, 'EVALUACIONES': consultar_evaluaciones}


def responder_chat(estudiante, mensaje, sesion=None):
    contexto = cargar_contexto(sesion, estudiante.pk) if sesion is not None else {}
    inscripciones = list(Inscripcion.objects.filter(estudiante=estudiante, estado='Activa')
                         .select_related('seccion__asignatura').order_by('pk'))
    respuesta, nuevo = conversar(estudiante, mensaje, contexto, inscripciones,
                                 OPERACIONES, interpretar_consulta, responder_simulacion,
                                 OPERACIONES_DETALLE)
    if sesion is not None and nuevo != contexto:
        guardar_contexto(sesion, estudiante.pk, nuevo)
    elif sesion is not None and nuevo:
        # Renovar la vigencia durante una conversación activa.
        guardar_contexto(sesion, estudiante.pk, nuevo)
    return respuesta

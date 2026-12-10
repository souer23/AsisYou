"""Coordina el chat. La API valida al usuario antes de invocar este servicio."""
import re
from ..models import Inscripcion
from ..llm import detectar_intencion
from ..simulaciones import responder_simulacion
from .consultas import consultar_asistencia, consultar_evaluaciones, consultar_notas, consultar_promedio
from .enrutador import interpretar_directo
from .identificacion import normalizar_texto, resolver_asignatura, mensaje_coincidencia
from .respuestas import saludar, fuera_de_alcance

OPERACIONES = {'NOTAS': consultar_notas, 'PROMEDIO': consultar_promedio,
               'ASISTENCIA': consultar_asistencia, 'EVALUACIONES': consultar_evaluaciones}


def responder_chat(estudiante, mensaje):
    directa = interpretar_directo(mensaje)
    if directa:
        intencion, mencion = directa
        if intencion == 'SALUDO':
            return saludar(estudiante.usuario.first_name)
        if intencion == 'AGRADECIMIENTO':
            return f'¡De nada, {estudiante.usuario.first_name or "estudiante"}! Estoy aquí para ayudarte con tus consultas académicas.'
    else:
        # Transición: se conserva la interpretación anterior para casos complejos.
        intencion = detectar_intencion(mensaje)
        consulta = normalizar_texto(mensaje)
        if intencion == 'SIMULACION' or consulta.startswith(('si me saco', 'si saco', 'si obtengo', 'si tengo un', 'si tuviera')):
            return responder_simulacion(estudiante, mensaje)
        if intencion not in OPERACIONES:
            if intencion is None:
                return 'No pude interpretar tu consulta en este momento. Intenta escribirla de otra forma.'
            return fuera_de_alcance()
        # No se supone que la ausencia de coincidencia significa «todos».
        # La siguiente fase sustituirá esto por extracción estructurada con Qwen.
        fragmento = re.search(r'\b(?:en|del ramo|de la asignatura) (.+)$', consulta)
        mencion = fragmento.group(1) if fragmento else None
        if mencion is None:
            return '¿Qué asignatura quieres consultar? Indica su nombre o pide explícitamente todas tus notas, tu promedio o tu asistencia.'

    inscripciones = list(Inscripcion.objects.filter(estudiante=estudiante, estado='Activa').select_related('seccion__asignatura'))
    if mencion is not None:
        resultado = resolver_asignatura(mencion, inscripciones)
        if resultado.estado != 'resuelta':
            return mensaje_coincidencia(resultado)
        inscripciones = resultado.opciones
    return OPERACIONES[intencion](inscripciones)

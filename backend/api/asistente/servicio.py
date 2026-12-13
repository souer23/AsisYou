"""Coordina el chat y persiste el contexto en la sesión autenticada."""
import re
from .identificacion import normalizar_texto
from ..models import Inscripcion
from ..simulaciones import responder_simulacion
from ..llm import interpretar_simulacion, responder_reglamento
from .consultas import consultar_asistencia, consultar_notas
from .academico_resultados import consultar_promedio, consultar_evaluaciones, consultar_nota_necesaria
from .simulacion_contextual import resolver_simulacion, ramo_pendiente
from .consultas_detalle import OPERACIONES_DETALLE
from .contexto import cargar_contexto, guardar_contexto
from .conversacion import conversar
from .interpretacion import interpretar_consulta
from .cliente_llm import medir_solicitud
from .generacion import generar_respuesta

OPERACIONES = {'NOTAS': consultar_notas, 'PROMEDIO': consultar_promedio,
               'ASISTENCIA': consultar_asistencia, 'EVALUACIONES': consultar_evaluaciones}


def responder_chat(estudiante, mensaje, sesion=None, *, incluir_fuentes=False):
    with medir_solicitud():
        contexto = cargar_contexto(sesion, estudiante.pk) if sesion is not None else {}
        inscripciones = list(Inscripcion.objects.filter(estudiante=estudiante, estado='Activa')
                             .select_related('seccion__asignatura').order_by('pk'))
        ejecutada = False
        nombres = []
        contexto_simulacion = None
        fuentes = []

        def consultar_documento(pregunta):
            nonlocal fuentes
            resultado = responder_reglamento(pregunta)
            fuentes = resultado['fuentes']
            return resultado['respuesta']

        def envolver(funcion):
            def consulta(seleccion):
                nonlocal ejecutada, nombres
                if funcion is consultar_evaluaciones:
                    fechas = bool(re.search(r'\b(?:fecha|fechas|cuando|que dia)\b', normalizar_texto(mensaje)))
                    respuesta = funcion(seleccion, incluir_fechas_pasadas=fechas)
                else:
                    respuesta = funcion(seleccion)
                ejecutada = True
                nombres = [i.seccion.asignatura.nombre for i in seleccion]
                return respuesta
            return consulta

        def simular(est, pregunta, datos=None):
            nonlocal ejecutada, nombres, contexto_simulacion
            if datos is None:
                datos = interpretar_simulacion(pregunta)
            datos, contexto_simulacion, error = resolver_simulacion(datos, contexto, inscripciones)
            if error:
                return error
            respuesta = responder_simulacion(est, pregunta, datos=datos)
            ejecutada = respuesta.startswith('Simulación de ')
            if ejecutada:
                nombres = [datos['asignatura']]
            return respuesta

        ramo = ramo_pendiente(mensaje, contexto, inscripciones)
        if ramo is not None:
            respuesta = simular(estudiante, mensaje, {'asignatura': ramo.seccion.asignatura.nombre,
                                                     'notas': contexto['simulacion_pendiente']})
            nuevo = contexto_simulacion or {}
        else:
            detalles = {**OPERACIONES_DETALLE, ('PROMEDIO', 'NOTA_NECESARIA'): consultar_nota_necesaria}
            respuesta, nuevo = conversar(estudiante, mensaje, contexto, inscripciones,
                                         {k: envolver(f) for k,f in OPERACIONES.items()},
                                         interpretar_consulta, simular,
                                         {k: envolver(f) for k,f in detalles.items()}, consultar_documento=consultar_documento)
            if contexto_simulacion is not None:
                nuevo = contexto_simulacion
        if sesion is not None:
            guardar_contexto(sesion, estudiante.pk, nuevo)
        if ejecutada:
            respuesta = generar_respuesta(mensaje, respuesta, nombres)
        return {'reply': respuesta, 'fuentes': fuentes} if incluir_fuentes else respuesta

"""Coordina el chat y persiste el contexto en la sesión autenticada."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto
from api.asistente.academico.proveedor_datos import inscripciones_activas
from api.simulaciones import responder_simulacion
from api.asistente.ia.operaciones import interpretar_simulacion, responder_reglamento
from api.asistente.academico.avisos import consultar_avisos, consultar_avisos_importantes, ResultadoAvisos, detalle_aviso
from api.asistente.conversacion.privacidad import consulta_ajena
from api.asistente.academico.consultas import consultar_asistencia, consultar_notas
from api.asistente.academico.resultados import consultar_promedio, consultar_evaluaciones, consultar_nota_necesaria
from api.asistente.academico.simulacion_contextual import resolver_simulacion, ramo_pendiente
from api.asistente.academico.consultas_detalle import OPERACIONES_DETALLE
from api.asistente.conversacion.contexto import cargar_contexto, guardar_contexto
from api.asistente.conversacion.flujo import conversar
from api.asistente.ia.interpretacion import interpretar_consulta
from api.asistente.ia.cliente import medir_solicitud, depurar_llm
from api.asistente.ia.generacion import generar_respuesta

OPERACIONES = {'NOTAS': consultar_notas, 'PROMEDIO': consultar_promedio,
               'ASISTENCIA': consultar_asistencia, 'EVALUACIONES': consultar_evaluaciones,
               'AVISOS': consultar_avisos}


def responder_chat(estudiante, mensaje, sesion=None, *, incluir_fuentes=False):
    with medir_solicitud():
        depurar_llm('consulta', pregunta=mensaje)
        contexto = cargar_contexto(sesion, estudiante.pk) if sesion is not None else {}
        inscripciones = inscripciones_activas(estudiante)
        ejecutada = False
        nombres = []
        tipo_generacion = None
        contexto_simulacion = None
        fuentes = []

        def consultar_documento(pregunta):
            nonlocal fuentes
            resultado = responder_reglamento(pregunta)
            fuentes = resultado['fuentes']
            return resultado['respuesta']

        def envolver(funcion):
            def consulta(seleccion, **kwargs):
                nonlocal ejecutada, nombres, tipo_generacion
                if funcion is consultar_evaluaciones:
                    fechas = bool(re.search(r'\b(?:fecha|fechas|cuando|que dia)\b', normalizar_texto(mensaje)))
                    respuesta = funcion(seleccion, incluir_fechas_pasadas=fechas)
                else:
                    respuesta = funcion(seleccion, **kwargs)
                tipo_generacion = "PROMEDIO" if funcion in (consultar_promedio, consultar_nota_necesaria) else "AVISOS" if funcion in (consultar_avisos, consultar_avisos_importantes) else None
                ejecutada = True
                nombres = [] if tipo_generacion == "AVISOS" else [i.seccion.asignatura.nombre for i in seleccion]
                return respuesta
            return consulta

        def simular(est, pregunta, datos=None):
            nonlocal ejecutada, nombres, contexto_simulacion, tipo_generacion
            if datos is None:
                datos = interpretar_simulacion(pregunta)
            datos, contexto_simulacion, error = resolver_simulacion(datos, contexto, inscripciones)
            if error:
                return error
            respuesta = responder_simulacion(est, pregunta, datos=datos)
            ejecutada = respuesta.startswith('Simulación de ')
            if ejecutada:
                nombres = [datos['asignatura']]
                tipo_generacion = 'SIMULACION'
            return respuesta

        detalle = None if consulta_ajena(mensaje) else detalle_aviso(mensaje, contexto, inscripciones)
        if detalle is not None:
            if sesion is not None:
                guardar_contexto(sesion, estudiante.pk, contexto)
            depurar_llm('respuesta_entregada', respuesta=detalle)
            return {'reply': detalle, 'fuentes': []} if incluir_fuentes else detalle
        ramo = ramo_pendiente(mensaje, contexto, inscripciones)
        if ramo is not None:
            respuesta = simular(estudiante, mensaje, {'asignatura': ramo.seccion.asignatura.nombre,
                                                     'notas': contexto['simulacion_pendiente']})
            nuevo = contexto_simulacion or {}
        else:
            detalles = OPERACIONES_DETALLE
            respuesta, nuevo = conversar(estudiante, mensaje, contexto, inscripciones,
                                         {k: envolver(f) for k,f in OPERACIONES.items()},
                                         interpretar_consulta, simular,
                                         {k: envolver(f) for k,f in detalles.items()}, consultar_documento=consultar_documento)
            if contexto_simulacion is not None:
                nuevo = contexto_simulacion
        if isinstance(respuesta, ResultadoAvisos):
            nuevo = {**nuevo, 'avisos_ids': [a['id'] for a in respuesta.registros]}
        if sesion is not None:
            guardar_contexto(sesion, estudiante.pk, nuevo)
        if ejecutada:
            # No mezclar promedios/requisitos de distintos ramos en un único texto libre.
            # La respuesta de Django ya separa correctamente los resultados por ramo.
            if tipo_generacion != 'PROMEDIO' or len(nombres) <= 1:
                respuesta = generar_respuesta(mensaje, respuesta, nombres, tipo=tipo_generacion)
        depurar_llm('respuesta_entregada', respuesta=respuesta)
        return {'reply': respuesta, 'fuentes': fuentes} if incluir_fuentes else respuesta

"""Consultas con distinción explícita entre requisitos y resultados."""
from django.utils import timezone
from api.calculos import calcular_notas
from api.asistente.academico.proveedor_datos import evaluaciones_y_notas
from api.asistente.academico.evaluaciones import describir_evaluaciones, describir_promedio, resumen_notas, resumen_pendientes
from api.asistente.respuestas import formato_nota, formato_porcentaje
from api.asistente.academico.hechos import ResultadoPromedio


def _unir(textos):
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_promedio(inscripciones, solo_necesaria=False):
    textos = []
    for i in inscripciones:
        resultado = calcular_notas(i)
        detalle = ''
        pendientes = ''
        if not solo_necesaria and 'error' not in resultado:
            evs, notas = evaluaciones_y_notas(i)
            ordinarias = [ev for ev in evs if ev.tipo != 'RECUPERACION']
            detalle = resumen_notas(ordinarias, notas)
            pendientes = resumen_pendientes(ordinarias, notas)
        nombre = i.seccion.asignatura.nombre
        texto = describir_promedio(nombre, resultado, solo_necesaria, detalle, pendientes)
        textos.append(ResultadoPromedio(texto, nombre, resultado, solo_necesaria, detalle, pendientes))
    return textos[0] if len(textos) == 1 else _unir(textos)


def consultar_nota_necesaria(inscripciones):
    return consultar_promedio(inscripciones, True)


def consultar_evaluaciones(inscripciones, incluir_fechas_pasadas=False):
    hoy = timezone.localdate()
    return _unir(describir_evaluaciones(i.seccion.asignatura.nombre, *evaluaciones_y_notas(i), hoy, formato_porcentaje,
                                         incluir_fechas_pasadas=incluir_fechas_pasadas) for i in inscripciones)

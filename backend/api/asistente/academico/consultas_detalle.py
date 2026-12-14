"""Consultas específicas sobre inscripciones previamente autorizadas."""
from functools import partial
from api.asistencia_calculos import calcular_asistencia
from api.asistente.academico.proveedor_datos import registros_asistencia
from api.asistente.academico.resultados import consultar_nota_necesaria
from api.asistente.academico.diagnostico import consultar_diagnostico_enfocado
from api.asistente.academico.detalles import asistencia_detallada, faltas_registradas


def _unir(textos):
    return '\n\n'.join(textos) or 'No encontré asignaturas inscritas.'


def consultar_proyeccion(inscripciones, detalle):
    return _unir(asistencia_detallada(i.seccion.asignatura.nombre, calcular_asistencia(i), detalle) for i in inscripciones)


def consultar_faltas(inscripciones):
    textos = []
    for ins in inscripciones:
        # No inferir que no hay faltas solo porque no se exige asistencia mínima.
        realizadas, estados = registros_asistencia(ins)
        presentes = estados.pop('PRESENTE', 0)
        ausentes = estados.pop('AUSENTE', 0)
        justificadas = estados.pop('JUSTIFICADA', 0)
        textos.append(faltas_registradas(ins.seccion.asignatura.nombre, realizadas,
                      presentes, ausentes, justificadas, sum(estados.values()), ins.seccion.requiere_asistencia))
    return _unir(textos)


OPERACIONES_DETALLE = {
    ('DIAGNOSTICO', 'RECOMENDACION'): partial(consultar_diagnostico_enfocado, detalle='RECOMENDACION'),
    ('DIAGNOSTICO', 'RIESGO'): partial(consultar_diagnostico_enfocado, detalle='RIESGO'),
    ('PROMEDIO', 'NOTA_NECESARIA'): consultar_nota_necesaria,
    ('ASISTENCIA', 'FALTAS'): consultar_faltas,
    ('ASISTENCIA', 'MARGEN'): partial(consultar_proyeccion, detalle='MARGEN'),
    ('ASISTENCIA', 'PROYECCION'): partial(consultar_proyeccion, detalle='PROYECCION'),
}

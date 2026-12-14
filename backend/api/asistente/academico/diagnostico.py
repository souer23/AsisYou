"""Diagnóstico combinado: utiliza cálculos existentes, sin inferir aprobación definitiva."""
from api.asistente.respuestas import formato_nota, formato_porcentaje


def describir_diagnostico(nombre, notas, asistencia):
    partes = [f'Diagnóstico académico de {nombre}.']
    estado_notas = 'desconocido'
    estado_asistencia = 'desconocido'
    if 'error' in notas:
        partes.append(f'No puedo determinar el estado de las calificaciones: {notas["error"]}')
    else:
        if notas['nota_final'] is not None:
            partes.append(f'Tu nota final es {formato_nota(notas["nota_final"])}.')
        elif notas['promedio_actual'] is not None:
            partes.append(f'Tu promedio actual es {formato_nota(notas["promedio_actual"])}.')
        else:
            partes.append('Aún no tienes calificaciones registradas.')
        partes.append(f'La nota mínima final exigida es {formato_nota(notas["nota_minima"])}.')
        if notas['nota_final'] is not None:
            estado_notas = 'cumplido' if notas['aprueba_por_notas'] else 'imposible'
            partes.append('Cumples el requisito de calificaciones.' if notas['aprueba_por_notas'] else 'No cumples el requisito de calificaciones.')
        elif notas['alcanzable'] is False:
            estado_notas = 'imposible'
            partes.append('No alcanzarías la nota mínima final, incluso obteniendo un 7,0 en las evaluaciones pendientes.')
        elif notas['nota_necesaria'] is not None:
            estado_notas = 'posible'
            partes.append(f'Necesitas promediar al menos {formato_nota(notas["nota_necesaria"])} en las evaluaciones sin nota, que juntas valen el {formato_porcentaje(notas["peso_pendiente"])}% de tu nota final.')
    if 'error' in asistencia:
        partes.append(f'No puedo determinar el estado de la asistencia: {asistencia["error"]}')
    elif not asistencia['requiere_asistencia']:
        estado_asistencia = 'cumplido'
        partes.append('En esta sección no se exige un porcentaje mínimo de asistencia.')
    elif asistencia['clases_realizadas'] + asistencia['clases_restantes'] == 0:
        partes.append('No hay clases realizadas ni programadas para evaluar el requisito de asistencia.')
    else:
        realizadas = asistencia['clases_realizadas']
        restantes = asistencia['clases_restantes']
        necesarias = asistencia['clases_necesarias']
        if realizadas and asistencia['porcentaje_actual'] is not None:
            partes.append(f'Has asistido a {asistencia["clases_presentes"]} de las {realizadas} clases realizadas: tu asistencia actual es {formato_porcentaje(asistencia["porcentaje_actual"])}%.')
        else:
            partes.append('Todavía no hay clases realizadas.')
        partes.append(f'El mínimo de asistencia exigido es {formato_porcentaje(asistencia["asistencia_minima"])}%. Quedan {restantes} clases programadas.')
        if not asistencia['alcanzable']:
            estado_asistencia = 'imposible'
            partes.append('No alcanzarías el mínimo de asistencia incluso asistiendo a todas las clases restantes.')
        elif necesarias == 0:
            estado_asistencia = 'cumplido'
            partes.append('Ya tienes suficientes asistencias para cumplir el mínimo con las clases programadas actualmente.')
        elif necesarias == restantes:
            estado_asistencia = 'sin_margen'
            partes.append('Necesitas asistir a todas las clases restantes para cumplir el mínimo de asistencia.')
        else:
            estado_asistencia = 'posible'
            partes.append(f'Necesitas asistir al menos a {necesarias} de las {restantes} clases restantes para cumplir el mínimo de asistencia.')
    if 'imposible' in (estado_notas, estado_asistencia):
        conclusion = 'Con los registros y reglas actuales, no puedes cumplir al menos uno de los requisitos evaluados; consulta a Coordinación de Carrera si existe alguna alternativa.'
    elif 'desconocido' in (estado_notas, estado_asistencia):
        conclusion = 'Falta información para evaluar ambos requisitos; verifica los registros con Coordinación de Carrera.'
    elif estado_asistencia == 'sin_margen':
        conclusion = 'Prioriza asistir a todas las clases restantes y cumple las condiciones de calificaciones indicadas.'
    elif estado_notas == 'cumplido' and estado_asistencia == 'cumplido':
        conclusion = 'Cumples los requisitos de calificaciones y asistencia evaluados.'
    elif estado_notas == 'cumplido' and estado_asistencia == 'posible':
        conclusion = 'Prioriza cumplir las asistencias restantes exigidas.'
    elif estado_notas == 'posible' and estado_asistencia == 'cumplido':
        conclusion = 'Prioriza las evaluaciones pendientes para alcanzar la nota mínima.'
    else:
        conclusion = 'Todavía puedes cumplir los requisitos evaluados; procura alcanzar la nota necesaria si tienes evaluaciones pendientes y mantener la asistencia exigida.'
    partes.append('Recomendación: ' + conclusion)
    partes.append('Esto no garantiza la aprobación del ramo; también pueden existir otras condiciones académicas.')
    return '\n'.join(partes)


def consultar_diagnostico(inscripciones):
    from api.calculos import calcular_notas
    from api.asistencia_calculos import calcular_asistencia
    inscripciones = list(inscripciones)
    # Resumen breve por ramo cuando se consulta el conjunto, sin repetir todos los cálculos.
    describir = (lambda n, notas, asistencia: describir_diagnostico_enfocado(n, notas, asistencia, 'RIESGO')) if len(inscripciones) > 1 else describir_diagnostico
    return '\n\n'.join(describir(i.seccion.asignatura.nombre, calcular_notas(i), calcular_asistencia(i))
                        for i in inscripciones) or 'No encontré asignaturas inscritas.'


def describir_diagnostico_enfocado(nombre, notas, asistencia, detalle):
    completo = describir_diagnostico(nombre, notas, asistencia)
    lineas = completo.splitlines()
    recomendacion = next(l for l in lineas if l.startswith('Recomendación: '))
    if detalle == 'RECOMENDACION':
        return f'En {nombre}: {recomendacion} Esto no garantiza la aprobación del ramo; también pueden existir otras condiciones académicas.'
    # El riesgo no equivale a una predicción probabilística; resume las condiciones pendientes.
    riesgo = []
    if 'error' in notas:
        riesgo.append('faltan datos de calificaciones')
    elif notas.get('nota_final') is not None:
        riesgo.append('cumples el requisito de calificaciones' if notas.get('aprueba_por_notas') else 'no cumples el requisito de calificaciones')
    elif notas.get('alcanzable') is False:
        riesgo.append('no alcanzarías la nota mínima final')
    else:
        riesgo.append('todavía tienes calificaciones pendientes')
    if 'error' in asistencia:
        riesgo.append('faltan registros de asistencia')
    elif not asistencia.get('requiere_asistencia'):
        riesgo.append('no se exige un porcentaje mínimo de asistencia')
    elif not asistencia.get('clases_realizadas', 0) and not asistencia.get('clases_restantes', 0):
        riesgo.append('no hay clases realizadas ni programadas')
    elif not asistencia.get('alcanzable'):
        riesgo.append('no alcanzarías el mínimo de asistencia')
    elif asistencia.get('clases_necesarias') == asistencia.get('clases_restantes') and asistencia.get('clases_restantes', 0) > 0:
        riesgo.append('necesitas asistir a todas las clases restantes')
    elif asistencia.get('clases_necesarias') == 0:
        riesgo.append('ya tienes suficientes asistencias')
    else:
        riesgo.append('todavía necesitas cumplir el requisito de asistencia')
    return f'En {nombre}: ' + '; '.join(riesgo) + '. ' + recomendacion + ' Esto no garantiza la aprobación del ramo; también pueden existir otras condiciones académicas.'


def consultar_diagnostico_enfocado(inscripciones, detalle):
    from api.calculos import calcular_notas
    from api.asistencia_calculos import calcular_asistencia
    return '\n\n'.join(describir_diagnostico_enfocado(i.seccion.asignatura.nombre, calcular_notas(i), calcular_asistencia(i), detalle)
                       for i in inscripciones) or 'No encontré asignaturas inscritas.'

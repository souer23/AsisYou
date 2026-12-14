"""Subtipos de consulta y presentación de resultados calculados por Django."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto
from api.asistente.respuestas import formato_nota, formato_porcentaje

DETALLES = {'PROMEDIO': {'NOTA_NECESARIA'}, 'ASISTENCIA': {'FALTAS', 'MARGEN', 'PROYECCION'}, 'DIAGNOSTICO': {'RECOMENDACION', 'RIESGO'}}


def detectar_detalle(mensaje, intencion):
    t = normalizar_texto(mensaje)
    if intencion == 'PROMEDIO' and re.search(r'\b(?:que nota necesito|que promedio necesito|cuanto necesito|que nota debo sacar)\b', t):
        return 'NOTA_NECESARIA'
    if intencion == 'DIAGNOSTICO':
        if re.search(r'\b(?:priorizar|recomiendas|recomendacion|que (?:debo|deberia|puedo) hacer)\b', t):
            return 'RECOMENDACION'
        if re.search(r'\b(?:riesgo|reprobar algun ramo)\b', t):
            return 'RIESGO'
    if intencion == 'ASISTENCIA':
        if re.search(r'\b(?:puedo faltar|si falto (?:a )?(?:una|otra) clase|faltas me quedan|faltas permitidas)\b', t):
            return 'MARGEN'
        if re.search(r'\b(?:si asisto a todas|si voy a todas|si asisto a todo|si voy a todo)\b', t):
            return 'PROYECCION'
        if re.search(r'\b(?:falte|he faltado|cuantas faltas tengo|cuantas veces falte|muchas faltas|cuantas inasistencias|cuantas faltas|cuantas veces falte)\b', t):
            return 'FALTAS'
    return None


def nota_necesaria(nombre, r):
    if 'error' in r:
        return f'En {nombre}: {r["error"]}'
    if r['nota_final'] is not None:
        return f'En {nombre} ya tienes todas las notas registradas. Tu nota final es {formato_nota(r["nota_final"])}.'
    if r['alcanzable'] is False:
        return f'En {nombre} no alcanzarías la nota mínima, incluso obteniendo un 7,0 en lo pendiente.'
    if r['nota_necesaria'] is None:
        return f'No pude determinar la nota necesaria en {nombre}.'
    return (f'Para alcanzar la nota mínima en {nombre}, necesitas promediar al menos '
            f'{formato_nota(r["nota_necesaria"])} en las evaluaciones pendientes '
            f'(representan el {formato_porcentaje(r["peso_pendiente"])}% de la nota final).')


def asistencia_detallada(nombre, r, detalle):
    if 'error' in r:
        return f'En {nombre}: {r["error"]}'
    if not r['requiere_asistencia']:
        return f'En {nombre} no se exige un porcentaje mínimo de asistencia.'
    if r['clases_realizadas'] + r['clases_restantes'] == 0:
        return f'En {nombre} no hay clases contabilizadas ni programadas para hacer esa proyección.'
    if detalle == 'PROYECCION':
        return (f'Si asistes a todas las clases restantes de {nombre}, terminarías con un '
                f'{formato_porcentaje(r["porcentaje_maximo"])}% de asistencia. '
                f'El mínimo exigido es {formato_porcentaje(r["asistencia_minima"])}%.')
    if not r['alcanzable']:
        return f'En {nombre} ya no alcanzarías el mínimo de asistencia, incluso si asistes a todas las clases restantes.'
    restantes = r['clases_restantes']
    margen = restantes - r['clases_necesarias']
    if not restantes:
        return f'En {nombre} ya no quedan clases programadas.'
    if margen == 0:
        return f'En {nombre} no puedes faltar a ninguna de las {restantes} clases restantes si quieres cumplir el mínimo de asistencia.'
    return f'En {nombre} puedes faltar como máximo a {margen} de las {restantes} clases restantes para cumplir el mínimo de asistencia.'


def faltas_registradas(nombre, realizadas, presentes, ausentes, justificadas, otros, requiere_minimo):
    registrados = presentes + ausentes + justificadas + otros
    if realizadas == 0:
        texto = f'En {nombre} todavía no hay clases realizadas registradas.'
    elif registrados == 0:
        texto = f'En {nombre} hay {realizadas} clases realizadas, pero no encontré registros de tu asistencia.'
    else:
        aus = 'ausencia' if ausentes == 1 else 'ausencias'
        jus = 'ausencia justificada' if justificadas == 1 else 'ausencias justificadas'
        texto = (f'En {nombre} hay {ausentes} {aus} y {justificadas} {jus} registradas a tu nombre '
                 f'en {realizadas} clases realizadas.')
        if registrados != realizadas or otros:
            texto += ' Los registros están incompletos o contienen estados no reconocidos; no puedo determinar todas tus faltas con certeza.'
    if not requiere_minimo:
        texto += ' Este ramo no exige un porcentaje mínimo de asistencia.'
    return texto

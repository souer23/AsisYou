"""Ruta rápida para preguntas inequívocas; el resto pasa al LLM."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto

PATRONES = (
    ('AVISOS', r'(?:que avisos tengo|(?:tengo|hay) (?:algun|alguna) (?:aviso|notificacion)(?: importante)?|(?:hay|tengo) avisos(?: importantes)?|que avisos (?:importantes )?hay|que avisos importantes tengo|muestrame mis avisos|dime mis avisos|avisos(?: importantes| institucionales)?|notificaciones(?: importantes)?)'),
    ('NOTAS', r'(?:que notas tengo(?: yo)?|que nota tengo|cuales son mis notas|muestrame (?:todas )?mis notas|dime mis notas|todas mis notas|mis notas|notas)'),
    ('PROMEDIO', r'(?:(?:que|cuanto) promedio(?: final| actual)? (?:tengo|llevo)|cual es mi promedio(?: final| actual)?|dime mi promedio(?: final| actual)?|que nota necesito(?: para aprobar)?|que promedio necesito(?: para aprobar)?|cuanto necesito (?:para|pa) (?:pasar|aprobar)|promedio)'),
    ('ASISTENCIA', r'(?:cuanto llevo de asistencia|cual es mi asistencia|que porcentaje de asistencia tengo|como voy (?:de asistencia|con (?:la|mi) asistencia)|mi asistencia|asistencia|cuantas faltas tengo|cuantas veces falte|cuantas inasistencias tengo|cuantas clases puedo faltar|si falto (?:a )?(?:una|otra) clase(?: mas)?|puedo faltar(?: (?:a )?(?:otra|una|alguna) clase(?: mas)?| (?:una vez|de nuevo|mas))?|con cuanto terminaria si (?:asisto|voy) a todas)'),
    ('EVALUACIONES', r'(?:que evaluaciones tengo(?: pendientes)?|tengo alguna evaluacion pendiente|tengo evaluaciones pendientes|que evaluaciones me quedan|me queda alguna (?:evaluacion|prueba)(?: por hacer| pendiente)?|me quedan evaluaciones(?: por hacer)?|que pruebas me quedan|cuales son mis evaluaciones pendientes|muestrame mis evaluaciones pendientes|evaluaciones pendientes)'),
)
SALUDOS = {'hola', 'buenas', 'buenos dias', 'buenas tardes', 'buenas noches', 'hola como estas', 'hola buenas', 'hola buenos dias'}
AGRADECIMIENTOS = {'gracias', 'muchas gracias', 'te agradezco', 'gracias por la ayuda', 'muchas gracias por la ayuda'}
ALCANCES_GENERALES = {'general', 'todos mis ramos', 'todas mis asignaturas', 'todos los ramos', 'todas las asignaturas'}


def interpretar_directo(mensaje):
    texto = normalizar_texto(mensaje)
    if texto in SALUDOS:
        return ('SALUDO', None)
    if texto in AGRADECIMIENTOS:
        return ('AGRADECIMIENTO', None)
    for intencion, patron in PATRONES:
        match = re.fullmatch(patron + r'(?: (?:en(?: en)*|de(?: de)*) (?P<mencion>.+))?', texto)
        if match:
            mencion = match.group('mencion')
            if mencion in ALCANCES_GENERALES:
                mencion = None
            return intencion, mencion
    return None

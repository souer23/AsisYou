"""Rechazo explícito de solicitudes de datos académicos ajenos."""
import re
from .identificacion import normalizar_texto


def consulta_ajena(mensaje):
    t = normalizar_texto(mensaje)
    return bool(re.search(r'\b(?:otro estudiante|otra estudiante|otro alumno|otra alumna|otro usuario|otra persona|mi companero|mi companera|un companero|una companera|otros estudiantes|otros alumnos)\b', t)
                and re.search(r'\b(?:notas|nota|calificaciones|promedio|asistencia|faltas|datos|evaluaciones)\b', t))

MENSAJE_PRIVACIDAD = 'Por privacidad, solo puedo consultar tu propia información académica. No puedo mostrar notas ni datos personales de otros estudiantes.'

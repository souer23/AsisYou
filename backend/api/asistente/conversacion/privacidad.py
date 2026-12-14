"""Rechazo explícito de solicitudes de datos académicos ajenos."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto


def consulta_ajena(mensaje):
    t = normalizar_texto(mensaje)
    # Verbo en tercera persona + sujeto: no consultar identidades ni registros ajenos.
    if re.search(r'\b(?:que|cuales|cuantas|cuanto|cual) (?:notas|nota|calificaciones|promedio|asistencia|faltas|evaluaciones) (?:tiene|lleva|tuvo|obtuvo)\b', t):
        return True
    return bool(re.search(r'\b(?:otro estudiante|otra estudiante|otro alumno|otra alumna|otro usuario|otra persona|mi companero|mi companera|un companero|una companera|otros estudiantes|otros alumnos)\b', t)
                and re.search(r'\b(?:notas|nota|calificaciones|promedio|asistencia|faltas|datos|evaluaciones)\b', t))

MENSAJE_PRIVACIDAD = 'Por privacidad, solo puedo consultar tu propia información académica. No puedo mostrar notas ni datos personales de otros estudiantes.'

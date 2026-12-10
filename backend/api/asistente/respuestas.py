"""Formato de datos y mensajes del asistente."""
from decimal import Decimal, ROUND_HALF_UP


def formato_nota(valor):
    return str(Decimal(str(valor)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)).replace('.', ',')


def formato_porcentaje(valor):
    return format(Decimal(str(valor)).normalize(), 'f').replace('.', ',')


def saludar(nombre):
    return f'¡Hola, {nombre or "estudiante"}! Soy AsisYou, tu asistente académico. ¿En qué puedo ayudarte hoy?'


def fuera_de_alcance():
    return ('Puedo ayudarte con tus notas, promedios, asistencia, evaluaciones pendientes y simulaciones. '
            '¿Qué información académica necesitas consultar?')

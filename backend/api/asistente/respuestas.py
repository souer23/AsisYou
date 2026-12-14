"""Formato de datos y mensajes del asistente."""
from decimal import Decimal, ROUND_HALF_UP


def formato_nota(valor):
    return str(Decimal(str(valor)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)).replace('.', ',')


def formato_porcentaje(valor):
    return format(Decimal(str(valor)).normalize(), 'f').replace('.', ',')


def saludar(nombre):
    saludo = f'¡Hola, {nombre}!' if nombre else '¡Hola!'
    return f'{saludo} ¿En qué te puedo ayudar hoy?'


def fuera_de_alcance():
    return ('Puedo ayudarte con tus notas, promedios, asistencia, evaluaciones pendientes, simulaciones, avisos y reglamentos. '
            '¿Qué información académica necesitas consultar?')

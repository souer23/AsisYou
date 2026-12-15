"""Interacciones breves del usuario autenticado, sin llamar al modelo."""
from api.asistente.conversacion.identificacion import normalizar_texto

_IDENTIDAD = {'como me llamo', 'cual es mi nombre', 'sabes como me llamo',
              'sabes mi nombre', 'me puedes decir mi nombre', 'dime mi nombre',
              'cual es mi nombre completo', 'quien soy', 'como se llama mi usuario'}
_DESPEDIDAS = {'chao', 'chau', 'adios', 'hasta luego', 'nos vemos', 'hasta pronto',
                'hasta manana', 'que estes bien', 'que te vaya bien', 'bye'}
_PREFIJOS = {'', 'ya ', 'gracias ', 'muchas gracias ', 'ya gracias ', 'ok ',
             'ok gracias ', 'bueno ', 'bueno gracias ', 'listo gracias '}
_SALUDOS = {'hola buenas tardes', 'hola buenas noches', 'holaa', 'hola que tal',
            'hola como vas', 'hola como te va', 'como estas', 'como vas', 'que tal',
            'como te va', 'buen dia', 'hola buen dia', 'buenas como estas'}


def responder_cortesia(usuario, mensaje, contexto):
    """Retorna None para cualquier consulta que no sea inequívocamente social."""
    texto = normalizar_texto(mensaje)
    nombre = getattr(usuario, 'first_name', '') or ''
    if texto in _IDENTIDAD:
        getter = getattr(usuario, 'get_full_name', None)
        completo = (getter().strip() if callable(getter) else nombre.strip())
        return ((f'Te llamas {completo}, según tu perfil estudiantil.' if completo else
                 'Tu perfil no tiene un nombre registrado.'), contexto)
    if any(texto == prefijo + despedida for prefijo in _PREFIJOS for despedida in _DESPEDIDAS):
        return (f'¡Hasta luego{", " + nombre if nombre else ""}! Que te vaya muy bien con tus estudios.', {})
    if texto in _SALUDOS:
        if texto in {'como estas', 'como vas', 'que tal', 'como te va'}:
            return ('¡Todo bien! ¿En qué puedo ayudarte con tus estudios?', contexto)
        return (f'¡Hola{", " + nombre if nombre else ""}! ¿En qué puedo ayudarte?', contexto)
    return None

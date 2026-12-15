"""Cortesía de ruta rápida; las expresiones ambiguas pasan al intérprete."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto

_IDENTIDAD = {'como me llamo', 'cual es mi nombre', 'sabes como me llamo',
              'sabes mi nombre', 'me puedes decir mi nombre', 'dime mi nombre',
              'cual es mi nombre completo', 'quien soy', 'como se llama mi usuario'}
# Gramática de expresiones sociales, no un catálogo de oraciones completas.
_SALUDO = r'(?:hol+a+|buenas(?: tardes| noches)?|buenos dias|buen dia)'
_ESTADO = r'(?:como estas|como vas|que tal|como te va|como andas)'
_GRACIAS = r'(?:(?:muchas |muchisimas )?gracias(?: por (?:todo|la ayuda|tu ayuda|ayudarme|responder))?|te agradezco)'
_DESPEDIDA = r'(?:chao+|chau+|adios+|hasta (?:luego|pronto|manana)|nos vemos|que (?:estes bien|te vaya bien)|bye)'
_SOCIAL = re.compile(r'(?:' + '|'.join((_SALUDO, _ESTADO, _GRACIAS, _DESPEDIDA, r'ya|ok|bueno|listo|vale|entendido')) + r')(?: |$)')


def respuesta_social(usuario, intencion, contexto):
    nombre = getattr(usuario, 'first_name', '') or ''
    trato = ', ' + nombre if nombre else ''
    if intencion == 'DESPEDIDA':
        return f'¡Hasta luego{trato}! Que te vaya muy bien con tus estudios.', {}
    if intencion == 'AGRADECIMIENTO':
        return f'¡De nada{trato}! Si necesitas algo más, aquí estoy.', contexto
    if intencion == 'ESTADO':
        return '¡Todo bien! ¿En qué puedo ayudarte con tus estudios?', contexto
    if intencion == 'SALUDO':
        return f'¡Hola{trato}! ¿En qué puedo ayudarte?', contexto
    return None


def responder_cortesia(usuario, mensaje, contexto):
    """La frase completa debe estar formada por expresiones sociales conocidas."""
    texto = normalizar_texto(mensaje)
    if texto in _IDENTIDAD:
        getter = getattr(usuario, 'get_full_name', None)
        completo = (getter().strip() if callable(getter) else getattr(usuario, 'first_name', '').strip())
        return ((f'Te llamas {completo}, según tu perfil estudiantil.' if completo else
                 'Tu perfil no tiene un nombre registrado.'), contexto)
    resto = texto
    clases = set()
    while resto:
        m = _SOCIAL.match(resto)
        if not m:
            return None
        pieza = m.group().strip()
        for tipo, patron in [('DESPEDIDA', _DESPEDIDA), ('AGRADECIMIENTO', _GRACIAS),
                             ('ESTADO', _ESTADO), ('SALUDO', _SALUDO)]:
            if re.fullmatch(patron, pieza):
                clases.add(tipo)
        resto = resto[m.end():]
    for tipo in ('DESPEDIDA', 'AGRADECIMIENTO', 'ESTADO', 'SALUDO'):
        if tipo in clases:
            return respuesta_social(usuario, tipo, contexto)
    return None

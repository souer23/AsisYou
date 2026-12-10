"""Resolución de referencias académicas sobre inscripciones autorizadas."""
import re
import unicodedata
from dataclasses import dataclass
from rapidfuzz.distance import DamerauLevenshtein


def normalizar_texto(texto):
    texto = unicodedata.normalize('NFKD', str(texto or ''))
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', texto.casefold()))


@dataclass
class Coincidencia:
    estado: str
    opciones: list


def _nombre(ins):
    return normalizar_texto(ins.seccion.asignatura.nombre)


def _codigo(ins):
    return normalizar_texto(ins.seccion.asignatura.codigo)


def resolver_asignatura(mencion, inscripciones):
    """Recibe el fragmento de asignatura, nunca la pregunta completa.

    Los umbrales son iniciales y conservadores; un resultado aproximado
    no es una autorización. Las inscripciones deben venir del usuario.
    """
    consulta = normalizar_texto(mencion)
    opciones = list(inscripciones)
    if not consulta:
        return Coincidencia('sin_mencion', [])
    exactas = [i for i in opciones if consulta in (
        _nombre(i), _codigo(i),
        f'{_nombre(i)} seccion {normalizar_texto(i.seccion.nombre_seccion)}',
        f'{_codigo(i)} seccion {normalizar_texto(i.seccion.nombre_seccion)}',
    )]
    if exactas:
        return Coincidencia('resuelta' if len(exactas) == 1 else 'ambigua', exactas)
    parciales = [i for i in opciones if len(consulta) >= 4 and
                 f' {consulta} ' in f' {_nombre(i)} ']
    if parciales:
        return Coincidencia('resuelta' if len(parciales) == 1 else 'ambigua', parciales)
    # Un código o número de nivel no se corrige automáticamente.
    if len(consulta) < 4 or any(c.isdigit() for c in consulta):
        return Coincidencia('no_encontrada', [])
    ranking = sorted(
        [(DamerauLevenshtein.normalized_similarity(consulta, _nombre(i)) * 100, i)
         for i in opciones], key=lambda par: par[0], reverse=True)
    if not ranking or ranking[0][0] < 70:
        return Coincidencia('no_encontrada', [])
    mejor = ranking[0][0]
    cercanas = [i for p, i in ranking if p >= 70 and mejor - p < 10]
    if len(cercanas) > 1:
        return Coincidencia('ambigua', cercanas[:5])
    # Incluso las coincidencias altas requieren confirmación si no son exactas.
    # Todavía no hay memoria para responder solamente «sí».
    return Coincidencia('sugerencia', [ranking[0][1]])


def etiqueta(ins):
    a = ins.seccion.asignatura
    return f'{a.nombre} ({a.codigo}, sección {ins.seccion.nombre_seccion})'


def mensaje_coincidencia(resultado):
    if resultado.estado == 'no_encontrada':
        return 'No encontré esa asignatura entre tus inscripciones activas. Revisa su nombre o código en el portal.'
    if resultado.estado == 'sugerencia':
        return f'¿Te refieres a {etiqueta(resultado.opciones[0])}? Repite la pregunta usando ese nombre o código.'
    if resultado.estado == 'ambigua':
        opciones = '; '.join(etiqueta(i) for i in resultado.opciones)
        return f'Encontré varias coincidencias: {opciones}. ¿Cuál quieres consultar? Repite la pregunta indicando la asignatura y, si corresponde, la sección.'
    return '¿Qué asignatura quieres consultar? Indica su nombre o código, o pide todas tus asignaturas.'

"""Resolución de referencias académicas sobre inscripciones autorizadas."""
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from rapidfuzz.distance import DamerauLevenshtein


UMBRAL_SUGERENCIA = 70
UMBRAL_AUTOMATICO = 85
MARGEN_MINIMO = 10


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


def _niveles(texto):
    return tuple(p for p in texto.split() if re.fullmatch(r'[ivxlcdm]+|\d+', p))


def _error_menor(consulta, nombre):
    """Corrige una edición en una palabra larga o diferencias de plural."""
    palabras, oficiales = consulta.split(), nombre.split()
    if len(palabras) != len(oficiales):
        return False
    diferencias = [(a, b) for a, b in zip(palabras, oficiales) if a != b]
    if not diferencias:
        return False
    if all(min(len(a), len(b)) >= 4 and (a + 's' == b or b + 's' == a)
           for a, b in diferencias):
        return True
    return (len(diferencias) == 1 and min(map(len, diferencias[0])) >= 4
            and DamerauLevenshtein.distance(*diferencias[0]) == 1)


def resolver_asignatura(mencion, inscripciones):
    """Identifica una asignatura únicamente entre inscripciones autorizadas."""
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
    # No corregir códigos ni niveles explícitos a otros números o niveles.
    if len(consulta) < 4 or any(c.isdigit() for c in consulta):
        return Coincidencia('no_encontrada', [])
    ranking = sorted(
        [(DamerauLevenshtein.normalized_similarity(consulta, _nombre(i)) * 100, i)
         for i in opciones if _niveles(consulta) == _niveles(_nombre(i))],
        key=lambda par: par[0], reverse=True)
    if not ranking or ranking[0][0] < UMBRAL_SUGERENCIA:
        return Coincidencia('no_encontrada', [])
    mejor, candidato = ranking[0]
    cercanas = [i for p, i in ranking
                if p >= UMBRAL_SUGERENCIA and mejor - p < MARGEN_MINIMO]
    if len(cercanas) > 1:
        return Coincidencia('ambigua', cercanas[:5])
    margen = mejor - ranking[1][0] if len(ranking) > 1 else 100
    if (mejor >= UMBRAL_AUTOMATICO and margen >= MARGEN_MINIMO
            and _error_menor(consulta, _nombre(candidato))):
        return Coincidencia('resuelta', [candidato])
    return Coincidencia('sugerencia', [candidato])


def etiqueta(ins):
    a = ins.seccion.asignatura
    return f'{a.nombre} ({a.codigo}, sección {ins.seccion.nombre_seccion})'


def mensaje_coincidencia(resultado):
    if resultado.estado == 'no_encontrada':
        return 'No encontré ese ramo entre tus asignaturas inscritas. ¿Puedes revisar su nombre?'
    if resultado.estado == 'sugerencia':
        nombre = resultado.opciones[0].seccion.asignatura.nombre
        return f'¿Te refieres a {nombre}? Por ahora, repite tu pregunta con ese nombre.'
    if resultado.estado == 'ambigua':
        nombres = Counter(_nombre(i) for i in resultado.opciones)
        opciones = [etiqueta(i) if nombres[_nombre(i)] > 1 else i.seccion.asignatura.nombre
                    for i in resultado.opciones]
        texto = ', '.join(opciones[:-1]) + ' o ' + opciones[-1] if len(opciones) > 1 else opciones[0]
        return f'¿Te refieres a {texto}? Repite tu pregunta indicando cuál quieres consultar.'
    return '¿Qué asignatura quieres consultar? También puedes pedirme todas tus asignaturas.'

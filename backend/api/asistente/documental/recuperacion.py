"""Recuperación léxica normalizada, sin dependencias de Django ni del LLM."""
import re
import math
from collections import Counter
from api.asistente.conversacion.identificacion import normalizar_texto

STOP = set("de la el los las un una unos unas y o en por para con sin del al que como cual cuales cuanto cuantos cuanta cuantas es son hay se me mi mis tu tus sobre segun puede pueden puedo tengo tiene cuando donde quien quienquiera dime sabes quiero saber necesito hacer hago hacer debo podria podria cual queria buenas hola reglamento normativa documento universidad utm".split())
GRUPOS = (
    ('falta','ausencia','inasistencia','ausente','faltar','falto','falte','faltare','inasistir'),
    ('prueba','evaluacion','examen','control'),
    ('justificar','justificacion','justificada','justifico'),
    ('enfermedad','enfermo','medico','medica'),
    ('tramite','procedimiento','solicitud','solicitar','solicito','pido'),
    ('nota','calificacion'),
    ('plazo','fecha','dias'),
)

def _raiz(p):
    # Normalización ligera de plurales, sin pretender ser un lematizador.
    if len(p) > 5 and p.endswith('ciones'):
        return p[:-2]
    if len(p) > 4 and p.endswith('s'):
        return p[:-1]
    return p

ALIAS = {_raiz(p): grupo[0] for grupo in GRUPOS for p in grupo}

def terminos(texto):
    normalizado = normalizar_texto(texto)
    normalizado = re.sub(r'\bno (?:puedo|pude|podre|podria|puede|podra) (?:asistir|rendir|ir|presentarme|presentarse)\b', 'inasistencia', normalizado)
    return {ALIAS.get(_raiz(p), _raiz(p)) for p in normalizado.split()
            if len(p) >= 3 and p not in STOP and not p.isdigit()}


def consulta_documental_explicita(mensaje):
    t = normalizar_texto(mensaje)
    # Preguntas procedimentales sobre faltar a una evaluación, no la asistencia personal.
    if re.search(r'\b(?:que pasa si|que hago si|que debo hacer si)\b', t) and re.search(r'\b(?:falto|falte|faltar|faltare|no (?:puedo|pude|podre|podria) (?:asistir|rendir|ir|presentarme))\b', t) and re.search(r'\b(?:prueba|evaluacion|examen|control)\b', t):
        return True
    return bool(re.search(r'\b(?:segun (?:el|la) (?:reglamento|normativa)|que (?:dice|establece) (?:el|la) (?:reglamento|normativa)|como (?:justifico|justificar|solicito|solicitar|tramito|tramitar))\b', t))


def ordenar_fragmentos(pregunta, fragmentos, limite=3):
    consulta = terminos(pregunta)
    if not consulta or limite <= 0:
        return []
    candidatos = [(f, terminos(f.contenido), terminos(f.documento.titulo)) for f in fragmentos]
    n = len(candidatos)
    frecuencia = Counter(t for _, cuerpo, _ in candidatos for t in cuerpo)
    puntuados = []
    for f, cuerpo, titulo in candidatos:
        comunes = consulta & cuerpo
        if not comunes:
            continue  # Nunca seleccionar un fragmento únicamente por su título.
        peso = sum(math.log(1 + (n + 1)/(frecuencia[t]+1)) for t in comunes)
        peso += 0.25 * len(consulta & titulo)
        puntuados.append((peso, len(comunes), f))
    puntuados.sort(key=lambda item: (-item[0], -item[1], item[2].documento.titulo, item[2].orden))
    return [f for _, _, f in puntuados[:limite]]

"""Referencias ordinales a evaluaciones ordinarias, en el orden fecha/id."""
import re
from api.asistente.conversacion.identificacion import normalizar_texto
_ORD = {'primer':1,'primera':1,'primero':1,'segunda':2,'segundo':2,'tercer':3,'tercera':3,'tercero':3,
        'cuarta':4,'cuarto':4,'quinta':5,'quinto':5,'sexta':6,'sexto':6,'septima':7,'septimo':7}


def posicion_evaluacion(texto):
    t = normalizar_texto(texto)
    m = re.fullmatch(r'(?:la |el )?(' + '|'.join(_ORD) + r') (?:nota|evaluacion)', t)
    if m:
        return _ORD[m[1]]
    m = re.fullmatch(r'(?:la |el )?(?:nota|evaluacion) numero (\d{1,2})', t)
    return int(m[1]) if m else None


def ordinales_mencionados(texto):
    t = normalizar_texto(texto)
    patron = r'\b(?:(?:' + '|'.join(_ORD) + r') (?:nota|evaluacion)|(?:nota|evaluacion) numero \d{1,2})\b'
    return [posicion_evaluacion(m.group()) for m in re.finditer(patron, t)]


def seleccionar_evaluacion(nombre, evaluaciones, normalizar):
    """La lista llega ordenada por fecha e ID y excluye recuperaciones."""
    ordinal = posicion_evaluacion(nombre)
    if ordinal is not None:
        return [evaluaciones[ordinal-1]] if 1 <= ordinal <= len(evaluaciones) else []
    buscada = normalizar(nombre)
    return ([e for e in evaluaciones if normalizar(e.nombre) == buscada]
            or [e for e in evaluaciones if buscada in normalizar(e.nombre)])

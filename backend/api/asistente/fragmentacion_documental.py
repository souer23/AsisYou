"""Fragmentación textual independiente de Django y del formato PDF.

Mantiene artículos completos cuando caben en el tamaño objetivo. Los bloques
largos se separan preferentemente por oraciones; el corte por palabras es
el último recurso para textos sin límites de oración utilizables.
"""
import re


def fragmentar_texto(texto, tamano=600, solape=100):
    if tamano <= 0 or not 0 <= solape < tamano:
        raise ValueError('El solape debe ser menor que el tamaño.')
    # Los títulos numerados y las marcas de página son límites naturales.
    bloques = re.split(r'(?m)(?=^[ \t]*(?:\[Página \d+\]|\d+\.[ \t]+[A-ZÁÉÍÓÚÑ]|(?:Artículo|ARTÍCULO|Art\.)[ \t]+\d+))', texto)
    salida = []
    for bloque in bloques:
        limpio = ' '.join(bloque.split())
        if not limpio:
            continue
        if len(limpio) <= tamano:
            salida.append(limpio)
            continue
        oraciones = re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])', limpio)
        actual = []
        for oracion in oraciones:
            if len(oracion) > tamano:
                if actual:
                    salida.append(' '.join(actual))
                    actual = []
                inicio = 0
                while inicio < len(oracion):
                    fin = min(inicio + tamano, len(oracion))
                    if fin < len(oracion):
                        corte = oracion.rfind(' ', inicio, fin + 1)
                        if corte > inicio + solape:
                            fin = corte
                    salida.append(oracion[inicio:fin].strip())
                    if fin == len(oracion):
                        break
                    nuevo = max(inicio + 1, fin - solape)
                    limite = oracion.find(' ', nuevo, fin)
                    inicio = limite + 1 if limite >= 0 else nuevo
                continue
            if actual and len(' '.join(actual + [oracion])) > tamano:
                salida.append(' '.join(actual))
                # Solapar solo oraciones completas, si caben junto a la nueva.
                ultima = actual[-1]
                actual = [ultima] if len(ultima) <= solape and len(ultima) + 1 + len(oracion) <= tamano else []
            actual.append(oracion)
        if actual:
            salida.append(' '.join(actual))
    return [f for f in salida if f]

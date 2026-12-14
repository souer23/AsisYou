"""Adaptador documental PostgreSQL del prototipo AsisYou."""
from .models import FragmentoDocumento
from .asistente.documental.recuperacion import terminos, ordenar_fragmentos


def extraer_palabras_clave(pregunta):
    return sorted(terminos(pregunta))


def buscar_fragmentos_reglamento(pregunta, limite=3):
    # El corpus de demostración es pequeño. Para un corpus institucional grande,
    # sustituir este acceso por búsqueda indexada o un recuperador semántico.
    fragmentos = FragmentoDocumento.objects.select_related('documento').filter(documento__estado='ACTIVO')
    return ordenar_fragmentos(pregunta, fragmentos, limite)


def formatear_contexto_reglamentos(fragmentos):
    return '\n\n---\n\n'.join(
        f'[Fuente {idx}: {f.documento.titulo} | Fragmento #{f.orden}]\n{f.contenido}'
        for idx, f in enumerate(fragmentos, 1))

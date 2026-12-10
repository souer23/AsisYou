import re
from django.db.models import Q
from .models import FragmentoDocumento

STOPWORDS = {
    "de", "la", "el", "los", "las", "un", "una", "unos", "unas",
    "y", "o", "en", "por", "para", "con", "sin", "del", "al",
    "que", "qué", "como", "cómo", "cual", "cuál", "cuanto", "cuánto",
    "es", "son", "hay", "se", "me", "mi", "mis", "tu", "tus",
    "sobre", "segun", "según", "puede", "pueden", "tengo", "tiene",
    "cual", "cuáles", "cuales", "cuando", "cuándo", "donde", "dónde",
}


def extraer_palabras_clave(pregunta: str) -> list[str]:
    palabras = re.findall(r"[a-zA-Z0-9áéíóúÁÉÍÓÚñÑ]+", pregunta.lower())
    return [p for p in palabras if len(p) >= 3 and p not in STOPWORDS]


def buscar_fragmentos_reglamento(pregunta: str, limite: int = 3) -> list[FragmentoDocumento]:
    palabras = extraer_palabras_clave(pregunta)
    if not palabras:
        return []

    consulta_q = Q()
    for palabra in palabras:
        consulta_q |= Q(contenido__icontains=palabra) | Q(documento__titulo__icontains=palabra)

    candidatos = list(
        FragmentoDocumento.objects.select_related("documento")
        .filter(documento__estado="ACTIVO")
        .filter(consulta_q)
        .distinct()
    )

    candidatos.sort(
        key=lambda frag: sum(
            1
            for p in palabras
            if p in frag.contenido.lower() or p in frag.documento.titulo.lower()
        ),
        reverse=True,
    )
    return candidatos[:limite]


def formatear_contexto_reglamentos(fragmentos: list[FragmentoDocumento]) -> str:
    if not fragmentos:
        return ""

    bloques = []
    for frag in fragmentos:
        bloques.append(
            f"[Documento: {frag.documento.titulo} | Fragmento #{frag.orden}]\n{frag.contenido}"
        )
    return "\n\n---\n\n".join(bloques)

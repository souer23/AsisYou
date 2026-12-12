import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from .rag import buscar_fragmentos_reglamento, formatear_contexto_reglamentos

MODELO = "qwen3:4b-instruct"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

INTENCIONES = {
    "NOTAS",
    "PROMEDIO",
    "ASISTENCIA",
    "SIMULACION",
    "REGLAMENTO",
    "OTRA",
}


def _llamar_ollama(mensajes: list[dict], *, formato_json: bool = False, temperatura: float = 0.0, max_tokens: int = 250, timeout: int = 45) -> str | None:
    datos = {
        "model": MODELO,
        "messages": mensajes,
        "stream": False,
        "options": {
            "temperature": temperatura,
            "num_predict": max_tokens,
        },
    }
    if formato_json:
        datos["format"] = "json"

    solicitud = Request(
        OLLAMA_URL,
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(solicitud, timeout=timeout) as respuesta:
            contenido = json.load(respuesta)
        return contenido["message"]["content"]
    except (URLError, TimeoutError, ValueError, KeyError, AttributeError):
        return None


def interpretar_simulacion(mensaje):
    instrucciones = """
    Eres un extractor de información para AsisYou.

    Tu tarea es analizar preguntas de estudiantes sobre
    notas hipotéticas.

    Extrae:
    - asignatura: nombre de la asignatura mencionada.
    - notas: lista de evaluaciones y notas hipotéticas.

    Devuelve solamente un objeto JSON con esta estructura:

    {
      "asignatura": "Bases de Datos",
      "notas": [
        {"evaluacion": "Proyecto", "nota": "7.0"}
      ]
    }

    Reglas:
    - No calcules promedios.
    - No inventes notas ni evaluaciones.
    - Si no se menciona asignatura, utiliza null.
    - Si no se especifica una evaluación, devuelve notas [].
    - Una pregunta puede mencionar varias evaluaciones.
    - Usa punto decimal en las notas.
    """

    texto = _llamar_ollama(
        [
            {"role": "system", "content": instrucciones},
            {"role": "user", "content": mensaje},
        ],
        formato_json=True,
        temperatura=0,
        max_tokens=180,
        timeout=45,
    )
    if not texto:
        return None

    try:
        resultado = json.loads(texto)
        if not isinstance(resultado, dict):
            return None
        if not isinstance(resultado.get("notas"), list):
            return None
        return resultado
    except ValueError:
        return None


def detectar_intencion(mensaje):
    instrucciones = """
    Eres el clasificador de preguntas de AsisYou,
    un asistente universitario.

    Clasifica la pregunta en una sola categoría:

    NOTAS: consultar calificaciones individuales.
    PROMEDIO: consultar promedios, aprobación o notas necesarias, sin proponer notas hipotéticas.
    ASISTENCIA: asistencia, faltas o clases restantes.
    SIMULACION: el estudiante propone una o más notas hipotéticas para evaluaciones, como "si me saco un 7 en el proyecto, ¿apruebo?".
    REGLAMENTO: consultas sobre reglamentos, normativas, porcentajes mínimos, justificaciones, plazos, trámites o beneficios.
    OTRA: cualquier consulta diferente.

    Responde exclusivamente con un objeto JSON:
    {"intencion": "CATEGORIA"}

    No inventes información académica.
    """

    texto = _llamar_ollama(
        [
            {"role": "system", "content": instrucciones},
            {"role": "user", "content": mensaje},
        ],
        formato_json=True,
        temperatura=0,
        max_tokens=50,
        timeout=30,
    )
    if not texto:
        return None

    try:
        resultado = json.loads(texto)
        intencion = resultado.get("intencion", "").upper()
        if intencion in INTENCIONES:
            return intencion
    except ValueError:
        pass

    return None


def responder_reglamento(mensaje: str, limite_fragmentos: int = 3) -> dict:
    fragmentos = buscar_fragmentos_reglamento(mensaje, limite=limite_fragmentos)
    contexto = formatear_contexto_reglamentos(fragmentos)

    if not contexto:
        return {
            "respuesta": "No encontré información relevante en los documentos institucionales cargados para responder esa consulta.",
            "fuentes": [],
        }

    instrucciones = f"""
    Eres AsisYou, asistente académico de la Universidad Tecnológica del Maule (UTM).
    Responde únicamente usando la información del CONTEXTO INSTITUCIONAL entregado.
    Si el contexto no contiene el dato exacto, dilo con claridad y no inventes normas, porcentajes ni plazos.
    Responde en español, de forma clara y directa.

    CONTEXTO INSTITUCIONAL:
    {contexto}
    """

    respuesta = _llamar_ollama(
        [
            {"role": "system", "content": instrucciones},
            {"role": "user", "content": mensaje},
        ],
        formato_json=False,
        temperatura=0.2,
        max_tokens=300,
        timeout=45,
    )

    fuentes = [
        {"documento": frag.documento.titulo, "fragmento": frag.orden}
        for frag in fragmentos
    ]

    if not respuesta:
        return {
            "respuesta": "No pude generar la respuesta en este momento por un problema con el servicio del modelo.",
            "fuentes": fuentes,
        }

    return {
        "respuesta": respuesta.strip(),
        "fuentes": fuentes,
    }

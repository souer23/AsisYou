"""Parámetros operativos de AsisYou. No contiene secretos ni reglas de una sección."""
import os

MODELO = os.getenv('ASISYOU_LLM_MODEL', 'qwen3:4b-instruct')
OLLAMA_URL = os.getenv('ASISYOU_OLLAMA_URL', 'http://127.0.0.1:11434/api/chat')
KEEP_ALIVE = os.getenv('ASISYOU_LLM_KEEP_ALIVE', '30m')

def entero(nombre, defecto, minimo=1, maximo=None):
    try:
        valor = int(os.getenv(nombre, str(defecto)))
    except ValueError:
        valor = defecto
    valor = max(minimo, valor)
    return min(valor, maximo) if maximo is not None else valor

def activo(nombre, defecto=True):
    return os.getenv(nombre, str(defecto)).lower() == 'true'

def institucion():
    return os.getenv('ASISYOU_INSTITUCION', 'Universidad Tecnológica del Maule (UTM)')

"""Crea únicamente el .env raíz de Compose. No toca backend/.env."""
from pathlib import Path
from secrets import token_hex
import os

raiz = Path(__file__).resolve().parent.parent
if not (raiz / 'compose.yaml').is_file():
    raise SystemExit('Copia los archivos de Docker a la raíz de AsisYou primero.')
ruta = raiz / '.env'
contenido = f'''DB_NAME=asisyou_db
DB_USER=asisyou_user
DB_PASSWORD={token_hex(24)}
DJANGO_SECRET_KEY={token_hex(32)}
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
HTTP_BIND=127.0.0.1
HTTP_PORT=8080
ASISYOU_LLM_MODEL=qwen3:4b-instruct
OLLAMA_IMAGE=ollama/ollama:0.40.22
'''
try:
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(contenido)
except FileExistsError:
    print('Ya existe .env en la raíz; no se modificó. Verifica su configuración antes de iniciar Compose.')
else:
    print('Creado .env en la raíz con secretos aleatorios. No subirlo a GitHub.')

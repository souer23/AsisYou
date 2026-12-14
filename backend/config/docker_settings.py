"""Configuración del contenedor de demostración; no altera el entorno local."""
from .settings import *  # noqa: F403,F401

STATIC_URL = '/static/'
# El proxy conserva Host, incluido el puerto; las peticiones son del mismo origen.
# HTTP solo para demo local o acceso a través de túnel SSH. Para producción, HTTPS.

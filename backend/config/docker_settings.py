"""Configuración Docker: HTTPS público opcional, HTTP local por defecto."""
import os
from .settings import *  # noqa: F403,F401

STATIC_URL = '/static/'
PUBLIC_HTTPS = os.environ.get('DJANGO_PUBLIC_HTTPS', 'false').lower() == 'true'
if PUBLIC_HTTPS:
    # El proxy público sobrescribe la cabecera; el puerto Docker queda en loopback.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    CSRF_COOKIE_SAMESITE = 'Lax'
    # Nginx del host realiza la redirección; el healthcheck interno usa HTTP.
    SECURE_SSL_REDIRECT = False

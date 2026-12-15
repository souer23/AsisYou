from django.urls import path
from .views import chat, perfil_demo
from .auth_views import obtener_csrf, iniciar_sesion, sesion_actual, cerrar_sesion

from .documentos_portal import listar_documentos, ver_documento
from .registro import registrar

urlpatterns = [
    path('documentos/', listar_documentos, name='documentos_listar'),
    path('documentos/<int:documento_id>/pdf/', ver_documento, name='documentos_pdf'),
    path('chat/', chat, name='chat'),
    path('perfil/', perfil_demo, name='perfil_demo'),
    path('auth/csrf/', obtener_csrf, name='auth_csrf'),
    path('auth/login/', iniciar_sesion, name='auth_login'),
    path('auth/register/', registrar, name='auth_register'),
    path('auth/me/', sesion_actual, name='auth_me'),
    path('auth/logout/', cerrar_sesion, name='auth_logout'),
]

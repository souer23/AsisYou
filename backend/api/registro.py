"""Alta de cuentas sin atribución de identidad académica ni permisos."""
import json
import os
import re
import unicodedata
from django.contrib.auth import get_user_model, login
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError, RequestDataTooBig
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from .auth_views import info_usuario


def nombre_valido(valor):
    return (1 <= len(valor) <= 80 and any(c.isalpha() for c in valor)
            and all(c.isalpha() or unicodedata.category(c).startswith('M')
                    or c in " '-’" for c in valor))


@never_cache
@require_POST
@csrf_protect
def registrar(request):
    if os.environ.get('ASISYOU_ALLOW_REGISTRATION', 'true').lower() != 'true':
        return JsonResponse({'error': 'El registro de cuentas está cerrado.'}, status=403)
    if request.user.is_authenticated:
        return JsonResponse({'error': 'Cierra sesión antes de registrar otra cuenta.'}, status=409)
    try:
        cuerpo = request.body
        if len(cuerpo) > 8192:
            return JsonResponse({'error': 'Solicitud demasiado extensa.'}, status=413)
        datos = json.loads(cuerpo)
    except RequestDataTooBig:
        return JsonResponse({'error': 'Solicitud demasiado extensa.'}, status=413)
    except (ValueError, TypeError, UnicodeDecodeError):
        return JsonResponse({'error': 'Solicitud inválida.'}, status=400)
    campos = {'first_name', 'last_name', 'username', 'password', 'confirm_password'}
    if not isinstance(datos, dict) or set(datos) != campos or not all(isinstance(v, str) for v in datos.values()):
        return JsonResponse({'error': 'Completa únicamente los campos del registro.'}, status=400)
    nombre = unicodedata.normalize('NFC', datos['first_name'].strip())
    apellido = unicodedata.normalize('NFC', datos['last_name'].strip())
    username = datos['username'].strip().lower()
    password = datos['password']
    if not nombre_valido(nombre) or not nombre_valido(apellido):
        return JsonResponse({'error': 'Indica un nombre y apellido válidos (máximo 80 caracteres cada uno).'}, status=400)
    if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,29}', username):
        return JsonResponse({'error': 'Usuario: 3 a 30 caracteres, letras sin tildes, números, punto, guion o guion bajo.'}, status=400)
    if password != datos['confirm_password'] or len(password) > 128:
        return JsonResponse({'error': 'Las contraseñas deben coincidir y tener como máximo 128 caracteres.'}, status=400)
    Usuario = get_user_model()
    usuario = Usuario(username=username, first_name=nombre, last_name=apellido,
                      is_active=True, is_staff=False, is_superuser=False)
    try:
        validate_password(password, user=usuario)
    except ValidationError as error:
        return JsonResponse({'error': ' '.join(error.messages)}, status=400)
    # Se crea solo User: nunca Estudiante, Inscripcion ni una relación a otro usuario.
    try:
        with transaction.atomic():
            if Usuario.objects.filter(username__iexact=username).exists():
                return JsonResponse({'error': 'Ese nombre de usuario no está disponible.'}, status=409)
            usuario.set_password(password)
            usuario.save(force_insert=True)
    except IntegrityError:
        return JsonResponse({'error': 'Ese nombre de usuario no está disponible.'}, status=409)
    login(request, usuario, backend='django.contrib.auth.backends.ModelBackend')
    return JsonResponse({'user': info_usuario(usuario), 'csrfToken': get_token(request)}, status=201)

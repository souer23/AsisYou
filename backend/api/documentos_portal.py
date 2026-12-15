"""Consulta autenticada de los PDF institucionales activos."""
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models import DocumentoInstitucional, Estudiante


def ruta_pdf(documento):
    """Solo archivos PDF de la carpeta institucional; nunca rutas arbitrarias."""
    try:
        base = Path(settings.BASE_DIR).resolve()
        carpeta = (base / 'reglamentos_pdf').resolve()
        ruta = (base / documento.ruta_archivo.replace('\\', '/')).resolve()
        if ruta.is_relative_to(carpeta) and ruta.suffix.lower() == '.pdf' and ruta.is_file():
            return ruta
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def estudiante_autorizado(request):
    return Estudiante.objects.filter(usuario=request.user).exists()


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def listar_documentos(request):
    if not estudiante_autorizado(request):
        return Response({'error': 'No tienes un perfil estudiantil asociado.'}, status=403)
    documentos = DocumentoInstitucional.objects.filter(estado='ACTIVO').order_by('titulo', 'pk')
    respuesta = Response({'documentos': [
        {'id': d.pk, 'titulo': d.titulo, 'tipo': d.get_tipo_display(),
         'fecha_actualizacion': d.fecha_actualizacion.isoformat(),
         'disponible': ruta_pdf(d) is not None}
        for d in documentos
    ]})
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def ver_documento(request, documento_id):
    if not estudiante_autorizado(request):
        return Response({'error': 'No tienes un perfil estudiantil asociado.'}, status=403)
    documento = DocumentoInstitucional.objects.filter(pk=documento_id, estado='ACTIVO').first()
    ruta = ruta_pdf(documento) if documento else None
    if ruta is None:
        raise Http404('Documento no disponible.')
    try:
        archivo = ruta.open('rb')
    except OSError:
        raise Http404('Documento no disponible.')
    respuesta = FileResponse(archivo, content_type='application/pdf', as_attachment=False, filename=ruta.name)
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta

"""Datos ficticios de avisos, sin alterar notas, clases ni credenciales."""
from django.core.management.base import BaseCommand
from django.db import transaction
from api.models import Aviso, Seccion

class Command(BaseCommand):
    help = 'Carga avisos ficticios de la UTM (idempotente).'

    @transaction.atomic
    def handle(self, *args, **options):
        avisos = [
            (None, 'Revisión de información académica', 'Coordinación de Carrera', 'ALTA',
             'Revisa tus notas y registros de asistencia en el portal. Si detectas una inconsistencia, comunícate con tu docente o con la Coordinación de Carrera.'),
            (None, 'Orientación sobre solicitudes académicas', 'Secretaría Académica', 'MEDIA',
             'Las solicitudes de certificados y trámites académicos se realizan por los canales institucionales. Consulta el procedimiento disponible en el portal.'),
            (None, 'Seminario de tecnología e innovación', 'Dirección de Vinculación con el Medio', 'BAJA',
             'Se invita a la comunidad estudiantil a participar en actividades de divulgación tecnológica. La participación es voluntaria y los detalles se informarán por los canales institucionales.'),
        ]
        for seccion in Seccion.objects.filter(asignatura__codigo='BDD101', periodo='2026-2'):
            avisos.append((seccion, 'Recordatorio de revisión del proyecto', 'Docente de Bases de Datos', 'ALTA',
                          'Revisa el estado de la calificación de tu proyecto en el portal. Si aún no se publica, espera la comunicación del docente. Este aviso no modifica la fecha de entrega.'))
        for seccion, titulo, remitente, prioridad, contenido in avisos:
            Aviso.objects.get_or_create(seccion=seccion, titulo=titulo, defaults={
                'remitente': remitente, 'prioridad': prioridad, 'contenido': contenido, 'estado':'PUBLICADO'})
        self.stdout.write(self.style.SUCCESS(f'{len(avisos)} avisos de demostración verificados.'))

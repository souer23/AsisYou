"""Ajusta solo el calendario ficticio conocido para la defensa de diciembre de 2026."""
from datetime import date, time
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from api.models import Aviso, Clase, Evaluacion, Inscripcion, Nota, Seccion

EVALUACIONES = {
    'BDD101': [('Proyecto', date(2026, 10, 23), date(2026, 12, 18)),
               ('Examen final', date(2026, 10, 30), date(2026, 12, 22))],
    'ING101': [('Actividad 2', date(2026, 10, 28), date(2026, 12, 21))],
}
CLASES = [(date(2026, 10, d), date(2026, 12, n)) for d, n in zip((20,23,26,29), (15,17,21,22))]


class Command(BaseCommand):
    help = 'Actualiza las fechas del escenario ficticio de Camila; por defecto solo verifica.'

    def add_arguments(self, parser):
        parser.add_argument('--aplicar', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        cambios = []
        secciones = {}
        for codigo, datos in EVALUACIONES.items():
            candidatas = list(Seccion.objects.filter(asignatura__codigo=codigo, nombre_seccion='001', periodo='2026-2', inscripcion__estudiante__usuario__username='alumno_demo', inscripcion__estado='Activa').distinct())
            if len(candidatas) != 1:
                raise CommandError(f'No se identificó una única sección ficticia {codigo}. No se aplicaron cambios.')
            seccion = secciones[codigo] = candidatas[0]
            if Inscripcion.objects.filter(seccion=seccion).exclude(estudiante__usuario__username='alumno_demo').exists():
                raise CommandError(f'{codigo} tiene otros inscritos: se conserva el calendario.')
            for nombre, anterior, nueva in datos:
                filas = list(Evaluacion.objects.select_for_update().filter(seccion=seccion, nombre=nombre))
                if len(filas) != 1 or filas[0].fecha not in (anterior, nueva):
                    raise CommandError(f'Fecha inesperada para {codigo} / {nombre}.')
                ev = filas[0]
                if ev.fecha == anterior:
                    if Nota.objects.filter(evaluacion=ev).exists():
                        raise CommandError(f'{codigo} / {nombre} ya tiene calificación; se conserva la fecha.')
                    cambios.append((ev, 'fecha', nueva))
        bases = secciones['BDD101']
        for anterior, nueva in CLASES:
            filas = list(Clase.objects.select_for_update().filter(seccion=bases, fecha__in=[anterior, nueva], hora_inicio=time(10)))
            if len(filas) != 1 or filas[0].estado != 'PROGRAMADA' or filas[0].asistencia_set.exists():
                raise CommandError(f'Clase de prueba inesperada entre {anterior} y {nueva}.')
            if filas[0].fecha == anterior:
                cambios.append((filas[0], 'fecha', nueva))
        # Solo el aviso antiguo identificado, no todos los avisos de prioridad alta.
        for aviso in Aviso.objects.select_for_update().filter(seccion=bases, titulo='Recordatorio del proyecto', contenido='El proyecto se entrega el 23 de octubre.', estado='PUBLICADO'):
            cambios.append((aviso, 'estado', 'ARCHIVADO'))
        for aviso in Aviso.objects.select_for_update().filter(seccion=bases, titulo='Recordatorio de revisión del proyecto', contenido='Revisa el estado de la calificación de tu proyecto en el portal. Si aún no se publica, espera la comunicación del docente. Este aviso no modifica la fecha de entrega.'):
            cambios.append((aviso, 'contenido', 'Consulta la fecha de entrega del proyecto en Evaluaciones. Si ya lo entregaste, espera la publicación de la calificación por el docente.'))
        for obj, campo, valor in cambios:
            self.stdout.write(f'{obj.__class__.__name__} #{obj.pk}: {campo}: {getattr(obj, campo)} -> {valor}')
        if options['aplicar']:
            for obj, campo, valor in cambios:
                setattr(obj, campo, valor)
                obj.save(update_fields=[campo])
        self.stdout.write(self.style.SUCCESS(f'{len(cambios)} cambios {"aplicados" if options["aplicar"] else "propuestos (sin guardar)"}. Notas, ponderaciones, asistencia y credenciales intactas.'))

"""Carga aditiva de estudiantes ficticios UTM para la defensa de diciembre de 2026."""
from datetime import date, time, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from api.models import Carrera, Estudiante, Asignatura, Seccion, Inscripcion, Evaluacion, Nota, Clase, Asistencia, Aviso

D = Decimal
PERIODO = '2026-2'
# Nombre, matrícula, asignaturas y notas en orden cronológico, asistencias presentes.
ALUMNOS = (
    ('diego_demo', 'Diego', 'Morales', 'UTM2026002', {
        'BDD101': (('6.2', '5.8', None, None), 9),
        'ING101': (('5.4', None), 0),
        'PRO201': (('4.8', '5.6', '6.0'), 8),
        'SEG201': ((None, None), 0),
    }),
    ('valentina_demo', 'Valentina', 'Fuentes', 'UTM2026003', {
        'BDD101': (('2.0', '2.5', None, None), 3),
        'RED201': (('5.5', '4.8', None), 6),
        'GES201': (('5.0', None), 7),
        'SEG201': ((None, None), 0),
        'SIS201': (('1.0', '1.5', None), 8),
    }),
    ('matias_demo', 'Matías', 'Vargas', 'UTM2026004', {
        'ING101': (('4.4', None), 0),
        'PRO201': (('2.5', '3.0', '3.5'), 6),
        'RED201': (('3.0', '3.2', None), 4),
        'SEG201': ((None, None), 0),
        'SIS201': (('6.0', '5.5', None), 7),
        'TEL201': (('6.0', '6.5', '6.0'), 8),
    }),
)
# Nuevas secciones, reglas y evaluaciones. No cambian las secciones de Camila.
CURSOS = {
    'PRO201': ('Programación Web', '75', [
        ('Prueba 1', 'PRUEBA', date(2026, 11, 13), '30'),
        ('Proyecto', 'TRABAJO', date(2026, 11, 27), '40'),
        ('Prueba 2', 'PRUEBA', date(2026, 12, 11), '30'),
    ], False, 'Revisión de notas de Programación Web', 'Revisa tus calificaciones publicadas. Si encuentras una inconsistencia, comunícate con el docente.', 'MEDIA'),
    'RED201': ('Redes de Computadores', '70', [
        ('Prueba 1', 'PRUEBA', date(2026, 11, 13), '30'),
        ('Laboratorio', 'TRABAJO', date(2026, 12, 4), '30'),
        ('Proyecto de redes', 'TRABAJO', date(2026, 12, 21), '40'),
    ], True, 'Entrega del proyecto de redes', 'El proyecto de redes está programado para el 21 de diciembre de 2026. Revisa la ponderación en Evaluaciones.', 'ALTA'),
    'GES201': ('Gestión de Proyectos', '80', [
        ('Informe', 'TRABAJO', date(2026, 11, 27), '40'),
        ('Presentación final', 'TRABAJO', date(2026, 12, 22), '60'),
    ], True, 'Presentación final de Gestión', 'La presentación final está programada para el 22 de diciembre de 2026. Consulta las instrucciones del docente.', 'ALTA'),
    'SEG201': ('Seguridad Informática', '75', [
        ('Laboratorio de seguridad', 'TRABAJO', date(2026, 12, 17), '40'),
        ('Evaluación integradora', 'PRUEBA', date(2026, 12, 22), '60'),
    ], True, 'Inicio del módulo de seguridad', 'Las actividades del módulo intensivo comienzan el 16 de diciembre. Revisa las evaluaciones programadas.', 'MEDIA'),
    'SIS201': ('Sistemas Operativos', '70', [
        ('Prueba 1', 'PRUEBA', date(2026, 11, 13), '40'),
        ('Laboratorio', 'TRABAJO', date(2026, 12, 4), '40'),
        ('Informe final', 'TRABAJO', date(2026, 12, 22), '20'),
    ], True, 'Informe final de Sistemas Operativos', 'El informe final está programado para el 22 de diciembre de 2026 y vale el 20% de la nota final.', 'ALTA'),
    'TEL201': ('Fundamentos de Telecomunicaciones', '85', [
        ('Prueba 1', 'PRUEBA', date(2026, 11, 13), '30'),
        ('Laboratorio', 'TRABAJO', date(2026, 11, 27), '40'),
        ('Prueba 2', 'PRUEBA', date(2026, 12, 11), '30'),
    ], False, 'Cierre de Telecomunicaciones', 'Las evaluaciones del módulo están publicadas. Revisa las calificaciones en el portal.', 'MEDIA'),
}


def unico(modelo, **filtro):
    filas = list(modelo.objects.filter(**filtro)[:2])
    if len(filas) != 1:
        raise CommandError(f'Se esperaba un registro de {modelo.__name__}: {filtro}.')
    return filas[0]


def crear_o_verificar(modelo, filtro, valores):
    filas = list(modelo.objects.filter(**filtro)[:2])
    if len(filas) > 1:
        raise CommandError(f'Registros duplicados de {modelo.__name__}: {filtro}.')
    if not filas:
        obj = modelo(**filtro, **valores)
        obj.full_clean()
        obj.save()
        return obj
    obj = filas[0]
    for campo, esperado in valores.items():
        if getattr(obj, campo) != esperado:
            raise CommandError(f'Conflicto en {modelo.__name__} #{obj.pk}, campo {campo}. No se sobrescribirá.')
    return obj


class Command(BaseCommand):
    help = 'Prepara tres estudiantes ficticios adicionales; sin --aplicar revierte toda la transacción.'

    def add_arguments(self, parser):
        parser.add_argument('--aplicar', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        Usuario = get_user_model()
        camila = unico(Estudiante, usuario__username='alumno_demo')
        carrera = camila.carrera
        if carrera.codigo != 'INF':
            raise CommandError('La carrera de Camila no coincide con el escenario original INF.')
        carrera_redes = crear_o_verificar(Carrera, {'codigo':'IRT'}, {'nombre':'Ingeniería en Redes y Telecomunicaciones'})
        secciones = {}
        for codigo, esperadas in {
            'BDD101': [('Prueba 1', date(2026, 10, 1), '25'), ('Prueba 2', date(2026, 10, 9), '25'), ('Proyecto', date(2026, 12, 18), '30'), ('Examen final', date(2026, 12, 22), '20')],
            'ING101': [('Actividad 1', date(2026, 10, 8), '50'), ('Actividad 2', date(2026, 12, 21), '50')],
        }.items():
            ins = unico(Inscripcion, estudiante=camila, seccion__asignatura__codigo=codigo, seccion__periodo=PERIODO, seccion__nombre_seccion='001', estado='Activa')
            sec = secciones[codigo] = ins.seccion
            actuales = list(Evaluacion.objects.filter(seccion=sec).order_by('fecha', 'pk').values_list('nombre', 'fecha', 'ponderacion'))
            if actuales != [(n, f, D(p)) for n, f, p in esperadas]:
                raise CommandError(f'Calendario inesperado en {codigo}. Ejecuta primero actualizar_escenario_demo --aplicar si aún no está actualizado. No se alterará Camila.')
        bases = secciones['BDD101']
        realizadas = list(Clase.objects.filter(seccion=bases, estado='REALIZADA').order_by('fecha', 'hora_inicio', 'pk'))
        futuras = list(Clase.objects.filter(seccion=bases, estado='PROGRAMADA').order_by('fecha', 'hora_inicio', 'pk').values_list('fecha', flat=True))
        if len(realizadas) != 10 or futuras != [date(2026, 12, d) for d in (15,17,21,22)]:
            raise CommandError('Calendario de clases de Camila distinto al escenario esperado. No se aplicaron cambios.')
        renombrar = []
        for codigo, (nombre, minimo, evaluaciones, futuras, titulo, mensaje, prioridad) in CURSOS.items():
            if sum(D(p) for _,_,_,p in evaluaciones) != 100:
                raise CommandError(f'Ponderaciones inválidas en {codigo}.')
            asig = crear_o_verificar(Asignatura, {'codigo': codigo}, {'nombre': nombre})
            # Reconocer las secciones ficticias v2 y conservar su clave primaria.
            antiguas = list(Seccion.objects.select_for_update().filter(asignatura=asig, nombre_seccion='DEMO', periodo=PERIODO)[:2])
            normales = list(Seccion.objects.select_for_update().filter(asignatura=asig, nombre_seccion='001', periodo=PERIODO)[:2])
            if len(antiguas) > 1 or len(normales) > 1 or (antiguas and normales):
                raise CommandError(f'Secciones incompatibles en {codigo}; no se renombrará ni fusionará nada.')
            if antiguas:
                esperados = {u for u, _, _, _, inscs in ALUMNOS if codigo in inscs}
                existentes = set(Inscripcion.objects.filter(seccion=antiguas[0]).values_list('estudiante__usuario__username', flat=True))
                if existentes - esperados:
                    raise CommandError(f'La sección DEMO de {codigo} contiene otros estudiantes; se conserva.')
            elif normales:
                esperados = {u for u, _, _, _, inscs in ALUMNOS if codigo in inscs}
                existentes = set(Inscripcion.objects.filter(seccion=normales[0]).values_list('estudiante__usuario__username', flat=True))
                if existentes - esperados:
                    raise CommandError(f'La sección 001 de {codigo} contiene otros estudiantes; se conserva.')
            sec = crear_o_verificar(Seccion, {'asignatura': asig, 'nombre_seccion': 'DEMO' if antiguas else '001', 'periodo': PERIODO}, {'modalidad':'Presencial','nota_minima':D('4.0'),'requiere_asistencia':True,'asistencia_minima':D(minimo),'tipo_examen':'SIN_EXAMEN','ponderacion_examen':None,'promedio_min_recuperacion':None})
            secciones[codigo] = sec
            if antiguas:
                renombrar.append(sec)
            for n, tipo, fecha, peso in evaluaciones:
                crear_o_verificar(Evaluacion, {'seccion':sec,'nombre':n}, {'tipo':tipo,'fecha':fecha,'ponderacion':D(peso)})
            if Evaluacion.objects.filter(seccion=sec).count() != len(evaluaciones):
                raise CommandError(f'Evaluaciones adicionales inesperadas en {codigo}.')
            fechas = [] if codigo == 'SEG201' else [(date(2026,11,10)+timedelta(days=i*4),'REALIZADA') for i in range(8)]
            if futuras:
                fechas += [(date(2026,12,d),'PROGRAMADA') for d in ((16,17,18,22) if codigo == 'SEG201' else (17,18,21,22))]
            hora = {'PRO201': 14, 'RED201': 16, 'GES201': 12, 'SEG201': 8, 'SIS201': 18, 'TEL201': 10}[codigo]
            for fecha, estado in fechas:
                crear_o_verificar(Clase, {'seccion':sec,'fecha':fecha,'hora_inicio':time(hora)}, {'hora_fin':time(hora+1,30),'modalidad':'Presencial','estado':estado})
            if Clase.objects.filter(seccion=sec).count() != len(fechas):
                raise CommandError(f'Clases adicionales inesperadas en {codigo}.')
            crear_o_verificar(Aviso, {'seccion':sec,'titulo':titulo}, {'contenido':mensaje,'remitente':f'Docente de {nombre}','prioridad':prioridad,'estado':'PUBLICADO'})
        for username, nombre, apellido, matricula, inscripciones in ALUMNOS:
            email = f'{username}@utm.test'
            usuario, creado = Usuario.objects.get_or_create(username=username, defaults={'first_name':nombre,'last_name':apellido,'email':email,'is_active':True,'is_staff':False,'is_superuser':False})
            if creado:
                usuario.set_unusable_password()
                usuario.save(update_fields=['password'])
            elif (usuario.first_name,usuario.last_name,usuario.email,usuario.is_active,usuario.is_staff,usuario.is_superuser) != (nombre,apellido,email,True,False,False):
                raise CommandError(f'La cuenta {username} no coincide con la identidad ficticia prevista.')
            elif not Estudiante.objects.filter(usuario=usuario,numero_matricula=matricula).exists():
                raise CommandError(f'La cuenta {username} ya existe sin el perfil ficticio esperado.')
            carrera_objetivo = carrera_redes if username == 'matias_demo' else carrera
            # Si se cargó v1, el único cambio permitido a un registro existente es
            # la carrera del perfil ficticio exacto de Matías. No toca sus notas.
            if username == 'matias_demo' and not creado:
                previo = unico(Estudiante, usuario=usuario)
                if previo.carrera_id == carrera.pk:
                    if previo.numero_matricula != matricula or previo.semestre_actual != 4:
                        raise CommandError('El perfil previo de Matías no coincide con la demo v1.')
                    codigos_previos = set(Inscripcion.objects.filter(estudiante=previo).values_list('seccion__asignatura__codigo', flat=True))
                    if codigos_previos != {'ING101','PRO201','RED201'}:
                        raise CommandError('Las inscripciones previas de Matías no coinciden con la demo v1.')
                    previo.carrera = carrera_redes
                    previo.full_clean()
                    previo.save(update_fields=['carrera'])
                    self.stdout.write('Matías: carrera ficticia INF -> IRT (actualización de demo v1).')
            est = crear_o_verificar(Estudiante, {'usuario':usuario}, {'carrera':carrera_objetivo,'numero_matricula':matricula,'semestre_actual':4})
            for codigo, (notas, presentes) in inscripciones.items():
                sec = secciones[codigo]
                ins = crear_o_verificar(Inscripcion, {'estudiante':est,'seccion':sec}, {'estado':'Activa'})
                evs = list(Evaluacion.objects.filter(seccion=sec).order_by('fecha','pk'))
                if len(evs) != len(notas):
                    raise CommandError(f'Número de notas incompatible para {username}/{codigo}.')
                for ev, nota in zip(evs, notas):
                    if nota is not None:
                        crear_o_verificar(Nota, {'inscripcion':ins,'evaluacion':ev}, {'calificacion':D(nota)})
                    elif Nota.objects.filter(inscripcion=ins,evaluacion=ev).exists():
                        raise CommandError(f'{username}/{codigo}/{ev.nombre} ya tiene una nota; no se borrará.')
                clases = list(Clase.objects.filter(seccion=sec,estado='REALIZADA').order_by('fecha','hora_inicio','pk')) if sec.requiere_asistencia else []
                if presentes > len(clases):
                    raise CommandError(f'Asistencias incompatibles para {username}/{codigo}.')
                for i, clase in enumerate(clases):
                    estado = 'PRESENTE' if i < presentes else ('JUSTIFICADA' if username == 'valentina_demo' and i == presentes else 'AUSENTE')
                    crear_o_verificar(Asistencia, {'inscripcion':ins,'clase':clase}, {'estado':estado})
            if Inscripcion.objects.filter(estudiante=est).count() != len(inscripciones):
                raise CommandError(f'{username} tiene inscripciones adicionales inesperadas. No se eliminarán.')
            self.stdout.write(f'{username}: {nombre} {apellido} | {carrera_objetivo.nombre} | {len(inscripciones)} inscripciones | {"creada, contraseña pendiente" if creado else "existente, contraseña conservada"}')
        for sec in renombrar:
            self.stdout.write(f'{sec.asignatura.codigo}: sección DEMO -> 001 (id {sec.pk} conservado).')
            sec.nombre_seccion = '001'
            sec.full_clean()
            sec.save(update_fields=['nombre_seccion'])
        if not options['aplicar']:
            transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS('Escenario verificado. ' + ('Cambios guardados.' if options['aplicar'] else 'Simulación: ningún cambio guardado.') + ' Camila y sus registros no se modificaron.'))

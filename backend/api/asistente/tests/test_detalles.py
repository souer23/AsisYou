"""Regresiones de correcciones y consultas enfocadas, sin servicios externos."""
import unittest
from types import SimpleNamespace as NS
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.detalles import nota_necesaria, asistencia_detallada, faltas_registradas
from api.asistente.ia.interpretacion import validar_interpretacion
from api.asistente.conversacion.contexto import guardar_contexto, cargar_contexto


def curso(pk, nombre, codigo):
    return NS(pk=pk, seccion=NS(asignatura=NS(nombre=nombre, codigo=codigo), nombre_seccion='001'))


def respuesta(etiqueta):
    return lambda cursos: etiqueta + ': ' + ', '.join(c.seccion.asignatura.nombre for c in cursos)


class DetalleTests(unittest.TestCase):
    def setUp(self):
        self.estudiante = NS(pk=1, usuario=NS(first_name='Camila'))
        self.cursos = [curso(11, 'Bases de Datos', 'BDD101'), curso(12, 'Inglés Online', 'ING101')]
        self.contexto = {}
        self.operaciones = {i: respuesta(i) for i in ('NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES')}
        self.detalles = {(i, d): respuesta(d) for i,d in [('PROMEDIO','NOTA_NECESARIA'),('ASISTENCIA','FALTAS'),('ASISTENCIA','MARGEN'),('ASISTENCIA','PROYECCION')]}
        self.llm = lambda *_: self.fail('No se necesita Qwen')

    def turno(self, mensaje):
        r, self.contexto = conversar(self.estudiante, mensaje, self.contexto, self.cursos,
            self.operaciones, self.llm, lambda *_: 'SIMULACION', self.detalles)
        return r

    def test_correcciones_con_verbo(self):
        for variante in ('entonces dime inglés', 'entonces muéstrame Inglés', 'entonces en Inglés', 'Ah, entonces Inglés'):
            with self.subTest(variante=variante):
                self.contexto = {}
                self.turno('¿Qué notas tengo en Arquitectura de Software?')
                self.turno('Oye, pero si yo tengo Arquitectura de Software')
                self.assertEqual(self.turno(variante), 'NOTAS: Inglés Online')

    def test_correccion_no_confunde_pregunta_nueva(self):
        self.turno('¿Qué notas tengo en Arquitectura de Software?')
        self.llm = lambda *_: {'intencion':'EVALUACIONES','alcance':'GENERAL','asignatura':None}
        self.assertEqual(self.turno('Entonces dime qué evaluaciones me quedan'), 'EVALUACIONES: Bases de Datos, Inglés Online')

    def test_nota_necesaria_contextual(self):
        self.turno('¿Qué promedio tengo en Bases de Datos?')
        self.assertEqual(self.turno('¿Y qué nota necesito?'), 'NOTA_NECESARIA: Bases de Datos')
        self.assertEqual(self.turno('¿Y en Inglés?'), 'NOTA_NECESARIA: Inglés Online')

    def test_nota_necesaria_con_confirmacion(self):
        self.turno('¿Qué nota necesito en bas de daot?')
        self.assertEqual(self.turno('Sí'), 'NOTA_NECESARIA: Bases de Datos')

    def test_faltas_con_qwen(self):
        self.llm = lambda *_: {'intencion':'ASISTENCIA','alcance':'ESPECIFICO','asignatura':'Inglés'}
        self.assertEqual(self.turno('Quiero saber si falté mucho a inglés'), 'FALTAS: Inglés Online')

    def test_margen_contextual(self):
        self.turno('¿Cómo voy con la asistencia en Bases de Datos?')
        self.assertEqual(self.turno('¿Y puedo faltar?'), 'MARGEN: Bases de Datos')

    def test_proyeccion_contextual(self):
        self.turno('¿Cómo voy con la asistencia en Bases de Datos?')
        self.assertEqual(self.turno('¿Y con cuánto terminaría si voy a todas?'), 'PROYECCION: Bases de Datos')

    def test_detalle_no_contamina_operacion_nueva(self):
        self.turno('¿Qué nota necesito en Bases de Datos?')
        self.assertEqual(self.turno('¿Qué promedio tengo en Bases de Datos?'), 'PROMEDIO: Bases de Datos')

    def test_detalle_validado_y_persistido(self):
        d = {'intencion':'ASISTENCIA','alcance':'ESPECIFICO','asignatura':'Inglés','detalle':'FALTAS'}
        self.assertEqual(validar_interpretacion(d, 'Falté a Inglés'), d)
        d['detalle'] = 'NOTA_NECESARIA'
        self.assertNotIn('detalle', validar_interpretacion(d, 'Falté a Inglés'))
        sesion = {}
        guardar_contexto(sesion, 1, {'detalle':'FALTAS'}, ahora=100)
        self.assertEqual(cargar_contexto(sesion, 1, ahora=101)['detalle'], 'FALTAS')

    def test_nota_necesaria_texto(self):
        self.assertIn('3,4', nota_necesaria('Bases de Datos', {'nota_final':None,'alcanzable':True,'nota_necesaria':'3.4','peso_pendiente':'50'}))

    def test_asistencia_margen_y_maximo(self):
        r = {'requiere_asistencia':True,'clases_realizadas':10,'clases_restantes':4,'clases_necesarias':4,'alcanzable':True,'porcentaje_maximo':'71.43','asistencia_minima':'70'}
        self.assertIn('no puedes faltar', asistencia_detallada('Bases de Datos', r, 'MARGEN'))
        self.assertIn('71,43%', asistencia_detallada('Bases de Datos', r, 'PROYECCION'))
        r['alcanzable'] = False
        self.assertIn('ya no alcanzarías', asistencia_detallada('Bases de Datos', r, 'MARGEN'))

    def test_sin_minimo_no_implica_cero_faltas(self):
        r = faltas_registradas('Inglés Online', 5, 3, 1, 1, 0, False)
        self.assertIn('1 ausencia y 1 ausencia justificada', r)
        self.assertIn('no exige', r)
        self.assertIn('no encontré registros', faltas_registradas('Inglés Online', 5, 0, 0, 0, 0, False))
        self.assertIn('incompletos', faltas_registradas('Inglés Online', 5, 3, 1, 0, 0, False))

    def test_sin_clases_programadas(self):
        r = {'requiere_asistencia':True,'clases_realizadas':0,'clases_restantes':0}
        self.assertIn('no hay clases', asistencia_detallada('Bases de Datos', r, 'PROYECCION'))

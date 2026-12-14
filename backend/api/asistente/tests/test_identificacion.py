"""Pruebas sin base de datos ni Ollama: python -m unittest api.asistente.tests.test_identificacion"""
import unittest
from types import SimpleNamespace as NS
from api.asistente.conversacion.identificacion import resolver_asignatura, mensaje_coincidencia
from api.asistente.conversacion.enrutador import interpretar_directo
from api.asistente.respuestas import saludar


def ins(nombre, codigo, seccion='001'):
    return NS(seccion=NS(asignatura=NS(nombre=nombre, codigo=codigo), nombre_seccion=seccion))


class IdentificacionTests(unittest.TestCase):
    def setUp(self):
        self.bdd = ins('Bases de Datos', 'BDD101')
        self.ingles = ins('Inglés Online', 'ING101')
        self.cursos = [self.bdd, self.ingles]

    def test_exacto_mayusculas(self):
        self.assertEqual(resolver_asignatura('BASES DE DATOS', self.cursos).opciones, [self.bdd])

    def test_codigo(self):
        self.assertEqual(resolver_asignatura('bdd101', self.cursos).opciones, [self.bdd])

    def test_parcial_tildes(self):
        self.assertEqual(resolver_asignatura('ingles', self.cursos).opciones, [self.ingles])

    def test_error_ortografico_menor(self):
        for texto in ('base de dato', 'base de datos', 'bases de dato', 'bases de daots'):
            with self.subTest(texto=texto):
                r = resolver_asignatura(texto, self.cursos)
                self.assertEqual((r.estado, r.opciones), ('resuelta', [self.bdd]))

    def test_error_ortografico_mayor(self):
        r = resolver_asignatura('bas de daot', self.cursos)
        self.assertEqual((r.estado, r.opciones), ('sugerencia', [self.bdd]))
        self.assertNotIn('BDD101', mensaje_coincidencia(r))

    def test_no_inscrita(self):
        self.assertEqual(resolver_asignatura('Inglés Online', [self.bdd]).estado, 'no_encontrada')

    def test_ramo_nuevo(self):
        nuevo = ins('Arquitectura de Software', 'ARQ201')
        self.assertEqual(resolver_asignatura('arquitectura de software', self.cursos + [nuevo]).opciones, [nuevo])

    def test_error_ramo_nuevo(self):
        nuevo = ins('Arquitectura de Software', 'ARQ201')
        r = resolver_asignatura('arqutiectura de software', self.cursos + [nuevo])
        self.assertEqual((r.estado, r.opciones), ('resuelta', [nuevo]))

    def test_ambiguo(self):
        cursos = [ins('Programación I', 'PRO101'), ins('Programación II', 'PRO102')]
        r = resolver_asignatura('programacion', cursos)
        self.assertEqual(r.estado, 'ambigua')
        self.assertNotIn('PRO101', mensaje_coincidencia(r))

    def test_aproximacion_ambigua(self):
        cursos = [ins('Bases de Datos', 'BDD101'), ins('Bases de Datos', 'BDD101', '002')]
        r = resolver_asignatura('base de datos', cursos)
        self.assertEqual(r.estado, 'ambigua')
        self.assertIn('sección 002', mensaje_coincidencia(r))

    def test_varias_secciones(self):
        self.assertEqual(resolver_asignatura('BDD101', [self.bdd, ins('Bases de Datos', 'BDD101', '002')]).estado, 'ambigua')

    def test_seccion_especifica(self):
        segunda = ins('Bases de Datos', 'BDD101', '002')
        self.assertEqual(resolver_asignatura('BDD101 sección 002', [self.bdd, segunda]).opciones, [segunda])

    def test_codigo_no_inscrito(self):
        self.assertEqual(resolver_asignatura('BDD102', self.cursos).estado, 'no_encontrada')

    def test_nivel_no_inscrito(self):
        self.assertEqual(resolver_asignatura('Programación II', [ins('Programación I', 'PRO101')]).estado, 'no_encontrada')

    def test_sin_mencion(self):
        self.assertEqual(resolver_asignatura(None, self.cursos).estado, 'sin_mencion')

    def test_rutas_directas(self):
        for q, expected in [('¿Qué notas tengo?', ('NOTAS', None)), ('¿Qué promedio tengo en bas de daot?', ('PROMEDIO', 'bas de daot')), ('¿Cuánto llevo de asistencia?', ('ASISTENCIA', None)), ('¿Qué evaluaciones tengo pendientes?', ('EVALUACIONES', None)), ('¡Hola!', ('SALUDO', None)), ('Gracias', ('AGRADECIMIENTO', None))]:
            with self.subTest(q=q):
                self.assertEqual(interpretar_directo(q), expected)

    def test_nuevas_rutas(self):
        for q, expected in [('¿Qué promedio llevo?', ('PROMEDIO', None)), ('¿Cómo voy con la asistencia?', ('ASISTENCIA', None)), ('¿Cómo voy con la asistencia en Inglés?', ('ASISTENCIA', 'ingles')), ('¿Cómo voy con la asistencia en general?', ('ASISTENCIA', None)), ('¿Qué notas tengo en todos mis ramos?', ('NOTAS', None)), ('Todas mis notas', ('NOTAS', None)), ('Muchas gracias por la ayuda', ('AGRADECIMIENTO', None))]:
            with self.subTest(q=q):
                self.assertEqual(interpretar_directo(q), expected)

    def test_no_ruta_directa(self):
        for q in ('¿Y qué nota necesito?', '¿Quién ganó el mundial?', 'Si me saco un 7 en el proyecto, ¿apruebo?', '¿Qué evaluaciones tengo pronto?'):
            with self.subTest(q=q):
                self.assertIsNone(interpretar_directo(q))

    def test_saludo_breve(self):
        self.assertEqual(saludar('Camila'), '¡Hola, Camila! ¿En qué te puedo ayudar hoy?')
        self.assertEqual(saludar(''), '¡Hola! ¿En qué te puedo ayudar hoy?')

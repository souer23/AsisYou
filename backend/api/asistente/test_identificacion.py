"""Pruebas sin base de datos ni Ollama: python -m unittest api.asistente.test_identificacion"""
import unittest
from types import SimpleNamespace as NS
from .identificacion import resolver_asignatura
from .enrutador import interpretar_directo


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

    def test_error_ortografico(self):
        for texto in ('base de dato', 'base de datos', 'bas de daot'):
            r = resolver_asignatura(texto, self.cursos)
            self.assertEqual((r.estado, r.opciones), ('sugerencia', [self.bdd]))

    def test_no_inscrita(self):
        self.assertEqual(resolver_asignatura('Inglés Online', [self.bdd]).estado, 'no_encontrada')

    def test_ramo_nuevo(self):
        nuevo = ins('Arquitectura de Software', 'ARQ201')
        self.assertEqual(resolver_asignatura('arquitectura de software', self.cursos + [nuevo]).opciones, [nuevo])

    def test_ambiguo(self):
        cursos = [ins('Programación I', 'PRO101'), ins('Programación II', 'PRO102')]
        self.assertEqual(resolver_asignatura('programacion', cursos).estado, 'ambigua')

    def test_varias_secciones(self):
        self.assertEqual(resolver_asignatura('BDD101', [self.bdd, ins('Bases de Datos', 'BDD101', '002')]).estado, 'ambigua')

    def test_seccion_especifica(self):
        segunda = ins('Bases de Datos', 'BDD101', '002')
        self.assertEqual(resolver_asignatura('BDD101 sección 002', [self.bdd, segunda]).opciones, [segunda])

    def test_sin_mencion(self):
        self.assertEqual(resolver_asignatura(None, self.cursos).estado, 'sin_mencion')

    def test_rutas_directas(self):
        for q, expected in [('¿Qué notas tengo?', ('NOTAS', None)), ('¿Qué promedio tengo en bas de daot?', ('PROMEDIO', 'bas de daot')), ('¿Cuánto llevo de asistencia?', ('ASISTENCIA', None)), ('¿Qué evaluaciones tengo pendientes?', ('EVALUACIONES', None)), ('¡Hola!', ('SALUDO', None)), ('Gracias', ('AGRADECIMIENTO', None))]:
            self.assertEqual(interpretar_directo(q), expected)

    def test_no_ruta_directa(self):
        for q in ('¿Y qué nota necesito?', '¿Quién ganó el mundial?', 'Si me saco un 7 en el proyecto, ¿apruebo?'):
            self.assertIsNone(interpretar_directo(q))

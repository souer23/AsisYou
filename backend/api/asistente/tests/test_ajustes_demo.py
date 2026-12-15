"""Regresión de variantes lingüísticas detectadas con los nuevos estudiantes."""
import unittest
from types import SimpleNamespace as NS
from api.asistente.conversacion.flujo import conversar
from api.asistente.conversacion.enrutador import interpretar_directo


class AjustesDemoTests(unittest.TestCase):
    def setUp(self):
        self.cursos = [NS(pk=i, seccion=NS(asignatura=NS(nombre=n, codigo=c), nombre_seccion='001'))
                       for i,n,c in [(1,'Bases de Datos','BDD101'),(2,'Programación Web','PRO201')]]
        self.est = NS(usuario=NS(first_name='Diego'))
    def turno(self, q, ctx=None, cursos=None):
        return conversar(self.est,q,ctx or {},self.cursos if cursos is None else cursos,
                         {'PROMEDIO':lambda cs: ('promedio', [i.pk for i in cs]),
                          'ASISTENCIA':lambda cs: ('asistencia', [i.pk for i in cs])},
                         lambda *_:self.fail('No debería necesitar el LLM'),lambda *_:'simulación',
                         {('ASISTENCIA','MARGEN'):lambda cs: ('margen', [i.pk for i in cs])})
    def test_preposicion_repetida(self):
        r,c = self.turno('Qué promedio final tengo en en programacion web?')
        self.assertEqual(r, ('promedio',[2])); self.assertEqual(c['inscripcion_id'],2)
    def test_promedio_actual(self):
        self.assertEqual(interpretar_directo('Qué promedio actual llevo en Programación Web'),('PROMEDIO','programacion web'))
    def test_margen_variantes(self):
        for q in ('puedo faltar a una clase más?', '¿Puedo faltar a otra clase?', '¿Puedo faltar una clase más?'):
            r,c = self.turno(q,{'intencion':'PROMEDIO','inscripcion_id':1})
            self.assertEqual(r,('margen',[1])); self.assertEqual(c['detalle'],'MARGEN')
    def test_no_autorizado(self):
        r,c = self.turno('Qué promedio final tengo en en Bases de Datos?',cursos=self.cursos[1:])
        self.assertIn('No encontré',r); self.assertEqual(c['pendiente']['tipo'],'NO_ENCONTRADA')

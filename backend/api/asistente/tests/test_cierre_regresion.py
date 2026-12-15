"""Regresiones de los registros reales del 14 de diciembre (LLM simulado)."""
import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.avisos import ResultadoAvisos, consultar_avisos
from api.asistente.ia.generacion import generar_respuesta
from api.asistente.ia.cliente import medir_solicitud

class ContextoTests(unittest.TestCase):
    def test_referencia_con_operacion_nueva(self):
        cursos = [NS(pk=1,seccion=NS(asignatura=NS(nombre='Bases de Datos',codigo='BDD101'),nombre_seccion='001')), NS(pk=2,seccion=NS(asignatura=NS(nombre='Inglés Online',codigo='ING101'),nombre_seccion='001'))]
        estudiante = NS(usuario=NS(first_name='Camila'))
        def asistencia(cs): return 'asistencia:'+str(cs[0].pk)
        def margen(cs): return 'margen:'+str(cs[0].pk)
        def turno(q,c):
            return conversar(estudiante,q,c,cursos,{'ASISTENCIA':asistencia},lambda *_:self.fail('ruta directa'),lambda *_:None,{('ASISTENCIA','MARGEN'):margen})
        r,c=turno('y en ese ramo puedo faltar otra clase ?',{'intencion':'PROMEDIO','inscripcion_id':1,'detalle':'NOTA_NECESARIA'})
        self.assertEqual(r,'margen:1');self.assertEqual(c['intencion'],'ASISTENCIA')
        r,c=turno('y en ingles?',c);self.assertEqual(r,'margen:2')

class SimulacionTests(unittest.TestCase):
    h='Simulación de Bases de Datos\nProyecto: 5,0\nExamen final: 4,0\n\nCon esas notas, tu promedio final sería 4,6. Sí alcanzarías la nota mínima.\n\nEsto considera solo las notas, no la asistencia ni otros requisitos académicos.'
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'respuesta':'Con un 5 en el proyecto y un 4 en el examen, tu promedio final sería 4,6. Sí alcanzarías la nota mínima.'}))
    def test_repeticion_verificada(self, llamar):
        with medir_solicitud() as m: r=generar_respuesta('y si saco un 5 en el proyecto y un 4 en el examen?',self.h,['Bases de Datos'],tipo='SIMULACION')
        self.assertEqual(m['generacion'],'generada');self.assertIn('Tu promedio final sería 4,6',r);llamar.assert_called_once()
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'respuesta':'Con un 4 en el proyecto y un 5 en el examen, tu promedio final sería 4,6. Sí alcanzarías la nota mínima.'}))
    def test_no_permite_intercambiar_notas(self,llamar):
        self.assertEqual(generar_respuesta('simula',self.h,['Bases de Datos'],tipo='SIMULACION'),self.h)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'respuesta':'Con un 5 en el proyecto y un 4 en el examen, tu promedio final sería 5,6. Sí alcanzarías la nota mínima.'}))
    def test_no_permite_resultado_inventado(self,llamar):
        self.assertEqual(generar_respuesta('simula',self.h,['Bases de Datos'],tipo='SIMULACION'),self.h)

class AvisosTests(unittest.TestCase):
    def setUp(self):
        self.registros=[dict(id=1,titulo='Revisión',contenido='Revisa la calificación del proyecto.',asignatura='Bases de Datos',prioridad='ALTA'),dict(id=2,titulo='Notas',contenido='Revisa tus notas.',asignatura=None,prioridad='ALTA'),dict(id=3,titulo='Entrega',contenido='Entrega el 23 de octubre.',asignatura='Bases de Datos',prioridad='ALTA')]
        self.resultado=ResultadoAvisos('original',self.registros,3,True)
    def generar(self,items):
        with patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'resumenes':items})):
            with medir_solicitud() as m: r=generar_respuesta('resume avisos importantes',self.resultado,tipo='AVISOS')
        return r,m
    def test_conteo_y_resumen(self):
        r,m=self.generar([dict(id=1,resumen='Revisa la nota del proyecto.'),dict(id=2,resumen='Consulta tus notas.'),dict(id=3,resumen='Entrega el 23 de octubre.')]);self.assertTrue(r.startswith('Tienes 3 avisos de prioridad alta.'));self.assertEqual(m['generacion'],'generada');self.assertIn('Revisión (Bases de Datos; prioridad alta)',r)
    def test_id_inventado(self):
        r,m=self.generar([dict(id=1,resumen='Revisa el proyecto.'),dict(id=2,resumen='Consulta tus notas.'),dict(id=99,resumen='Entrega el 23 de octubre.')]);self.assertEqual(m['generacion'],'respaldo_validacion');self.assertIn('Entrega el 23 de octubre.',r)
    def test_fecha_cambiada(self):
        r,m=self.generar([dict(id=1,resumen='Revisa el proyecto.'),dict(id=2,resumen='Consulta tus notas.'),dict(id=3,resumen='Entrega el 24 de octubre.')]);self.assertEqual(m['generacion'],'respaldo_validacion');self.assertNotIn('24 de octubre',r)
    def test_sin_avisos(self):
        with patch('api.asistente.ia.generacion.llamar_ollama') as llamar:
            r=generar_respuesta('avisos?',ResultadoAvisos('No tienes avisos publicados.',[],0,False),tipo='AVISOS');llamar.assert_not_called();self.assertEqual(r,'No tienes avisos publicados.')

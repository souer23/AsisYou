"""Regresiones de preguntas informales y recuperación documental sin servicios externos."""
from datetime import date
import json
import sys
import unittest
from types import SimpleNamespace as NS, ModuleType
from unittest.mock import patch
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.evaluaciones import describir_promedio, describir_evaluaciones
from api.asistente.ia.generacion import validar_respuesta
from api.asistente.ia.interpretacion import interpretar_consulta
from api.asistente.ia.cliente import medir_solicitud
from api.asistente.conversacion.privacidad import MENSAJE_PRIVACIDAD
from api.asistente.documental.recuperacion import ordenar_fragmentos, terminos
from api.asistente.ia.operaciones import responder_reglamento

class Etapa25Tests(unittest.TestCase):
    def setUp(self):
        self.est = NS(pk=1, usuario=NS(first_name='Camila'))
        self.curso = NS(pk=11, seccion=NS(asignatura=NS(nombre='Bases de Datos', codigo='BDD101'), nombre_seccion='001'))
        self.ctx = {'intencion':'ASISTENCIA', 'inscripcion_id':11}
        self.ops = {k:(lambda c, k=k: k) for k in ('ASISTENCIA','NOTAS','PROMEDIO','EVALUACIONES')}
        self.det = {('ASISTENCIA','MARGEN'):lambda c:'MARGEN'}
    def turno(self, q, contexto=None, interpretar=None, documento=None):
        return conversar(self.est,q,self.ctx if contexto is None else contexto,[self.curso],self.ops,
                          interpretar or (lambda *_:self.fail('No se esperaba inferencia')),
                          lambda *_:'SIMULACION',self.det,consultar_documento=documento)
    def test_puedo_faltar_informal(self):
        r,c=self.turno('puedo faltar a otra clase ?'); self.assertIn('MARGEN',r);self.assertEqual(c['inscripcion_id'],11)
    def test_evaluacion_singular(self):
        self.assertEqual(self.turno('tengo alguna evaluacion pendiente ?')[0],'EVALUACIONES')
    def test_primera_persona(self):
        self.assertEqual(self.turno('qué notas tengo yo?')[0],'NOTAS')
    def test_simulacion_y_si(self):
        self.assertEqual(self.turno('y si me saco un 7 en el proyecto, apruebo?')[0],'SIMULACION')
    def test_reinicio_natural(self):
        self.assertEqual(self.turno('podriamos hacer una nueva conversacion?')[1],{})
    def test_tercera_persona(self):
        for q in ('qué notas tiene Tomás','qué promedio lleva Pepito','cuantas faltas tiene Ana'):
            self.assertEqual(self.turno(q)[0],MENSAJE_PRIVACIDAD)
    def test_promedio_conciso(self):
        r={'nota_final':None,'promedio_actual':'4.5','nota_minima':'4.0','nota_necesaria':'3.4','alcanzable':True,'peso_pendiente':'50'}
        self.assertEqual(describir_promedio('Bases de Datos',r),'En Bases de Datos, tu promedio actual es 4,5.')
        self.assertIn('3,4',describir_promedio('Bases de Datos',r,True))
    def test_fecha_malformada(self):
        h='Actividad 2 (28/10/2026, 50%); examen (30/10/2026, 20%).'
        self.assertFalse(validar_respuesta(h.replace('28/10/2026','28/10/20 2026'),h))
    def test_no_afirmar_realizacion(self):
        h='En Bases de Datos, tienes estas evaluaciones pendientes de calificación: Proyecto (23/10/2026, 30%).'
        self.assertFalse(validar_respuesta('No tienes evaluaciones por hacer. '+h,h))
    def test_no_garantizar_aprobacion(self):
        h='Esto no garantiza la aprobación del ramo.'
        self.assertFalse(validar_respuesta('Para garantizar la aprobación. '+h,h))
    @patch('api.asistente.ia.interpretacion.llamar_ollama', return_value='{"intencion":"NOTAS","alcance":"ESPECIFICO","asignatura":null}')
    def test_estado_interpretacion(self,_):
        with medir_solicitud() as registro:
            self.assertIsNone(interpretar_consulta('consulta',{}))
        self.assertEqual(registro['interpretacion_estado'],'rechazada')
    def test_ruta_documental_no_consulta_personal(self):
        self.assertEqual(self.turno('qué dice el reglamento sobre las faltas?',documento=lambda q:'RAG')[0],'RAG')
        self.assertIn('ASISTENCIA',self.turno('cómo voy con la asistencia',documento=lambda q:self.fail('No es documental'))[0])
    def test_ruta_documental_llm(self):
        self.assertEqual(self.turno('qué papeles piden para una solicitud', interpretar=lambda *_:{'intencion':'REGLAMENTO','alcance':'GENERAL','asignatura':None}, documento=lambda q:'RAG')[0],'RAG')
    def test_privacidad_antes_documental(self):
        self.assertEqual(self.turno('qué notas tiene Tomas según el reglamento',documento=lambda q:self.fail('No acceder'))[0],MENSAJE_PRIVACIDAD)
    def frag(self, n, titulo, contenido):
        return NS(orden=n, documento=NS(titulo=titulo), contenido=contenido)
    def test_recuperacion_normalizada(self):
        a=self.frag(1,'Normativa','La justificación de ausencias requiere un certificado médico.')
        b=self.frag(2,'Reglamento de faltas','La inscripción en cursos se abre en marzo.')
        self.assertEqual(ordenar_fragmentos('como justifico mis faltas?', [b,a]),[a])
    def test_no_resultado(self):
        self.assertEqual(ordenar_fragmentos('estacionamiento bicicletas', [self.frag(1,'Bicicletas','Las notas se publican.')]),[])
    def test_terminos_sin_duplicados(self):
        self.assertEqual(terminos('falta faltas ausencia'),{'falta'})
    def mock_rag(self, fragmentos, salida):
        mod=ModuleType('api.rag')
        mod.buscar_fragmentos_reglamento=lambda *_a,**_kw:fragmentos
        mod.formatear_contexto_reglamentos=lambda f:'\n'.join(x.contenido for x in f)
        with patch.dict(sys.modules, {'api.rag':mod}), patch('api.asistente.ia.operaciones.llamar_ollama',return_value=salida) as llm:
            r=responder_reglamento('consulta');return r,llm.call_count
    def test_fuentes_validas(self):
        r,n=self.mock_rag([self.frag(4,'Normativa','El plazo es 3 días.')],json.dumps({'respuesta':'El plazo es de 3 días.','fuentes':[1]}))
        self.assertEqual(r['fuentes'],[{'documento':'Normativa','fragmento':4}]);self.assertEqual(n,1)
    def test_fuente_inventada(self):
        r,_=self.mock_rag([self.frag(4,'Normativa','El plazo es 3 días.')],json.dumps({'respuesta':'El plazo es de 3 días.','fuentes':[9]}))
        self.assertEqual(r['fuentes'],[])
    def test_cifra_inventada(self):
        r,_=self.mock_rag([self.frag(4,'Normativa','El plazo es 3 días.')],json.dumps({'respuesta':'El plazo es de 5 días.','fuentes':[1]}))
        self.assertEqual(r['fuentes'],[])
    def test_abstencion_sin_contexto(self):
        r,n=self.mock_rag([],None);self.assertEqual(n,0);self.assertEqual(r['fuentes'],[])

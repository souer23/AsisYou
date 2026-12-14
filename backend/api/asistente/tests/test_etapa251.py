"""Regresiones observadas con Ollama real; pruebas de lógica sin servicios."""
import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
from api.asistente.conversacion.flujo import conversar
from api.asistente.ia.generacion import generar_respuesta, motivo_rechazo
from api.asistente.ia.cliente import medir_solicitud
from api.asistente.documental.recuperacion import consulta_documental_explicita

class Etapa251(unittest.TestCase):
    def setUp(self):
        self.est = NS(pk=1, usuario=NS(first_name='Camila'))
        self.cursos = [NS(pk=pk, seccion=NS(asignatura=NS(nombre=n,codigo=c), nombre_seccion='001')) for pk,n,c in [(11,'Bases de Datos','BDD101'),(12,'Inglés Online','ING101')]]
        self.contexto = {'intencion':'PROMEDIO','inscripcion_id':11}
        self.ops = {k:(lambda cs,k=k: k+': '+','.join(c.seccion.asignatura.nombre for c in cs)) for k in ('NOTAS','PROMEDIO','ASISTENCIA','EVALUACIONES')}
        self.det = {('PROMEDIO','NOTA_NECESARIA'):lambda cs:'NECESARIA: '+cs[0].seccion.asignatura.nombre,('ASISTENCIA','MARGEN'):lambda cs:'MARGEN: '+cs[0].seccion.asignatura.nombre}
    def turno(self,q,interpretar=None,doc=None):
        r,self.contexto=conversar(self.est,q,self.contexto,self.cursos,self.ops,interpretar or (lambda *_:self.fail('inferencia inesperada')),lambda *_:'SIMULACION',self.det,consultar_documento=doc)
        return r
    def test_promedio_variantes(self):
        for q in ('cuanto promedio tengo en base de dato?', 'cuanto promedio llevo en base de datos?'):
            self.assertEqual(self.turno(q),'PROMEDIO: Bases de Datos')
    def test_cuanto_necesito(self):
        self.assertEqual(self.turno('y cuanto necesito pa pasar?'),'NECESARIA: Bases de Datos')
        self.assertEqual(self.turno('cuanto promedio llevo en base de datos?'),'PROMEDIO: Bases de Datos')
    def test_aviso_solo_cambio(self):
        self.assertNotIn('todos tus ramos',self.turno('como voy de asistencia?'))
        self.assertNotIn('todos tus ramos',self.turno('puedo faltar a otra clase?'))
    def test_referencia_con_estado(self):
        self.turno('como voy de asistencia?');self.turno('puedo faltar a otra clase?')
        self.assertEqual(self.turno('y en ingles como ando?'),'ASISTENCIA: Inglés Online')
        self.assertNotIn('detalle',self.contexto)
    def test_referencia_ambigua_no_inventa(self):
        self.turno('como voy de asistencia?')
        self.assertIn('No encontré',self.turno('y en arquitectura como ando?'))
    def test_esa_materia(self):
        self.turno('me queda alguna prueba en ingles?')
        self.assertEqual(self.turno('y que nota tengo en esa materia?'),'NOTAS: Inglés Online')
    def test_esa_materia_sin_contexto(self):
        self.contexto={}
        self.assertIn('De qué ramo',self.turno('y que nota tengo en esa materia?'))
    def test_esa_materia_llm(self):
        self.assertEqual(self.turno('mis calificaciones para esa materia',interpretar=lambda *_:{'intencion':'NOTAS','alcance':'ESPECIFICO','asignatura':'esa materia'}),'NOTAS: Bases de Datos')
    def test_reglamento_por_ausencia_a_prueba(self):
        self.assertEqual(self.turno('que pasa si falto a una prueba por estar enfermo?',doc=lambda q:'RAG'),'RAG')
        self.assertFalse(consulta_documental_explicita('cuantas faltas tengo en bases de datos?'))
    def test_motivos_validacion(self):
        h='Inglés Online: 60%.'
        self.assertEqual(motivo_rechazo('Inglés Online: 65%.',h),'cifras')
        self.assertEqual(motivo_rechazo('Inglés Online: 60.',h),'porcentajes')
        self.assertEqual(motivo_rechazo('No hay información.',h),'cifras')
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'respuesta':'En Bases de Datos tienes 5,0.'}))
    def test_motivo_en_log(self,_):
        with medir_solicitud() as r:
            self.assertEqual(generar_respuesta('promedio','En Bases de Datos tienes 4,5.'),'En Bases de Datos tienes 4,5.')
        self.assertEqual(r['motivo_validacion'],'cifras')
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=json.dumps({'respuesta':'- En Bases de Datos tienes 4,5.'}))
    def test_sin_vinetas(self,_):
        self.assertEqual(generar_respuesta('promedio','En Bases de Datos tienes 4,5.'),'En Bases de Datos tienes 4,5.')

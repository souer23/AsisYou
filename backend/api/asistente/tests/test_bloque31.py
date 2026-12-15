"""Regresiones de las pruebas manuales del 15/12/2026."""
import json
import sys
import unittest
from types import SimpleNamespace as NS, ModuleType
from unittest.mock import patch
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.avisos import detalle_aviso
from api.asistente.ia.operaciones import responder_reglamento
from api.asistente.ia.cliente import medir_solicitud
from api.asistente.academico.simulacion_contextual import resolver_simulacion

class Bloque31Tests(unittest.TestCase):
    def setUp(self):
        self.cursos = [NS(pk=i, seccion=NS(asignatura=NS(nombre=n,codigo=c),nombre_seccion='001'))
                       for i,n,c in [(1,'Bases de Datos','BDD101'),(2,'Inglés Online','ING101')]]
        self.est = NS(usuario=NS(first_name='Camila'))
    def turno(self,q,ctx):
        return conversar(self.est,q,ctx,self.cursos,{'PROMEDIO':lambda cs:'promedio:'+str([i.pk for i in cs])},
                         lambda *_:self.fail('No debería clasificar con LLM'),lambda *_:'simulación',
                         {('PROMEDIO','NOTA_NECESARIA'):lambda cs:'necesaria:'+str([i.pk for i in cs])})
    def test_contexto_aprobacion(self):
        _, ctx = self.turno('Cuánto promedio llevo en Bases de Datos',{})
        for q in ['y que necesito para pasar el ramo ?', 'Qué necesito para pasar ese ramo?', 'Qué nota necesito para aprobar esa asignatura']:
            r,nuevo = self.turno(q,ctx)
            self.assertEqual(r,'necesaria:[1]'); self.assertEqual(nuevo['inscripcion_id'],1)
            self.assertEqual(nuevo['detalle'],'NOTA_NECESARIA')
            d,c,e=resolver_simulacion({'asignatura':None,'notas':[{'evaluacion':'tercera nota','nota':'7'}]},nuevo,self.cursos)
            self.assertIsNone(e); self.assertEqual(d['asignatura'],'Bases de Datos')
    def test_cambio_explicito(self):
        r,c=self.turno('qué necesito para aprobar Inglés Online',{'intencion':'PROMEDIO','inscripcion_id':1})
        self.assertEqual(r,'necesaria:[2]'); self.assertEqual(c['inscripcion_id'],2)
    def test_sin_contexto_pide_ramo(self):
        r,c=self.turno('qué necesito para pasar ese ramo',{})
        self.assertIn('De qué ramo',r);self.assertEqual(c['pendiente']['detalle'],'NOTA_NECESARIA')
    def test_avisos_ordinales_contextuales(self):
        ctx={'intencion':'AVISOS','avisos_ids':[3,8]}
        with patch('api.asistente.academico.avisos.avisos_visibles') as v, patch('api.asistente.academico.avisos.serializar_aviso') as serial:
            v.return_value.filter.return_value=[NS(pk=3),NS(pk=8)]
            serial.side_effect=lambda a: {'titulo':f'Aviso {a.pk}','contenido':'Texto original','remitente':'Docente','prioridad':'ALTA'}
            self.assertTrue(detalle_aviso('que dice el primer aviso?',ctx,self.cursos).startswith('Aviso 3'))
            self.assertTrue(detalle_aviso('¿Y el segundo?',ctx,self.cursos).startswith('Aviso 8'))
            self.assertIsNone(detalle_aviso('y en Inglés?',ctx,self.cursos))
    def test_regla_examen_fuente_literal(self):
        f=NS(orden=5,documento=NS(titulo='Reglamento',pk=3),contenido='El examen final no es obligatorio en todas las asignaturas. Si el programa contempla un examen final, su ponderación integra el 100% de la nota final. Las secciones sin examen cierran su calificación con las demás evaluaciones previstas.')
        mod=ModuleType('api.rag');mod.buscar_fragmentos_reglamento=lambda *a,**k:[f];mod.formatear_contexto_reglamentos=lambda fs:f.contenido
        with patch.dict(sys.modules,{'api.rag':mod}),patch('api.asistente.ia.operaciones.llamar_ollama') as m,medir_solicitud() as met:
            r=responder_reglamento('Es obligatorio rendir examen final en todas las asignaturas?')
            self.assertEqual(r['respuesta'],f.contenido); self.assertEqual(r['fuentes'][0]['documento_id'],3)
            self.assertEqual(met['generacion'],'rag_extractiva');m.assert_not_called()
    def test_regla_examen_no_hardcodeada(self):
        f=NS(orden=5,documento=NS(titulo='Reglamento actualizado',pk=3),contenido='El examen final es obligatorio en todas las asignaturas.')
        mod=ModuleType('api.rag');mod.buscar_fragmentos_reglamento=lambda *a,**k:[f];mod.formatear_contexto_reglamentos=lambda fs:f.contenido
        with patch.dict(sys.modules,{'api.rag':mod}):
            r=responder_reglamento('Es obligatorio el examen final en todas las asignaturas?')
            self.assertEqual(r['respuesta'],f.contenido)

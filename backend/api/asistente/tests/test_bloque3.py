"""Regresiones de naturalidad y protección de datos; no requieren Ollama ni DB."""
import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch, MagicMock
from api.asistente.conversacion.cortesia import responder_cortesia
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.hechos import ResultadoPromedio
from api.asistente.academico.avisos import ResultadoAvisos, detalle_aviso
from api.asistente.academico.ordinales import posicion_evaluacion, seleccionar_evaluacion
from api.asistente.ia.generacion import generar_respuesta
from api.asistente.ia.operaciones import interpretar_simulacion
from api.asistente.ia.cliente import medir_solicitud
from api.asistente.conversacion.contexto import guardar_contexto, cargar_contexto


def j(t): return json.dumps({'respuesta':t})


class Bloque3Tests(unittest.TestCase):
    def setUp(self):
        self.usuario = NS(first_name='Camila',get_full_name=lambda:'Camila Rojas')
        self.h = ResultadoPromedio('RESPALDO', 'Bases de Datos', {'nota_necesaria':'3.4','peso_pendiente':'50','nota_minima':'4.0','alcanzable':True,'nota_final':None}, True)
        self.a = {'id':3,'titulo':'Entrega','contenido':'Si aún no se publica la nota, espera al docente.','asignatura':'Bases de Datos','prioridad':'ALTA','remitente':'Docente'}

    def test_despedida_compuesta(self):
        r,c = responder_cortesia(self.usuario,'ya, gracias por todo, chao',{'intencion':'PROMEDIO'})
        self.assertIn('Hasta luego',r); self.assertEqual(c,{})

    def test_saludo_flexible(self):
        self.assertIn('Camila', responder_cortesia(self.usuario,'Holaaaa, buenas tardes',{})[0])

    def test_social_no_absorbe_academica(self):
        for q in ['gracias por todo, pero dime mis notas','hola y cómo voy de asistencia','chao, qué nota necesito']:
            self.assertIsNone(responder_cortesia(self.usuario,q,{}))

    def test_llm_interpreta_social(self):
        r,c=conversar(NS(usuario=self.usuario),'me despido por hoy',{},[],{},lambda *_:{'intencion':'DESPEDIDA','alcance':'IMPLICITO','asignatura':None},lambda *_:None)
        self.assertIn('Hasta luego',r); self.assertEqual(c,{})

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_promedio_tipado(self,m):
        m.return_value=j('En Bases de Datos necesitas promediar 3,4 en las pendientes, que representan el 50% de la nota. La nota mínima final es 4,0.')
        with medir_solicitud() as met:
            r=generar_respuesta('qué necesito',self.h,['Bases de Datos'])
        self.assertIn('necesitas promediar 3,4',r); self.assertIn('asistencia',r);self.assertEqual(met['generacion'],'generada')
        self.assertEqual(json.loads(m.call_args.args[0][1]['content'])['datos']['promedio_requerido_pendientes'],'3,4');m.assert_called_once()

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_no_intercambia_roles(self,m):
        m.return_value=j('En Bases de Datos necesitas promediar 4,0 en las pendientes, que representan el 50%. La nota mínima final es 3,4.')
        self.assertEqual(generar_respuesta('qué necesito',self.h),'RESPALDO');m.assert_called_once()

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_no_garantiza_aprobacion(self,m):
        m.return_value=j('En Bases de Datos necesitas promediar 3,4 en las pendientes, que representan el 50%. La nota mínima final es 4,0. Así apruebas.')
        self.assertEqual(generar_respuesta('qué necesito',self.h),'RESPALDO')

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_promedio_simple(self,m):
        h=ResultadoPromedio('original','Bases de Datos',{'promedio_actual':'4.5','nota_final':None},False,'Prueba 1: 5,0','Proyecto')
        m.return_value=j('Por ahora llevas un promedio de 4,5 en Bases de Datos.')
        self.assertIn('Por ahora llevas',generar_respuesta('promedio',h)); self.assertIn('Proyecto',generar_respuesta('promedio',h))

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_avisos_cortos(self,m):
        h=ResultadoAvisos('original',[self.a],1,True)
        r=generar_respuesta('qué avisos tengo',h,tipo='AVISOS');m.assert_not_called();self.assertIn('1. Entrega',r);self.assertNotIn('Si aún',r)

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_aviso_condicional_literal(self,m):
        h=ResultadoAvisos(self.a['contenido'],[self.a],1,True)
        r=generar_respuesta('resume avisos',h,tipo='AVISOS');m.assert_not_called();self.assertIn(self.a['contenido'],r)

    @patch('api.asistente.academico.avisos.serializar_aviso')
    @patch('api.asistente.academico.avisos.avisos_visibles')
    def test_detalle_autorizado(self,visibles,serializar):
        visibles.return_value.filter.return_value=[NS(pk=3)];serializar.return_value=self.a
        r=detalle_aviso('qué dice el primero',{'intencion':'AVISOS','avisos_ids':[3]},['inscripcion'])
        self.assertIn(self.a['contenido'],r);visibles.assert_called_once_with(['inscripcion']);visibles.return_value.filter.assert_called_once_with(pk__in=[3])

    @patch('api.asistente.academico.avisos.avisos_visibles')
    def test_detalle_inactivo(self,visibles):
        visibles.return_value.filter.return_value=[]
        self.assertIn('ya no está disponible',detalle_aviso('el primero',{'intencion':'AVISOS','avisos_ids':[3]},[]))

    def test_contexto_avisos_aislado(self):
        sesion={};guardar_contexto(sesion,1,{'intencion':'AVISOS','avisos_ids':[3]},ahora=1)
        self.assertEqual(cargar_contexto(sesion,1,ahora=2)['avisos_ids'],[3]);self.assertEqual(cargar_contexto(sesion,2,ahora=2),{})

    def test_ordinales(self):
        evs=[NS(nombre=n) for n in ['Prueba 1','Prueba 2','Proyecto','Examen final']]
        self.assertEqual(posicion_evaluacion('la tercera nota'),3)
        self.assertEqual(seleccionar_evaluacion('tercera nota',evs,str.lower)[0].nombre,'Proyecto')
        self.assertEqual(seleccionar_evaluacion('quinta nota',evs,str.lower),[])
        self.assertEqual(seleccionar_evaluacion('examen',evs,str.lower)[0].nombre,'Examen final')

    @patch('api.asistente.ia.operaciones.llamar_ollama')
    def test_llm_no_cambia_ordinal(self,m):
        m.return_value=json.dumps({'asignatura':'Bases de Datos','notas':[{'evaluacion':'Examen final','nota':'7.0'}]})
        self.assertIsNone(interpretar_simulacion('si saco 7 en la tercera nota de Bases de Datos'))
        m.return_value=json.dumps({'asignatura':'Bases de Datos','notas':[{'evaluacion':'tercera nota','nota':'7.0'}]})
        self.assertIsNotNone(interpretar_simulacion('si saco 7 en la tercera nota de Bases de Datos'))

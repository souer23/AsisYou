"""Regresiones de depuración y asistencia; sin acceso a Ollama ni PostgreSQL."""
import json
import unittest
from unittest.mock import patch, MagicMock
from api.asistente.ia.cliente import _timeout, llamar_ollama, depurar_llm, medir_solicitud
from api.asistente.ia.generacion import generar_respuesta, _normalizar_nombre_respuesta, motivo_rechazo
from api.asistente.academico.detalles import detectar_detalle
from types import SimpleNamespace as NS
from api.asistente.conversacion.flujo import conversar
from api.asistente.conversacion.contexto import guardar_contexto, cargar_contexto

class DepuracionTests(unittest.TestCase):
    @patch.dict('os.environ', {}, clear=True)
    def test_timeout_predeterminado(self):
        self.assertEqual(_timeout(30,'interpretacion'),150)
        self.assertEqual(_timeout(15,'generacion_reintento'),90)
    @patch.dict('os.environ', {'ASISYOU_LLM_TIMEOUT':'180','ASISYOU_LLM_RETRY_TIMEOUT':'100'})
    def test_timeout_configurable(self):
        self.assertEqual(_timeout(45,'simulacion_extraccion'),180)
        self.assertEqual(_timeout(45,'generacion_reintento'),100)
    @patch.dict('os.environ', {'ASISYOU_DEBUG_LLM':'false'})
    @patch('api.asistente.ia.cliente.logger.info')
    def test_debug_desactivado(self,log):
        depurar_llm('consulta',pregunta='texto privado')
        log.assert_not_called()
    @patch.dict('os.environ', {'ASISYOU_DEBUG_LLM':'true'})
    @patch('api.asistente.ia.cliente.logger.info')
    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_debug_cifras_y_reparacion(self,llamar,log):
        hechos='En Bases de Datos tienes 4,5.'
        llamar.side_effect=[json.dumps({'respuesta':'En Bases de Datos tienes 5,0.'}),json.dumps({'respuesta':hechos})]
        with medir_solicitud() as r:
            self.assertEqual(generar_respuesta('promedio?',hechos,['Bases de Datos']),hechos)
        self.assertEqual(r['reintento_motivo'],'cifras')
        self.assertEqual(r['generacion'],'generada')
        logs=[json.loads(c.args[1]) for c in log.call_args_list if c.args[0].startswith('[ASISYOU_DEBUG]')]
        self.assertEqual(logs[0]['cifras_faltantes'],['4.5'])
        self.assertEqual(logs[0]['cifras_adicionales'],['5.0'])
        self.assertEqual(logs[0]['respuesta'],'En Bases de Datos tienes 5,0.')
        self.assertIsNone(logs[1]['motivo'])
    @patch.dict('os.environ', {'ASISYOU_DEBUG_LLM':'true'})
    @patch('api.asistente.ia.cliente.logger.info')
    @patch('api.asistente.ia.cliente.urlopen')
    def test_salida_modelo(self,abrir,log):
        resp=MagicMock();resp.read.return_value=json.dumps({'message':{'content':'respuesta cruda'}});abrir.return_value.__enter__.return_value=resp
        self.assertEqual(llamar_ollama([],etapa='interpretacion'),'respuesta cruda')
        self.assertEqual(abrir.call_args.kwargs['timeout'],150)
        self.assertTrue(any('respuesta cruda' in c.args[1] for c in log.call_args_list))
    def test_plural_limitado(self):
        self.assertEqual(_normalizar_nombre_respuesta('En Base de Dato tienes 4,5.',['Bases de Datos']),'En Bases de Datos tienes 4,5.')
    def test_no_corregir_nivel(self):
        self.assertEqual(_normalizar_nombre_respuesta('En Programación II tienes 4,5.',['Programación I']),'En Programación II tienes 4,5.')
    def test_no_corregir_varios_ramos(self):
        self.assertEqual(_normalizar_nombre_respuesta('Base de Datos',['Bases de Datos','Inglés Online']),'Base de Datos')
    def test_no_corregir_otro_nombre(self):
        self.assertEqual(_normalizar_nombre_respuesta('Base de Redes',['Bases de Datos']),'Base de Redes')

class AsistenciaInformalTests(unittest.TestCase):
    def test_sin_margen(self):
        self.assertEqual(detectar_detalle('y si falto a una clase mas?', 'ASISTENCIA'),'MARGEN')

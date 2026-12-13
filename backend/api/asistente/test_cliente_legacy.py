import json
import unittest
from unittest.mock import patch
from ..llm import interpretar_simulacion, detectar_intencion

class CompatibilidadTests(unittest.TestCase):
    @patch('api.llm.llamar_ollama')
    def test_simulacion(self, llamada):
        datos = {'asignatura':'Bases de Datos','notas':[{'evaluacion':'Proyecto','nota':'7.0'}]}
        llamada.return_value=json.dumps(datos)
        self.assertEqual(interpretar_simulacion('Si saco 7 en el proyecto de Bases de Datos'),datos)
        self.assertEqual(llamada.call_args.kwargs['etapa'],'simulacion_extraccion')
    @patch('api.llm.llamar_ollama', return_value=None)
    def test_simulacion_fallo(self, _):
        self.assertIsNone(interpretar_simulacion('simular'))
    @patch('api.llm.llamar_ollama', return_value='{"intencion":"REGLAMENTO"}')
    def test_clasificacion(self, _):
        self.assertEqual(detectar_intencion('reglamento'), 'REGLAMENTO')

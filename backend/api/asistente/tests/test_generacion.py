import json
import unittest
from unittest.mock import patch
from api.asistente.ia.generacion import validar_respuesta, generar_respuesta
from api.asistente.ia.cliente import llamar_ollama, medir_solicitud
from urllib.error import URLError
from unittest.mock import MagicMock

HECHOS = 'En Bases de Datos llevas un 60% de asistencia. Necesitas un 70%.'

class GeneracionTests(unittest.TestCase):
    def test_reescritura(self):
        self.assertTrue(validar_respuesta('Bases de Datos: tienes 60% y el mínimo es 70%.', HECHOS, ['Bases de Datos']))
    def test_cifra_inventada(self):
        self.assertFalse(validar_respuesta('Bases de Datos: 60%, mínimo 75%.', HECHOS))
    def test_omision(self):
        self.assertFalse(validar_respuesta('Bases de Datos: 60%.', HECHOS))
    def test_unidad(self):
        self.assertFalse(validar_respuesta('Bases de Datos: 60 y 70%.', HECHOS))
    def test_asignatura(self):
        self.assertFalse(validar_respuesta('Inglés: 60%, mínimo 70%.', HECHOS, ['Bases de Datos']))
    def test_decimal(self):
        self.assertTrue(validar_respuesta('Promedio 4.5', 'Promedio 4,5'))
    @patch('api.asistente.ia.generacion.llamar_ollama', return_value=None)
    def test_respaldo(self, _):
        self.assertEqual(generar_respuesta('¿Cómo voy?', HECHOS), HECHOS)
    @patch('api.asistente.ia.generacion.llamar_ollama', return_value='no JSON')
    def test_json_invalido(self, _):
        self.assertEqual(generar_respuesta('¿Cómo voy?', HECHOS), HECHOS)
    @patch('api.asistente.ia.generacion.llamar_ollama', return_value=json.dumps({'respuesta':'En Bases de Datos tienes 60%. El mínimo es 70%.'}))
    def test_generacion_y_alcance(self, _):
        sufijo='\n\nSi te referías a todos tus ramos, puedes pedirme la consulta en general.'
        with medir_solicitud() as registro:
            r=generar_respuesta('¿Cómo voy?', HECHOS+sufijo, ['Bases de Datos'])
        self.assertEqual(registro['generacion'], 'generada')
        self.assertTrue(r.endswith(sufijo))
        self.assertNotEqual(r, HECHOS+sufijo)
    @patch.dict('os.environ', {'ASISYOU_GENERATIVE_RESPONSES':'false'})
    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_modo_respaldo(self, llamada):
        self.assertEqual(generar_respuesta('¿Cómo voy?', HECHOS), HECHOS)
        llamada.assert_not_called()
    @patch('api.asistente.ia.cliente.urlopen')
    def test_metricas(self, abrir):
        resp=MagicMock()
        resp.read.return_value=json.dumps({'message':{'content':'respuesta'}, 'eval_count':10,'eval_duration':2_000_000_000,'load_duration':100_000_000})
        abrir.return_value.__enter__.return_value=resp
        with medir_solicitud() as registro:
            self.assertEqual(llamar_ollama([], etapa='prueba'), 'respuesta')
        self.assertEqual(registro['llamadas'][0]['tokens_por_s'],5)
        self.assertEqual(registro['llamadas'][0]['load_s'],.1)
    @patch('api.asistente.ia.cliente.urlopen', side_effect=URLError('fallo'))
    def test_error_medido(self, _):
        with medir_solicitud() as registro:
            self.assertIsNone(llamar_ollama([], etapa='prueba'))
        self.assertEqual(registro['llamadas'][0]['estado'],'error')
    @patch('api.asistente.ia.cliente.urlopen')
    def test_truncado(self, abrir):
        resp=MagicMock()
        resp.read.return_value=json.dumps({'message':{'content':'incompleta'},'done_reason':'length'})
        abrir.return_value.__enter__.return_value=resp
        self.assertIsNone(llamar_ollama([], etapa='prueba'))

"""Validación de la extracción del LLM; no requiere Ollama en ejecución."""
import json
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import URLError
from api.asistente.ia.interpretacion import validar_interpretacion, interpretar_consulta


class InterpretacionTests(unittest.TestCase):
    def test_fragmento_literal_normalizado(self):
        datos = {'intencion': 'ASISTENCIA', 'alcance': 'ESPECIFICO', 'asignatura': 'inglés'}
        self.assertEqual(validar_interpretacion(datos, '¿Cómo van mis faltas en INGLES?'), datos)

    def test_ramo_inventado(self):
        datos = {'intencion': 'NOTAS', 'alcance': 'ESPECIFICO', 'asignatura': 'Bases de Datos'}
        self.assertIsNone(validar_interpretacion(datos, 'Mis notas en Inglés'))

    def test_intencion_invalida(self):
        self.assertIsNone(validar_interpretacion({'intencion': 'EDITAR_NOTAS', 'alcance': 'GENERAL'}, 'Hola'))

    def test_sin_mencion_especifica(self):
        self.assertIsNone(validar_interpretacion({'intencion': 'NOTAS', 'alcance': 'ESPECIFICO', 'asignatura': None}, 'Mis notas'))

    def test_general_con_mencion(self):
        self.assertIsNone(validar_interpretacion({'intencion': 'NOTAS', 'alcance': 'GENERAL', 'asignatura': 'Inglés'}, 'Mis notas en Inglés'))

    @patch('api.asistente.ia.cliente.urlopen')
    def test_llamada_json(self, abrir):
        datos = {'intencion': 'PROMEDIO', 'alcance': 'CONTEXTUAL', 'asignatura': None}
        respuesta = MagicMock()
        respuesta.read.return_value = json.dumps({'message': {'content': json.dumps(datos)}})
        abrir.return_value.__enter__.return_value = respuesta
        self.assertEqual(interpretar_consulta('Y para aprobar', {'ultimo_ramo': 'Inglés'}), datos)
        carga = json.loads(abrir.call_args.args[0].data)
        self.assertFalse(carga['stream'])
        self.assertEqual(carga['format']['type'], 'object')
        self.assertIn('ASISTENCIA', carga['format']['properties']['intencion']['enum'])
        self.assertEqual(abrir.call_count, 1)

    @patch('api.asistente.ia.cliente.urlopen', side_effect=URLError('No disponible'))
    def test_ollama_no_disponible(self, _):
        self.assertIsNone(interpretar_consulta('Consulta compleja', {}))

    @patch('api.asistente.ia.cliente.urlopen')
    def test_json_invalido(self, abrir):
        respuesta = MagicMock()
        respuesta.read.return_value = json.dumps({'message': {'content': 'no es JSON'}})
        abrir.return_value.__enter__.return_value = respuesta
        self.assertIsNone(interpretar_consulta('Consulta compleja', {}))

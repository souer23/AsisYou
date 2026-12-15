import unittest
from types import SimpleNamespace
from api.asistente.conversacion.cortesia import responder_cortesia


class CortesiaTests(unittest.TestCase):
    def setUp(self):
        self.usuario = SimpleNamespace(first_name='Camila', get_full_name=lambda: 'Camila Rojas')
        self.contexto = {'intencion': 'PROMEDIO', 'inscripcion_id': 4}

    def test_identidad_propia(self):
        respuesta, contexto = responder_cortesia(self.usuario, '¿Cómo me llamo?', self.contexto)
        self.assertIn('Camila Rojas', respuesta)
        self.assertEqual(contexto, self.contexto)

    def test_despedidas(self):
        for consulta in ['chao', 'Ya gracias, chao!', 'Hasta mañana', 'Adiós']:
            with self.subTest(consulta=consulta):
                respuesta, contexto = responder_cortesia(self.usuario, consulta, self.contexto)
                self.assertIn('Camila', respuesta)
                self.assertEqual(contexto, {})

    def test_cortesia_no_intercepta_consultas(self):
        for consulta in ['¿Cómo voy?', '¿Cómo voy con la asistencia?', '¿Cómo se llama otro alumno?', 'Hola, dime mis notas', 'gracias, ¿qué promedio tengo?']:
            self.assertIsNone(responder_cortesia(self.usuario, consulta, self.contexto))

    def test_saludo(self):
        self.assertIn('ayudarte', responder_cortesia(self.usuario, '¿Cómo vas?', self.contexto)[0])

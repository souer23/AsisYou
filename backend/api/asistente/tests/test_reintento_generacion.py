"""Regresiones del reintento acotado; no requieren Ollama."""
import json
import unittest
from unittest.mock import patch
from api.asistente.ia.generacion import generar_respuesta
from api.asistente.ia.cliente import medir_solicitud

HECHOS = ('En Bases de Datos, tu promedio actual es 4,5. Notas registradas: '
          'Prueba 1: 5,0 (25%); Prueba 2: 4,0 (25%). '
          'Pendientes de calificación: Proyecto; Examen final.')
CORRECTA = ('Tu promedio en Bases de Datos es 4,5. Tienes un 5,0 en Prueba 1 (25%) '
            'y un 4,0 en Prueba 2 (25%). Aún faltan Proyecto y Examen final.')
SIM = ('Simulación de Bases de Datos\nProyecto: 7,0\n\nSí, alcanzarías la nota mínima incluso '
       'si obtienes un 1,0 en todas las evaluaciones que quedan pendientes. '
       'En ese escenario, tu nota final sería 4,6.')
SUFIJO = '\n\nEsta simulación no modifica tus notas reales. También debes cumplir los requisitos de asistencia.'

def j(texto):
    return json.dumps({'respuesta': texto})


class ReintentoTests(unittest.TestCase):
    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_repara_nombre(self, llamar):
        llamar.side_effect = [j(CORRECTA.replace('Bases de Datos', 'Base de Datos')), j(CORRECTA)]
        with medir_solicitud() as r:
            resultado = generar_respuesta('cuanto promedio llevo?', HECHOS, ['Bases de Datos'])
        self.assertEqual(resultado, CORRECTA)
        self.assertEqual(r['generacion'], 'generada')
        self.assertEqual(r['reintento_motivo'], 'asignaturas')
        self.assertEqual(llamar.call_count, 2)
        self.assertEqual(llamar.call_args.kwargs['etapa'], 'generacion_reintento')
        entrada = json.loads(llamar.call_args.args[0][1]['content'])
        self.assertEqual(entrada['asignaturas_requeridas'], ['Bases de Datos'])
        self.assertNotIn('Base de Datos', entrada['hechos'])

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_repara_simulacion_sin_garantizar_aprobacion(self, llamar):
        correcta = 'En la simulación de Bases de Datos, con un 7,0 en Proyecto, alcanzarías la nota mínima incluso con un 1,0 en lo pendiente. Tu nota final sería 4,6.'
        llamar.side_effect = [j(correcta + ' Sí, apruebas.'), j(correcta)]
        with medir_solicitud() as r:
            resultado = generar_respuesta('apruebo?', SIM + SUFIJO, ['Bases de Datos'])
        self.assertEqual(resultado, correcta + SUFIJO)
        self.assertEqual(r['reintento_motivo'], 'condiciones_academicas')
        self.assertEqual(r['generacion'], 'generada')

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_reintento_no_relaja_validacion(self, llamar):
        llamar.side_effect = [j(CORRECTA.replace('Bases de Datos','Inglés')), j(CORRECTA.replace('4,5','6,5'))]
        with medir_solicitud() as r:
            self.assertEqual(generar_respuesta('promedio?', HECHOS, ['Bases de Datos']), HECHOS)
        self.assertEqual(r['generacion'], 'respaldo_validacion')
        self.assertEqual(r['motivo_validacion'], 'cifras')
        self.assertEqual(llamar.call_count, 2)

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_sin_reintento_si_valida(self, llamar):
        llamar.return_value = j(CORRECTA)
        self.assertEqual(generar_respuesta('promedio?', HECHOS, ['Bases de Datos']), CORRECTA)
        llamar.assert_called_once()

    @patch.dict('os.environ', {'ASISYOU_GENERATION_RETRY':'false'})
    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_desactivar_reintento(self, llamar):
        llamar.return_value = j(CORRECTA.replace('Bases de Datos','Inglés'))
        self.assertEqual(generar_respuesta('promedio?', HECHOS, ['Bases de Datos']), HECHOS)
        llamar.assert_called_once()

    @patch('api.asistente.ia.generacion.perf_counter', side_effect=[0, 20])
    @patch.dict('os.environ', {'ASISYOU_RETRY_MAX_FIRST_S':'15'})
    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_sin_reintento_si_primera_llamada_lenta(self, llamar, reloj):
        llamar.return_value = j(CORRECTA.replace('Bases de Datos','Inglés'))
        self.assertEqual(generar_respuesta('promedio?', HECHOS, ['Bases de Datos']), HECHOS)
        llamar.assert_called_once()

    @patch('api.asistente.ia.generacion.llamar_ollama')
    def test_fallo_del_reintento(self, llamar):
        llamar.side_effect = [j(CORRECTA.replace('Bases de Datos','Inglés')), None]
        with medir_solicitud() as r:
            self.assertEqual(generar_respuesta('promedio?', HECHOS, ['Bases de Datos']), HECHOS)
        self.assertEqual(r['generacion'], 'respaldo_validacion')
        self.assertEqual(r['motivo_validacion'], 'asignaturas')
        self.assertEqual(llamar.call_count, 2)

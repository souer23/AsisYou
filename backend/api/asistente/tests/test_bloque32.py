"""Regresiones de redacción observadas en las 67 consultas."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
import json
from api.asistente.ia.generacion import generar_respuesta, motivo_rechazo
from api.asistente.conversacion.flujo import conversar

class Bloque32Tests(unittest.TestCase):
    def test_no_hablar_como_estudiante(self):
        self.assertEqual(motivo_rechazo('Llevo un promedio de 4,5 en Bases de Datos.',
                         'En Bases de Datos tu promedio es 4,5.', ('Bases de Datos',)), 'perspectiva')

    def test_no_agregar_comentarios_de_aprobacion(self):
        hechos='En Bases de Datos tienes Prueba 1: 5,0.'
        salida=hechos+' No se especifica la nota mínima final exigida.'
        with patch('api.asistente.ia.generacion.llamar_ollama', return_value=json.dumps({'respuesta':salida})) as llamada:
            self.assertEqual(generar_respuesta('Mis notas', hechos, ('Bases de Datos',)), hechos)
            llamada.assert_called_once()

    def test_redaccion_valida_sin_comentarios(self):
        hechos='En Bases de Datos tienes Prueba 1: 5,0.'
        salida='Tu nota de Prueba 1 en Bases de Datos es 5,0.'
        with patch('api.asistente.ia.generacion.llamar_ollama', return_value=json.dumps({'respuesta':salida})):
            self.assertEqual(generar_respuesta('Mis notas', hechos, ('Bases de Datos',)), salida)

    def test_confirmacion_sin_pregunta_pendiente(self):
        ctx={'intencion':'NOTAS','inscripcion_id':1}
        curso=NS(pk=1,seccion=NS(asignatura=NS(nombre='Bases de Datos',codigo='BDD101'),nombre_seccion='001'))
        est=NS(usuario=NS(first_name='Camila'))
        r,nuevo=conversar(est,'Sí, ese',ctx,[curso],{},lambda *_:self.fail('No debe clasificar'),lambda *_:None)
        self.assertEqual(nuevo,ctx)
        self.assertIn('Qué más quieres consultar',r)

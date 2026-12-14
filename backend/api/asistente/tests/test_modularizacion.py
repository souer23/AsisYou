"""Pruebas aisladas de los límites de integración y presentación."""
import os
import sys
import unittest
from decimal import Decimal
from types import SimpleNamespace as NS, ModuleType
from unittest.mock import MagicMock, patch
from api.asistente.configuracion import activo, entero
from api.asistente.academico.evaluaciones import describir_promedio, resumen_pendientes
from api.asistente.academico.proveedor_datos import inscripciones_activas, evaluaciones_y_notas

class ModularizacionTests(unittest.TestCase):
    def test_promedio_pendientes(self):
        evs=[NS(id=1,nombre='Prueba 1'),NS(id=2,nombre='Proyecto')]
        datos={'promedio_actual':'5.0','nota_final':None}
        t=describir_promedio('Bases de Datos',datos,detalle_notas='Prueba 1: 5,0',pendientes=resumen_pendientes(evs,{1:object()}))
        self.assertIn('Pendientes de calificación: Proyecto.',t)
        self.assertNotIn('nota mínima',t)
    def test_promedio_sin_notas(self):
        t=describir_promedio('Inglés',{'promedio_actual':None,'nota_final':None},pendientes='Actividad 1')
        self.assertIn('aún no tienes calificaciones registradas',t)
        self.assertIn('Actividad 1',t)
    def test_configuracion(self):
        with patch.dict(os.environ,{'TEST_FLAG':'false','TEST_INT':'999'}):
            self.assertFalse(activo('TEST_FLAG'))
            self.assertEqual(entero('TEST_INT',3,1,10),10)
    def test_configuracion_invalida(self):
        with patch.dict(os.environ,{'TEST_INT':'x'}):
            self.assertEqual(entero('TEST_INT',3),3)
    def test_inscripciones_autorizadas(self):
        m=ModuleType('api.models'); m.Inscripcion=MagicMock()
        estudiante=object()
        with patch.dict(sys.modules,{'api.models':m}):
            inscripciones_activas(estudiante)
        m.Inscripcion.objects.filter.assert_called_once_with(estudiante=estudiante,estado='Activa')
    def test_notas_limitadas_a_inscripcion(self):
        m=ModuleType('api.models'); m.Evaluacion=MagicMock(); m.Nota=MagicMock()
        ins=NS(seccion=object()); ev=NS(id=7)
        m.Evaluacion.objects.filter.return_value.order_by.return_value=[ev]
        m.Nota.objects.filter.return_value=[]
        with patch.dict(sys.modules,{'api.models':m}):
            evaluaciones_y_notas(ins)
        m.Nota.objects.filter.assert_called_once_with(inscripcion=ins,evaluacion__in=[ev])

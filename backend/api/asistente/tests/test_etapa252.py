"""Regresiones de presentación, confirmación y recuperación documental."""
import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.evaluaciones import describir_promedio, describir_evaluaciones, resumen_notas
from api.asistente.ia.generacion import motivo_rechazo
from api.asistente.documental.recuperacion import terminos, ordenar_fragmentos, consulta_documental_explicita
from api.asistente.respuestas import formato_porcentaje
from api.asistente.documental.fragmentacion import fragmentar_texto


class Etapa252(unittest.TestCase):
    def setUp(self):
        self.r = {'nota_final':None, 'promedio_actual':'6.0', 'nota_minima':'4.0',
                  'nota_necesaria':'1.9', 'alcanzable':True, 'peso_pendiente':'50'}
        self.evs = [NS(id=1,nombre='Actividad 1',fecha=date(2026,10,1),ponderacion=Decimal('50')),
                    NS(id=2,nombre='Actividad 2',fecha=date(2026,10,28),ponderacion=Decimal('50'))]
        self.notas = {1:NS(calificacion=Decimal('6.0'))}

    def test_resumen_solo_notas_reales(self):
        detalle = resumen_notas(self.evs, self.notas)
        self.assertEqual(detalle, 'Actividad 1: 6,0 (50%)')
        respuesta = describir_promedio('Inglés Online',self.r,detalle_notas=detalle)
        self.assertIn('promedio actual es 6,0',respuesta)
        self.assertNotIn('Actividad 2',respuesta)
        self.assertNotIn('nota mínima',respuesta)

    def test_todas_las_notas(self):
        self.notas[2] = NS(calificacion=Decimal('4.0'))
        self.r['nota_final'] = '5.0'
        texto = describir_promedio('Inglés Online',self.r,detalle_notas=resumen_notas(self.evs,self.notas))
        self.assertIn('nota final es 5,0',texto)
        self.assertIn('Actividad 2: 4,0',texto)

    def test_promedio_parcial_no_negacion(self):
        hechos = 'En Inglés Online, tu promedio actual es 6,0. Actividad 1: 6,0 (50%). Sin nota registrada: Actividad 2 (50%).'
        self.assertEqual(motivo_rechazo(hechos+' No se puede calcular un promedio actual.',hechos), 'condiciones_academicas')
        self.assertIsNone(motivo_rechazo(hechos,hechos))

    def test_evaluaciones_no_repetir_fechas_pasadas(self):
        hoy = date(2026,12,13)
        t = describir_evaluaciones('Inglés Online',self.evs,self.notas,hoy,formato_porcentaje)
        self.assertIn('Actividad 2 (50%)',t)
        self.assertNotIn('28/10/2026',t)
        self.assertIn('28/10/2026',describir_evaluaciones('Inglés Online',self.evs,self.notas,hoy,formato_porcentaje,True))

    def test_confirmacion_reconsulta_asistencia(self):
        curso = NS(pk=7,seccion=NS(asignatura=NS(nombre='Bases de Datos',codigo='BDD101'),nombre_seccion='001'))
        est = NS(usuario=NS(first_name='Camila'))
        contexto={'intencion':'ASISTENCIA','detalle':'MARGEN','inscripcion_id':7}
        resp,nuevo=conversar(est,'segura?',contexto,[curso],{'ASISTENCIA':lambda cs:'CALCULO COMPLETO'},
                              lambda *_:self.fail('No necesita reinterpretar'),lambda *_:None,
                              {('ASISTENCIA','MARGEN'):lambda cs:'MARGEN'})
        self.assertEqual(resp,'CALCULO COMPLETO')
        self.assertEqual(nuevo['inscripcion_id'],7)

    def test_no_asistir_recuperacion(self):
        q = 'qué hago si no puedo asistir a un examen?'
        self.assertTrue(consulta_documental_explicita(q))
        self.assertIn('falta',terminos(q))
        a=NS(orden=1,documento=NS(titulo='Evaluaciones'),contenido='Inasistencia a una evaluación: presentar una justificación por enfermedad.')
        b=NS(orden=2,documento=NS(titulo='Solicitudes'),contenido='Certificado de alumno regular.')
        self.assertEqual(ordenar_fragmentos(q,[a,b]),[a])

    def test_ausencia_no_confunde_consulta_personal(self):
        self.assertFalse(consulta_documental_explicita('cuantas faltas tengo en bases de datos?'))
        self.assertTrue(consulta_documental_explicita('qué hago si no podré rendir una prueba?'))

    def test_fragmentos_articulos_completos(self):
        texto = "1. Evaluaciones\nHay varias evaluaciones.\n2. Examen\nEl examen final no es obligatorio en todas las asignaturas."
        partes = fragmentar_texto(texto, tamano=100, solape=15)
        self.assertEqual(len(partes),2)
        self.assertIn('El examen final no es obligatorio',partes[1])

    def test_fragmentos_largos_terminan_en_oraciones(self):
        partes=fragmentar_texto('El examen es opcional. No se exige a todos. Las ponderaciones son variables.', tamano=45, solape=15)
        self.assertTrue(all(len(f)<=45 for f in partes))
        self.assertIn('No se exige a todos.', ' '.join(partes))

    def test_nota_necesaria_peso(self):
        t=describir_promedio('Inglés Online',self.r,True)
        self.assertIn('1,9',t)
        self.assertIn('juntas valen el 50% de tu nota final',t)

if __name__ == '__main__':
    unittest.main()

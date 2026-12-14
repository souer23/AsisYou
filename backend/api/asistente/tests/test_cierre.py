"""Regresiones de cierre: generación, rutas de avisos y filtros ORM simulados."""
import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from api.asistente.ia.generacion import generar_respuesta, motivo_rechazo
from api.asistente.ia.cliente import medir_solicitud
from api.asistente.ia.interpretacion import validar_interpretacion
from api.asistente.conversacion.flujo import conversar
from api.asistente.academico.avisos import consultar_avisos, consultar_avisos_importantes, describir_avisos, serializar_aviso
from api.asistente.academico.detalles import detectar_detalle

NOMBRE='Bases de Datos'
PROMEDIO='En Bases de Datos, tu promedio actual es 4,5. Notas registradas: Prueba 1: 5,0 (25%); Prueba 2: 4,0 (25%). Pendientes de calificación: Proyecto; Examen final.'
SIM='Simulación de Bases de Datos\nProyecto: 7,0\n\nSí, alcanzarías la nota mínima incluso si obtienes un 1,0 en todas las evaluaciones que quedan pendientes.\nEn ese escenario, tu nota final sería 4,6.\n\nEsta simulación no modifica tus notas reales. También debes cumplir los requisitos de asistencia.'

def j(t): return json.dumps({'respuesta':t})

class GeneracionCierreTests(unittest.TestCase):
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Llevas un promedio actual de 4,5 en Bases de Datos.'))
    def test_promedio_registro_real(self, llamar):
        with medir_solicitud() as m:
            r=generar_respuesta('oye cuanto promedio llevo?',PROMEDIO,[NOMBRE],tipo='PROMEDIO')
        self.assertEqual(m['generacion'],'generada');self.assertIn('Prueba 1: 5,0',r);self.assertIn('Pendientes de calificación',r)
        llamar.assert_called_once()
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('En Bases de Datos, tu promedio actual es 5,5.'))
    def test_promedio_no_cifra_inventada(self, llamar):
        self.assertEqual(generar_respuesta('promedio?',PROMEDIO,[NOMBRE],tipo='PROMEDIO'),PROMEDIO)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Tu nota final en Bases de Datos es 4,5.'))
    def test_promedio_no_confunde_final(self, llamar):
        self.assertEqual(generar_respuesta('promedio?',PROMEDIO,[NOMBRE],tipo='PROMEDIO'),PROMEDIO)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Sí, alcanzarías la nota mínima incluso con un 1,0 en lo pendiente. En ese escenario tu nota final sería 4,6.'))
    def test_simulacion_cabecera_conservada(self,llamar):
        with medir_solicitud() as m:
            r=generar_respuesta('apruebo?',SIM,[NOMBRE],tipo='SIMULACION')
        self.assertEqual(m['generacion'],'generada');self.assertIn('Proyecto: 7,0',r);self.assertIn('asistencia',r)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Sí, apruebas. Con un 1,0 terminarías con 4,6.'))
    def test_simulacion_no_garantiza(self,llamar):
        self.assertEqual(generar_respuesta('apruebo?',SIM,[NOMBRE],tipo='SIMULACION'),SIM)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('No alcanzarías la nota mínima con un 1,0. Tu nota final sería 4,6.'))
    def test_simulacion_no_invierte_conclusion(self,llamar):
        self.assertEqual(generar_respuesta('apruebo?',SIM,[NOMBRE],tipo='SIMULACION'),SIM)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Tu promedio en Bases de Datos es 4,5. Asignatura requerida: Bases de Datos.'))
    def test_no_filtra_etiqueta_interna(self,llamar):
        r=generar_respuesta('promedio?',PROMEDIO,[NOMBRE],tipo='PROMEDIO'); self.assertNotIn('Asignatura requerida',r);self.assertTrue(r.startswith('Tu promedio'))
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Sí, tienes avisos publicados.'))
    def test_avisos_vacios_no_inventa(self,llamar):
        h='No tienes avisos publicados.'; self.assertEqual(generar_respuesta('avisos?',h,tipo='AVISOS'),h)
    @patch('api.asistente.ia.generacion.llamar_ollama',return_value=j('Solo hay un seminario.'))
    def test_avisos_no_omite_titulo(self,llamar):
        h='Revisión de notas (General de la universidad; prioridad alta). Remitente: Coordinación. Revisa tus calificaciones.'
        self.assertEqual(generar_respuesta('avisos?',h,tipo='AVISOS'),h)

class AvisosTests(unittest.TestCase):
    def setUp(self):
        self.cursos=[NS(pk=1,seccion_id=10,seccion=NS(asignatura=NS(nombre=NOMBRE,codigo='BDD101'),nombre_seccion='001')),NS(pk=2,seccion_id=11,seccion=NS(asignatura=NS(nombre='Inglés Online',codigo='ING101'),nombre_seccion='001'))]
        self.est=NS(usuario=NS(first_name='Camila'))
    def turno(self,q,ctx=None):
        def avisos(cs,*,incluir_generales): return ('general' if incluir_generales else 'seccion')+':'+','.join(str(c.pk) for c in cs)
        def importantes(cs,*,incluir_generales): return 'ALTA '+avisos(cs,incluir_generales=incluir_generales)
        return conversar(self.est,q,ctx or {},self.cursos,{'AVISOS':avisos},lambda *_:self.fail('ruta directa'),lambda *_:None,{('AVISOS','IMPORTANTE'):importantes})
    def test_general(self):
        r,c=self.turno('que avisos tengo?');self.assertEqual(r,'general:1,2')
    def test_importantes(self):
        r,c=self.turno('tengo algun aviso importante?');self.assertEqual(r,'ALTA general:1,2')
    def test_seccion(self):
        r,c=self.turno('hay avisos de bases de datos?');self.assertEqual(r,'seccion:1')
    def test_contexto(self):
        r,c=self.turno('que avisos tengo?');r,c=self.turno('y en ingles?',c);self.assertEqual(r,'seccion:2')
    def test_sin_asignaturas(self):
        self.cursos=[];r,c=self.turno('que avisos tengo?');self.assertEqual(r,'general:')
    def test_ramo_no_autorizado(self):
        r,c=self.turno('hay avisos de Arquitectura?');self.assertIn('No encontré',r)
    def test_diagnostico_no_disponible(self):
        self.assertIsNone(validar_interpretacion({'intencion':'DIAGNOSTICO','alcance':'GENERAL','asignatura':None},'como voy?'))
        r,c=self.turno('como voy en general?');self.assertIn('notas',r)
    @patch('api.asistente.academico.avisos.avisos_visibles')
    def test_importantes_usa_filtro(self,consultar):
        consultar.return_value=[]
        self.assertIn('prioridad alta',consultar_avisos_importantes(self.cursos,incluir_generales=False))
        consultar.assert_called_once_with(self.cursos,incluir_generales=False,solo_importantes=True)
    def test_original_serializado(self):
        a=NS(pk=5,titulo='Aviso',contenido='Texto original',remitente='UTM',prioridad='ALTA',fecha_publicacion=datetime(2026,12,14,tzinfo=timezone.utc),seccion_id=None)
        r=serializar_aviso(a);self.assertEqual(r['contenido'],'Texto original');self.assertIsNone(r['asignatura'])
        self.assertIn('Texto original',describir_avisos([r]))

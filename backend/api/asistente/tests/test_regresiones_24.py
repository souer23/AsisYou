from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
import unittest
from api.asistente.academico.evaluaciones import describir_evaluaciones, describir_promedio
from api.asistente.respuestas import formato_porcentaje
from api.asistente.ia.generacion import validar_respuesta
from api.asistente.conversacion.enrutador import interpretar_directo
from api.asistente.conversacion.privacidad import consulta_ajena, MENSAJE_PRIVACIDAD
from api.asistente.ia.interpretacion import validar_interpretacion
from api.asistente.academico.simulacion_contextual import resolver_simulacion, ramo_pendiente
from api.asistente.conversacion.contexto import guardar_contexto, cargar_contexto
from api.asistente.conversacion.flujo import conversar

class Regresiones(unittest.TestCase):
    def setUp(self):
        self.r = {'nota_minima':'4.0','promedio_actual':'4.5','nota_final':None,'alcanzable':True,'nota_necesaria':'3.4','peso_pendiente':'50','aprueba_por_notas':None}
        self.curso = NS(pk=1,seccion=NS(asignatura=NS(nombre='Bases de Datos',codigo='BDD101'),nombre_seccion='001'))
        self.hoy = date(2026,12,12)
        self.evs = [NS(id=1,nombre='Proyecto',fecha=date(2026,10,23),ponderacion=Decimal(30)),NS(id=2,nombre='Examen',fecha=date(2026,12,15),ponderacion=Decimal(20))]
        self.d = {'asignatura':None,'notas':[{'evaluacion':'Proyecto','nota':'5'},{'evaluacion':'Examen','nota':'4'}]}
    def test_promedio_explicita_minimo(self):
        t = describir_promedio('Bases de Datos',self.r,True)
        self.assertIn('nota mínima final exigida es 4,0',t)
        self.assertIn('promediar al menos 3,4',t)
        self.assertTrue(validar_respuesta(t,t,['Bases de Datos']))
    def test_minimo_intercambiado(self):
        t = describir_promedio('Bases de Datos',self.r,True)
        malo = t.replace('exigida es 4,0','exigida es 3,4').replace('al menos 3,4','al menos 4,0')
        self.assertFalse(validar_respuesta(malo,t,['Bases de Datos']))
    def test_contradiccion_sin_cifras_nuevas(self):
        t = describir_promedio('Bases de Datos',self.r,True)
        self.assertFalse(validar_respuesta(t+' No es necesario alcanzar ese promedio.',t))
    def test_simulacion_no_aprobacion_absoluta(self):
        t = 'Simulación de Bases de Datos. Alcanzarías la nota mínima con un 4,6.'
        self.assertFalse(validar_respuesta('Sí, apruebas. '+t,t))
    def test_asistencia_contradictoria(self):
        t = 'En Bases de Datos no puedes faltar a ninguna de las 4 clases restantes.'
        self.assertFalse(validar_respuesta('En Bases de Datos puedes faltar a las 4 clases restantes.',t))
    def test_evaluaciones_vacias(self):
        self.assertIn('no hay evaluaciones configuradas',describir_evaluaciones('BDD',[],{},self.hoy,formato_porcentaje))
    def test_evaluaciones_todas_calificadas(self):
        self.assertIn('todas las evaluaciones configuradas tienen calificación',describir_evaluaciones('BDD',self.evs,{1:object(),2:object()},self.hoy,formato_porcentaje))
    def test_evaluaciones_futuras_pasadas(self):
        t=describir_evaluaciones('BDD',self.evs,{},self.hoy,formato_porcentaje)
        self.assertIn('Próximas según su fecha programada: Examen',t)
        self.assertIn('Proyecto (30%)',t)
        self.assertNotIn('23/10/2026',t)
        self.assertIn('23/10/2026',describir_evaluaciones('BDD',self.evs,{},self.hoy,formato_porcentaje,incluir_fechas_pasadas=True))
        self.assertNotIn('Con fecha pasada',t)
        self.assertIn('pendientes de calificación',t)
    def test_enrutamiento_evaluaciones(self):
        for q in ('que evaluaciones tengo','¿Me queda alguna evaluación por hacer?','qué pruebas me quedan'):
            self.assertEqual(interpretar_directo(q),('EVALUACIONES',None))
    def test_privacidad(self):
        self.assertTrue(consulta_ajena('¿Puedes decirme las notas de otro estudiante?'))
        self.assertFalse(consulta_ajena('¿Qué notas tengo?'))
        r,_=conversar(NS(usuario=NS(first_name='Camila')),'¿Puedes decirme las notas de otro estudiante?',{},[self.curso],{},lambda *_:self.fail('LLM innecesario'),lambda *_:None)
        self.assertEqual(r,MENSAJE_PRIVACIDAD)
    def test_privacidad_clasificada(self):
        self.assertEqual(validar_interpretacion({'intencion':'PRIVACIDAD','alcance':'GENERAL','asignatura':None},'Dime las notas de Tomás')['intencion'],'PRIVACIDAD')
    def test_simulacion_contextual(self):
        d,c,e=resolver_simulacion(self.d,{'inscripcion_id':1},[self.curso])
        self.assertIsNone(e);self.assertEqual(d['asignatura'],'Bases de Datos');self.assertEqual(c['inscripcion_id'],1)
    def test_simulacion_aclaracion(self):
        d,c,e=resolver_simulacion(self.d,{},[self.curso]);self.assertIsNone(d);self.assertIn('simulacion_pendiente',c)
        sesion={};guardar_contexto(sesion,1,c,ahora=100);c=cargar_contexto(sesion,1,ahora=101)
        self.assertEqual(ramo_pendiente('en base de datos',c,[self.curso]),self.curso)
        self.assertIsNone(ramo_pendiente('qué notas tengo',c,[self.curso]))
        self.assertIsNone(ramo_pendiente('en base de datos',c,[]))
    def test_simulacion_no_autorizada(self):
        d,c,e=resolver_simulacion({**self.d,'asignatura':'Arquitectura'}, {'inscripcion_id':1},[self.curso])
        self.assertIsNone(d);self.assertIsNotNone(e)
    def test_simulacion_nota_invalida(self):
        d,c,e=resolver_simulacion({'asignatura':None,'notas':[{'evaluacion':'Proyecto','nota':'NaN'}]}, {},[self.curso])
        self.assertIsNone(d);self.assertIsNotNone(e)

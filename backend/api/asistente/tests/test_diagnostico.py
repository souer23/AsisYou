"""Diagnóstico combinado con resultados de cálculo simulados; sin BD ni Ollama."""
import unittest
from types import SimpleNamespace as NS
from api.asistente.academico.diagnostico import describir_diagnostico
from api.asistente.conversacion.flujo import conversar
from api.asistente.ia.interpretacion import validar_interpretacion
from api.asistente.ia.generacion import motivo_rechazo

NOTAS = dict(nota_final=None, promedio_actual='4.5', nota_minima='4.0',
             nota_necesaria='3.4', alcanzable=True, peso_pendiente='50', aprueba_por_notas=None)
ASISTENCIA = dict(requiere_asistencia=True, clases_realizadas=10, clases_presentes=6,
                  clases_restantes=4, clases_necesarias=4, porcentaje_actual='60',
                  asistencia_minima='70', porcentaje_maximo='71.43', alcanzable=True)

class DiagnosticoTests(unittest.TestCase):
    def test_camila_sin_margen(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,ASISTENCIA)
        for dato in ('4,5','3,4','60%','70%','Prioriza asistir a todas','no garantiza la aprobación'):
            self.assertIn(dato,t)
        self.assertIsNone(motivo_rechazo(t,t,['Bases de Datos']))
    def test_notas_imposibles(self):
        t=describir_diagnostico('Bases de Datos',{**NOTAS,'alcanzable':False,'nota_necesaria':None},ASISTENCIA)
        self.assertIn('No alcanzarías la nota mínima final',t)
        self.assertIn('no puedes cumplir al menos uno',t)
    def test_asistencia_imposible(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,{**ASISTENCIA,'alcanzable':False,'clases_necesarias':5})
        self.assertIn('No alcanzarías el mínimo de asistencia',t)
        self.assertIn('no puedes cumplir al menos uno',t)
    def test_registros_incompletos(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,{'error':'Faltan registros de asistencia.'})
        self.assertIn('Falta información para evaluar ambos requisitos',t)
    def test_ingles_sin_minimo(self):
        t=describir_diagnostico('Inglés Online',NOTAS,{'requiere_asistencia':False})
        self.assertIn('no se exige un porcentaje mínimo',t)
        self.assertIn('Prioriza las evaluaciones pendientes',t)
    def test_sin_clases(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,{**ASISTENCIA,'clases_realizadas':0,'clases_restantes':0})
        self.assertIn('Falta información',t)
    def test_notas_finales(self):
        t=describir_diagnostico('Inglés Online',{**NOTAS,'nota_final':'5.0','aprueba_por_notas':True}, {'requiere_asistencia':False})
        self.assertIn('Cumples los requisitos de calificaciones y asistencia evaluados',t)
        self.assertIn('no garantiza la aprobación',t)
    def test_sin_notas(self):
        t=describir_diagnostico('Bases de Datos',{**NOTAS,'promedio_actual':None,'nota_necesaria':'4.0','peso_pendiente':'100'},ASISTENCIA)
        self.assertIn('Aún no tienes calificaciones registradas',t)
    def test_guardar_conclusion(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,ASISTENCIA)
        self.assertEqual(motivo_rechazo(t.replace('Prioriza asistir a todas','Puedes faltar a todas'),t,['Bases de Datos']),'condiciones_academicas')
    def test_no_garantizar_aprobacion(self):
        t=describir_diagnostico('Bases de Datos',NOTAS,ASISTENCIA)
        self.assertEqual(motivo_rechazo(t+' Sí, apruebas.',t,['Bases de Datos']),'condiciones_academicas')

class RutaDiagnosticoTests(unittest.TestCase):
    def setUp(self):
        self.cursos=[NS(pk=1,seccion=NS(asignatura=NS(nombre='Bases de Datos',codigo='BDD101'),nombre_seccion='001')),
                     NS(pk=2,seccion=NS(asignatura=NS(nombre='Inglés Online',codigo='ING101'),nombre_seccion='001'))]
        self.est=NS(usuario=NS(first_name='Camila'))
        self.ops={k:lambda cs,k=k:k+': '+', '.join(c.seccion.asignatura.nombre for c in cs) for k in ('DIAGNOSTICO','PROMEDIO','ASISTENCIA','NOTAS','EVALUACIONES')}
    def turno(self,q,ctx=None,interpretar=None):
        return conversar(self.est,q,ctx or {},self.cursos,self.ops,interpretar or (lambda *_:self.fail('Ruta directa esperada')),lambda *_:'SIMULACION')
    def test_diagnostico_explicito(self):
        r,c=self.turno('como voy en bases de datos?'); self.assertEqual(r,'DIAGNOSTICO: Bases de Datos'); self.assertEqual(c['inscripcion_id'],1)
    def test_diagnostico_con_pregunta_adicional(self):
        r,c=self.turno('como voy en bases de datos? voy a pasar?'); self.assertEqual(r,'DIAGNOSTICO: Bases de Datos')
    def test_recomendacion_contextual(self):
        r,c=self.turno('que deberia priorizar?',{'intencion':'DIAGNOSTICO','inscripcion_id':1}); self.assertEqual(r,'DIAGNOSTICO: Bases de Datos')
    def test_ambiguedad_aclaracion(self):
        r,c=self.turno('voy a pasar?'); self.assertIn('De qué ramo',r); r,c=self.turno('ingles',c); self.assertEqual(r,'DIAGNOSTICO: Inglés Online')
    def test_general(self):
        r,c=self.turno('como voy en general?'); self.assertEqual(r,'DIAGNOSTICO: Bases de Datos, Inglés Online'); self.assertNotIn('inscripcion_id',c)
    def test_no_confundir_promedio(self):
        r,c=self.turno('cuanto promedio llevo en ingles?'); self.assertEqual(r,'PROMEDIO: Inglés Online')
    def test_simulacion_no_confundir(self):
        r,c=self.turno('si me saco un 7 en el proyecto, apruebo?'); self.assertEqual(r,'SIMULACION')
    def test_interpretacion_llm(self):
        datos={'intencion':'DIAGNOSTICO','alcance':'ESPECIFICO','asignatura':'ingles','detalle':None}
        v=validar_interpretacion(datos,'estoy en riesgo en ingles?'); self.assertIsNotNone(v)
        r,c=self.turno('estoy en riesgo en ingles?',interpretar=lambda *_:v); self.assertEqual(r,'DIAGNOSTICO: Inglés Online')

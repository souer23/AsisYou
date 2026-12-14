"""Pruebas del contexto y las rutas sin PostgreSQL ni Ollama."""
import unittest
from types import SimpleNamespace as NS
from api.asistente.conversacion.contexto import cargar_contexto, guardar_contexto, CLAVE, DURACION
from api.asistente.conversacion.flujo import conversar


def curso(pk, nombre, codigo, seccion='001'):
    return NS(pk=pk, seccion=NS(asignatura=NS(nombre=nombre, codigo=codigo), nombre_seccion=seccion))


def respuesta(intencion):
    return lambda cursos: intencion + ': ' + ', '.join(c.seccion.asignatura.nombre for c in cursos)


class ConversacionTests(unittest.TestCase):
    def setUp(self):
        self.estudiante = NS(pk=1, usuario=NS(first_name='Camila'))
        self.cursos = [curso(11, 'Bases de Datos', 'BDD101'), curso(12, 'Inglés Online', 'ING101')]
        self.contexto = {}
        self.operaciones = {i: respuesta(i) for i in ('NOTAS', 'PROMEDIO', 'ASISTENCIA', 'EVALUACIONES')}
        self.llm = lambda *_: self.fail('La ruta directa no debe invocar al LLM')
        self.simular = lambda *_: 'SIMULACION ANTERIOR'

    def turno(self, mensaje):
        r, self.contexto = conversar(self.estudiante, mensaje, self.contexto, self.cursos, self.operaciones, self.llm, self.simular)
        return r

    def test_contexto_asistencia_implicita(self):
        self.turno('¿Qué notas tengo en Bases de Datos?')
        r = self.turno('¿Cómo voy con la asistencia?')
        self.assertIn('ASISTENCIA: Bases de Datos', r)
        self.assertNotIn('todos tus ramos', r)
        self.assertNotIn('Inglés Online', r)

    def test_general_prevalece(self):
        self.turno('¿Qué notas tengo en Bases de Datos?')
        self.assertEqual(self.turno('¿Cómo voy con la asistencia en general?'), 'ASISTENCIA: Bases de Datos, Inglés Online')
        self.assertNotIn('inscripcion_id', self.contexto)

    def test_todas_las_notas(self):
        self.turno('¿Qué promedio tengo en Bases de Datos?')
        self.assertEqual(self.turno('Todas mis notas'), 'NOTAS: Bases de Datos, Inglés Online')

    def test_continuacion(self):
        self.turno('¿Qué promedio tengo en Bases de Datos?')
        self.assertEqual(self.turno('¿Y qué nota necesito?'), 'PROMEDIO: Bases de Datos')
        self.assertEqual(self.turno('¿Y en Inglés?'), 'PROMEDIO: Inglés Online')
        self.assertEqual(self.contexto['inscripcion_id'], 12)

    def test_confirmar_sugerencia(self):
        self.assertEqual(self.turno('¿Qué promedio tengo en bas de daot?'), '¿Te refieres a Bases de Datos?')
        self.assertEqual(self.turno('Sí'), 'PROMEDIO: Bases de Datos')
        self.assertNotIn('pendiente', self.contexto)

    def test_rechazar_sugerencia(self):
        self.turno('¿Qué promedio tengo en bas de daot?')
        self.assertIn('ramo correcto', self.turno('No'))
        self.assertEqual(self.turno('Inglés'), 'PROMEDIO: Inglés Online')

    def test_ramo_desconocido_e_insistencia(self):
        self.assertIn('No encontré «arquitectura de software»', self.turno('¿Qué notas tengo en Arquitectura de Software?'))
        self.assertIn('Volví a revisar', self.turno('Oye, pero si yo tengo Arquitectura de Software'))
        self.assertEqual(self.turno('Ah, entonces Inglés'), 'NOTAS: Inglés Online')

    def test_inscripcion_aparece_entre_turnos(self):
        self.turno('¿Qué notas tengo en Arquitectura de Software?')
        self.cursos.append(curso(13, 'Arquitectura de Software', 'ARQ201'))
        self.assertEqual(self.turno('Pero si yo tengo Arquitectura de Software'), 'NOTAS: Arquitectura de Software')

    def test_repetir_nombre_desconocido(self):
        self.turno('¿Qué notas tengo en Arquitectura de Software?')
        self.assertIn('Volví a revisar', self.turno('Arquitectura de Software'))

    def test_consulta_nueva_prevalece(self):
        self.turno('¿Qué promedio tengo en bas de daot?')
        self.assertEqual(self.turno('¿Qué evaluaciones tengo pendientes?'), 'EVALUACIONES: Bases de Datos, Inglés Online')
        self.assertNotIn('pendiente', self.contexto)

    def test_ambiguedad_ordinal(self):
        self.cursos.extend([curso(13, 'Programación I', 'PRO101'), curso(14, 'Programación II', 'PRO102')])
        r = self.turno('¿Qué promedio tengo en Programación?')
        self.assertIn('Programación I; Programación II', r)
        self.assertEqual(self.turno('La segunda'), 'PROMEDIO: Programación II')

    def test_candidato_retirado(self):
        self.turno('¿Qué promedio tengo en bas de daot?')
        self.cursos.pop(0)
        self.assertIn('ya no está disponible', self.turno('Sí'))

    def test_contexto_retirado(self):
        self.turno('¿Qué notas tengo en Bases de Datos?')
        self.cursos.pop(0)
        self.assertIn('ramo', self.turno('¿Y cómo voy de asistencia?'))
        self.assertNotIn('inscripcion_id', self.contexto)

    def test_general_un_ramo_no_crea_contexto_especifico(self):
        self.cursos.pop()
        self.turno('¿Qué notas tengo?')
        self.assertNotIn('inscripcion_id', self.contexto)

    def test_inscripcion_no_autorizada(self):
        self.contexto = {'intencion': 'NOTAS', 'inscripcion_id': 999}
        self.assertNotIn('NOTAS:', self.turno('¿Y qué notas tengo?'))

    def test_simulacion_legacy(self):
        self.turno('¿Qué notas tengo en Bases de Datos?')
        self.assertEqual(self.turno('Si me saco un 7 en el proyecto de Bases de Datos, ¿apruebo?'), 'SIMULACION ANTERIOR')

    def test_interpretacion_flexible(self):
        self.llm = lambda *_: {'intencion': 'ASISTENCIA', 'alcance': 'ESPECIFICO', 'asignatura': 'Inglés'}
        self.assertEqual(self.turno('Quisiera saber si tengo faltas en Inglés'), 'ASISTENCIA: Inglés Online')

    def test_llm_aclaracion(self):
        self.turno('¿Qué notas tengo en Arquitectura de Software?')
        self.llm = lambda *_: {'intencion': 'ACLARACION', 'alcance': 'ESPECIFICO', 'asignatura': 'Inglés'}
        self.assertEqual(self.turno('En realidad quería decir Inglés, disculpa'), 'NOTAS: Inglés Online')

    def test_llm_no_disponible(self):
        self.llm = lambda *_: None
        self.assertIn('No pude interpretar', self.turno('Pregunta compleja'))
        self.assertEqual(self.turno('¿Qué notas tengo?'), 'NOTAS: Bases de Datos, Inglés Online')

    def test_reinicio(self):
        self.turno('¿Qué notas tengo en Bases de Datos?')
        self.turno('Nueva conversación')
        self.assertEqual(self.contexto, {})


class SesionTests(unittest.TestCase):
    def test_guardar_y_recuperar(self):
        sesion = {}
        datos = {'intencion': 'NOTAS', 'inscripcion_id': 11}
        guardar_contexto(sesion, 1, datos, ahora=100)
        self.assertEqual(cargar_contexto(sesion, 1, ahora=101), datos)

    def test_expiracion(self):
        sesion = {}
        guardar_contexto(sesion, 1, {'intencion': 'NOTAS'}, ahora=100)
        self.assertEqual(cargar_contexto(sesion, 1, ahora=100+DURACION+1), {})
        self.assertNotIn(CLAVE, sesion)

    def test_usuario_distinto(self):
        sesion = {}
        guardar_contexto(sesion, 1, {'inscripcion_id': 11}, ahora=100)
        self.assertEqual(cargar_contexto(sesion, 2, ahora=101), {})
        self.assertNotIn(CLAVE, sesion)

    def test_sesiones_separadas(self):
        a, b = {}, {}
        guardar_contexto(a, 1, {'inscripcion_id': 11}, ahora=100)
        guardar_contexto(b, 2, {'inscripcion_id': 12}, ahora=100)
        self.assertEqual(cargar_contexto(a, 1, ahora=101)['inscripcion_id'], 11)
        self.assertEqual(cargar_contexto(b, 2, ahora=101)['inscripcion_id'], 12)


if __name__ == '__main__':
    unittest.main()

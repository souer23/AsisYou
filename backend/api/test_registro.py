"""Integración: registro, sesión, CSRF y aislamiento de cuenta no vinculada."""
import json
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from api.models import Carrera, Estudiante


class RegistroTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.url = '/api/auth/register/'
        self.datos = dict(first_name='Laura', last_name='Prueba', username='laura_prueba',
                          password='Z8!nQ4p#rT2', confirm_password='Z8!nQ4p#rT2')
        self.env = patch.dict('os.environ', {'ASISYOU_ALLOW_REGISTRATION': 'true'})
        self.env.start(); self.addCleanup(self.env.stop)

    def post(self, url=None, datos=None):
        token = self.client.get('/api/auth/csrf/').json()['csrfToken']
        return self.client.post(url or self.url, json.dumps(self.datos if datos is None else datos),
                                content_type='application/json', HTTP_X_CSRFTOKEN=token)

    def test_registro_y_sesion(self):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(r.json()['user']['perfil_academico'])
        usuario = get_user_model().objects.get(username='laura_prueba')
        self.assertTrue(usuario.check_password(self.datos['password']))
        self.assertNotEqual(usuario.password, self.datos['password'])
        self.assertFalse(usuario.is_staff or usuario.is_superuser)
        self.assertFalse(Estudiante.objects.filter(usuario=usuario).exists())
        self.assertFalse(self.client.get('/api/auth/me/').json()['user']['perfil_academico'])

    def test_pendiente_sin_datos(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.client.get('/api/perfil/').status_code, 403)
        self.assertEqual(self.client.get('/api/documentos/').status_code, 403)
        self.assertEqual(self.client.get('/api/documentos/1/pdf/').status_code, 403)
        self.assertEqual(self.post('/api/chat/', {'message':'Mis notas'}).status_code, 403)

    def test_cierre_reingreso_y_vinculacion(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post('/api/auth/logout/', {}).status_code, 200)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)
        r = self.post('/api/auth/login/', {'username':self.datos['username'], 'password':self.datos['password']})
        self.assertEqual(r.status_code, 200)
        usuario = get_user_model().objects.get(username=self.datos['username'])
        carrera = Carrera.objects.create(codigo='TESTREG', nombre='Carrera ficticia')
        Estudiante.objects.create(usuario=usuario, carrera=carrera, numero_matricula='TESTREG01')
        self.assertTrue(self.client.get('/api/auth/me/').json()['user']['perfil_academico'])
        self.assertEqual(self.client.get('/api/perfil/').json()['total_asignaturas'], 0)

    def test_password_requisitos(self):
        for clave in ['A1!bc', 'ab8!cdefgh', 'Ab!cdefghi', 'Ab8cdefghi']:
            with self.subTest(clave=clave):
                r = self.post(datos={**self.datos, 'password':clave, 'confirm_password':clave})
                self.assertEqual(r.status_code, 400)
        self.assertFalse(get_user_model().objects.filter(username=self.datos['username']).exists())

    def test_confirmacion(self):
        self.assertEqual(self.post(datos={**self.datos, 'confirm_password':'distinta'}).status_code, 400)

    def test_usuario_duplicado(self):
        get_user_model().objects.create_user(username='LAURA_PRUEBA')
        self.assertEqual(self.post().status_code, 409)

    def test_no_elevacion_permisos(self):
        self.assertEqual(self.post(datos={**self.datos, 'is_staff':True}).status_code, 400)
        self.assertEqual(self.post(datos={**self.datos, 'estudiante_id':1}).status_code, 400)

    def test_csrf(self):
        self.assertEqual(self.client.post(self.url, json.dumps(self.datos), content_type='application/json').status_code, 403)

    def test_json_invalido(self):
        self.assertEqual(self.post(datos=[]).status_code, 400)
        self.assertEqual(self.post('/api/auth/login/', []).status_code, 400)

    def test_registro_desactivable(self):
        with patch.dict('os.environ', {'ASISYOU_ALLOW_REGISTRATION':'false'}):
            self.assertEqual(self.post().status_code, 403)

    def test_sesion_existente(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post(datos={**self.datos, 'username':'otro_usuario'}).status_code, 409)

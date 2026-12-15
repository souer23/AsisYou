"""Pruebas de integración del catálogo documental (base de datos de pruebas)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from api.models import Carrera, DocumentoInstitucional, Estudiante


class DocumentosPortalTests(TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        base = Path(temporal.name)
        (base / 'reglamentos_pdf').mkdir()
        (base / 'reglamentos_pdf' / 'reglamento.pdf').write_bytes(b'%PDF-1.4\n%%EOF\n')
        (base / 'privado.pdf').write_bytes(b'%PDF-1.4\nPRIVADO\n')
        override = override_settings(BASE_DIR=base)
        override.enable()
        self.addCleanup(override.disable)
        usuario = get_user_model().objects.create_user(username='prueba_documentos')
        carrera = Carrera.objects.create(nombre='Informática', codigo='TESTDOC')
        Estudiante.objects.create(usuario=usuario, carrera=carrera, numero_matricula='TESTDOC01')
        self.usuario = usuario
        self.activo = self.documento('Activo', 'reglamentos_pdf/reglamento.pdf')
        self.inactivo = self.documento('Inactivo', 'reglamentos_pdf/reglamento.pdf', 'INACTIVO')
        self.inseguro = self.documento('Inseguro', 'reglamentos_pdf/../privado.pdf')
        self.client = APIClient()

    def documento(self, titulo, ruta, estado='ACTIVO'):
        return DocumentoInstitucional.objects.create(titulo=titulo, tipo='REGLAMENTO', ruta_archivo=ruta, estado=estado)

    def url(self, doc):
        return f'/api/documentos/{doc.pk}/pdf/'

    def test_anonimo(self):
        self.assertIn(self.client.get('/api/documentos/').status_code, (401,403))
        self.assertIn(self.client.get(self.url(self.activo)).status_code, (401,403))

    def test_catalogo(self):
        self.client.force_login(self.usuario)
        r = self.client.get('/api/documentos/')
        self.assertEqual(r.status_code, 200)
        items = {d['id']: d for d in r.json()['documentos']}
        self.assertTrue(items[self.activo.pk]['disponible'])
        self.assertFalse(items[self.inseguro.pk]['disponible'])
        self.assertNotIn(self.inactivo.pk, items)
        self.assertNotIn('ruta_archivo', items[self.activo.pk])

    def test_pdf_y_restricciones(self):
        self.client.force_login(self.usuario)
        r = self.client.get(self.url(self.activo))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertIn('inline', r['Content-Disposition'])
        self.assertTrue(b''.join(r.streaming_content).startswith(b'%PDF'))
        r.close()
        self.assertEqual(self.client.get(self.url(self.inactivo)).status_code, 404)
        self.assertEqual(self.client.get(self.url(self.inseguro)).status_code, 404)

"""Ingesta documental del prototipo: conservar estado y actualizar atómicamente."""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from pypdf import PdfReader
from api.models import DocumentoInstitucional, FragmentoDocumento


def extraer_texto_pdf(ruta_pdf: Path) -> str:
    lector = PdfReader(str(ruta_pdf))
    partes = []
    for i, pagina in enumerate(lector.pages, start=1):
        texto = (pagina.extract_text() or '').strip()
        if texto:
            partes.append(f'[Página {i}]\n{texto}')
    return '\n\n'.join(partes)


def fragmentar_texto(texto, tamano=600, solape=100):
    if not 0 <= solape < tamano:
        raise ValueError('El solape debe ser menor que el tamaño.')
    texto = ' '.join(texto.split())
    chunks, inicio = [], 0
    while inicio < len(texto):
        fin = min(inicio + tamano, len(texto))
        if fin < len(texto):
            corte = texto.rfind(' ', inicio, fin + 1)
            if corte > inicio + solape:
                fin = corte
        chunks.append(texto[inicio:fin].strip())
        if fin == len(texto):
            break
        nuevo = max(inicio + 1, fin - solape)
        # Avanzar al límite de palabra sin crear un bucle si hay palabras largas.
        limite = texto.find(' ', nuevo, fin)
        inicio = limite + 1 if limite >= 0 else nuevo
    return [c for c in chunks if c]


def inferir_tipo_documento(nombre_archivo):
    nombre = nombre_archivo.lower()
    if 'reglamento' in nombre or 'normativa' in nombre:
        return 'REGLAMENTO'
    if 'protocolo' in nombre:
        return 'PROTOCOLO'
    if any(p in nombre for p in ('guia','guía','procedimiento')):
        return 'GUIA'
    return 'OTRO'


class Command(BaseCommand):
    help = 'Carga PDF de reglamentos y actualiza sus fragmentos, conservando el estado existente.'

    def handle(self, *args, **options):
        carpeta = Path(settings.BASE_DIR) / 'reglamentos_pdf'
        pdfs = sorted(carpeta.glob('*.pdf'))
        if not pdfs:
            raise CommandError(f'No se encontraron PDF en {carpeta}')
        total = 0
        # Preparar los textos antes de modificar los registros.
        preparados = []
        for pdf in pdfs:
            try:
                chunks = fragmentar_texto(extraer_texto_pdf(pdf))
            except Exception as exc:
                raise CommandError(f'No se pudo leer {pdf.name}: {exc}') from exc
            if not chunks:
                raise CommandError(f'{pdf.name} no contiene texto extraíble; se conserva el índice anterior.')
            preparados.append((pdf, chunks))
        with transaction.atomic():
            for pdf, chunks in preparados:
                ruta = pdf.relative_to(settings.BASE_DIR).as_posix()
                # Compatibilidad con las rutas de Windows generadas por el comando anterior.
                existentes = list(DocumentoInstitucional.objects.select_for_update().filter(
                    ruta_archivo__in=[ruta, ruta.replace('/', '\\')]))
                if len(existentes) > 1:
                    raise CommandError(f'Hay registros duplicados para {ruta}; resolverlos antes de actualizar.')
                documento = existentes[0] if existentes else DocumentoInstitucional(estado='ACTIVO')
                documento.ruta_archivo = ruta
                documento.titulo = pdf.stem.replace('_',' ').strip()
                documento.tipo = inferir_tipo_documento(pdf.name)
                documento.save()
                documento.fragmentos.all().delete()
                FragmentoDocumento.objects.bulk_create([
                    FragmentoDocumento(documento=documento, orden=i, contenido=c)
                    for i,c in enumerate(chunks,1)])
                total += len(chunks)
                self.stdout.write(f'{pdf.name}: {len(chunks)} fragmentos ({documento.estado})')
        self.stdout.write(self.style.SUCCESS(f'Listo. Total de fragmentos: {total}'))

from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from pypdf import PdfReader
from api.models import DocumentoInstitucional, FragmentoDocumento  # Cambia tu_app por el nombre de tu app


def extraer_texto_pdf(ruta_pdf: Path) -> str:
    lector = PdfReader(str(ruta_pdf))
    partes = []
    for i, pagina in enumerate(lector.pages, start=1):
        texto = (pagina.extract_text() or "").strip()
        if texto:
            partes.append(f"[Página {i}]\n{texto}")
    return "\n\n".join(partes)


def fragmentar_texto(texto: str, tamano: int = 600, solape: int = 100) -> list[str]:
    texto_limpio = " ".join(texto.split())
    if not texto_limpio:
        return []

    chunks = []
    inicio = 0
    largo = len(texto_limpio)

    while inicio < largo:
        fin = min(inicio + tamano, largo)
        chunk = texto_limpio[inicio:fin].strip()
        if chunk:
            chunks.append(chunk)
        if fin >= largo:
            break
        inicio += max(1, tamano - solape)

    return chunks


def inferir_tipo_documento(nombre_archivo: str) -> str:
    nombre = nombre_archivo.lower()
    if "reglamento" in nombre or "normativa" in nombre:
        return "REGLAMENTO"
    if "protocolo" in nombre:
        return "PROTOCOLO"
    if "guia" in nombre or "guía" in nombre or "procedimiento" in nombre:
        return "GUIA"
    return "OTRO"


class Command(BaseCommand):
    help = "Carga los PDF de reglamentos en DocumentoInstitucional y genera sus FragmentoDocumento"

    def handle(self, *args, **options):
        carpeta_pdf = Path(settings.BASE_DIR) / "reglamentos_pdf"
        if not carpeta_pdf.exists():
            self.stderr.write(self.style.ERROR(f"No existe la carpeta: {carpeta_pdf}"))
            return

        pdfs = sorted(carpeta_pdf.glob("*.pdf"))
        if not pdfs:
            self.stderr.write(self.style.WARNING("No se encontraron archivos PDF."))
            return

        total_fragmentos = 0
        for pdf in pdfs:
            ruta_relativa = str(pdf.relative_to(settings.BASE_DIR))
            titulo_limpio = pdf.stem.replace("_", " ").strip()

            documento, _ = DocumentoInstitucional.objects.update_or_create(
                ruta_archivo=ruta_relativa,
                defaults={
                    "titulo": titulo_limpio,
                    "tipo": inferir_tipo_documento(pdf.name),
                    "estado": "ACTIVO",
                },
            )

            texto = extraer_texto_pdf(pdf)
            chunks = fragmentar_texto(texto)

            documento.fragmentos.all().delete()
            objetos = [
                FragmentoDocumento(documento=documento, orden=idx, contenido=chunk)
                for idx, chunk in enumerate(chunks, start=1)
            ]
            FragmentoDocumento.objects.bulk_create(objetos)
            total_fragmentos += len(objetos)
            self.stdout.write(f"{pdf.name}: {len(objetos)} fragmentos guardados")

        self.stdout.write(self.style.SUCCESS(f"Listo. Total de fragmentos: {total_fragmentos}"))

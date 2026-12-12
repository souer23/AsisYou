from pathlib import Path
from pypdf import PdfReader

CARPETA_PDF = Path("reglamentos_pdf")  # Ajusta si ejecutas el script desde dentro de backend/
TAMANO_CHUNK = 600
SOLAPAMIENTO = 100


def extraer_texto_pdf(ruta_pdf: Path) -> str:
    lector = PdfReader(str(ruta_pdf))
    partes = []
    for i, pagina in enumerate(lector.pages, start=1):
        texto = (pagina.extract_text() or "").strip()
        if texto:
            partes.append(f"[Página {i}]\n{texto}")
    return "\n\n".join(partes)


def fragmentar_texto(texto: str, tamano: int = TAMANO_CHUNK, solape: int = SOLAPAMIENTO) -> list[str]:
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


def main():
    if not CARPETA_PDF.exists():
        print(f"No existe la carpeta: {CARPETA_PDF.resolve()}")
        return

    archivos_pdf = sorted(CARPETA_PDF.glob("*.pdf"))
    if not archivos_pdf:
        print("No se encontraron archivos .pdf en la carpeta.")
        return

    total_chunks = 0
    for pdf in archivos_pdf:
        texto = extraer_texto_pdf(pdf)
        chunks = fragmentar_texto(texto)
        total_chunks += len(chunks)
        print(f"\n=== {pdf.name} | {len(chunks)} fragmentos ===")
        for idx, ch in enumerate(chunks[:2], start=1):
            print(f"  [{idx}] {ch[:160]}...")

    print(f"\nTotal general de fragmentos generados: {total_chunks}")


if __name__ == "__main__":
    main()

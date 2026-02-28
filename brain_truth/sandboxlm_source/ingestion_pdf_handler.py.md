# Archivo: ingestion\pdf_handler.py

`py
"""
ingestion/pdf_handler.py — Importación y conversión de PDFs a Markdown.
"""
import os
from config import BRAIN_TRUTH_DIR


def process_pdf(source_path: str) -> tuple[str, str]:
    """
    Extracts text from a PDF and saves it as a Markdown file in brain_truth/.

    Returns:
        (dest_path, dest_filename) — the path and filename of the created .md file.

    Raises:
        ImportError  — if pypdf is not installed.
        Exception    — on any PDF processing error.
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError(
            "La librería 'pypdf' no está instalada. Ejecuta: pip install pypdf"
        )

    name = os.path.splitext(os.path.basename(source_path))[0]
    dest_filename = f"{name}.md"
    dest_path     = os.path.join(BRAIN_TRUTH_DIR, dest_filename)

    reader      = PdfReader(source_path)
    total_pages = len(reader.pages)
    print(f"[*] PDF detectado: {total_pages} páginas.", flush=True)

    # Write header
    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(
            f"# Libro: {name}\n"
            f"Origen: {source_path}\n"
            f"Total Páginas: {total_pages}\n\n"
        )

    # Extract in chunks of 50 pages to avoid memory spikes
    chunk_size = 50
    for start in range(0, total_pages, chunk_size):
        end  = min(start + chunk_size, total_pages)
        text = ""
        for i in range(start, end):
            try:
                page_text = reader.pages[i].extract_text()
                if page_text:
                    text += f"## Página {i + 1}\n{page_text}\n\n"
            except Exception:
                continue

        with open(dest_path, "a", encoding="utf-8") as f:
            f.write(text)

        pct = (end / total_pages) * 100
        print(f"  Progreso: {pct:.1f}% ({end}/{total_pages} páginas)...", end="\r", flush=True)

    print(f"\n[✅] PDF importado como '{dest_filename}'.")
    return dest_path, dest_filename

`

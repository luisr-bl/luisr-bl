# Archivo: ingestion\file_handler.py

`py
"""
ingestion/file_handler.py — Manejo genérico de archivos (PDF, DOCX, TXT, MD).
"""
import os
import shutil
from config import BRAIN_TRUTH_DIR
from ingestion.pdf_handler import process_pdf
from ingestion.docx_handler import process_docx

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx"}


def process_file(source_path: str) -> tuple[str, str]:
    """
    Processes any supported file and copies/converts it to brain_truth/.

    Supported formats:
        - .pdf   → extracted to Markdown via pypdf
        - .docx  → extracted to Markdown via python-docx (tables + headings)
        - .txt   → copied as .md (plain text)
        - .md    → copied as-is

    Returns:
        (dest_path, dest_filename)

    Raises:
        FileNotFoundError — if source_path doesn't exist.
        ValueError        — if the file extension is not supported.
        Exception         — on processing errors.
    """
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Archivo no encontrado: {source_path}")

    name, ext = os.path.splitext(os.path.basename(source_path))
    ext = ext.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Formato '{ext}' no soportado. "
            f"Formatos válidos: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if ext == ".pdf":
        return process_pdf(source_path)

    if ext == ".docx":
        return process_docx(source_path)

    # .txt and .md — copy as Markdown
    dest_filename = f"{name}.md"
    dest_path     = os.path.join(BRAIN_TRUTH_DIR, dest_filename)
    shutil.copy2(source_path, dest_path)
    print(f"[✅] Archivo copiado como '{dest_filename}'.")
    return dest_path, dest_filename

`

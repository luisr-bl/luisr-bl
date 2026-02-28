# Archivo: ingestion\docx_handler.py

`py
"""
ingestion/docx_handler.py — Importación de archivos DOCX a Markdown.
"""
import os
from config import BRAIN_TRUTH_DIR


def process_docx(source_path: str) -> tuple[str, str]:
    """
    Extracts text from a DOCX file and saves it as a Markdown file in brain_truth/.

    Returns:
        (dest_path, dest_filename)

    Raises:
        ImportError  — if python-docx is not installed.
        Exception    — on any processing error.
    """
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "La librería 'python-docx' no está instalada. Ejecuta: pip install python-docx"
        )

    name          = os.path.splitext(os.path.basename(source_path))[0]
    dest_filename = f"{name}.md"
    dest_path     = os.path.join(BRAIN_TRUTH_DIR, dest_filename)

    doc = Document(source_path)

    lines: list[str] = [f"# Documento: {name}\n", f"Origen: {source_path}\n\n"]

    # Extract headings and paragraphs preserving structure
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            lines.append("\n")
            continue
        style = para.style.name.lower() if para.style else ""
        if "heading 1" in style:
            lines.append(f"# {text}\n\n")
        elif "heading 2" in style:
            lines.append(f"## {text}\n\n")
        elif "heading 3" in style:
            lines.append(f"### {text}\n\n")
        else:
            lines.append(f"{text}\n\n")

    # Extract tables
    for table in doc.tables:
        # Header row
        if table.rows:
            header = " | ".join(cell.text.strip() for cell in table.rows[0].cells)
            separator = " | ".join("---" for _ in table.rows[0].cells)
            lines.append(f"\n| {header} |\n| {separator} |\n")
            for row in table.rows[1:]:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                lines.append(f"| {row_text} |\n")
            lines.append("\n")

    content = "".join(lines)

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"[✅] DOCX importado como '{dest_filename}' ({len(doc.paragraphs)} párrafos).")
    return dest_path, dest_filename

`

# Archivo: ingestion\url_handler.py

`py
"""
ingestion/url_handler.py — Web scraping: descarga URL y convierte a Markdown.
"""
import os
import hashlib
import requests
from config import BRAIN_TRUTH_DIR

# Max size of downloaded content to avoid bloating brain_truth
_MAX_MARKDOWN_CHARS = 80_000


def process_url(url: str) -> tuple[str, str]:
    """
    Downloads content from a URL, converts it to Markdown,
    and saves it in brain_truth/.

    Returns:
        (dest_path, dest_filename)

    Raises:
        ImportError — if beautifulsoup4 or html2text are missing.
        Exception   — on network or parsing errors.
    """
    try:
        from bs4 import BeautifulSoup
        import html2text as h2t
    except ImportError:
        raise ImportError(
            "Librerías de scraping no instaladas. "
            "Ejecuta: pip install beautifulsoup4 html2text"
        )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    print(f"[*] Descargando: {url}", flush=True)
    r = requests.get(url, timeout=20, headers=headers, allow_redirects=True)
    r.raise_for_status()

    soup  = BeautifulSoup(r.text, "html.parser")
    # Use get_text() to safely handle nested tags inside <title>
    title = soup.title.get_text(strip=True) if soup.title else "Contenido Web"

    # Build a safe, collision-resistant filename from the page title + URL hash
    url_hash = hashlib.md5(url.encode()).hexdigest()[:6]
    safe  = "".join(c for c in title if c.isalnum() or c in (" ", "_")).strip()
    safe  = safe.replace(" ", "_")[:50] or f"web_{url_hash}"
    safe  = f"{safe}_{url_hash}"  # guarantee uniqueness

    converter             = h2t.HTML2Text()
    converter.ignore_links  = False
    converter.ignore_images = True
    converter.body_width    = 0
    markdown = converter.handle(r.text)

    dest_filename = f"{safe}.md"
    dest_path     = os.path.join(BRAIN_TRUTH_DIR, dest_filename)

    # Truncate to avoid very large files
    if len(markdown) > _MAX_MARKDOWN_CHARS:
        markdown = markdown[:_MAX_MARKDOWN_CHARS] + "\n\n... [Contenido truncado] ..."

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(f"# Fuente: {title}\nURL: {url}\n\n{markdown}")

    print(f"[✅] URL guardada como '{dest_filename}'.", flush=True)
    return dest_path, dest_filename

`

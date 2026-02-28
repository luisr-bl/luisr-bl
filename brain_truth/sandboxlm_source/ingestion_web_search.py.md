# Archivo: ingestion\web_search.py

`py
"""
ingestion/web_search.py — Búsqueda web sin API key.

Usa DuckDuckGo Instant Answer API (gratuito, sin límite estricto).
Fallback: descarga la primera página de resultados.
"""
import re
import requests

DDGR_URL   = "https://api.duckduckgo.com/"
TIMEOUT    = 8   # segundos


def web_search(query: str, max_results: int = 3) -> list[dict]:
    """
    Busca en DuckDuckGo y retorna una lista de:
        [{"title": str, "url": str, "snippet": str}, ...]

    Usa el endpoint Instant Answer primero; si no da resultados,
    intenta con una búsqueda HTML simple.
    """
    results = _ddg_instant(query)
    if not results:
        results = _ddg_html(query, max_results)
    return results[:max_results]


def web_search_context(query: str, max_results: int = 3) -> tuple[str, list[str]]:
    """
    Convenience wrapper — devuelve (context_text, sources_list).
    context_text es un bloque listo para inyectar en el prompt.
    """
    hits = web_search(query, max_results)
    if not hits:
        return "", []

    lines = ["[🌐 BÚSQUEDA WEB — resultados en tiempo real]"]
    sources: list[str] = []

    for i, h in enumerate(hits, 1):
        title   = h.get("title",   "Sin título")
        snippet = h.get("snippet", "")
        url     = h.get("url",     "")
        lines.append(f"\n--- Resultado {i}: {title} ---")
        if snippet:
            lines.append(snippet)
        if url:
            lines.append(f"Fuente: {url}")
            sources.append(url)

    return "\n".join(lines), sources


# ── Backends ────────────────────────────────────────────────────────────────

def _ddg_instant(query: str) -> list[dict]:
    """DuckDuckGo Instant Answer API — ideal para preguntas directas."""
    try:
        r = requests.get(
            DDGR_URL,
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=TIMEOUT,
            headers={"User-Agent": "MiniNotebookLM/2.1"},
        )
        r.raise_for_status()
        data = r.json()

        results: list[dict] = []

        # Abstract (ej: definiciones de Wikipedia)
        if data.get("AbstractText"):
            results.append({
                "title":   data.get("Heading", query),
                "url":     data.get("AbstractURL", ""),
                "snippet": data["AbstractText"],
            })

        # Related Topics
        for topic in data.get("RelatedTopics", [])[:3]:
            text = topic.get("Text", "")
            url  = topic.get("FirstURL", "")
            if text and len(text) > 30:
                results.append({
                    "title":   topic.get("Name", url),
                    "url":     url,
                    "snippet": text,
                })

        return results
    except Exception as e:
        print(f"[!] DDG Instant error: {e}")
        return []


def _ddg_html(query: str, n: int) -> list[dict]:
    """Scraping HTML ligero de DuckDuckGo como último recurso."""
    try:
        r = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query, "kl": "es-es"},
            timeout=TIMEOUT,
            headers={"User-Agent": "Mozilla/5.0 MiniNotebookLM/2.1"},
        )
        r.raise_for_status()
        html = r.text

        results: list[dict] = []
        # Extrae bloques de resultado con regex (sin BeautifulSoup como dep. extra)
        snippets = re.findall(
            r'class="result__snippet"[^>]*>(.*?)</a>',
            html, re.DOTALL
        )[:n]
        titles   = re.findall(
            r'class="result__a"[^>]*>(.*?)</a>',
            html, re.DOTALL
        )[:n]
        urls     = re.findall(
            r'class="result__url"[^>]*>(.*?)</a>',
            html, re.DOTALL
        )[:n]

        for i in range(min(len(snippets), len(titles))):
            snip  = re.sub(r'<[^>]+>', '', snippets[i]).strip()
            title = re.sub(r'<[^>]+>', '', titles[i]).strip()
            url   = urls[i].strip() if i < len(urls) else ""
            if snip:
                results.append({"title": title, "url": url, "snippet": snip})

        return results
    except Exception as e:
        print(f"[!] DDG HTML error: {e}")
        return []

`

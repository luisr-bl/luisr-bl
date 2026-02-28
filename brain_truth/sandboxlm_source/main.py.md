# Archivo: main.py

`py
#!/usr/bin/env python
"""
SandboxLM v2.0 — Punto de entrada principal

Modos de ejecución:
  python main.py                        → Servidor web en http://127.0.0.1:8080
  python main.py --cli                  → Modo interactivo en terminal (legado)
  python main.py --cli "¿qué es RAG?"  → Consulta directa (legado)
  python main.py --cli --url <url>      → Añadir URL
  python main.py --cli --add <archivo>  → Añadir archivo
  python main.py --cli --quiz <archivo> → Generar quiz
"""

import os
import sys
import io
import argparse

# ── Encoding fix for Windows terminals ─────────────────────────────────────
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Add project root to path ────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


# ════════════════════════════════════════════════════════════════════════════
#  SERVER MODE (default)
# ════════════════════════════════════════════════════════════════════════════

def run_server():
    """Starts the FastAPI/Uvicorn web server."""
    try:
        import uvicorn
    except ImportError:
        print("[!] Uvicorn no instalado.")
        print("[*] Ejecuta: pip install fastapi uvicorn[standard] python-multipart")
        sys.exit(1)

    from config import SERVER_HOST, SERVER_PORT

    print("\n" + "=" * 62)
    print("  🧠  SandboxLM v2.0 — Servidor Web Iniciado")
    print("=" * 62)
    print(f"  🌐  Interfaz:  http://{SERVER_HOST}:{SERVER_PORT}")
    print(f"  📡  API REST:  http://{SERVER_HOST}:{SERVER_PORT}/api/")
    print(f"  📚  Docs API:  http://{SERVER_HOST}:{SERVER_PORT}/docs")
    print(f"  🛑  Salir:     Ctrl+C")
    print("=" * 62 + "\n")

    # Import here so modules are loaded after PATH is set
    from api.server import app

    uvicorn.run(
        app,
        host=SERVER_HOST,
        port=SERVER_PORT,
        log_level="warning",
    )


# ════════════════════════════════════════════════════════════════════════════
#  CLI MODE (legacy — fully backward compatible)
# ════════════════════════════════════════════════════════════════════════════

def run_cli(args):
    """Interactive / direct-query CLI mode."""
    from core.llm import OllamaLLM
    from core.knowledge import KnowledgeBase
    from core.sessions import SessionManager

    llm      = OllamaLLM()
    kb       = KnowledgeBase(llm)
    sessions = SessionManager()
    session_id = sessions.create_session()

    def _ask(query: str):
        snippets, sources = kb.search_and_build_context(query)
        history = sessions.get_chat_tuples(session_id)
        answer  = llm.answer_with_context(snippets, query, history)
        if answer:
            sessions.append(session_id, query, answer, sources)
            print("\n" + "─" * 50)
            print(answer)
            print("─" * 50)
            if sources:
                print(f"Fuentes: {', '.join(sources)}")
        else:
            print("[!] Sin respuesta del modelo.")

    # ── Single-command modes ─────────────────────────────────────────────
    if args.quiz:
        from core.knowledge import KnowledgeBase
        with kb._lock:
            path = kb.file_paths.get(args.quiz)
        if not path:
            print(f"[!] Archivo '{args.quiz}' no encontrado.")
            return
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        quiz = llm.generate_quiz(content)
        print("\n" + "=" * 50)
        print(f"QUIZ: {args.quiz}")
        print("=" * 50)
        print(quiz or "[Sin respuesta]")
        return

    if args.url:
        from ingestion.url_handler import process_url
        try:
            dest_path, dest_filename = process_url(args.url)
            kb.add_document(dest_filename, dest_path)
            print(f"[✅] URL añadida: {dest_filename}")
        except Exception as e:
            print(f"[!] Error: {e}")
        return

    if args.add:
        from ingestion.file_handler import process_file
        try:
            dest_path, dest_filename = process_file(args.add)
            kb.add_document(dest_filename, dest_path)
            print(f"[✅] Archivo añadido: {dest_filename}")
        except Exception as e:
            print(f"[!] Error: {e}")
        return

    # ── Direct query ─────────────────────────────────────────────────────
    if args.query:
        _ask(" ".join(args.query))
        return

    # ── Interactive loop ─────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("      MINI NOTEBOOKLM v2.0 — MODO CLI")
    print("=" * 60)
    print("Comandos: 'salir' · 'ayuda'")
    print()

    while True:
        try:
            query = input("Pregunta > ").strip()
            if not query:
                continue
            if query.lower() in ("salir", "exit", "quit"):
                print("[*] ¡Hasta luego!")
                break
            if query.lower() in ("ayuda", "help"):
                print(
                    "\nOpciones:\n"
                    "  python main.py                       → Modo servidor web\n"
                    "  python main.py --cli --add <archivo> → Añadir PDF/TXT/MD\n"
                    "  python main.py --cli --url <url>     → Añadir URL\n"
                    "  python main.py --cli --quiz <arch>   → Generar quiz\n"
                    "  salir                                → Terminar\n"
                )
                continue
            _ask(query)
        except KeyboardInterrupt:
            print("\n[*] ¡Hasta luego!")
            break
        except Exception as e:
            print(f"[!] Error inesperado: {e}")


# ════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="SandboxLM v2.0 — Sistema de Memoria de IA Local",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python main.py                              → Servidor web (recomendado)
  python main.py --cli                        → Modo terminal interactivo
  python main.py --cli "¿Qué es el deep learning?"
  python main.py --cli --url https://es.wikipedia.org/wiki/Python
  python main.py --cli --add mi_libro.pdf
  python main.py --cli --quiz nombre_archivo.md
        """,
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Ejecutar en modo terminal (sin servidor web)",
    )
    parser.add_argument("query", nargs="*", help="Consulta directa (solo en modo --cli)")
    parser.add_argument("--add",  type=str, help="Añadir un archivo (PDF, TXT, MD)")
    parser.add_argument("--url",  type=str, help="Añadir contenido desde una URL")
    parser.add_argument("--quiz", type=str, help="Generar quiz de un archivo")
    args = parser.parse_args()

    if args.cli:
        run_cli(args)
    else:
        run_server()


if __name__ == "__main__":
    main()

`

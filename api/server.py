"""
api/server.py — API REST v4.0

Nuevos endpoints v4.0:
  POST   /api/lab/experiments/{id}/rollback   → Revertir aprobación
  GET    /api/lab/agent/status                → Estado del agente autónomo
  POST   /api/lab/agent/start                 → Iniciar agente
  POST   /api/lab/agent/stop                  → Detener agente
  GET    /api/lab/agent/proposals             → Ver propuestas pendientes
  DELETE /api/lab/agent/proposals/{id}        → Descartar propuesta
  POST   /api/lab/agent/proposals/{id}/run    → Ejecutar propuesta ahora
  GET    /api/knowledge/graph                 → Grafo de similitud entre docs
  POST   /api/lab/experiments/{id}/approve    → Ahora acepta force=True
"""
import os
import sys
import json
import tempfile
import datetime
import threading
import queue as _queue
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── Path setup ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import CHAT_HISTORY_LIMIT, AUTH_TOKEN
from core.llm import OllamaLLM
from core.knowledge import KnowledgeBase
from core.sessions import SessionManager
from ingestion.url_handler import process_url
from ingestion.file_handler import process_file
from experiments.lab_engine import (
    create_experiment,
    approve_experiment,
    rollback_experiment,
    reject_experiment,
    delete_experiment,
    get_experiment,
    list_experiments,
    get_stats as lab_get_stats,
    _exp_id,
    _save_meta,
)
from experiments import lab_agent

# ── App bootstrap ─────────────────────────────────────────────────────────────
print("[*] Iniciando SandboxLM v4.0...", flush=True)
llm      = OllamaLLM()
kb       = KnowledgeBase(llm)
sessions = SessionManager()

app = FastAPI(
    title="SandboxLM API",
    version="2.1",
    description="Sistema de Memoria de IA 100% Local con Workspaces y Estadísticas",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = ROOT / "frontend"

# Atomic counter — tracks how many queries are active (replaces boolean flag
# that had a race condition when two concurrent queries ran simultaneously).
_query_counter = 0
_query_counter_lock = threading.Lock()


# ── Optional token auth ───────────────────────────────────────────────────────
def verify_token(authorization: str | None = None):
    """
    If AUTH_TOKEN is set in config, all API requests must include:
        Authorization: Bearer <token>
    If AUTH_TOKEN is empty/None, auth is disabled.
    """
    if not AUTH_TOKEN:
        return  # Auth disabled
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de autorización requerido.")
    token = authorization.split("Bearer ", 1)[1].strip()
    if token != AUTH_TOKEN:
        raise HTTPException(status_code=403, detail="Token inválido.")


# Short alias for dependency injection
Auth = Depends(verify_token)


# ── Request models ────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    query:      str
    session_id: str | None = None
    workspace:  str | None = None      # Filter search to a specific workspace
    strict:     bool = False


class UrlRequest(BaseModel):
    url:       str
    workspace: str | None = "general"


class ModelRequest(BaseModel):
    model: str


class LabRequest(BaseModel):
    prompt:    str
    workspace: str = "lab_results"   # target workspace when approving


# ── Helper ────────────────────────────────────────────────────────────────────
def _http_error(code: int, detail: str):
    raise HTTPException(status_code=code, detail=detail)


# ══════════════════════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


# ── Status ────────────────────────────────────────────────────────────────────
@app.get("/api/status")
async def get_status():
    return {
        "status":           "online",
        "model":            llm.current_model,
        "available_models": llm.get_available_models(),
        "documents_total":  len(kb.file_paths),
        "indexing":         kb.get_indexing_status(),
        "auth_enabled":     bool(AUTH_TOKEN),
    }


# ── Stats ─────────────────────────────────────────────────────────────────────
@app.get("/api/stats")
async def get_stats(_auth=Auth):
    """Comprehensive knowledge base statistics with workspace breakdown."""
    return kb.get_full_stats()


# ── Workspaces ────────────────────────────────────────────────────────────────
@app.get("/api/workspaces")
async def get_workspaces(_auth=Auth):
    return {
        "workspaces": kb.get_workspaces(),
        "stats":      kb.get_workspace_stats(),
    }


# ── Query (RAG — 3-tier pipeline) ─────────────────────────────────────────
@app.post("/api/query")
async def query_knowledge(req: QueryRequest, _auth=Auth):
    """
    3-tier knowledge pipeline:
      Tier 1 → local brain_truth documents (RAG)
      Tier 2 → LLM general knowledge (Qwen2.5 / model weights)
      Tier 3 → DuckDuckGo web search (real-time)
    """
    if not req.query.strip():
        _http_error(400, "La consulta no puede estar vacía.")
    if len(req.query) > 2000:
        _http_error(400, "La consulta no puede superar los 2000 caracteres.")

    session_id = req.session_id or sessions.create_session()
    history    = sessions.get_chat_tuples(session_id, limit=CHAT_HISTORY_LIMIT)

    ctx = kb.search_and_build_cited_context(req.query, workspace=req.workspace)
    snippets   = ctx["snippets"]
    sources    = ctx["sources"]
    citations  = ctx["citations"]
    evidence   = ctx["evidence"]

    max_score = float(evidence.get("semantic_max_score") or 0.0)
    sem_n     = int(evidence.get("semantic_results") or 0)
    kw_n      = int(evidence.get("keyword_results") or 0)

    strong_local = (max_score >= 0.55) or (sem_n >= 2 and max_score >= 0.48)
    has_any_local = bool(snippets)

    tier = 1
    answer = None
    web_sources: list[str] = []

    if req.strict:
        if not has_any_local:
            answer = "No encontré información sobre esa pregunta en tus documentos locales."
        else:
            answer = llm.answer_with_context_strict(snippets, req.query, history)
        if not answer:
            _http_error(500, "El modelo de IA no respondió. Verifica que Ollama esté activo.")
        sessions.append(session_id, req.query, answer, sources)
        return {
            "answer":      answer,
            "session_id":  session_id,
            "sources":     sources,
            "citations":   citations,
            "had_context": has_any_local,
            "tier":        "local-strict",
            "workspace":   req.workspace or "all",
            "evidence":    evidence,
        }

    if has_any_local and strong_local:
        answer = llm.answer_with_context(snippets, req.query, history)
        if answer and len(answer.strip()) < 10:
            print(f"[!] Tier 1 respuesta sospechosa: '{answer.strip()}' → subiendo a Tier 2")
            answer = None

    # ── Tier 2: LLM general knowledge ───────────────────────────────────────
    if not answer:
        tier    = 2
        sources = []
        citations = []
        print("[*] Tier 2 — usando conocimiento general del LLM...", flush=True)
        answer = llm.answer_general(req.query, history)

        # If still bad → Tier 3
        if not answer or len(answer.strip()) < 10:
            tier = 3

    # ── Tier 3: Web search ───────────────────────────────────────────────────
    if tier == 3:
        print("[*] Tier 3 — búsqueda web (DuckDuckGo)...", flush=True)
        try:
            from ingestion.web_search import web_search_context
            web_context, web_sources = web_search_context(req.query, max_results=3)
            if web_context:
                answer = llm.answer_with_context([web_context], req.query, history)
                sources = web_sources
                citations = []
            else:
                answer = "[🌐 Sin resultados web disponibles] No encontré información sobre ese tema ni en documentos locales ni en internet."
        except Exception as e:
            print(f"[!] Error en búsqueda web: {e}")
            answer = f"[⚠️ Error en búsqueda web] {e}"

    if not answer:
        _http_error(500, "El modelo de IA no respondió. Verifica que Ollama esté activo.")

    sessions.append(session_id, req.query, answer, sources)

    had_local_context = has_any_local

    tier_labels = {
        1: "local",
        2: "llm-knowledge",
        3: "web-search",
    }

    return {
        "answer":           answer,
        "session_id":       session_id,
        "sources":          sources,
        "citations":        citations,
        "had_context":      had_local_context,
        "tier":             tier_labels.get(tier, "unknown"),
        "workspace":        req.workspace or "all",
        "evidence":         evidence,
    }


# ── Query stream (SSE) ────────────────────────────────────────────────────────
@app.post("/api/query/stream")
async def query_stream(req: QueryRequest, _auth=Auth):
    """
    Streaming version of /api/query using Server-Sent Events (SSE).

    Event format (JSON lines prefixed with 'data: '):
      data: {"type": "meta",  "session_id": "...", "tier": "local", "sources": [...]}
      data: {"type": "token", "text": "..."}
      data: {"type": "done"}
      data: {"type": "error", "message": "..."}
    """
    if not req.query.strip():
        _http_error(400, "La consulta no puede estar vacía.")
    if len(req.query) > 2000:
        _http_error(400, "La consulta no puede superar los 2000 caracteres.")

    # Capture values at request time (thread-safe)
    query     = req.query
    workspace = req.workspace
    sess_id   = req.session_id
    strict    = bool(req.strict)

    def event(obj: dict) -> str:
        return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"

    def stream_generator():
        """
        Synchronous generator — FastAPI runs it in a threadpool automatically.

        For think-models (deepseek-r1), generate_stream() now accumulates all
        raw tokens first, strips <think> blocks, then re-streams the clean
        text. During that wait we send SSE keep-alive comments (: ping) so
        browsers / proxies do not close the connection prematurely.
        """

        global _query_counter
        with _query_counter_lock:
            _query_counter += 1
        kb._query_active = True  # pause background indexing during this query
        try:
            session_id = sess_id or sessions.create_session()
            history    = sessions.get_chat_tuples(session_id, limit=CHAT_HISTORY_LIMIT)

            tier_labels = {1: "local", 2: "llm-knowledge", 3: "web-search"}
            tier        = 1
            answer_text = ""
            sources     = []
            citations   = []
            evidence    = {}
            had_local_context = False

            # ── Tier 1: local RAG ──────────────────────────────────────────
            ctx = kb.search_and_build_cited_context(query, workspace=workspace)
            snippets  = ctx["snippets"]
            sources   = ctx["sources"]
            citations = ctx["citations"]
            evidence  = ctx["evidence"]
            had_local_context = bool(snippets)

            max_score = float(evidence.get("semantic_max_score") or 0.0)
            sem_n     = int(evidence.get("semantic_results") or 0)
            strong_local = (max_score >= 0.55) or (sem_n >= 2 and max_score >= 0.48)

            # ── Helper: stream tokens from a queue (with keep-alive pings) ─
            _SENTINEL = object()

            def _stream_from_queue(q: _queue.Queue):
                """
                Reads tokens from queue q and yields SSE events.
                Sends a keep-alive comment every 15 s while waiting.
                Stops when it sees the _SENTINEL marker.
                """
                nonlocal answer_text
                while True:
                    try:
                        item = q.get(timeout=15)
                    except _queue.Empty:
                        # No token in 15 s → send keep-alive ping
                        yield ": ping\n\n"
                        continue
                    if item is _SENTINEL:
                        break
                    if isinstance(item, Exception):
                        raise item
                    # item is a str token
                    answer_text += item
                    yield event({"type": "token", "text": item})

            def _run_stream(prompt: str, q: _queue.Queue):
                """Runs generate_stream in a background thread, pushing tokens to q."""
                try:
                    for tok in llm.generate_stream(prompt):
                        q.put(tok)
                except Exception as e:
                    q.put(e)
                finally:
                    q.put(_SENTINEL)

            def _yield_stream(prompt: str):
                """Launch LLM in a thread and yield SSE events with keep-alive."""
                q: _queue.Queue = _queue.Queue(maxsize=200)
                t = threading.Thread(target=_run_stream, args=(prompt, q), daemon=True)
                t.start()
                yield from _stream_from_queue(q)
                t.join()

            # ──────────────────────────────────────────────────────────────

            if strict:
                tier = 1
                if not had_local_context:
                    msg = "No encontré información sobre esa pregunta en tus documentos locales."
                    answer_text = msg
                    yield event({"type": "token", "text": msg})
                else:
                    prompt = llm._build_strict_rag_prompt(snippets, query, history)
                    yield from _yield_stream(prompt)
                sessions.append(session_id, query, answer_text.strip(), sources)
                yield event({
                    "type":        "meta",
                    "session_id":  session_id,
                    "tier":        "local-strict",
                    "sources":     sources,
                    "citations":   citations,
                    "had_context": had_local_context,
                    "evidence":    evidence,
                })
                yield event({"type": "done"})
                return

            if had_local_context and strong_local:
                prompt = llm._build_rag_prompt(snippets, query, history)
                yield from _yield_stream(prompt)
                if len(answer_text.strip()) < 10:
                    answer_text = ""
                    tier = 2
            else:
                tier = 2

            # ── Tier 2: LLM general knowledge ─────────────────────────────
            if tier == 2:
                sources = []
                citations = []
                had_local_context = False
                print("[*] Tier 2 — LLM conocimiento general...", flush=True)
                prompt = llm._build_general_prompt(query, history)
                yield from _yield_stream(prompt)

                # ── Tier 3: Web search ─────────────────────────────────────
                if len(answer_text.strip()) < 10:
                    tier = 3
                    print("[*] Tier 3 — búsqueda web...", flush=True)
                    try:
                        from ingestion.web_search import web_search_context
                        web_ctx, web_src = web_search_context(query, max_results=3)
                        if web_ctx:
                            answer_text = ""
                            sources = web_src
                            citations = []
                            prompt = llm._build_rag_prompt([web_ctx], query, history)
                            yield from _yield_stream(prompt)
                        else:
                            msg = "[🌐 Sin resultados web] No encontré información."
                            answer_text = msg
                            yield event({"type": "token", "text": msg})
                    except Exception as web_err:
                        print(f"[!] Error Tier 3: {web_err}")
                        msg = f"[⚠️ Error búsqueda web] {web_err}"
                        answer_text = msg
                        yield event({"type": "token", "text": msg})

            # Persist to session history
            sessions.append(session_id, query, answer_text.strip(), sources)

            # Meta and done events
            yield event({
                "type":        "meta",
                "session_id":  session_id,
                "tier":        tier_labels.get(tier, "local"),
                "sources":     sources,
                "citations":   citations,
                "had_context": had_local_context,
                "evidence":    evidence,
            })
            yield event({"type": "done"})

        except Exception as err:
            import traceback
            traceback.print_exc()
            yield event({"type": "error", "message": str(err)})
        finally:
            with _query_counter_lock:
                _query_counter -= 1
                if _query_counter <= 0:
                    _query_counter = 0
                    kb._query_active = False  # resume bg indexing only when ALL queries are done

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Ingest: URL ────────────────────────────────────────────────────────────────

@app.post("/api/add-url")
async def add_url(req: UrlRequest, _auth=Auth):
    if not req.url.startswith(("http://", "https://")):
        _http_error(400, "La URL debe comenzar con http:// o https://")
    try:
        dest_path, dest_filename = process_url(req.url)
        kb.add_document(dest_filename, dest_path, workspace=req.workspace or "general")
        return {
            "success":   True,
            "filename":  dest_filename,
            "workspace": req.workspace or "general",
            "message":   f"URL añadida y en proceso de indexado: '{dest_filename}'",
        }
    except ImportError as e:
        _http_error(400, str(e))
    except Exception as e:
        _http_error(500, f"Error procesando URL: {e}")


# ── Ingest: File ──────────────────────────────────────────────────────────────
@app.post("/api/add-file")
async def add_file(file: UploadFile = File(...), _auth=Auth):
    suffix   = Path(file.filename or "upload").suffix
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        dest_path, dest_filename = process_file(tmp_path)

        # Rename to use original filename (not the temp one)
        import shutil as _shutil
        orig_stem = Path(file.filename or "upload").stem
        final_name = f"{orig_stem}.md"
        final_path = Path(dest_path).parent / final_name
        if str(final_path) != dest_path:
            _shutil.move(dest_path, str(final_path))
            dest_path, dest_filename = str(final_path), final_name

        kb.add_document(dest_filename, dest_path)
        return {
            "success":  True,
            "filename": dest_filename,
            "message":  f"Archivo añadido: '{dest_filename}'",
        }
    except (ValueError, FileNotFoundError) as e:
        _http_error(400, str(e))
    except Exception as e:
        _http_error(500, f"Error procesando archivo: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ── Documents ─────────────────────────────────────────────────────────────────
@app.get("/api/documents")
async def get_documents(workspace: str | None = None, _auth=Auth):
    return {"documents": kb.get_document_list(workspace=workspace)}


@app.post("/api/reindex/{filename}")
async def reindex_document(filename: str, _auth=Auth):
    """Forces re-indexing of a specific document (ignores content hash cache)."""
    try:
        kb.reindex_document(filename)
        return {"success": True, "message": f"Re-indexado iniciado para '{filename}'"}
    except FileNotFoundError as e:
        _http_error(404, str(e))
    except Exception as e:
        _http_error(500, f"Error: {e}")


# ── Quiz ──────────────────────────────────────────────────────────────────────
@app.get("/api/quiz/{filename}")
async def generate_quiz(filename: str, _auth=Auth):
    with kb._lock:
        file_path = kb.file_paths.get(filename)
    if not file_path:
        _http_error(404, f"Documento '{filename}' no encontrado.")
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        quiz = llm.generate_quiz(content)
        if not quiz:
            _http_error(500, "El modelo no generó el quiz.")
        return {"quiz": quiz, "filename": filename}
    except Exception as e:
        _http_error(500, f"Error: {e}")


# ── Summarize ─────────────────────────────────────────────────────────────────
@app.get("/api/summarize/{filename}")
async def summarize_document(filename: str, _auth=Auth):
    """Returns a concise AI summary of a specific document."""
    with kb._lock:
        file_path = kb.file_paths.get(filename)
    if not file_path:
        _http_error(404, f"Documento '{filename}' no encontrado.")
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        summary = llm.summarize(content)
        if not summary:
            _http_error(500, "El modelo no generó el resumen.")
        return {"summary": summary, "filename": filename}
    except Exception as e:
        _http_error(500, f"Error: {e}")


# ── Sessions ──────────────────────────────────────────────────────────────────
@app.get("/api/sessions")
async def list_sessions(_auth=Auth):
    return {"sessions": sessions.list_sessions()}


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str, _auth=Auth):
    history = sessions.get_history(session_id)
    return {"session_id": session_id, "history": history}


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str, _auth=Auth):
    if not sessions.delete_session(session_id):
        _http_error(404, f"Sesión '{session_id}' no encontrada.")
    return {"success": True, "deleted": session_id}


@app.get("/api/sessions/{session_id}/export")
async def export_session(session_id: str, _auth=Auth):
    """
    Exports a session as a Markdown document.
    Returns the file as a downloadable attachment.
    """
    history = sessions.get_history(session_id)
    if not history:
        _http_error(404, f"Sesión '{session_id}' vacía o no encontrada.")

    now   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# Chat Export — SandboxLM",
        f"**Sesión:** `{session_id}`  ",
        f"**Generado:** {now}  ",
        f"**Turnos:** {len(history)}",
        "",
        "---",
        "",
    ]

    for i, turn in enumerate(history, 1):
        ts   = turn.get("timestamp", "")[:16].replace("T", " ")
        srcs = turn.get("sources", [])
        src_text = (
            "\n> 📚 **Fuentes:** " + ", ".join(f"`{s}`" for s in srcs)
            if srcs else ""
        )
        lines += [
            f"## Turno {i}  <sub>{ts}</sub>",
            "",
            f"**👤 Tú:** {turn['user']}",
            "",
            f"**🧠 SandboxLM:**",
            "",
            turn["ai"],
            src_text,
            "",
            "---",
            "",
        ]

    markdown = "\n".join(lines)
    filename = f"chat_{session_id}_{datetime.datetime.now().strftime('%Y%m%d')}.md"

    return Response(
        content=markdown.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Model ─────────────────────────────────────────────────────────────────────
@app.put("/api/model")
async def set_model(req: ModelRequest, _auth=Auth):
    available = llm.get_available_models()
    if req.model not in available and f"{req.model}:latest" not in available:
        _http_error(400, f"Modelo '{req.model}' no disponible. Disponibles: {available}")
    llm.current_model = req.model
    return {"success": True, "model": llm.current_model}


# ── Session cleanup (expiración automática) ──────────────────────────────────
@app.delete("/api/sessions/cleanup")
async def cleanup_old_sessions(days: int = 30, _auth=Auth):
    """
    Deletes sessions older than `days` days.
    Default: 30 days. Pass ?days=7 for weekly cleanup.
    """
    removed = sessions.delete_old_sessions(older_than_days=days)
    return {"deleted": removed, "threshold_days": days}


# ══════════════════════════════════════════════════════════════════════════════
#  🔬  LABORATORIO
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/lab/stats")
async def lab_stats(_auth=Auth):
    """Aggregate statistics for the experiments directory."""
    return lab_get_stats()


@app.get("/api/lab/experiments")
async def lab_list(status: str | None = None, limit: int = 50, _auth=Auth):
    """Lists all experiments, newest first. Optional ?status= filter."""
    return list_experiments(status_filter=status, limit=limit)


@app.get("/api/lab/experiments/{exp_id}")
async def lab_get(exp_id: str, _auth=Auth):
    """Returns full detail + Markdown content of one experiment."""
    exp = get_experiment(exp_id)
    if not exp:
        _http_error(404, f"Experimento '{exp_id}' no encontrado.")
    return exp


@app.post("/api/lab/run")
async def lab_run(req: LabRequest, background_tasks: BackgroundTasks, _auth=Auth):
    """Runs a new experiment asynchronously, returning a job tracking id."""
    if not req.prompt.strip():
        _http_error(400, "El prompt no puede estar vacío.")
    if len(req.prompt) > 3000:
        _http_error(400, "El prompt no puede superar los 3000 caracteres.")
        
    exp_id = _exp_id()
    meta = {
        "id": exp_id,
        "prompt": req.prompt,
        "category": "pendiente",
        "status": "running",
        "error": "",
        "sources": [],
        "created": datetime.datetime.now().isoformat(),
        "updated": datetime.datetime.now().isoformat(),
        "exec_ok": False,
        "exec_out": "",
        "approved": False,
        "has_code": False,
        "char_count": 0,
        "confidence_score": 0,
        "coherent": False,
        "has_hallucination": False,
        "validation_feedback": "El agente está razonando la solución...",
        "safe_to_approve": False
    }
    _save_meta(exp_id, meta)
    
    def _run_experiment_task():
        try:
            create_experiment(req.prompt, llm, kb, exp_id=exp_id)
        except Exception as e:
            meta["status"] = "error"
            meta["error"] = str(e)
            _save_meta(exp_id, meta)

    background_tasks.add_task(_run_experiment_task)
    return {"job_id": exp_id, "status": "running"}


@app.post("/api/lab/experiments/{exp_id}/approve")
async def lab_approve(exp_id: str, workspace: str = "lab_results", _auth=Auth):
    """Approves an experiment and copies it to brain_truth/<workspace>/."""
    try:
        meta = approve_experiment(exp_id, workspace=workspace)
        import threading
        t = threading.Thread(
            target=lambda: (kb._scan_files(), kb._background_index(only_new=True)),
            daemon=True,
        )
        t.start()
        return meta
    except FileNotFoundError as e:
        _http_error(404, str(e))
    except ValueError as e:
        _http_error(400, str(e))


@app.post("/api/lab/experiments/{exp_id}/reject")
async def lab_reject(exp_id: str, _auth=Auth):
    """Marks an experiment as rejected (keeps file, marks metadata)."""
    try:
        return reject_experiment(exp_id)
    except FileNotFoundError as e:
        _http_error(404, str(e))


@app.delete("/api/lab/experiments/{exp_id}")
async def lab_delete(exp_id: str, _auth=Auth):
    """Permanently deletes an experiment (.md + .meta.json)."""
    ok = delete_experiment(exp_id)
    if not ok:
        _http_error(404, f"Experimento '{exp_id}' no encontrado.")
    return {"deleted": True, "id": exp_id}


@app.post("/api/lab/experiments/{exp_id}/rollback")
async def lab_rollback(exp_id: str, _auth=Auth):
    """
    Revokes a previously approved experiment:
      - Deletes the .md copy from brain_truth/
      - Marks the experiment as rolled_back
    Triggers immediate KB re-scan to remove it from the index.
    """
    try:
        meta = rollback_experiment(exp_id)
        import threading
        t = threading.Thread(
            target=lambda: (kb._scan_files(), kb._background_index(only_new=False)),
            daemon=True,
        )
        t.start()
        return meta
    except FileNotFoundError as e:
        _http_error(404, str(e))
    except ValueError as e:
        _http_error(400, str(e))


# ── Approve with force override ────────────────────────────────────────────
@app.post("/api/lab/experiments/{exp_id}/approve_force")
async def lab_approve_force(exp_id: str, workspace: str = "lab_results", _auth=Auth):
    """Force-approve an experiment even if its confidence score is below threshold."""
    try:
        meta = approve_experiment(exp_id, workspace=workspace, force=True)
        import threading
        t = threading.Thread(
            target=lambda: (kb._scan_files(), kb._background_index(only_new=True)),
            daemon=True,
        )
        t.start()
        return meta
    except FileNotFoundError as e:
        _http_error(404, str(e))
    except ValueError as e:
        _http_error(400, str(e))


# ──────────────────────────────────────────────────────────────────────────────
#  🤖  AGENTE AUTÓNOMO
# ──────────────────────────────────────────────────────────────────────────────

@app.get("/api/lab/agent/status")
async def agent_status_ep(_auth=Auth):
    """Current status of the autonomous lab agent."""
    return lab_agent.agent_status()


@app.post("/api/lab/agent/start")
async def agent_start(interval: int = 3600, _auth=Auth):
    """Start the autonomous agent (runs in background)."""
    lab_agent.start_agent(llm, kb, interval=interval)
    return lab_agent.agent_status()


@app.post("/api/lab/agent/stop")
async def agent_stop(_auth=Auth):
    """Stop the autonomous agent."""
    lab_agent.stop_agent()
    return {"stopped": True}


@app.get("/api/lab/agent/proposals")
async def agent_proposals(_auth=Auth):
    """Returns all pending experiment proposals from the agent."""
    return lab_agent.get_proposals()


@app.delete("/api/lab/agent/proposals/{proposal_id}")
async def agent_dismiss(proposal_id: str, _auth=Auth):
    """Dismiss (discard) an agent proposal."""
    ok = lab_agent.dismiss_proposal(proposal_id)
    if not ok:
        _http_error(404, f"Propuesta '{proposal_id}' no encontrada.")
    return {"dismissed": True, "id": proposal_id}


@app.post("/api/lab/agent/proposals/{proposal_id}/run")
async def agent_run_proposal(proposal_id: str, _auth=Auth):
    """
    Immediately runs an agent proposal as a full experiment.
    Returns the experiment metadata.
    """
    import asyncio, concurrent.futures

    proposals = lab_agent.get_proposals()
    prop = next((p for p in proposals if p["id"] == proposal_id), None)
    if not prop:
        _http_error(404, f"Propuesta '{proposal_id}' no encontrada.")

    loop = asyncio.get_event_loop()
    with concurrent.futures.ThreadPoolExecutor() as pool:
        meta = await loop.run_in_executor(
            pool,
            lambda: create_experiment(prop["prompt"], llm, kb),
        )

    # Mark proposal as executed
    lab_agent.dismiss_proposal(proposal_id)
    return meta


@app.post("/api/lab/agent/propose_now")
async def agent_propose_now(_auth=Auth):
    """
    Triggers one agent cycle immediately (generates new proposals).
    Returns the new proposals added.
    """
    import asyncio, concurrent.futures
    loop = asyncio.get_event_loop()
    with concurrent.futures.ThreadPoolExecutor() as pool:
        added = await loop.run_in_executor(
            pool,
            lambda: lab_agent.run_agent_cycle(llm, kb),
        )
    return {"proposals_added": added, "proposals": lab_agent.get_proposals()}


# ──────────────────────────────────────────────────────────────────────────────
#  🕸️  GRAFO DE CONOCIMIENTO
# ──────────────────────────────────────────────────────────────────────────────

@app.get("/api/knowledge/graph")
async def knowledge_graph(
    threshold: float = 0.55,
    max_edges:  int   = 5,
    _auth=Auth,
):
    """
    Returns a D3.js-compatible force-directed graph of document relationships.
    Each node is a document in the knowledge base.
    Each edge represents a cosine similarity >= threshold.

    Use ?threshold=0.5&max_edges=4 to tune density.
    """
    try:
        from core.vector_index import get_index
        idx = get_index()
        graph = idx.build_similarity_graph(
            threshold=threshold,
            max_edges_per_node=max_edges,
        )
        # Enrich nodes with KB metadata if available
        doc_index = {d["filename"]: d for d in kb.get_document_list()}
        enriched_nodes = []
        for node in graph["nodes"]:
            doc = doc_index.get(node["id"], {})
            enriched_nodes.append({
                **node,
                "workspace": doc.get("workspace", "?"),
                "size":      doc.get("size_kb", 0),
                "indexed":   doc.get("indexed", False),
            })
        graph["nodes"] = enriched_nodes
        graph["stats"] = idx.stats()
        return graph
    except Exception as e:
        return {"nodes": [], "links": [], "error": str(e)}


@app.get("/api/knowledge/index_stats")
async def vector_index_stats(_auth=Auth):
    """Returns FAISS / vector index statistics."""
    try:
        from core.vector_index import get_index
        return get_index().stats()
    except Exception as e:
        return {"error": str(e)}


# ── Static files — MUST be last ────────────────────────────────────────────
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="static")


"""
core/knowledge.py — Base de conocimiento v3.0

Mejoras v3.0:
- Re-scan periódico de brain_truth/ (detecta archivos nuevos sin reiniciar)
- semantic_search usa EmbeddingEngine.search_file() con batch numpy (muy más rápido)
- MAX_EMBEDDING_FILES expandido a 100 (configurable) con pre-ranking inteligente
- Expiración automática de sesiones (delegada a SessionManager)
- Soporte de documentos .docx (via file_handler actualizado)
"""
import os
import glob
import json
import shutil
import string
import datetime
import threading
from typing import TYPE_CHECKING
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import (
    BRAIN_TRUTH_DIR,
    METADATA_DIR,
    EMBEDDINGS_DIR,
    BACKUP_DIR,
    MAX_EMBEDDING_FILES_PER_SEARCH,
    SIMILARITY_THRESHOLD,
    TOP_K_RESULTS,
)
from core.embeddings import EmbeddingEngine

if TYPE_CHECKING:
    from core.llm import OllamaLLM
from core.graph.graph_manager import GraphManager

# Directorios especiales dentro de brain_truth/ que NO son workspaces
_SYSTEM_DIRS = {"backups", "metadata", "embeddings"}

# Intervalo de re-scan periódico (segundos)
_RESCAN_INTERVAL = 60


class KnowledgeBase:
    """Manages the full knowledge lifecycle: scan → index → search → answer."""

    def __init__(self, llm: "OllamaLLM"):
        self.llm         = llm
        self.embeddings  = EmbeddingEngine()
        self.file_paths:      dict[str, str] = {}
        self.file_workspaces: dict[str, str] = {}
        self._lock  = threading.Lock()
        self._status = {
            "running": False,
            "current": "",
            "pending": 0,
            "done":    0,
            "total":   0,
        }
        self._query_active = False  # True while LLM is answering a query
        self.graph = GraphManager()

        self._ensure_dirs()
        self._scan_files()
        self._clean_corrupt()
        self._start_background_index()
        self._start_periodic_rescan()

    # ── Setup ───────────────────────────────────────────────────────────────
    def _ensure_dirs(self):
        for d in [BRAIN_TRUTH_DIR, METADATA_DIR, EMBEDDINGS_DIR, BACKUP_DIR]:
            os.makedirs(d, exist_ok=True)

    def _scan_files(self) -> int:
        """
        Discovers all .md files under brain_truth/ and assigns workspaces.
        Returns the number of new files found since last scan.
        """
        files = glob.glob(
            os.path.join(BRAIN_TRUTH_DIR, "**", "*.md"), recursive=True
        )
        file_paths:      dict[str, str] = {}
        file_workspaces: dict[str, str] = {}

        for p in files:
            rel   = os.path.relpath(p, BRAIN_TRUTH_DIR)
            key   = rel.replace(os.sep, "_")
            parts = rel.split(os.sep)

            # Skip files inside system directories
            if parts[0] in _SYSTEM_DIRS:
                continue

            # Determine workspace (top-level subdir or 'general')
            workspace = parts[0] if len(parts) > 1 and parts[0] not in _SYSTEM_DIRS else "general"

            file_paths[key]      = p
            file_workspaces[key] = workspace

        with self._lock:
            prev_count  = len(self.file_paths)
            new_keys    = set(file_paths) - set(self.file_paths)
            self.file_paths      = file_paths
            self.file_workspaces = file_workspaces

        total = len(file_paths)
        ws_count = len(set(file_workspaces.values()))
        if new_keys:
            print(f"[*] Re-scan: +{len(new_keys)} nuevo(s) → {total} docs en {ws_count} workspace(s).", flush=True)
        elif prev_count == 0:
            print(f"[*] {total} documentos en {ws_count} workspace(s).", flush=True)

        return len(new_keys)

    def _clean_corrupt(self):
        self.embeddings.clean_corrupt()

    # ── Background indexing ─────────────────────────────────────────────────
    def _start_background_index(self):
        thread = threading.Thread(
            target=self._background_index, name="BGIndexer", daemon=True
        )
        thread.start()

    def _start_periodic_rescan(self):
        """Starts a daemon thread that re-scans brain_truth/ every N seconds."""
        thread = threading.Thread(
            target=self._periodic_rescan_loop, name="Rescanner", daemon=True
        )
        thread.start()

    def _periodic_rescan_loop(self):
        """Loops forever, rescanning for new files and auto-indexing them."""
        import time
        time.sleep(_RESCAN_INTERVAL)  # initial delay
        while True:
            try:
                new_count = self._scan_files()
                if new_count > 0:
                    # Index any new files found
                    self._background_index(only_new=True)
            except Exception as e:
                print(f"[!] Error en re-scan periódico: {e}")
            time.sleep(_RESCAN_INTERVAL)

    def _background_index(self, only_new: bool = False):
        """Indexes all unvectorized files in background."""
        # Snapshot under lock — avoids holding lock while doing I/O
        with self._lock:
            file_paths_snapshot = dict(self.file_paths)

        try:
            existing = {
                f.replace(".embeddings.json", "")
                for f in os.listdir(EMBEDDINGS_DIR)
                if f.endswith(".embeddings.json")
            }
        except OSError:
            existing = set()

        pending = [f for f in file_paths_snapshot if f not in existing]

        if not pending:
            if not only_new:
                print("[✅] Todos los documentos ya están indexados.", flush=True)
            return

        print(f"[*] Background indexing: {len(pending)} archivo(s) pendiente(s)...", flush=True)
        self._status.update({
            "running": True,
            "pending": len(pending),
            "total":   len(pending),
            "done":    0,
        })

        for filename in pending:
            # ── Pause while a chat query is active ──────────────────────
            import time as _time
            while self._query_active:
                _time.sleep(0.5)

            file_path = file_paths_snapshot.get(filename)
            if not file_path or not os.path.exists(file_path):
                continue

            self._status["current"] = filename
            print(f"  [>] Indexando: {filename}", flush=True)

            content = ""
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                cache = self.embeddings.index_document(filename, content)
                if cache:
                    self.embeddings.save_cache(filename, cache)
                    self._status["done"]    += 1
                    self._status["pending"] -= 1
            except Exception as ex:
                print(f"  [!] Error indexando {filename}: {ex}")

            # Only generate metadata when there are few pending files to avoid hammering the LLM
            if content and self._status.get("pending", 0) < 50:
                self._generate_metadata_if_needed(filename, content)

            _time.sleep(0.05)  # yield CPU between files

        self._status.update({"running": False, "current": ""})
        print(
            f"[✅] Indexado completo: {self._status['done']} archivo(s).",
            flush=True,
        )

    def _index_single(self, filename: str, file_path: str, force: bool = False):
        """Index (or re-index) a single document. Used after adding or forcing."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            # Force re-index: delete cached embeddings
            if force:
                cache_path = os.path.join(EMBEDDINGS_DIR, f"{filename}.embeddings.json")
                if os.path.exists(cache_path):
                    os.remove(cache_path)

            self._status.update({"running": True, "current": filename})
            cache = self.embeddings.index_document(filename, content)
            if cache:
                self.embeddings.save_cache(filename, cache)
                print(f"[✅] Indexado: {filename}", flush=True)
            self._generate_metadata_if_needed(filename, content)
        except Exception as ex:
            print(f"[!] Error indexando {filename}: {ex}")
        finally:
            self._status.update({"running": False, "current": ""})

    # ── Metadata ────────────────────────────────────────────────────────────
    def _generate_metadata_if_needed(self, filename: str, content: str):
        meta_path = os.path.join(METADATA_DIR, f"{filename}.json")
        if os.path.exists(meta_path):
            return
        result = self.llm.generate_metadata(content)
        if result:
            try:
                with open(meta_path, "w", encoding="utf-8") as f:
                    f.write(result)
                    
                # Secondary step: extract relationships for our Knowledge Graph
                prompt_graph = f"Extrae hasta 5 relaciones semánticas del siguiente texto en formato JSON. Formato esperado a devolver SOLO:\n[{{\"sujeto\": \"...\", \"predicado\": \"...\", \"objeto\": \"...\", \"contexto\": \"...\"}}]\n\nTexto: {content[:3000]}"
                graph_json = self.llm.generate(prompt_graph, format_json=True, timeout=120)
                if graph_json:
                    import re
                    import json
                    clean = re.sub(r'```(?:json)?', '', graph_json).strip().strip("`")
                    triplets = json.loads(clean)
                    if isinstance(triplets, list):
                        for trip in triplets:
                            if "sujeto" in trip and "objeto" in trip and "predicado" in trip:
                                self.graph.add_relacion(
                                    trip.get("sujeto", ""),
                                    trip.get("objeto", ""),
                                    trip.get("predicado", "RELACIONA"),
                                    contexto=trip.get("contexto", filename)
                                )
            except Exception as e:
                print(f"[!] Error saving metadata for {filename}: {e}")

    def get_metadata(self, filename: str) -> dict:
        meta_path = os.path.join(METADATA_DIR, f"{filename}.json")
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    # ── Workspaces ──────────────────────────────────────────────────────────
    def get_workspaces(self) -> list[str]:
        """Returns a sorted list of unique workspace names."""
        with self._lock:
            ws = set(self.file_workspaces.values())
        return sorted(ws)

    def get_workspace_stats(self) -> list[dict]:
        """Returns document/index counts per workspace."""
        with self._lock:
            fp = dict(self.file_paths)
            fw = dict(self.file_workspaces)

        existing_indices = {
            f.replace(".embeddings.json", "")
            for f in os.listdir(EMBEDDINGS_DIR)
            if f.endswith(".embeddings.json")
        }

        counts: dict[str, dict] = {}
        for filename, workspace in fw.items():
            if workspace not in counts:
                counts[workspace] = {"total": 0, "indexed": 0}
            counts[workspace]["total"] += 1
            if filename in existing_indices:
                counts[workspace]["indexed"] += 1

        return [
            {"workspace": ws, **data}
            for ws, data in sorted(counts.items())
        ]

    # ── Status & Stats ──────────────────────────────────────────────────────
    def get_indexing_status(self) -> dict:
        return dict(self._status)

    def get_full_stats(self) -> dict:
        """Comprehensive statistics about the knowledge base."""
        emb_stats = self.embeddings.get_stats()

        with self._lock:
            total_docs = len(self.file_paths)

        meta_count = len([
            f for f in os.listdir(METADATA_DIR) if f.endswith(".json")
        ]) if os.path.exists(METADATA_DIR) else 0

        backup_count = len([
            f for f in os.listdir(BACKUP_DIR) if f.endswith(".bak")
        ]) if os.path.exists(BACKUP_DIR) else 0

        pending = max(0, total_docs - emb_stats["indexed_files"])
        return {
            "total_documents":   total_docs,
            "indexed_documents": min(emb_stats["indexed_files"], total_docs),
            "pending_documents": pending,
            "total_chunks":      emb_stats["total_chunks"],
            "storage_mb":        emb_stats["storage_mb"],
            "metadata_count":    meta_count,
            "backup_count":      backup_count,
            "numpy_enabled":     emb_stats.get("numpy_enabled", False),
            "workspaces":        self.get_workspace_stats(),
        }

    # ── Search: Semantic (numpy-accelerated) ────────────────────────────────
    def semantic_search(
        self, query: str, top_k: int = TOP_K_RESULTS, workspace: str | None = None
    ) -> list[dict]:
        """
        Vector similarity search using batch matrix operations (numpy).
        Optionally filtered by workspace.
        """
        # Get embedding with timeout — if Ollama is busy indexing, skip semantic search
        import concurrent.futures as _cf
        try:
            with _cf.ThreadPoolExecutor(max_workers=1) as _pool:
                fut = _pool.submit(self.embeddings.get_embedding, query)
                query_vector = fut.result(timeout=15)  # 15s timeout
        except (_cf.TimeoutError, Exception) as _e:
            print(f"[!] Embedding de query fallido ({_e}), usando solo keyword search", flush=True)
            query_vector = None
        if not query_vector:
            return []

        emb_files = glob.glob(os.path.join(EMBEDDINGS_DIR, "*.embeddings.json"))

        # Filter by workspace if specified
        if workspace and workspace != "all":
            with self._lock:
                ws_files = {
                    fname
                    for fname, ws in self.file_workspaces.items()
                    if ws == workspace
                }
            emb_files = [
                f for f in emb_files
                if os.path.basename(f).replace(".embeddings.json", "") in ws_files
            ]

        # Smart pre-ranking: prioritize files whose name matches query terms
        # (never random — that loses relevant docs)
        if len(emb_files) > MAX_EMBEDDING_FILES_PER_SEARCH:
            query_lower = query.lower().replace(" ", "_")
            query_words = [w for w in query_lower.split("_") if len(w) > 2]

            def _rank_file(p: str) -> int:
                base = os.path.basename(p).lower()
                return -sum(1 for w in query_words if w in base)

            emb_files.sort(key=_rank_file)
            emb_files = emb_files[:MAX_EMBEDDING_FILES_PER_SEARCH]

        # Parallel batch search across all files
        all_matches: list[dict] = []

        def _search_one(path: str) -> list[dict]:
            return self.embeddings.search_file(path, query_vector, SIMILARITY_THRESHOLD)

        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(_search_one, p): p for p in emb_files}
            for future in as_completed(futures):
                try:
                    all_matches.extend(future.result())
                except Exception:
                    pass

        all_matches.sort(key=lambda x: x["score"], reverse=True)
        return all_matches[:top_k]

    # ── Search: Keyword ─────────────────────────────────────────────────────
    def keyword_search(
        self, query: str, workspace: str | None = None
    ) -> list[dict]:
        """Keyword density search with optional workspace filter."""
        stop_words = {
            "como", "cómo", "un", "una", "el", "la", "los", "las", "en", "de",
            "del", "que", "y", "o", "a", "para", "por", "se", "su", "con", "lo",
            "al", "es", "unos", "unas", "este", "esta", "mi", "tu", "yo", "me",
            "sí", "qué", "quién", "cuál", "dónde", "cuándo",
        }
        punct = string.punctuation + "¿¡"
        clean = query.translate(str.maketrans("", "", punct))
        terms = [t for t in clean.lower().split() if t not in stop_words and len(t) > 2]
        if not terms:
            terms = [t for t in clean.lower().split() if len(t) > 1]
        unique_terms = set(terms)

        with self._lock:
            fp_copy = dict(self.file_paths)
            fw_copy = dict(self.file_workspaces)

        # Limit to avoid reading thousands of files on large KBs
        _MAX_KW_FILES = 300
        if len(fp_copy) > _MAX_KW_FILES:
            # Prefer: (1) workspace-filtered, (2) files whose name contains query terms
            clean_q = query.lower().replace(" ", "_")
            q_words = [w for w in clean_q.split("_") if len(w) > 2]
            scored = sorted(
                fp_copy.keys(),
                key=lambda f: -sum(1 for w in q_words if w in f.lower())
            )
            fp_copy = {k: fp_copy[k] for k in scored[:_MAX_KW_FILES]}

        results: list[dict] = []
        for filename, file_path in fp_copy.items():
            # Workspace filter
            if workspace and workspace != "all":
                if fw_copy.get(filename) != workspace:
                    continue
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                continue

            lines = content.split("\n")
            matching_idx = [
                i for i, line in enumerate(lines)
                if any(t in line.lower() for t in unique_terms)
            ]
            if not matching_idx:
                continue

            candidates: list[dict] = []
            for i in matching_idx:
                start = max(0, i - 8)
                end   = min(len(lines), i + 25)
                is_dup = any(not (end < c["start"] or start > c["end"]) for c in candidates)
                if not is_dup:
                    text = "\n".join(lines[start:end])
                    score = sum(2 for t in unique_terms if t in text.lower())
                    if len(unique_terms) > 1 and all(t in text.lower() for t in unique_terms):
                        score += 10
                    candidates.append({
                        "score": score, "start": start, "end": end,
                        "text":  f"--- Archivo: {filename} (L{i + 1}) ---\n{text}",
                    })

            candidates.sort(key=lambda x: x["score"], reverse=True)
            if candidates:
                results.append({
                    "file":     filename,
                    "matches":  len(matching_idx),
                    "snippets": [c["text"] for c in candidates[:5]],
                })

        return sorted(results, key=lambda x: x["matches"], reverse=True)

    # ── Unified search → context ────────────────────────────────────────────
    def search_and_build_context(
        self, query: str, workspace: str | None = None
    ) -> tuple[list[str], list[str]]:
        """Runs both engines and merges results. Returns (snippets, sources)."""
        ws_label = f"workspace '{workspace}'" if workspace and workspace != "all" else "todos los workspaces"
        print(f"[*] Búsqueda semántica en {ws_label}...", flush=True)
        semantic = self.semantic_search(query, workspace=workspace)

        print("[*] Búsqueda por palabras clave...", flush=True)
        keyword  = self.keyword_search(query, workspace=workspace)

        snippets: list[str] = []
        seen: set[str]      = set()
        sources: list[str]  = []

        for res in semantic:
            snippet = (
                f"--- Archivo: {res['file']} "
                f"(Relevancia Semántica: {res['score']:.2f}) ---\n{res['text']}"
            )
            snippets.append(snippet)
            seen.add(res["text"][:50])
            if res["file"] not in sources:
                sources.append(res["file"])

        for res in keyword:
            for s in res["snippets"]:
                key = (s.split("\n", 1)[1][:50] if "\n" in s else s[:50])
                if key not in seen:
                    snippets.append(s)
                    seen.add(key)
            if res["file"] not in sources:
                sources.append(res["file"])

        print(
            f"  [✅] {len(semantic)} semánticos + {len(keyword)} keyword matches.",
            flush=True,
        )
        return snippets, sources

    def search_and_build_cited_context(
        self, query: str, workspace: str | None = None
    ) -> dict:
        semantic = self.semantic_search(query, workspace=workspace)
        keyword  = self.keyword_search(query, workspace=workspace)

        semantic_max = 0.0
        if semantic:
            try:
                semantic_max = max(float(r.get("score") or 0.0) for r in semantic)
            except Exception:
                semantic_max = 0.0

        evidence = {
            "semantic_results": len(semantic),
            "semantic_max_score": semantic_max,
            "keyword_results": len(keyword),
        }

        snippets: list[str] = []
        citations: list[dict] = []
        sources: list[str] = []
        seen: set[str] = set()
        
        # Inject Structural Knowledge Graph relations if available
        graph_summary = self.graph.query_graph_summary()
        if graph_summary and "vacío" not in graph_summary.lower():
            snippets.append(f"[0] Archivo: Memoria Estructural (Grafo Semántico)\nRELACIONES LÓGICAS CONOCIDAS POR EL CEREBRO:\n{graph_summary}")

        def add_item(file: str, text: str, score: float | None):
            key = text[:120]
            if key in seen:
                return
            seen.add(key)
            idx = len(citations) + 1
            label = f"[{idx}]"
            snippets.append(f"{label} Archivo: {file}\n{text}")
            citations.append({
                "id": idx,
                "file": file,
                "score": score,
                "text": text[:600],
            })
            if file not in sources:
                sources.append(file)

        for res in semantic:
            file = res.get("file") or "?"
            text = res.get("text") or ""
            score = res.get("score")
            if text:
                add_item(file, text, float(score) if score is not None else None)

        for res in keyword:
            file = res.get("file") or "?"
            snips = res.get("snippets") or []
            for s in snips[:2]:
                if not isinstance(s, str) or not s.strip():
                    continue
                parts = s.split("\n", 1)
                text = parts[1] if len(parts) > 1 else s
                add_item(file, text, None)

        return {
            "snippets": snippets,
            "sources": sources,
            "citations": citations,
            "evidence": evidence,
        }

    # ── Document management ─────────────────────────────────────────────────
    def add_document(self, filename: str, file_path: str, workspace: str = "general"):
        with self._lock:
            self.file_paths[filename]      = file_path
            self.file_workspaces[filename] = workspace
        thread = threading.Thread(
            target=self._index_single, args=(filename, file_path), daemon=True
        )
        thread.start()

    def reindex_document(self, filename: str):
        """Force re-index of a specific document (ignores hash cache)."""
        with self._lock:
            file_path = self.file_paths.get(filename)
        if not file_path:
            raise FileNotFoundError(f"'{filename}' no está en la base de conocimiento.")
        thread = threading.Thread(
            target=self._index_single, args=(filename, file_path, True), daemon=True
        )
        thread.start()

    def create_backup(self, source_path: str):
        filename  = os.path.basename(source_path)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        dest      = os.path.join(BACKUP_DIR, f"{filename}.{timestamp}.bak")
        try:
            shutil.copy2(source_path, dest)
        except Exception as e:
            print(f"[!] Backup error {filename}: {e}")

    def get_document_list(self, workspace: str | None = None) -> list[dict]:
        """Returns all documents with indexing status, optionally filtered."""
        with self._lock:
            fp_copy = dict(self.file_paths)
            fw_copy = dict(self.file_workspaces)

        # Pre-compute indexed set (O(1) lookups instead of loading each cache file)
        try:
            indexed_set = {
                f.replace(".embeddings.json", "")
                for f in os.listdir(EMBEDDINGS_DIR)
                if f.endswith(".embeddings.json")
            }
        except OSError:
            indexed_set = set()

        docs: list[dict] = []
        for filename, path in fp_copy.items():
            if workspace and workspace != "all" and fw_copy.get(filename) != workspace:
                continue

            is_indexed = filename in indexed_set
            meta  = self.get_metadata(filename)
            size  = os.path.getsize(path) if os.path.exists(path) else 0

            # Only load chunk count when explicitly indexed (avoids parsing large JSON)
            chunks = 0
            if is_indexed:
                cache = self.embeddings.load_cache(filename)
                chunks = len(cache.get("chunks", [])) if cache else 0

            docs.append({
                "filename":  filename,
                "path":      path,
                "workspace": fw_copy.get(filename, "general"),
                "indexed":   is_indexed,
                "chunks":    chunks,
                "size_kb":   round(size / 1024, 1),
                "tags":      meta.get("tags", []),
                "resumen":   meta.get("resumen", ""),
            })

        return sorted(docs, key=lambda x: (x["workspace"], x["filename"]))

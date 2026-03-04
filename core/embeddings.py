"""
core/embeddings.py — Motor de vectorización v3.0

Mejoras v3.0:
- cosine_similarity con numpy (10-50x más rápido que Python puro)
  con fallback automático a math si numpy no está disponible
- Chunking con solapamiento (overlap) para mejor contexto en RAG
- Retry automático de embeddings en errores transitorios
- Escritura atómica de caché (os.replace)
- Limpieza mejorada: tamaño + validación JSON + chunks vacíos
- Batch similarity: compara la query contra TODOS los chunks de un doc en una sola operación matricial
"""
import os
import json
import re
import math
import hashlib
import threading
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import OLLAMA_API_URL, EMBEDDING_MODEL, EMBEDDINGS_DIR, CHUNK_SIZE, CHUNK_OVERLAP as _CONFIG_CHUNK_OVERLAP

# ── numpy (opcional pero recomendado) ─────────────────────────────────────────
try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    _HAS_NUMPY = False
    print("[!] numpy no disponible — usando similitud coseno en Python puro (más lento).", flush=True)

# Semáforo: máximo de peticiones simultáneas a Ollama
_EMBED_SEMAPHORE = threading.Semaphore(3)
# Máximo de hilos del pool de vectorización
EMBED_WORKERS = 4
CHUNK_OVERLAP = _CONFIG_CHUNK_OVERLAP


class EmbeddingEngine:
    """Handles all text vectorization operations."""

    # ── Hashing ────────────────────────────────────────────────────────────
    @staticmethod
    def content_hash(text: str) -> str:
        """Returns an MD5 of the content — used to skip unchanged files."""
        return hashlib.md5(text.encode("utf-8", errors="replace")).hexdigest()

    # ── Similarity ─────────────────────────────────────────────────────────
    @staticmethod
    def cosine_similarity(v1: list, v2: list) -> float:
        """
        Cosine similarity between two vectors.
        Uses numpy when available (10-50x faster); falls back to pure Python.
        """
        if not v1 or not v2 or len(v1) != len(v2):
            return 0.0
        if _HAS_NUMPY:
            a = np.asarray(v1, dtype=np.float32)
            b = np.asarray(v2, dtype=np.float32)
            denom = np.linalg.norm(a) * np.linalg.norm(b)
            return float(np.dot(a, b) / denom) if denom else 0.0
        # Pure-Python fallback
        dot  = sum(a * b for a, b in zip(v1, v2))
        mag1 = math.sqrt(sum(a * a for a in v1))
        mag2 = math.sqrt(sum(b * b for b in v2))
        return dot / (mag1 * mag2) if mag1 * mag2 else 0.0

    @staticmethod
    def batch_similarity(query_vec: list, chunk_vecs: list[list]) -> list[float]:
        """
        Computes cosine similarity between a query vector and many chunk vectors
        in a single matrix operation (numpy only; falls back to loop).

        Returns a list of float scores, one per chunk.
        """
        if not chunk_vecs:
            return []
        if _HAS_NUMPY:
            q = np.asarray(query_vec, dtype=np.float32)
            M = np.asarray(chunk_vecs, dtype=np.float32)          # shape (n, dim)
            q_norm = np.linalg.norm(q)
            if q_norm == 0:
                return [0.0] * len(chunk_vecs)
            M_norms = np.linalg.norm(M, axis=1)                   # shape (n,)
            M_norms[M_norms == 0] = 1e-10                         # avoid div by zero
            scores = (M @ q) / (M_norms * q_norm)                 # shape (n,)
            return scores.tolist()
        # Fallback: element-by-element
        return [EmbeddingEngine.cosine_similarity(query_vec, v) for v in chunk_vecs]

    # ── Single embedding ────────────────────────────────────────────────────
    def get_embedding(self, text: str) -> list | None:
        """Requests a text embedding from Ollama. Thread-safe, rate-limited."""
        if not text or not text.strip():
            return None
        with _EMBED_SEMAPHORE:
            for attempt in range(2):  # 1 retry on transient errors
                try:
                    r = requests.post(
                        f"{OLLAMA_API_URL}/embeddings",
                        json={"model": EMBEDDING_MODEL, "prompt": text[:2000]},
                        timeout=30,
                    )
                    r.raise_for_status()
                    embedding = r.json().get("embedding")
                    if embedding and isinstance(embedding, list) and len(embedding) > 0:
                        return embedding
                    print(f"[!] Embedding vacío del modelo (intento {attempt + 1})")
                except Exception as e:
                    if attempt == 0:
                        print(f"[!] Error al generar embedding (reintentando): {e}")
                    else:
                        print(f"[!] Error al generar embedding: {e}")
        return None

    # ── Text chunking ───────────────────────────────────────────────────────
    def text_to_chunks(self, content: str) -> list[str]:
        """
        Splits text into overlapping chunks for better RAG context.

        Strategy:
        1. Split on paragraph boundaries first (markdown-friendly).
        2. Long paragraphs are sub-chunked at CHUNK_SIZE with CHUNK_OVERLAP overlap.
        3. Overlap ensures sentences at chunk boundaries aren't lost.
        """
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
        chunks: list[str] = []
        for p in paragraphs:
            if len(p) <= CHUNK_SIZE:
                chunks.append(p)
            else:
                step = max(CHUNK_SIZE - CHUNK_OVERLAP, 100)
                for i in range(0, len(p), step):
                    chunk = p[i: i + CHUNK_SIZE]
                    if chunk.strip():
                        chunks.append(chunk)
        # Deduplicate while preserving order
        seen: set[str] = set()
        unique: list[str] = []
        for c in chunks:
            # Use a hash for reliable dedup (the old 80-char prefix caused
            # false collisions on chunks with similar headers).
            key = hashlib.md5(c.encode("utf-8", errors="replace")).hexdigest()
            if key not in seen:
                seen.add(key)
                unique.append(c)
        return unique

    # ── Cache I/O ───────────────────────────────────────────────────────────
    def load_cache(self, filename: str) -> dict | None:
        path = os.path.join(EMBEDDINGS_DIR, f"{filename}.embeddings.json")
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data and data.get("chunks"):
                    return data
            except Exception:
                pass
        return None

    def save_cache(self, filename: str, data: dict):
        """Atomically saves cache to avoid corrupt files on crash."""
        path = os.path.join(EMBEDDINGS_DIR, f"{filename}.embeddings.json")
        tmp_path = path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(tmp_path, path)  # atomic on Windows (same volume)
        except Exception as e:
            print(f"[!] Error guardando caché de {filename}: {e}")
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    # ── Parallel indexing ───────────────────────────────────────────────────
    def index_document(self, filename: str, content: str) -> dict | None:
        """
        Vectorizes a document using parallel embedding requests.

        - Skips re-indexing if the content hash matches stored cache.
        - Uses a ThreadPoolExecutor for concurrent Ollama calls (3–4x speedup).
        - Returns the cache dict (hash + chunks) or None on failure.
        """
        content_hash = self.content_hash(content)

        # Skip if nothing changed
        existing = self.load_cache(filename)
        if existing and existing.get("hash") == content_hash:
            return existing

        chunks = self.text_to_chunks(content)
        if not chunks:
            return None

        total = len(chunks)
        if total > 10:
            print(f"    Vectorizando {total} fragmentos en paralelo...", flush=True)

        # Results dict to preserve chunk order
        results: dict[int, dict] = {}
        lock = threading.Lock()
        completed = [0]

        def embed_one(idx: int, chunk: str):
            vec = self.get_embedding(chunk)
            with lock:
                completed[0] += 1
                if completed[0] % 15 == 0 and total > 15:
                    pct = int(completed[0] / total * 100)
                    print(
                        f"    [{pct:3d}%] {completed[0]}/{total} fragmentos...",
                        end="\r",
                        flush=True,
                    )
            if vec:
                results[idx] = {"text": chunk, "vector": vec}

        with ThreadPoolExecutor(max_workers=EMBED_WORKERS) as pool:
            futures = [pool.submit(embed_one, i, chunk) for i, chunk in enumerate(chunks)]
            for f in as_completed(futures):
                try:
                    f.result()
                except Exception:
                    pass

        if total > 10:
            print(
                f"    [100%] Vectorización completa: {len(results)}/{total} fragmentos.    ",
                flush=True,
            )

        if not results:
            return None

        # Return chunks in original order
        embedded = [results[i] for i in sorted(results)]
        return {"hash": content_hash, "chunks": embedded}

    # ── Batch search (optimized) ─────────────────────────────────────────────
    def search_file(
        self,
        emb_path: str,
        query_vector: list,
        threshold: float,
    ) -> list[dict]:
        """
        Loads one embedding file and scores ALL chunks against the query
        using vectorized matrix multiplication (when numpy is available).

        Returns a list of {score, file, text} dicts above threshold.
        """
        try:
            with open(emb_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return []

        chunks = data.get("chunks", [])
        if not chunks:
            return []

        fname = os.path.basename(emb_path).replace(".embeddings.json", "")
        texts  = [c["text"]   for c in chunks]
        vecs   = [c["vector"] for c in chunks]

        scores = self.batch_similarity(query_vector, vecs)

        return [
            {"score": s, "file": fname, "text": t}
            for s, t in zip(scores, texts)
            if s > threshold
        ]

    # ── Cleanup ─────────────────────────────────────────────────────────────
    def clean_corrupt(self):
        """Deletes embedding files that are corrupt (too small or invalid JSON)."""
        removed = 0
        if not os.path.exists(EMBEDDINGS_DIR):
            return
        for fname in os.listdir(EMBEDDINGS_DIR):
            if not fname.endswith(".embeddings.json"):
                continue
            fpath = os.path.join(EMBEDDINGS_DIR, fname)
            try:
                if os.path.getsize(fpath) < 100:
                    os.remove(fpath)
                    removed += 1
                    continue
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not data.get("chunks"):
                    os.remove(fpath)
                    removed += 1
            except (json.JSONDecodeError, OSError):
                try:
                    os.remove(fpath)
                    removed += 1
                except OSError:
                    pass
        if removed:
            print(f"[*] {removed} embedding(s) corrupto(s) eliminado(s).")

    def get_stats(self) -> dict:
        """Returns statistics about the embeddings directory."""
        if not os.path.exists(EMBEDDINGS_DIR):
            return {
                "indexed_files": 0,
                "total_chunks":  0,
                "storage_mb":    0.0,
                "numpy_enabled": _HAS_NUMPY,
            }
        files  = [f for f in os.listdir(EMBEDDINGS_DIR) if f.endswith(".embeddings.json")]
        total_chunks = 0
        total_size   = 0
        for fname in files:
            fpath = os.path.join(EMBEDDINGS_DIR, fname)
            total_size += os.path.getsize(fpath)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                total_chunks += len(data.get("chunks", []))
            except Exception:
                pass
        return {
            "indexed_files":  len(files),
            "total_chunks":   total_chunks,
            "storage_mb":     round(total_size / 1_048_576, 2),
            "numpy_enabled":  _HAS_NUMPY,
        }

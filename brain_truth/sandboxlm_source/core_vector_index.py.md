# Archivo: core\vector_index.py

`py
"""
core/vector_index.py — Índice Vectorial v1.0

Jerarquía de backends (auto-selección):
  1. FAISS (faiss-cpu)  → búsqueda ANN en <1ms para 100k+ vectores
  2. hnswlib            → alternativa ANN con buena precisión
  3. numpy              → brute-force, sin dependencias, <500 docs OK

El índice se reconstruye al arrancar y se actualiza de forma incremental.
Persiste en EMBEDDINGS_DIR/vector_index.bin + .meta.json para reinicio rápido.
"""
from __future__ import annotations

import os
import json
import threading
import time
from typing import Callable

import numpy as np

from config import EMBEDDINGS_DIR

# ── Backend detection ─────────────────────────────────────────────────────────
_BACKEND = "numpy"
try:
    import faiss  # noqa: F401
    _BACKEND = "faiss"
except ImportError:
    try:
        import hnswlib  # noqa: F401
        _BACKEND = "hnswlib"
    except ImportError:
        pass

print(f"[VectorIndex] Backend: {_BACKEND}")

_INDEX_META  = os.path.join(EMBEDDINGS_DIR, "_vi_meta.json")
_INDEX_BIN   = os.path.join(EMBEDDINGS_DIR, "_vi_index.bin")


# ─────────────────────────────────────────────────────────────────────────────
class VectorIndex:
    """
    Thread-safe vector index that maps:
        doc_key (str)  →  embedding vector (list[float])

    Supports:
        add(key, vector)     – add / update a single vector
        remove(key)          – remove a vector
        search(query, top_k) – returns [(key, score), ...] sorted by similarity
    """

    def __init__(self):
        self._lock   = threading.RLock()
        self._keys:  list[str]       = []   # ordered list of doc keys
        self._vecs:  np.ndarray | None = None   # (N, dim) float32
        self._dim:   int             = 0
        self._dirty: bool            = False
        self._backend: str           = _BACKEND

        # Backend-specific index
        self._faiss_index   = None
        self._hnsw_index    = None

        self._load_or_init()

    # ── Persistence ───────────────────────────────────────────────────────────
    def _load_or_init(self):
        """Try loading persisted index; fall back to empty."""
        if os.path.exists(_INDEX_META) and os.path.exists(_INDEX_BIN):
            try:
                with open(_INDEX_META, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                self._keys = meta["keys"]
                self._dim  = meta["dim"]
                self._vecs = np.load(_INDEX_BIN, allow_pickle=False).astype(np.float32)
                if self._vecs.shape != (len(self._keys), self._dim):
                    raise ValueError("Shape mismatch")
                self._rebuild_backend_index()
                print(f"[VectorIndex] Cargado: {len(self._keys)} vectores (dim={self._dim})")
                return
            except Exception as e:
                print(f"[VectorIndex] No se pudo cargar índice persistido: {e}")
        # Fresh start
        self._keys = []
        self._vecs = None
        self._dim  = 0

    def save(self):
        """Persist index to disk (atomic)."""
        if self._vecs is None or len(self._keys) == 0:
            return
        os.makedirs(EMBEDDINGS_DIR, exist_ok=True)
        tmp_bin  = _INDEX_BIN  + ".tmp"
        tmp_meta = _INDEX_META + ".tmp"
        np.save(tmp_bin, self._vecs)
        with open(tmp_meta, "w", encoding="utf-8") as f:
            json.dump({"keys": self._keys, "dim": self._dim}, f)
        os.replace(tmp_bin + ".npy", _INDEX_BIN)  # numpy appends .npy automatically
        os.replace(tmp_meta, _INDEX_META)
        self._dirty = False

    # ── Mutations ─────────────────────────────────────────────────────────────
    def add(self, key: str, vector: list[float]) -> None:
        """Add or update a vector."""
        if not vector:
            return
        vec = np.array(vector, dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm  # L2 normalize for cosine sim via inner product

        with self._lock:
            if self._dim == 0:
                self._dim = len(vec)
            if len(vec) != self._dim:
                return  # dimension mismatch

            if key in self._keys:
                idx = self._keys.index(key)
                self._vecs[idx] = vec
            else:
                self._keys.append(key)
                if self._vecs is None:
                    self._vecs = vec.reshape(1, -1)
                else:
                    self._vecs = np.vstack([self._vecs, vec.reshape(1, -1)])
            self._dirty = True
            self._rebuild_backend_index()

    def remove(self, key: str) -> bool:
        """Remove a vector by key. Returns True if found."""
        with self._lock:
            if key not in self._keys:
                return False
            idx = self._keys.index(key)
            self._keys.pop(idx)
            if self._vecs is not None:
                self._vecs = np.delete(self._vecs, idx, axis=0)
                if len(self._keys) == 0:
                    self._vecs = None
            self._dirty = True
            self._rebuild_backend_index()
            return True

    def _rebuild_backend_index(self):
        """Rebuilds the FAISS / hnswlib index from current _vecs."""
        if self._vecs is None or len(self._keys) == 0 or self._dim == 0:
            return
        n = len(self._keys)

        if self._backend == "faiss":
            import faiss as _faiss
            idx = _faiss.IndexFlatIP(self._dim)  # Inner product = cosine (if normalized)
            idx.add(self._vecs)
            self._faiss_index = idx

        elif self._backend == "hnswlib":
            import hnswlib as _hnsw
            idx = _hnsw.Index(space="ip", dim=self._dim)
            idx.init_index(max_elements=max(n + 1000, 5000), ef_construction=200, M=16)
            idx.add_items(self._vecs, list(range(n)))
            idx.set_ef(50)
            self._hnsw_index = idx

    # ── Search ────────────────────────────────────────────────────────────────
    def search(
        self,
        query_vector: list[float],
        top_k: int = 10,
        score_threshold: float = 0.0,
    ) -> list[tuple[str, float]]:
        """
        Returns [(key, score), ...] sorted by descending similarity.
        Score is cosine similarity in [0, 1].
        """
        if not query_vector or self._vecs is None or len(self._keys) == 0:
            return []

        q = np.array(query_vector, dtype=np.float32)
        norm = np.linalg.norm(q)
        if norm == 0:
            return []
        q = q / norm

        with self._lock:
            n = len(self._keys)
            k = min(top_k, n)

            if self._backend == "faiss" and self._faiss_index is not None:
                scores, indices = self._faiss_index.search(q.reshape(1, -1), k)
                results = [
                    (self._keys[int(i)], float(s))
                    for s, i in zip(scores[0], indices[0])
                    if i >= 0 and float(s) >= score_threshold
                ]

            elif self._backend == "hnswlib" and self._hnsw_index is not None:
                labels, distances = self._hnsw_index.knn_query(q.reshape(1, -1), k=k)
                results = [
                    (self._keys[int(l)], float(d))
                    for l, d in zip(labels[0], distances[0])
                    if float(d) >= score_threshold
                ]
                results.sort(key=lambda x: x[1], reverse=True)

            else:
                # numpy brute-force
                scores = self._vecs @ q  # cosine sim (vecs are normalized)
                top_idx = np.argsort(scores)[::-1][:k]
                results = [
                    (self._keys[int(i)], float(scores[i]))
                    for i in top_idx
                    if float(scores[i]) >= score_threshold
                ]

        return results

    # ── Introspection ─────────────────────────────────────────────────────────
    def __len__(self) -> int:
        return len(self._keys)

    def keys(self) -> list[str]:
        with self._lock:
            return list(self._keys)

    def get_vector(self, key: str) -> np.ndarray | None:
        with self._lock:
            if key not in self._keys:
                return None
            idx = self._keys.index(key)
            return self._vecs[idx].copy() if self._vecs is not None else None

    @property
    def backend(self) -> str:
        return self._backend

    def stats(self) -> dict:
        return {
            "backend":     self._backend,
            "total_vecs":  len(self._keys),
            "dim":         self._dim,
            "dirty":       self._dirty,
        }

    # ── Similarity graph (for knowledge graph UI) ─────────────────────────────
    def build_similarity_graph(
        self,
        threshold: float = 0.55,
        max_edges_per_node: int = 5,
    ) -> dict:
        """
        Returns a dict suitable for D3.js force graph:
          { nodes: [{id, label, ...}], links: [{source, target, value}] }
        Builds pairwise cosine similarity between ALL document vectors.
        Only includes edges with sim >= threshold.
        """
        with self._lock:
            if self._vecs is None or len(self._keys) < 2:
                return {"nodes": [], "links": []}

            keys  = list(self._keys)
            vecs  = self._vecs.copy()  # (N, dim)

        N = len(keys)
        # Pairwise similarity matrix
        sim_matrix = vecs @ vecs.T  # (N, N) cosine sim (already L2 normalized)

        nodes = [{"id": k, "label": os.path.basename(k).replace(".embeddings.json", "")} for k in keys]
        links: list[dict] = []
        seen:  set[tuple] = set()

        for i in range(N):
            # Get top neighbors for node i
            row = sim_matrix[i]
            top_j = np.argsort(row)[::-1]

            count = 0
            for j in top_j:
                if int(j) == i:
                    continue
                sim = float(row[j])
                if sim < threshold:
                    break
                edge_key = (min(i, int(j)), max(i, int(j)))
                if edge_key in seen:
                    continue
                seen.add(edge_key)
                links.append({
                    "source": keys[i],
                    "target": keys[int(j)],
                    "value":  round(sim, 3),
                })
                count += 1
                if count >= max_edges_per_node:
                    break

        return {"nodes": nodes, "links": links}


# ── Module-level singleton (imported by knowledge.py) ────────────────────────
_global_index: VectorIndex | None = None
_index_lock = threading.Lock()


def get_index() -> VectorIndex:
    global _global_index
    if _global_index is None:
        with _index_lock:
            if _global_index is None:
                _global_index = VectorIndex()
    return _global_index

`

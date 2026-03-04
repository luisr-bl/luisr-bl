import os
import json
import uuid
import datetime
import threading
from pathlib import Path

# Local storage configuration for the structural knowledge edge graph
ROOT = Path(__file__).resolve().parent.parent.parent
GRAPH_DIR = ROOT / "brain_truth" / "graph_store"


class Ente:
    __slots__ = ("id", "label", "tipo", "descripcion")

    def __init__(self, id: str, label: str, tipo: str = "Concepto", descripcion: str = ""):
        self.id = id
        self.label = label
        self.tipo = tipo
        self.descripcion = descripcion


class Relacion:
    __slots__ = ("source_id", "target_id", "tipo", "contexto")

    def __init__(self, source_id: str, target_id: str, tipo: str, contexto: str = ""):
        self.source_id = source_id
        self.target_id = target_id
        self.tipo = tipo
        self.contexto = contexto


class GraphManager:
    """
    Manages a local edge/node storage system holding dense semantic relationships.
    This acts as the 'structured language' evolution for the Agent's reasoning.

    Thread-safe: all public methods acquire the lock before reading or writing.
    """

    def __init__(self):
        os.makedirs(GRAPH_DIR, exist_ok=True)
        self.nodes_file = GRAPH_DIR / "nodos.json"
        self.edges_file = GRAPH_DIR / "aristas.json"

        self._lock = threading.Lock()
        self.nodos: dict[str, dict] = {}
        self.aristas: list[dict] = []
        # Reverse index: lowercase label → node id (for O(1) upsert lookups)
        self._label_index: dict[str, str] = {}
        self._cargar()

    def _cargar(self):
        if self.nodes_file.exists():
            try:
                with open(self.nodes_file, "r", encoding="utf-8") as f:
                    self.nodos = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                print(f"[!] Error loading graph nodes: {e}")
                self.nodos = {}
        if self.edges_file.exists():
            try:
                with open(self.edges_file, "r", encoding="utf-8") as f:
                    self.aristas = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                print(f"[!] Error loading graph edges: {e}")
                self.aristas = []
        # Build label index
        self._label_index = {
            data["label"].lower(): nid
            for nid, data in self.nodos.items()
            if "label" in data
        }

    def _guardar(self):
        """Atomically writes both files to prevent corruption."""
        for path, data in [
            (self.nodes_file, self.nodos),
            (self.edges_file, self.aristas),
        ]:
            tmp = str(path) + ".tmp"
            try:
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                os.replace(tmp, str(path))
            except Exception as e:
                print(f"[!] Error saving graph ({path.name}): {e}")
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

    def upsert_nodo(self, label: str, tipo: str = "Concepto", descripcion: str = "") -> str:
        """Insert or update a node. Uses O(1) lookup via _label_index."""
        with self._lock:
            label_key = label.lower()
            existing_id = self._label_index.get(label_key)

            if existing_id and existing_id in self.nodos:
                # Update existing node
                if descripcion:
                    self.nodos[existing_id]["descripcion"] = descripcion
                self._guardar()
                return existing_id

            # Create new node
            nid = f"n_{uuid.uuid4().hex[:8]}"
            self.nodos[nid] = {
                "id": nid,
                "label": label,
                "tipo": tipo,
                "descripcion": descripcion,
                "created": datetime.datetime.now().isoformat(),
            }
            self._label_index[label_key] = nid
            self._guardar()
            return nid

    def add_relacion(self, source_label: str, target_label: str, tipo: str, contexto: str = ""):
        """Adds a relationship between two nodes (creates nodes if needed)."""
        s_id = self.upsert_nodo(source_label)
        t_id = self.upsert_nodo(target_label)

        with self._lock:
            # Avoid exact duplicates
            for rel in self.aristas:
                if rel["source"] == s_id and rel["target"] == t_id and rel["tipo"] == tipo:
                    return False

            self.aristas.append({
                "source": s_id,
                "target": t_id,
                "tipo": tipo.upper().replace(" ", "_"),
                "contexto": contexto,
                "created": datetime.datetime.now().isoformat(),
            })
            self._guardar()
        return True

    def query_graph_summary(self) -> str:
        """Returns a string representation of the graph for the LLM to read."""
        with self._lock:
            if not self.nodos:
                return "El grafo semántico estructurado está vacío."

            lines = []
            for rel in self.aristas[-40:]:  # Most recent 40 edges
                s_node = self.nodos.get(rel["source"])
                t_node = self.nodos.get(rel["target"])
                # Guard against missing node references (data integrity)
                if not s_node or not t_node:
                    continue
                s_label = s_node.get("label", "?")
                t_label = t_node.get("label", "?")
                lines.append(
                    f"[{s_label}] --({rel['tipo']})--> [{t_label}] (Contexto: {rel['contexto']})"
                )
            return "\n".join(lines) if lines else "El grafo semántico estructurado está vacío."

    def stats(self) -> dict:
        """Returns basic graph statistics."""
        with self._lock:
            return {
                "nodes": len(self.nodos),
                "edges": len(self.aristas),
            }

# Archivo: core\graph\graph_manager.py

`py
import os
import json
import uuid
import datetime
from pathlib import Path
from pydantic import BaseModel, Field

# Local storage configuration for the structural knowledge edge graph
ROOT = Path(__file__).resolve().parent.parent.parent
GRAPH_DIR = ROOT / "brain_truth" / "graph_store"

class Ente(BaseModel):
    id: str
    label: str
    tipo: str = "Concepto" # Concepto, Persona, Herramienta, Proyecto, etc
    descripcion: str = ""
    
class Relacion(BaseModel):
    source_id: str
    target_id: str
    tipo: str # "USA", "ES_PARTE_DE", "CREADO_POR", "CONTRADICE"
    contexto: str = ""

class GraphManager:
    """
    Manages a local edge/node storage system holding dense semantic relationships.
    This acts as the 'structured language' evolution for the Agent's reasoning.
    """
    def __init__(self):
        os.makedirs(GRAPH_DIR, exist_ok=True)
        self.nodes_file = GRAPH_DIR / "nodos.json"
        self.edges_file = GRAPH_DIR / "aristas.json"
        
        self.nodos: dict[str, dict] = {}
        self.aristas: list[dict] = []
        self._cargar()

    def _cargar(self):
        if self.nodes_file.exists():
            with open(self.nodes_file, "r", encoding="utf-8") as f:
                self.nodos = json.load(f)
        if self.edges_file.exists():
            with open(self.edges_file, "r", encoding="utf-8") as f:
                self.aristas = json.load(f)

    def _guardar(self):
        with open(self.nodes_file, "w", encoding="utf-8") as f:
            json.dump(self.nodos, f, indent=2, ensure_ascii=False)
        with open(self.edges_file, "w", encoding="utf-8") as f:
            json.dump(self.aristas, f, indent=2, ensure_ascii=False)

    def upsert_nodo(self, label: str, tipo: str = "Concepto", descripcion: str = "") -> str:
        # Check if already exists by label (case insensitive approach)
        label_key = label.lower()
        for nid, data in self.nodos.items():
            if data["label"].lower() == label_key:
                # Update stats
                self.nodos[nid]["descripcion"] = descripcion or self.nodos[nid]["descripcion"]
                self._guardar()
                return nid
                
        # Create new
        nid = f"n_{uuid.uuid4().hex[:8]}"
        self.nodos[nid] = {
            "id": nid,
            "label": label,
            "tipo": tipo,
            "descripcion": descripcion,
            "created": datetime.datetime.now().isoformat()
        }
        self._guardar()
        return nid

    def add_relacion(self, source_label: str, target_label: str, tipo: str, contexto: str = ""):
        s_id = self.upsert_nodo(source_label)
        t_id = self.upsert_nodo(target_label)
        
        # Avoid exact duplicates
        for rel in self.aristas:
            if rel["source"] == s_id and rel["target"] == t_id and rel["tipo"] == tipo:
                return False
                
        self.aristas.append({
            "source": s_id,
            "target": t_id,
            "tipo": tipo.upper().replace(" ", "_"),
            "contexto": contexto,
            "created": datetime.datetime.now().isoformat()
        })
        self._guardar()
        return True
        
    def query_graph_summary(self) -> str:
        """Returns a string representation of the graph for the LLM to read."""
        if not self.nodos:
            return "El grafo semántico estructurado está vacío."
            
        lines = []
        for rel in self.aristas[-40:]: # Most recent 40 edges
            s_label = self.nodos[rel["source"]]["label"]
            t_label = self.nodos[rel["target"]]["label"]
            lines.append(f"[{s_label}] --({rel['tipo']})--> [{t_label}] (Contexto: {rel['contexto']})")
        return "\n".join(lines)

`

"""
experiments/lab_agent.py — Agente Autónomo del Laboratorio v1.0

El agente observa el estado del knowledge base y propone/ejecuta experimentos
automáticamente para expandir el conocimiento del sistema.

Comportamiento:
  - Cada N minutos analiza brain_truth para detectar brechas de conocimiento
  - Propone 1-2 experimentos relevantes (guarda como propuestas, no ejecuta solo)
  - El usuario aprueba la propuesta → se ejecuta el experimento completo
  - Si AUTONOMOUS_EXECUTE=True, puede ejecutar automáticamente con baja confianza
    → solo se aprueban a brain_truth si score >= MIN_APPROVAL_SCORE

Modelos de propuesta:
  - "gap"       → tema mencionado en docs pero sin desarrollo propio
  - "synthesis" → combinar conceptos de múltiples documentos
  - "deepen"    → profundizar en un tema existente con nueva perspectiva
"""
from __future__ import annotations

import os
import json
import time
import uuid
import datetime
import threading
import random
from typing import Callable

from config import BRAIN_TRUTH_DIR, EXPERIMENTS_DIR

# ── Configuración ─────────────────────────────────────────────────────────────
AGENT_INTERVAL_SECONDS  = 3600   # cada 1 hora
AGENT_MAX_PROPOSALS     = 3      # máx propuestas pendientes a la vez
AUTONOMOUS_EXECUTE      = False  # si True → ejecuta sin esperar aprobación
PROPOSALS_FILE          = os.path.join(EXPERIMENTS_DIR, "_agent_proposals.json")

# ── Estado ────────────────────────────────────────────────────────────────────
_agent_thread:    threading.Thread | None = None
_agent_running:   bool = False
_last_run:        str  = ""
_proposals_lock   = threading.Lock()


# ── Propuestas ────────────────────────────────────────────────────────────────
def _load_proposals() -> list[dict]:
    if not os.path.exists(PROPOSALS_FILE):
        return []
    try:
        with open(PROPOSALS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def _save_proposals(proposals: list[dict]):
    tmp = PROPOSALS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(proposals, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PROPOSALS_FILE)

def get_proposals() -> list[dict]:
    """Returns all pending agent proposals."""
    with _proposals_lock:
        return _load_proposals()

def dismiss_proposal(proposal_id: str) -> bool:
    """Removes a proposal without executing it."""
    with _proposals_lock:
        proposals = _load_proposals()
        before = len(proposals)
        proposals = [p for p in proposals if p["id"] != proposal_id]
        _save_proposals(proposals)
        return len(proposals) < before


# ── Core: generate proposals ─────────────────────────────────────────────────
def _scan_brain_truth_topics() -> list[str]:
    """
    Scans brain_truth/ for .md and .txt files and extracts unique topics
    from the first lines (headings) of each file.
    Returns a list of topic strings.
    """
    topics: list[str] = []
    for root, dirs, files in os.walk(BRAIN_TRUTH_DIR):
        # Skip metadata/embeddings dirs
        dirs[:] = [d for d in dirs if d not in ("metadata", "embeddings", "backups")]
        for fname in files:
            if not fname.lower().endswith((".md", ".txt")):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    lines = [l.strip() for l in f.readlines(50) if l.strip()]
                for line in lines[:10]:
                    if line.startswith("#"):
                        topic = line.lstrip("#").strip()
                        if 5 < len(topic) < 120:
                            topics.append(topic)
                        break
                    elif len(line) > 15 and not line.startswith("**"):
                        topics.append(line[:100])
                        break
            except Exception:
                continue
    return topics


def generate_proposals(llm, knowledge_base=None) -> list[dict]:
    """
    Uses the LLM to propose 2-3 experiment ideas based on existing knowledge.
    Returns a list of proposal dicts (not yet executed).
    """
    global _last_run
    topics_text = ""
    
    # 1. Ask KnowledgeBase for vector-based document metadata
    if knowledge_base is not None:
        docs = knowledge_base.get_document_list()
        docs_with_meta = [d for d in docs if d.get("resumen") or d.get("tags")]
        if docs_with_meta:
            sample = random.sample(docs_with_meta, min(10, len(docs_with_meta)))
            lines = []
            for d in sample:
                tags_str = ", ".join(d.get("tags", []))
                resumen = (d.get("resumen") or "")[:120].replace("\n", " ")
                lines.append(f"- Archivo '{d['filename']}' ({tags_str}): {resumen}...")
            topics_text = "\n".join(lines)
            print(f"[Agente] Basando propuestas en {len(sample)} metadatos de documentos reales.")
            
    # 2. Fallback to rudimentary headers if KB not ready or no metadata
    if not topics_text:
        topics = _scan_brain_truth_topics()
        if not topics:
            return []
        sample = random.sample(topics, min(15, len(topics)))
        topics_text = "\n".join(f"- {t}" for t in sample)

    proposal_prompt = f"""You are the lab agent of a knowledge management system.
Analyze these topics already present in the knowledge base:

{topics_text}

Your task is to propose exactly 2 useful experiments that would EXPAND or CONNECT this knowledge.
Proposals must be:
- Concrete and executable (not purely conceptual).
- Generating new content, avoiding repeating existing data.
- From diverse categories: code, synthesis, analysis, research.

Reply ONLY with valid JSON formatting:
{{
  "propuestas": [
    {{
      "titulo": "<descriptive title in the user's language>",
      "prompt": "<exact prompt to be sent to the lab, max 200 chars>",
      "tipo": "gap|synthesis|deepening",
      "razon": "<why this experiment is useful, max 80 chars>"
    }}
  ]
}}

REPLY EXCLUSIVELY WITH THE JSON, no extra text:"""

    try:
        raw = llm.generate(proposal_prompt, format_json=True, timeout=120, temperature=0.7)
        if not raw:
            return []
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw.strip())
        proposals_raw = data.get("propuestas", [])
    except Exception as e:
        print(f"[Agente] Error generando propuestas: {e}")
        return []

    now = datetime.datetime.now().isoformat()
    proposals: list[dict] = []
    for p in proposals_raw[:3]:
        proposals.append({
            "id":         f"prop_{uuid.uuid4().hex[:8]}",
            "titulo":     str(p.get("titulo", ""))[:120],
            "prompt":     str(p.get("prompt", ""))[:300],
            "tipo":       str(p.get("tipo", "general")),
            "razon":      str(p.get("razon", ""))[:150],
            "created_at": now,
            "status":     "pending",   # pending | approved | dismissed
        })

    _last_run = now
    return proposals


def run_agent_cycle(llm, knowledge_base=None) -> int:
    """
    One agent cycle:
      1. Check pending proposals (skip if already too many)
      2. Generate new proposals
      3. Save them
      4. If AUTONOMOUS_EXECUTE: execute immediately
    Returns number of new proposals added.
    """
    with _proposals_lock:
        existing = _load_proposals()
        pending  = [p for p in existing if p["status"] == "pending"]
        if len(pending) >= AGENT_MAX_PROPOSALS:
            print(f"[Agente] {len(pending)} propuestas pendientes, saltando ciclo.")
            return 0

    print("[Agente] Iniciando ciclo de propuestas...", flush=True)
    new_proposals = generate_proposals(llm, knowledge_base)

    if not new_proposals:
        return 0

    with _proposals_lock:
        existing = _load_proposals()
        # Avoid duplicates by prompt content
        existing_prompts = {p["prompt"] for p in existing}
        added = 0
        for prop in new_proposals:
            if prop["prompt"] not in existing_prompts:
                existing.append(prop)
                added += 1
        _save_proposals(existing)

    print(f"[Agente] {added} nuevas propuestas guardadas.")

    if AUTONOMOUS_EXECUTE and added > 0:
        print("[Agente] Modo autónomo activo — ejecutando propuestas...")
        from experiments.lab_engine import create_experiment
        with _proposals_lock:
            proposals = _load_proposals()
        for prop in proposals:
            if prop["status"] == "pending":
                try:
                    meta = create_experiment(prop["prompt"], llm, knowledge_base)
                    prop["status"] = "executed"
                    prop["exp_id"] = meta["id"]
                    print(f"[Agente] Ejecutado: {meta['id']}")
                except Exception as e:
                    print(f"[Agente] Error ejecutando propuesta: {e}")
        with _proposals_lock:
            _save_proposals(proposals)

    return added


# ── Background thread ─────────────────────────────────────────────────────────
def start_agent(llm, knowledge_base=None, interval: int = AGENT_INTERVAL_SECONDS):
    """Starts the autonomous agent in a background daemon thread."""
    global _agent_thread, _agent_running

    if _agent_running:
        print("[Agente] Ya está corriendo.")
        return

    _agent_running = True
    os.makedirs(EXPERIMENTS_DIR, exist_ok=True)

    def _loop():
        global _agent_running
        print(f"[Agente] 🤖 Iniciado (intervalo={interval}s, autónomo={AUTONOMOUS_EXECUTE})")
        while _agent_running:
            try:
                run_agent_cycle(llm, knowledge_base)
            except Exception as e:
                print(f"[Agente] Error en ciclo: {e}")
            # Sleep in small chunks to allow fast shutdown
            for _ in range(interval):
                if not _agent_running:
                    break
                time.sleep(1)
        print("[Agente] 🛑 Detenido.")

    _agent_thread = threading.Thread(target=_loop, daemon=True, name="LabAgent")
    _agent_thread.start()


def stop_agent():
    """Signals the agent loop to stop."""
    global _agent_running
    _agent_running = False
    print("[Agente] Señal de parada enviada.")


def agent_status() -> dict:
    """Returns current agent state."""
    with _proposals_lock:
        proposals = _load_proposals()
    pending = [p for p in proposals if p["status"] == "pending"]
    return {
        "running":          _agent_running,
        "last_run":         _last_run,
        "autonomous":       AUTONOMOUS_EXECUTE,
        "interval_seconds": AGENT_INTERVAL_SECONDS,
        "proposals_total":  len(proposals),
        "proposals_pending":len(pending),
    }

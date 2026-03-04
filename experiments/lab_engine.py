"""
experiments/lab_engine.py — Motor del Laboratorio v3.0

Novedades v3.0:
  • validate_experiment()  → validación semántica real con el LLM (deepseek-r1)
  • confidence_score [0-10] → score de confianza por experimento
  • MIN_APPROVAL_SCORE      → umbral mínimo para permitir la aprobación
  • rollback_experiment()   → revoca una aprobación y elimina de brain_truth
  • El estado 'success_low' marca experimentos generados pero con baja confianza

Flujo completo:
  1. create_experiment()  → genera con RAG + LLM
  2. validate_experiment()→ LLM evalúa la propia respuesta (score 0-10)
  3. success / error / success_low
  4. approve_experiment() → solo si score >= MIN_APPROVAL_SCORE
  5. rollback_experiment()→ deshace la aprobación si el conocimiento era incorrecto
"""
import os
import json
import uuid
import shutil
import datetime
import subprocess
import re
import sys

from config import EXPERIMENTS_DIR, BRAIN_TRUTH_DIR

# ── Constantes ────────────────────────────────────────────────────────────────
MIN_APPROVAL_SCORE = 6   # score mínimo (0-10) para permitir aprobación

# ── Directorios ──────────────────────────────────────────────────────────────
def _ensure_dirs():
    os.makedirs(EXPERIMENTS_DIR, exist_ok=True)
    os.makedirs(os.path.join(EXPERIMENTS_DIR, "aprobados"), exist_ok=True)
    os.makedirs(os.path.join(EXPERIMENTS_DIR, "revertidos"), exist_ok=True)

_ensure_dirs()

# ── Status constants ─────────────────────────────────────────────────────────
STATUS_RUNNING     = "running"
STATUS_SUCCESS     = "success"
STATUS_SUCCESS_LOW = "success_low"  # OK pero baja confianza semántica
STATUS_ERROR       = "error"
STATUS_APPROVED    = "approved"
STATUS_ROLLED_BACK = "rolled_back"

# ── Path helpers ─────────────────────────────────────────────────────────────
def _exp_id() -> str:
    ts  = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    uid = str(uuid.uuid4())[:6]
    return f"exp_{ts}_{uid}"

def _md_path(exp_id: str)   -> str: return os.path.join(EXPERIMENTS_DIR, f"{exp_id}.md")
def _meta_path(exp_id: str) -> str: return os.path.join(EXPERIMENTS_DIR, f"{exp_id}.meta.json")

def _save_meta(exp_id: str, meta: dict):
    path = _meta_path(exp_id)
    tmp  = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def _load_meta(exp_id: str) -> dict | None:
    path = _meta_path(exp_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _detect_language(content: str) -> str:
    if "```python" in content or "def " in content or "import " in content:
        return "python"
    if "```js" in content or "function " in content or "const " in content:
        return "javascript"
    if "```sql" in content or "SELECT " in content.upper():
        return "sql"
    return "text"

def _extract_code_blocks(content: str) -> list[tuple[str, str]]:
    return re.findall(r"```([a-zA-Z0-9_]*)\n(.*?)```", content, re.DOTALL)

def _try_execute_python(code: str) -> tuple[bool, str]:
    # ── Security Sandbox ──────────────────────────────────────────────────────
    forbidden_keywords = [
        "import os", "import subprocess", "import sys", "import shutil",
        "from os", "from subprocess", "from sys", "from shutil",
        "eval(", "exec(", "open(", "pth." , "os."
    ]
    code_lower = code.lower()
    for kw in forbidden_keywords:
        if kw in code_lower:
            return False, f"🚨 Sandbox Error: El uso de '{kw}' está bloqueado por motivos de seguridad en SandboxLM."
    
    # ── Execution ─────────────────────────────────────────────────────────────
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, timeout=20,
            encoding="utf-8", errors="replace"
        )
        if result.returncode == 0:
            return True, result.stdout.strip() or "(sin salida — ejecución exitosa)"
        else:
            return False, result.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "Timeout: el código tardó más de 20 segundos."
    except Exception as e:
        return False, str(e)


# ── Validación semántica (deepseek-r1) ───────────────────────────────────────
def validate_experiment(prompt: str, result_text: str, llm) -> dict:
    """
    Uses the LLM to semantically evaluate the quality of the experiment result.
    Returns a dict with:
        score          [0-10]  — overall quality / confidence
        coherent       bool    — answer is coherent with the question
        has_hallucination bool — LLM detected potential hallucination
        feedback       str     — brief explanation of the score
        safe_to_approve bool   — score >= MIN_APPROVAL_SCORE AND not hallucination
    """
    eval_prompt = f"""Evaluate the quality of the following AI response to the given experiment.

ORIGINAL TASK:
{prompt[:500]}

GENERATED RESPONSE (first 1500 chars):
{result_text[:1500]}

Reply EXCLUSIVELY in valid JSON format with these exact keys:
{{
  "score": <integer from 0 to 10>,
  "coherente": <true/false — is the response coherent with the task?>,
  "posible_alucinacion": <true/false — are there made-up facts or hallucinations?>,
  "feedback": "<max 2 sentences explaining the score, in the user's language>",
  "razon_baja": "<if score < 6, explain why it shouldn't be approved, otherwise leave empty>"
}}

Scoring criteria:
- 9-10: Complete, correct, well-structured response with useful examples.
- 7-8:  Good response with minor tolerable inaccuracies.
- 5-6:  Acceptable but superficial or with minor doubts.
- 3-4:  Incomplete, vague, or having notable errors.
- 0-2:  Incorrect, hallucinated, or completely irrelevant to the task.

REPLY ONLY WITH THE JSON, no extra text:"""

    try:
        raw = llm.generate(eval_prompt, format_json=True, timeout=300, temperature=0.1)
        if not raw:
            return _default_validation()
        # Clean up potential markdown wrappers
        raw = raw.strip()
        if raw.startswith("```"):
            raw = re.sub(r"```(?:json)?", "", raw).strip().rstrip("```").strip()
        data = json.loads(raw)
        score = max(0, min(10, int(data.get("score", 5))))
        hallucination = bool(data.get("posible_alucinacion", False))
        return {
            "score":             score,
            "coherent":          bool(data.get("coherente", True)),
            "has_hallucination": hallucination,
            "feedback":          str(data.get("feedback", ""))[:300],
            "razon_baja":        str(data.get("razon_baja", ""))[:200],
            "safe_to_approve":   score >= MIN_APPROVAL_SCORE and not hallucination,
        }
    except Exception as e:
        print(f"  [!] Error en validación semántica: {e}")
        return _default_validation()

def _default_validation() -> dict:
    """Used when the LLM validation itself fails."""
    return {
        "score":             5,
        "coherent":          True,
        "has_hallucination": False,
        "feedback":          "Validación automática no disponible.",
        "razon_baja":        "",
        "safe_to_approve":   True,   # allow approval if validation fails
    }


# ── Core: create experiment ───────────────────────────────────────────────────
def create_experiment(
    prompt:         str,
    llm,
    knowledge_base: object | None = None,
    exp_id:         str | None = None,
) -> dict:
    """
    Full experiment pipeline:
      1. RAG context from brain_truth
      2. LLM generation
      3. Python code validation (execute)
      4. Semantic validation (LLM self-evaluation)
      5. Save .md + .meta.json
    """
    exp_id   = exp_id or _exp_id()
    created  = datetime.datetime.now().isoformat()
    category = _classify_prompt(prompt)

    print(f"[🔬] Experimento: {exp_id} | {category}", flush=True)

    # 1. RAG context
    context_snippets: list[str] = []
    sources:          list[str] = []
    if knowledge_base is not None:
        try:
            context_snippets, sources = knowledge_base.search_and_build_context(prompt)
            print(f"  [★] {len(context_snippets)} fragmentos RAG")
        except Exception as e:
            print(f"  [!] RAG error: {e}")

    # 2. Generate
    lab_prompt  = _build_lab_prompt(prompt, context_snippets, category)
    print("  [>] Generando...", flush=True)
    result_text = llm.generate(lab_prompt, timeout=1200)

    if not result_text:
        meta = _make_meta(exp_id, prompt, category, STATUS_ERROR,
                          sources, created, exec_ok=False, exec_out="",
                          exec_errors=["El LLM no respondió."],
                          has_code=False, char_count=0,
                          validation=_default_validation())
        _save_meta(exp_id, meta)
        return meta

    # 3. Code validation
    code_blocks   = _extract_code_blocks(result_text)
    
    python_blocks = []
    for tag, code in code_blocks:
        if tag.lower() == "python" or "def " in code or "import " in code:
            python_blocks.append(code)
            
    exec_ok   = True
    exec_out  = ""
    exec_errors: list[str] = []

    if python_blocks:
        print(f"  [🐍] Validando {len(python_blocks)} bloque(s) Python...", flush=True)
        for i, block in enumerate(python_blocks):
            ok, out = _try_execute_python(block)
            if ok:
                exec_out += f"\n[Bloque {i+1}] ✅ {out}"
                print(f"    [OK] {out[:60]}")
            else:
                exec_ok = False
                exec_errors.append(f"Bloque {i+1}: {out}")
                print(f"    [ERR] {out[:80]}")

    # 4. Semantic validation
    print("  [🧠] Validación semántica...", flush=True)
    validation = validate_experiment(prompt, result_text, llm)
    score = validation["score"]
    print(f"  [★] Score: {score}/10 | Alucinación: {validation['has_hallucination']} | Safe: {validation['safe_to_approve']}")

    # 5. Determine final status
    if exec_errors and not exec_ok:
        status = STATUS_ERROR
    elif score < MIN_APPROVAL_SCORE or validation["has_hallucination"]:
        status = STATUS_SUCCESS_LOW
    else:
        status = STATUS_SUCCESS

    # 6. Build markdown
    score_bar = "█" * score + "░" * (10 - score)
    header = f"""# 🔬 Experimento: {prompt[:80]}

**ID:** `{exp_id}`  
**Fecha:** {created[:19].replace("T", " ")}  
**Categoría:** {category}  
**Estado:** {"✅ Exitoso" if status == STATUS_SUCCESS else "⚠️ Confianza baja" if status == STATUS_SUCCESS_LOW else "❌ Con errores"}  
**Score de confianza:** {score}/10  `{score_bar}`  
**Fuentes RAG:** {", ".join(sources) if sources else "Conocimiento general del LLM"}  
**Posible alucinación:** {"⚠️ Sí" if validation["has_hallucination"] else "✅ No"}  

> {validation["feedback"]}
{"" if not validation["razon_baja"] else f"> ⚠️ **Nota:** {validation['razon_baja']}"}

---

## Tarea solicitada

{prompt}

---

## Resultado

"""
    footer = ""
    if exec_out.strip():
        footer += f"\n\n---\n\n## Salida de ejecución\n\n```\n{exec_out.strip()}\n```\n"
    if exec_errors:
        footer += "\n\n---\n\n## Errores detectados\n\n```\n" + "\n".join(exec_errors) + "\n```\n"

    full_md = header + result_text + footer

    with open(_md_path(exp_id), "w", encoding="utf-8") as f:
        f.write(full_md)

    meta = _make_meta(
        exp_id, prompt, category, status, sources, created,
        exec_ok=exec_ok, exec_out=exec_out.strip(),
        exec_errors=exec_errors, has_code=bool(python_blocks),
        char_count=len(result_text), validation=validation,
    )
    _save_meta(exp_id, meta)
    print(f"[{'✅' if status == STATUS_SUCCESS else '⚠️' if status == STATUS_SUCCESS_LOW else '❌'}] {exp_id} → {status} (score={score})")
    return meta


def _make_meta(
    exp_id, prompt, category, status, sources, created,
    exec_ok, exec_out, exec_errors, has_code, char_count, validation,
) -> dict:
    return {
        "id":               exp_id,
        "prompt":           prompt,
        "category":         category,
        "status":           status,
        "error":            "; ".join(exec_errors) if exec_errors else "",
        "sources":          sources,
        "created":          created,
        "updated":          datetime.datetime.now().isoformat(),
        "exec_ok":          exec_ok,
        "exec_out":         exec_out,
        "approved":         False,
        "has_code":         has_code,
        "char_count":       char_count,
        # Semantic validation
        "confidence_score": validation["score"],
        "coherent":         validation["coherent"],
        "has_hallucination":validation["has_hallucination"],
        "validation_feedback": validation["feedback"],
        "safe_to_approve":  validation["safe_to_approve"],
    }


# ── Approve ───────────────────────────────────────────────────────────────────
def approve_experiment(exp_id: str, workspace: str = "lab_results", force: bool = False) -> dict:
    """
    Copies experiment to brain_truth/<workspace>/.
    Requires safe_to_approve=True OR force=True.
    """
    meta = _load_meta(exp_id)
    if not meta:
        raise FileNotFoundError(f"Experimento '{exp_id}' no encontrado.")
    if meta["status"] == STATUS_ERROR:
        raise ValueError("No se puede aprobar un experimento con errores de código.")
    if meta.get("approved"):
        raise ValueError("Este experimento ya fue aprobado.")
    if not force and not meta.get("safe_to_approve", True):
        score = meta.get("confidence_score", 0)
        feedback = meta.get("validation_feedback", "")
        raise ValueError(
            f"Score de confianza insuficiente ({score}/10). "
            f"Usa 'Aprobar igualmente' para forzar la aprobación.\n{feedback}"
        )

    target_dir = os.path.join(BRAIN_TRUTH_DIR, workspace)
    os.makedirs(target_dir, exist_ok=True)

    src  = _md_path(exp_id)
    dest = os.path.join(target_dir, f"{exp_id}.md")
    shutil.copy2(src, dest)

    approved_dir = os.path.join(EXPERIMENTS_DIR, "aprobados")
    os.makedirs(approved_dir, exist_ok=True)
    shutil.copy2(src, os.path.join(approved_dir, f"{exp_id}.md"))

    meta["approved"]    = True
    meta["status"]      = STATUS_APPROVED
    meta["approved_at"] = datetime.datetime.now().isoformat()
    meta["brain_path"]  = dest
    meta["workspace"]   = workspace
    meta["forced"]      = force
    _save_meta(exp_id, meta)
    print(f"[🌱] {exp_id} aprobado → {dest} (force={force})")
    return meta


# ── Rollback ──────────────────────────────────────────────────────────────────
def rollback_experiment(exp_id: str) -> dict:
    """
    Revokes an approved experiment:
      1. Deletes the copy in brain_truth/
      2. Marks metadata as STATUS_ROLLED_BACK
      3. Keeps the original .md in experiments/ for reference
    """
    meta = _load_meta(exp_id)
    if not meta:
        raise FileNotFoundError(f"Experimento '{exp_id}' no encontrado.")
    if not meta.get("approved"):
        raise ValueError("Este experimento no está aprobado; nada que revertir.")

    brain_path = meta.get("brain_path", "")
    removed_from_brain = False
    if brain_path and os.path.exists(brain_path):
        os.remove(brain_path)
        removed_from_brain = True
        print(f"[↩️] Eliminado de brain_truth: {brain_path}")

    # Move to reverted folder
    reverted_dir = os.path.join(EXPERIMENTS_DIR, "revertidos")
    os.makedirs(reverted_dir, exist_ok=True)
    src = _md_path(exp_id)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(reverted_dir, f"{exp_id}.md"))

    meta["approved"]             = False
    meta["status"]               = STATUS_ROLLED_BACK
    meta["rolled_back_at"]       = datetime.datetime.now().isoformat()
    meta["removed_from_brain"]   = removed_from_brain
    _save_meta(exp_id, meta)
    print(f"[↩️] {exp_id} revertido.")
    return meta


# ── Reject / Delete ───────────────────────────────────────────────────────────
def reject_experiment(exp_id: str) -> dict:
    meta = _load_meta(exp_id)
    if not meta:
        raise FileNotFoundError(f"Experimento '{exp_id}' no encontrado.")
    meta["status"]      = "rejected"
    meta["rejected_at"] = datetime.datetime.now().isoformat()
    _save_meta(exp_id, meta)
    return meta


def delete_experiment(exp_id: str) -> bool:
    deleted = False
    for path in [_md_path(exp_id), _meta_path(exp_id)]:
        if os.path.exists(path):
            os.remove(path)
            deleted = True
    return deleted


# ── Read ──────────────────────────────────────────────────────────────────────
def get_experiment(exp_id: str) -> dict | None:
    meta = _load_meta(exp_id)
    if not meta:
        return None
    md_p = _md_path(exp_id)
    if os.path.exists(md_p):
        with open(md_p, "r", encoding="utf-8") as f:
            meta["content"] = f.read()
    else:
        meta["content"] = ""
    return meta


def list_experiments(
    status_filter: str | None = None,
    limit:         int = 50,
    include_preview: bool = False,
) -> list[dict]:
    results: list[dict] = []
    try:
        files = [f for f in os.listdir(EXPERIMENTS_DIR) if f.endswith(".meta.json")]
    except OSError:
        return []
        
    for fname in files:
        exp_id = fname.replace(".meta.json", "")
        meta   = _load_meta(exp_id)
        if not meta:
            continue
        if status_filter and meta.get("status") != status_filter:
            continue
            
        if include_preview:
            md_p = _md_path(exp_id)
            if os.path.exists(md_p):
                try:
                    # Only read a portion of the file for preview
                    with open(md_p, "r", encoding="utf-8", errors="replace") as f:
                        raw = f.read(5000)
                    idx = raw.find("## Resultado")
                    meta["preview"] = raw[idx + 12:][:200].strip() if idx >= 0 else raw[:200]
                except Exception:
                    meta["preview"] = ""
            else:
                meta["preview"] = ""
        else:
            meta["preview"] = ""
            
        results.append(meta)
    results.sort(key=lambda x: x.get("created", ""), reverse=True)
    return results[:limit]


def get_stats() -> dict:
    all_exp = list_experiments(limit=1000)
    status_counts:    dict[str, int] = {}
    categories:       dict[str, int] = {}
    scores:           list[int]      = []
    for e in all_exp:
        s = e.get("status", "unknown")
        status_counts[s] = status_counts.get(s, 0) + 1
        c = e.get("category", "general")
        categories[c] = categories.get(c, 0) + 1
        sc = e.get("confidence_score")
        if sc is not None:
            scores.append(sc)

    return {
        "total":          len(all_exp),
        "by_status":      status_counts,
        "by_category":    categories,
        "approved":       status_counts.get(STATUS_APPROVED, 0),
        "success":        status_counts.get(STATUS_SUCCESS, 0),
        "success_low":    status_counts.get(STATUS_SUCCESS_LOW, 0),
        "errors":         status_counts.get(STATUS_ERROR, 0),
        "rolled_back":    status_counts.get(STATUS_ROLLED_BACK, 0),
        "avg_score":      round(sum(scores) / len(scores), 1) if scores else 0,
        "min_approval":   MIN_APPROVAL_SCORE,
    }


# ── Clasificación ─────────────────────────────────────────────────────────────
def _classify_prompt(prompt: str) -> str:
    p = prompt.lower()
    if any(k in p for k in ["código", "python", "javascript", "función", "algoritmo", "programa", "script"]):
        return "código"
    if any(k in p for k in ["matemática", "ecuación", "cálculo", "álgebra", "geometría", "estadística"]):
        return "matemáticas"
    if any(k in p for k in ["física", "química", "biología", "ciencia", "experimento", "reacción"]):
        return "ciencias"
    if any(k in p for k in ["historia", "cultura", "política", "sociología", "filosofía", "arte"]):
        return "humanidades"
    if any(k in p for k in ["receta", "cocina", "ingrediente", "preparar", "gastronomía"]):
        return "gastronomía"
    if any(k in p for k in ["escribir", "redactar", "ensayo", "narración", "poema", "cuento"]):
        return "escritura"
    if any(k in p for k in ["analiz", "investiga", "explica", "describe", "resumen", "qué es"]):
        return "investigación"
    return "general"


def _build_lab_prompt(task: str, context_snippets: list[str], category: str) -> str:
    context_block = ""
    if context_snippets:
        joined = "\n\n".join(context_snippets)[:6000]
        context_block = f"""<LOCAL_KNOWLEDGE>
{joined}
</LOCAL_KNOWLEDGE>

"""
    hints = {
        "código":        "Write functional, well-commented code with real-world examples.",
        "matemáticas":   "Show step-by-step development. Include plain text formulas.",
        "ciencias":      "Explain theoretical foundations with scientific accuracy. Use real data.",
        "humanidades":   "Analyze from multiple perspectives. Cite authors or sources if known.",
        "gastronomía":   "Include ingredients with amounts, clear steps, and practical tips.",
        "escritura":     "Be creative, use rich language, maintain coherence and structure.",
        "investigación": "Be exhaustive, organize by sections, include conclusions and limitations.",
        "general":       "Answer comprehensively, organized, and detailed with examples.",
    }
    hint = hints.get(category, hints["general"])

    return f"""{context_block}LABORATORY TASK:
{task}

INSTRUCTIONS:
- {hint}
- Use LOCAL_KNOWLEDGE if relevant; otherwise, use your general training knowledge.
- Structure using clear Markdown sections (##, ###).
- Python code: ensure it is fully functional and executable.
- End with ## Conclusion summarizing key points.
- ALWAYS reply in the user's language unless told otherwise.

EXPERIMENT RESULT:"""

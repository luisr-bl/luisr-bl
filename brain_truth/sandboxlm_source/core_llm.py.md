# Archivo: core\llm.py

`py
"""
core/llm.py — Capa de comunicación con Ollama v4.0

Novedades v4.0 (deepseek-r1:8b):
- strip_think(): elimina el bloque <think>...</think> del razonamiento interno
- num_ctx aumentado a 8192 para aprovechar la ventana mayor del modelo
- generate_stream() filtra tokens <think> en tiempo real
- Timeouts más generosos para modelos de 8B
"""
import re
import requests
from config import (
    OLLAMA_API_URL,
    DEFAULT_MODEL,
    FALLBACK_MODELS,
    MAX_CONTEXT_CHARS,
)


class OllamaLLM:
    """All Ollama interactions go through this class."""

    # Detect if the active model uses chain-of-thought <think> tags
    _THINK_MODELS = ("deepseek-r1", "deepseek-v3", "qwq", "r1")

    def __init__(self):
        self.current_model = DEFAULT_MODEL
        self.validate_model()

    # ── DeepSeek-R1 chain-of-thought filter ─────────────────────────────────
    def _uses_think(self) -> bool:
        """Returns True if the active model emits <think> blocks."""
        m = self.current_model.lower()
        return any(k in m for k in self._THINK_MODELS)

    @staticmethod
    def strip_think(text: str) -> str:
        """
        Removes <think>...</think> blocks that deepseek-r1 emits as
        internal chain-of-thought reasoning. The user only sees the
        clean final answer.

        Handles:
          - Complete  <think>...</think>
          - Orphan    <think>... (block never closed)
          - Nested    <think><think>...</think></think>
        """
        if not text or "<think>" not in text:
            return text
        # Remove complete blocks (greedy=False to handle nested)
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        # Remove orphan opening tag and everything after it
        cleaned = re.sub(r"<think>.*", "", cleaned, flags=re.DOTALL)
        
        result = cleaned.lstrip("\n").strip()
        # If the model put everything inside <think>, return the original text
        # so we don't return an empty response and fail the experiment.
        if not result and text.strip():
            return text.strip()
            
        return result

    # ── Model management ────────────────────────────────────────────────────
    def get_available_models(self) -> list[str]:
        """Returns a list of model names currently loaded in Ollama."""
        try:
            r = requests.get(f"{OLLAMA_API_URL}/tags", timeout=5)
            if r.status_code == 200:
                return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            pass
        return []

    def validate_model(self):
        """Checks if the preferred model is available; falls back if not."""
        models = self.get_available_models()
        if not models:
            print("[!] Ollama no disponible. Inicia Ollama antes de continuar.")
            return

        # A model may be listed as "name" or "name:latest"
        def is_available(name: str) -> bool:
            return name in models or f"{name}:latest" in models

        if is_available(self.current_model):
            print(f"[✅] Modelo activo: {self.current_model}")
            return

        # Try fallbacks
        print(f"[!] Modelo '{self.current_model}' no encontrado en Ollama.")
        for fallback in FALLBACK_MODELS:
            if is_available(fallback):
                self.current_model = fallback
                print(f"[*] Usando modelo alternativo: {self.current_model}")
                return

        # Last resort: use whatever Ollama has
        self.current_model = models[0]
        print(f"[*] Usando primer modelo disponible: {self.current_model}")

    # ── Core generation ─────────────────────────────────────────────────────
    def generate(
        self,
        prompt: str,
        format_json: bool = False,
        timeout: int = 240,
        temperature: float = 0.3,
    ) -> str | None:
        """
        Sends a prompt to Ollama and returns the response text.
        For deepseek-r1, <think> blocks are automatically stripped.
        Returns None on network/model errors.
        """
        # Larger context window for 8B+ models
        num_ctx = 8192 if self._uses_think() else 4096

        payload: dict = {
            "model": self.current_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": num_ctx,
                "temperature": temperature,
            },
        }
        if format_json:
            payload["format"] = "json"

        try:
            r = requests.post(
                f"{OLLAMA_API_URL}/generate",
                json=payload,
                timeout=timeout,
            )
            r.raise_for_status()
            raw = r.json().get("response") or ""
            return self.strip_think(raw) if self._uses_think() else raw
        except Exception as e:
            print(f"[!] Error al consultar Ollama: {e}")
            return None

    def generate_stream(
        self,
        prompt: str,
        temperature: float = 0.3,
    ):
        """
        Streams tokens from Ollama one by one.
        For deepseek-r1, <think>...</think> tokens are suppressed so the
        user only sees the final clean answer (not the internal reasoning).
        Yields str tokens as they arrive.
        """
        num_ctx = 8192 if self._uses_think() else 4096
        payload = {
            "model": self.current_model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "num_ctx": num_ctx,
                "temperature": temperature,
            },
        }
        import json as _json

        # We keep a small buffer to handle split tags like "<thi" + "nk>"
        # Max tag length is 8 for "</think>"
        in_think = False
        buf = ""

        with requests.post(
            f"{OLLAMA_API_URL}/generate",
            json=payload,
            stream=True,
            timeout=360,
        ) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:
                    continue
                try:
                    data = _json.loads(line)
                    token = data.get("response", "")
                    
                    if self._uses_think() and token:
                        buf += token
                        
                        # Process the buffer and emit non-think content
                        while True:
                            if in_think:
                                end_idx = buf.find("</think>")
                                if end_idx != -1:
                                    # Found the end, discard what was before and the tag itself
                                    buf = buf[end_idx + len("</think>"):]
                                    in_think = False
                                    # Continue scanning the rest of the buffer
                                    continue
                                else:
                                    # Still in think. Keep only the possible start of a closing tag 
                                    # in case it's split. "</think>" is 8 chars.
                                    # Keep last 7 chars to be safe (if "</think" is split)
                                    if len(buf) > 7:
                                        buf = buf[-7:]
                                    break
                            else:
                                start_idx = buf.find("<think>")
                                if start_idx != -1:
                                    # Found the start, yield what was before it
                                    safe = buf[:start_idx]
                                    if safe:
                                        yield safe
                                    buf = buf[start_idx + len("<think>"):]
                                    in_think = True
                                    continue
                                else:
                                    # Not in think, no <think> tag found. 
                                    # Yield but keep the last 6 chars in case they are the start of "<think>"
                                    # "<think>" is 7 chars.
                                    if len(buf) > 6:
                                        safe = buf[:-6]
                                        yield safe
                                        buf = buf[-6:]
                                    break
                    elif token:
                        yield token

                    if data.get("done"):
                        # Yield remaining buffer if not in_think
                        if buf and not in_think:
                            # Final search for <think> just in case
                            if "<think>" in buf:
                                yield buf[:buf.find("<think>")]
                            else:
                                yield buf
                        break
                except _json.JSONDecodeError:
                    continue

    # ── High-level prompts ──────────────────────────────────────────────────
    def _build_rag_prompt(
        self,
        context_snippets: list[str],
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str:
        """Builds and returns the RAG prompt string (used by both blocking and streaming calls)."""
        full_context = (
            "\n\n".join(context_snippets).replace("\0", "")
            if context_snippets
            else ""
        )
        if len(full_context) > MAX_CONTEXT_CHARS:
            full_context = (
                full_context[:MAX_CONTEXT_CHARS]
                + "\n\n... [Contexto restante omitido] ..."
            )

        history_text = ""
        if chat_history:
            history_text = "\n--- HISTORIAL DE CONVERSACIÓN ---\n"
            for user_msg, ai_msg in chat_history:
                history_text += f"Usuario: {user_msg}\nIA: {ai_msg}\n\n"

        return f"""<DOCUMENT_CONTEXT>
{full_context if full_context else "No local documents on this specific topic."}
</DOCUMENT_CONTEXT>

{history_text}
USER: {user_query}

RULES FOR RESPONDING:
1. If the DOCUMENT_CONTEXT has relevant info → use it and cite the file name.
2. If the DOCUMENT_CONTEXT does NOT have the answer (or the topic is missing) →
   answer using your GENERAL KNOWLEDGE. In that case, start your answer with: [🧠 General Knowledge]
3. NEVER just answer "NO", "I don't know", or refuse to answer. Always give a useful reply.
4. If the user asks for code, write it inside markdown blocks (```).
5. If the question is simple and direct (math, dates, definitions) → answer directly without fluff.
6. ALWAYS reply in the same language the user is speaking to you. Be clear and detailed.

RESPONSE:"""

    def _build_strict_rag_prompt(
        self,
        context_snippets: list[str],
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str:
        full_context = (
            "\n\n".join(context_snippets).replace("\0", "")
            if context_snippets
            else ""
        )
        if len(full_context) > MAX_CONTEXT_CHARS:
            full_context = (
                full_context[:MAX_CONTEXT_CHARS]
                + "\n\n... [Contexto restante omitido] ..."
            )

        history_text = ""
        if chat_history:
            history_text = "\n--- HISTORIAL DE CONVERSACIÓN ---\n"
            for user_msg, ai_msg in chat_history:
                history_text += f"Usuario: {user_msg}\nIA: {ai_msg}\n\n"

        return f"""<DOCUMENT_CONTEXT>
{full_context if full_context else ""}
</DOCUMENT_CONTEXT>

{history_text}
USER: {user_query}

RULES FOR RESPONDING (STRICT MODE):
1. Answer using EXCLUSIVELY the DOCUMENT_CONTEXT.
2. If the information is not in the context, reply exactly: "I do not have enough information in the provided documents."
3. When using info from context, add numerical citations in brackets, for example: [1] or [2].
4. Do not invent data, do not use general knowledge, do not use external info.
5. ALWAYS reply in the same language the user is speaking to you.

RESPONSE:"""

    def _build_general_prompt(
        self,
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str:
        """Builds and returns the Tier-2 general LLM prompt string."""
        history_text = ""
        if chat_history:
            history_text = "\n--- HISTORIAL ---\n"
            for user_msg, ai_msg in chat_history:
                history_text += f"Usuario: {user_msg}\nIA: {ai_msg}\n\n"

        return f"""{history_text}
USER: {user_query}

Answer this question using your general training knowledge.
Be clear, direct, and detailed. If the answer is a concrete fact (number, date, name),
provide the exact data without fluff. ALWAYS reply in the same language the user is speaking to you.

RESPONSE:"""

    def answer_with_context(
        self,
        context_snippets: list[str],
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str | None:
        """Builds the RAG prompt and returns the model's full answer (blocking)."""
        prompt = self._build_rag_prompt(context_snippets, user_query, chat_history)
        return self.generate(prompt)

    def answer_with_context_strict(
        self,
        context_snippets: list[str],
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str | None:
        prompt = self._build_strict_rag_prompt(context_snippets, user_query, chat_history)
        return self.generate(prompt, temperature=0.2)

    def answer_general(
        self,
        user_query: str,
        chat_history: list[tuple[str, str]],
    ) -> str | None:
        """Tier 2: answers using the LLM's training knowledge only (blocking)."""
        prompt = self._build_general_prompt(user_query, chat_history)
        return self.generate(prompt, temperature=0.4)

    def generate_metadata(self, content: str) -> str | None:
        """Generates JSON metadata (summary, tags, confidence) for a document."""
        # Skip navigation menus common in web-scraped pages
        if "Ir al contenido" in content[:2000] or "Menú principal" in content[:2000]:
            fragment = content[2000:6000]
        else:
            fragment = content[:4000]

        prompt = f"""Analyze this document and extract its ESSENCE (ignore navigation menus or links).
Generate a JSON with exactly these keys:
1. "resumen": (max 3 lines about the CENTRAL THEME of the document, in the same language as the text)
2. "tags": (list of exactly 5 keywords from the actual content)
3. "confianza": (number from 1 to 10 based on the formality and quality of the text)

Document (fragment):
{fragment}

REPLY ONLY WITH THE VALID JSON, no extra text:"""

        return self.generate(prompt, format_json=True, timeout=90)

    def generate_quiz(self, content: str) -> str | None:
        """Generates a 3-question multiple-choice quiz based on a document."""
        prompt = f"""Basándote EXCLUSIVAMENTE en este texto, genera 3 preguntas de opción múltiple (A, B, C) \
para evaluar el conocimiento del lector. Incluye la respuesta correcta al final de cada pregunta.

Texto:
{content[:4000]}

RESPUESTA (en español):"""
        return self.generate(prompt, timeout=120)

    def summarize(self, content: str, max_length: int = 500) -> str | None:
        """Returns a concise summary of the provided content."""
        prompt = f"""Resume el siguiente texto en máximo {max_length} caracteres, \
capturando los puntos más importantes:

{content[:5000]}

RESUMEN (en español):"""
        return self.generate(prompt, timeout=90, temperature=0.2)

`

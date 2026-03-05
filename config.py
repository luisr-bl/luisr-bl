"""
config.py — Configuración centralizada de SandboxLM v4.0.1
Todos los parámetros del sistema en un solo lugar.
"""
import os

# ─────────────────────────────────────────────────────────────────────────────
#  RUTAS DEL SISTEMA
# ─────────────────────────────────────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
BRAIN_TRUTH_DIR = os.path.join(BASE_DIR, 'brain_truth')
EXPERIMENTS_DIR = os.path.join(BASE_DIR, 'experiments')
SESSIONS_DIR    = os.path.join(BASE_DIR, 'sessions')
BACKUP_DIR      = os.path.join(BRAIN_TRUTH_DIR, 'backups')
METADATA_DIR    = os.path.join(BRAIN_TRUTH_DIR, 'metadata')
EMBEDDINGS_DIR  = os.path.join(BRAIN_TRUTH_DIR, 'embeddings')

# ─────────────────────────────────────────────────────────────────────────────
#  MODELOS OLLAMA
# ─────────────────────────────────────────────────────────────────────────────
# deepseek-r1:8b — modelo principal (razonamiento profundo, 5.9 GB)
# Ventajas sobre qwen2.5-coder:1.5b:
#   • 8B parámetros vs 1.5B  → respuestas mucho más precisas y ricas
#   • Cadena de razonamiento <think>  → analiza antes de responder
#   • Mejor comprensión del contexto RAG  → usa mejor los documentos locales
#   • Código, ciencias, humanidades — todo a nivel superior
DEFAULT_MODEL    = "deepseek-r1:8b"
EMBEDDING_MODEL  = "nomic-embed-text"
FALLBACK_MODELS  = ["deepseek-r1:8b", "qwen2.5-coder:1.5b", "phi3:mini", "llama3.2:1b", "mistral:latest"]

OLLAMA_API_URL   = "http://127.0.0.1:11434/api"

# ─────────────────────────────────────────────────────────────────────────────
#  BÚSQUEDA Y VECTORIZACIÓN
#  NOTA: MAX_CONTEXT_CHARS debe ser menor que la ventana del modelo (num_ctx).
#  deepseek-r1:8b  →  num_ctx 16384 (≈ 12 000 chars usables para contexto)
#  Dejar MAX_CONTEXT_CHARS > num_ctx causa que el modelo se bloquee.
# ─────────────────────────────────────────────────────────────────────────────
MAX_EMBEDDING_FILES_PER_SEARCH = 20   # Archivos revisados en búsqueda semántica
MAX_CONTEXT_CHARS              = 6000  # Límite de texto RAG enviado al modelo (<<num_ctx)
CHAT_HISTORY_LIMIT             = 5    # Turnos de historial incluidos en el prompt
CHUNK_SIZE                     = 800  # Tamaño de fragmento en caracteres
CHUNK_OVERLAP                  = 100  # Solapamiento entre chunks
SIMILARITY_THRESHOLD           = 0.40 # Umbral de similitud semántica
TOP_K_RESULTS                  = 4    # Resultados semánticos máximos por búsqueda

# ─────────────────────────────────────────────────────────────────────────────
#  LABORATORIO
# ─────────────────────────────────────────────────────────────────────────────
LAB_EXEC_TIMEOUT   = 20   # segundos — timeout para ejecutar código en el lab
LAB_MAX_PROMPT_LEN = 3000 # caracteres máximos en un prompt de laboratorio

# ─────────────────────────────────────────────────────────────────────────────
#  SERVIDOR WEB
# ─────────────────────────────────────────────────────────────────────────────
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8080

# ─────────────────────────────────────────────────────────────────────────────
#  SEGURIDAD (opcional)
# ─────────────────────────────────────────────────────────────────────────────
# Deja vacío ("") para deshabilitar la autenticación (uso local, por defecto).
# Ponle cualquier valor para requerir Authorization: Bearer <token> en todas
# las llamadas a /api/  (útil si expones el servidor en una red local).
AUTH_TOKEN: str = ""

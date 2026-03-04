"""
core/sessions.py — Persistencia de sesiones de conversación.

Cada sesión se almacena como un archivo JSON en sessions/.
Las sesiones sobreviven reinicios del servidor.
"""
import os
import json
import uuid
import datetime

from config import SESSIONS_DIR


class SessionManager:
    """Loads, saves and lists conversation sessions."""

    def __init__(self):
        os.makedirs(SESSIONS_DIR, exist_ok=True)

    # ── CRUD ────────────────────────────────────────────────────────────────
    def create_session(self) -> str:
        """Creates a new empty session and returns its ID."""
        session_id = str(uuid.uuid4())[:8]
        self._save(session_id, [])
        return session_id

    def get_history(self, session_id: str) -> list[dict]:
        """Loads the full message history for a session."""
        path = self._path(session_id)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def append(self, session_id: str, user_msg: str, ai_msg: str, sources: list[str] = None):
        """Appends a turn to the session log."""
        history = self.get_history(session_id)
        history.append({
            "user":      user_msg,
            "ai":        ai_msg,
            "sources":   sources or [],
            "timestamp": datetime.datetime.now().isoformat(),
        })
        self._save(session_id, history)

    def list_sessions(self, limit: int = 50) -> list[dict]:
        """Returns metadata for the most recent `limit` sessions, sorted newest first."""
        sessions: list[dict] = []
        try:
            filenames = [f for f in os.listdir(SESSIONS_DIR) if f.endswith(".json")]
        except OSError:
            return []

        # Pre-sort by file modification time (newest first) — avoids loading ALL
        # files when we only need the most recent `limit` sessions.
        filenames.sort(
            key=lambda f: os.path.getmtime(os.path.join(SESSIONS_DIR, f)),
            reverse=True,
        )
        # Only read the most recent files
        filenames = filenames[:limit]

        for fname in filenames:
            sid     = fname.replace(".json", "")
            history = self.get_history(sid)
            if not isinstance(history, list):
                continue  # skip corrupt sessions
            try:
                sessions.append({
                    "id":       sid,
                    "messages": len(history),
                    "last":     history[-1]["timestamp"] if history else None,
                    "preview":  history[-1]["user"][:60] if history else "(vacía)",
                })
            except (KeyError, IndexError):
                continue  # skip malformed session entries
        return sorted(sessions, key=lambda x: x["last"] or "", reverse=True)[:limit]

    def delete_session(self, session_id: str) -> bool:
        """Deletes a session file. Returns True if it existed."""
        path = self._path(session_id)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    def delete_old_sessions(self, older_than_days: int = 30) -> int:
        """
        Deletes sessions whose last message is older than `older_than_days` days.
        Returns the number of sessions deleted.
        """
        removed = 0
        cutoff = datetime.datetime.now() - datetime.timedelta(days=older_than_days)
        try:
            filenames = [f for f in os.listdir(SESSIONS_DIR) if f.endswith(".json")]
        except OSError:
            return 0
        for fname in filenames:
            sid     = fname.replace(".json", "")
            history = self.get_history(sid)
            if not isinstance(history, list):
                continue
            # Determine the last activity timestamp
            last_ts = None
            if history:
                try:
                    last_ts = datetime.datetime.fromisoformat(history[-1]["timestamp"])
                except (KeyError, ValueError):
                    pass
            if last_ts is None or last_ts < cutoff:
                try:
                    os.remove(self._path(sid))
                    removed += 1
                except OSError:
                    pass
        if removed:
            print(f"[*] {removed} sesión(es) expirada(s) eliminada(s) (>{older_than_days} días).")
        return removed


    def get_chat_tuples(
        self, session_id: str, limit: int = 5
    ) -> list[tuple[str, str]]:
        """
        Returns the last `limit` turns as (user, ai) tuples —
        the format expected by OllamaLLM.answer_with_context().
        """
        history = self.get_history(session_id)
        return [(m["user"], m["ai"]) for m in history[-limit:]]

    # ── Internals ────────────────────────────────────────────────────────────
    def _path(self, session_id: str) -> str:
        return os.path.join(SESSIONS_DIR, f"{session_id}.json")

    def _save(self, session_id: str, history: list):
        """Atomically writes session to disk."""
        path = self._path(session_id)
        tmp  = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except Exception as e:
            print(f"[!] Error guardando sesión {session_id}: {e}")
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

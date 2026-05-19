import uuid
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

SESSIONS_DIR = Path(".") / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

SESSION_TTL_HOURS = 24
_sessions: dict = {}


def create_session(username: str) -> str:
    session_id = str(uuid.uuid4())
    (SESSIONS_DIR / session_id).mkdir(parents=True, exist_ok=True)
    _sessions[session_id] = {"created": datetime.utcnow().isoformat(), "last_used": datetime.utcnow().isoformat(), "username": username}
    return session_id


def get_session_dir(session_id: str) -> Optional[Path]:
    if session_id not in _sessions:
        d = SESSIONS_DIR / session_id
        if d.exists():
            _sessions[session_id] = {"created": datetime.utcnow().isoformat(), "last_used": datetime.utcnow().isoformat(), "username": "unknown"}
            return d
        return None
    _sessions[session_id]["last_used"] = datetime.utcnow().isoformat()
    return SESSIONS_DIR / session_id


def get_session_info(session_id: str) -> Optional[dict]:
    return _sessions.get(session_id)


def delete_session(session_id: str):
    d = SESSIONS_DIR / session_id
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    _sessions.pop(session_id, None)


def list_active_sessions() -> list:
    now = datetime.utcnow()
    expired = [sid for sid, info in _sessions.items() if now - datetime.fromisoformat(info["last_used"]) > timedelta(hours=SESSION_TTL_HOURS)]
    for sid in expired:
        delete_session(sid)
    return [{"session_id": sid, **info} for sid, info in _sessions.items()]
